import os

import yaml

from apps_exceptions import ValidationErrors
from catalog_reader.dev_directory import (
    REQUIRED_METADATA_FILES,
    get_app_version,
    get_ci_development_directory,
    get_to_keep_versions,
    version_has_been_bumped,
)
from catalog_reader.names import TO_KEEP_VERSIONS
from catalog_reader.train_utils import get_train_path

from .app_version import validate_app_version_file
from .parse import ParseError
from .validate_app_version import validate_catalog_item_version
from .validate_deprecated_apps_file import validate_deprecated_apps
from .validate_library import validate_base_libraries
from .validate_templates import validate_native_render_parity


def validate_dev_directory_structure(catalog_path: str, to_check_apps: dict) -> None:
    verrors = ValidationErrors()
    dev_directory = get_ci_development_directory(catalog_path)
    if not os.path.exists(dev_directory):
        return

    for train_name in filter(
        lambda name: name in to_check_apps and os.path.isdir(os.path.join(dev_directory, name)),
        os.listdir(dev_directory),
    ):
        validate_train(
            catalog_path, os.path.join(dev_directory, train_name), f"dev.{train_name}", to_check_apps[train_name]
        )

    validate_base_libraries(catalog_path, verrors)
    verrors.check()


def validate_train(catalog_path: str, train_path: str, schema: str, to_check_apps: list) -> None:
    verrors = ValidationErrors()
    train_name = os.path.basename(train_path)
    for app_name in filter(lambda name: os.path.isdir(os.path.join(train_path, name)), os.listdir(train_path)):
        if app_name not in to_check_apps:
            continue

        app_path = os.path.join(train_path, app_name)
        published_train_app_path = os.path.join(get_train_path(catalog_path), train_name, app_name)
        try:
            validate_app(app_path, f"{schema}.{app_name}", train_name, published_train_app_path)
        except ValidationErrors as ve:
            verrors.extend(ve)
        else:
            if not os.path.exists(published_train_app_path):
                # The application is new and we are good
                continue

            if not version_has_been_bumped(published_train_app_path, get_app_version(app_path)):
                verrors.add(
                    f"{schema}.{app_name}.version",
                    "Version must be bumped as app has been changed but version has not been updated",
                )

        verrors.check()


def validate_app(app_dir_path: str, schema: str, train_name: str, published_app_path: str) -> None:
    app_name = os.path.basename(app_dir_path)
    chart_version_path = os.path.join(app_dir_path, "app.yaml")
    verrors = validate_app_version_file(ValidationErrors(), chart_version_path, schema, app_name)
    validate_deprecated_apps(app_dir_path, schema, verrors)
    verrors.check()

    # Needs a valid app.yaml for the current version
    validate_keep_versions(app_dir_path, schema, get_app_version(app_dir_path), published_app_path, verrors)
    verrors.check()

    validate_catalog_item_version(
        app_dir_path,
        schema,
        get_app_version(app_dir_path),
        app_name,
        True,
        train_name=train_name,
        require_test_values=True,
    )
    # FIXME: Drop with Jinja support
    validate_native_render_parity(app_dir_path, f"{schema}.templates", verrors)
    verrors.check()

    required_files = set(REQUIRED_METADATA_FILES)
    available_files = set(
        f for f in filter(lambda f: os.path.isfile(os.path.join(app_dir_path, f)), os.listdir(app_dir_path))
    )
    if missing_files := required_files - available_files:
        verrors.add(f"{schema}.required_files", f"{', '.join(missing_files)!r} file(s) must be specified")
    verrors.check()


def validate_keep_versions(
    app_dir_path: str,
    schema: str,
    current_version: str,
    published_app_path: str,
    verrors: ValidationErrors,
):
    """
    Publishing deletes every published version of the app that is not listed here, a listed version that is not
    published (and is not the version being published now) would be silently ignored.
    """
    try:
        to_keep_versions = get_to_keep_versions(app_dir_path)
    except yaml.YAMLError:
        verrors.add(f"{schema}.{TO_KEEP_VERSIONS}", "Invalid yaml format")
        return
    except ParseError as e:
        verrors.add(f"{schema}.{TO_KEEP_VERSIONS}.{e.path}" if e.path else f"{schema}.{TO_KEEP_VERSIONS}", e.message)
        return

    for index, version in enumerate(to_keep_versions):
        if version != current_version and not os.path.isdir(os.path.join(published_app_path, version)):
            verrors.add(f"{schema}.{TO_KEEP_VERSIONS}.{index}", f"Version {version} is not published")
