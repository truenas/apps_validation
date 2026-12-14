import dataclasses
import os
from typing import Annotated

import yaml

from apps_exceptions import ValidationErrors

from .parse import ParseError, parse
from .utils import check_version, safe_yaml_load


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class VersionRange:
    # TrueNAS compares these with packaging.version.Version
    min_version: Annotated[str, check_version] = ""
    max_version: Annotated[str, check_version] = ""


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class Migration:
    file: str
    from_: VersionRange = dataclasses.field(
        default_factory=VersionRange, metadata={"key": "from"}
    )
    target: VersionRange = dataclasses.field(default_factory=VersionRange)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class AppMigrations:
    """app_migrations.yaml of an app version, TrueNAS reads it too so unknown fields are allowed"""

    migrations: list[Migration]


def get_migration_file_names(migration_yaml_path: str, schema: str) -> list[str]:
    verrors = ValidationErrors()
    try:
        with open(migration_yaml_path, "r") as f:
            yaml_data = safe_yaml_load(f)
            # Collect file names from the migrations
            files = [migration["file"] for migration in yaml_data["migrations"]]
        return files
    except FileNotFoundError:
        return []
    except yaml.YAMLError:
        verrors.add(f"{schema}.yaml_file", "Must be a valid YAML file")

    verrors.check()
    return []


def validate_migration_config(migration_yaml_path: str, schema: str):
    verrors = ValidationErrors()
    with open(migration_yaml_path, "r") as f:
        try:
            data = safe_yaml_load(f)
        except yaml.YAMLError:
            verrors.add(f"{schema}.yaml_file", "Must be a valid YAML file")

    verrors.check()

    try:
        parse(AppMigrations, data, strict=False)
    except ParseError as e:
        verrors.add(f"{schema}.{e.path}" if e.path else schema, e.message)

    verrors.check()


def validate_migration_file(migration_file_path: str, schema: str):
    verrors = ValidationErrors()
    if not os.path.isfile(migration_file_path):
        verrors.add(schema, f"{migration_file_path} is not a valid file")
    else:
        if not os.access(migration_file_path, os.X_OK):
            verrors.add(schema, f"{migration_file_path} is not executable")

        with open(migration_file_path, "r") as r:
            if not r.readline().startswith("#!"):
                verrors.add(schema, "Migration file should start with shebang line")

    verrors.check()
