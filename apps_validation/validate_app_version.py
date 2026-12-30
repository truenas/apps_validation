import os
import pathlib

import yaml

from apps_exceptions import ValidationErrors
from catalog_reader.app_utils import get_app_basic_details
from catalog_reader.hash_utils import get_hash_of_directory
from catalog_reader.names import get_base_library_dir_name_from_version

from .app_version import AppVersions, validate_app_version_file
from .ix_values import validate_ix_values, validate_renovate_finds_images
from .parse import ParseError, parse
from .utils import check_version, safe_yaml_load
from .validate_migrations import get_migration_file_names, validate_migration_config, validate_migration_file
from .validate_questions import validate_questions_yaml
from .validate_templates import validate_templates

WANTED_FILES_IN_ITEM_VERSION = {
    "app.yaml",
    "questions.yaml",
    "README.md",
}


def validate_catalog_item_version_data(version_data: dict, schema: str, verrors: ValidationErrors) -> ValidationErrors:
    if isinstance(version_data, dict):
        # A version that fails validation gets only a few keys and the reason in healthy_error.
        # Report that reason, not the keys it lacks.
        unhealthy = {
            version
            for version, details in version_data.items()
            if isinstance(details, dict) and details.get("healthy") is False
        }
        for version in sorted(unhealthy):
            verrors.add(f"{schema}.{version}", version_data[version].get("healthy_error") or "Version is not healthy")

        version_data = {version: details for version, details in version_data.items() if version not in unhealthy}

    try:
        parse(AppVersions, version_data)
    except ParseError as e:
        verrors.add(f"{schema}.{e.path}" if e.path else schema, e.message)
    return verrors


def validate_catalog_item_version(
    version_path: str,
    schema: str,
    version_name: str | None = None,
    item_name: str | None = None,
    validate_values: bool = False,
    train_name: str | None = None,
    require_test_values: bool = False,
):
    verrors = ValidationErrors()
    version_name = version_name or os.path.basename(version_path)
    item_name = item_name or version_path.split("/")[-2]
    try:
        check_version(version_name)
    except ValueError as e:
        verrors.add(f"{schema}.name", f"{version_name!r} {e}")

    files_diff = WANTED_FILES_IN_ITEM_VERSION - set(os.listdir(version_path))
    if files_diff:
        verrors.add(f"{schema}.required_files", f"Missing {', '.join(files_diff)} required configuration files.")

    app_version_path = os.path.join(version_path, "app.yaml")
    validate_app_version_file(verrors, app_version_path, schema, item_name, version_name, train_name=train_name)
    app_basic_details = get_app_basic_details(version_path)
    if app_basic_details.get("lib_version") is not None:
        # Now we just want to make sure that actual directory for this lib version exists
        base_lib_dir = pathlib.Path(
            os.path.join(
                version_path,
                "templates/library",
                get_base_library_dir_name_from_version(app_basic_details["lib_version"]),
            )
        )
        if not base_lib_dir.exists():
            verrors.add(
                f"{schema}.lib_version",
                f"Specified {app_basic_details['lib_version']!r} library version does not exist",
            )
        elif not base_lib_dir.is_dir():
            verrors.add(f"{schema}.lib_version", f"{base_lib_dir!r} is not a directory")
        elif get_hash_of_directory(str(base_lib_dir)) != app_basic_details["lib_version_hash"]:
            verrors.add(f"{schema}.lib_version", "Library version hash does not match with the actual library version")

    questions_path = os.path.join(version_path, "questions.yaml")
    migrations_yaml_path = os.path.join(version_path, "app_migrations.yaml")
    app_migrations_dir = os.path.join(version_path, "migrations")
    if os.path.exists(questions_path):
        try:
            validate_questions_yaml(questions_path, f"{schema}.questions_configuration")
        except ValidationErrors as v:
            verrors.extend(v)

    # Validating structure of app_migrations YAML
    if os.path.exists(migrations_yaml_path):
        try:
            validate_migration_config(migrations_yaml_path, f"{schema}.migrations_configuration")
        except ValidationErrors as v:
            verrors.extend(v)

    # Validating actual migration files
    if os.path.exists(migrations_yaml_path):
        try:
            filenames = get_migration_file_names(migrations_yaml_path, f"{schema}.migrations_configuration")
            if filenames and not os.path.isdir(app_migrations_dir):
                verrors.add(
                    f"{schema}.migrations_configuration",
                    f"{app_migrations_dir!r} directory is missing, but app_migrations.yaml lists migration files",
                )
            else:
                for filename in filenames:
                    migration_file_path = os.path.join(app_migrations_dir, filename)
                    validate_migration_file(migration_file_path, f"{schema}.migration_file.{filename}")
        except ValidationErrors as v:
            verrors.extend(v)

    validate_templates(version_path, f"{schema}.templates", verrors, require_test_values)

    ix_values_path = os.path.join(version_path, "ix_values.yaml")
    if os.path.exists(ix_values_path):
        try:
            validate_ix_values_yaml(ix_values_path, f"{schema}.values_configuration")
        except ValidationErrors as v:
            verrors.extend(v)

    # validate_app_migrations(verrors, version_path, f'{schema}.app_migrations')
    # FIXME: Add validation for app migrations

    verrors.check()


def validate_ix_values_yaml(ix_values_yaml_path: str, schema: str):
    verrors = ValidationErrors()

    with open(ix_values_yaml_path) as f:
        raw = f.read()

    try:
        ix_values = safe_yaml_load(raw)
    except yaml.YAMLError:
        verrors.add(schema, "Must be a valid yaml file")
        raise verrors from None

    validate_renovate_finds_images(schema, validate_ix_values(schema, ix_values), raw)
