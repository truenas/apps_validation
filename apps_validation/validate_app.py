import dataclasses
import json
import os

from apps_ci.names import CACHED_VERSION_FILE_NAME
from apps_exceptions import ValidationErrors

from .parse import ParseError, parse
from .utils import safe_yaml_load
from .validate_app_version import (
    validate_catalog_item_version_data,
    validate_catalog_item_version,
)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ItemConfig:
    """item.yaml of an app"""

    categories: list[str]
    icon_url: str = ""
    screenshots: list[str] = dataclasses.field(default_factory=list)
    tags: list[str] = dataclasses.field(default_factory=list)


def validate_catalog_item(
    catalog_item_path: str, schema: str, train_name: str, validate_versions: bool = True
):
    # We should ensure that each catalog item has at least 1 version available
    # Also that we have item.yaml present
    verrors = ValidationErrors()
    item_name = os.path.join(catalog_item_path)
    files = []
    versions = []

    if not os.path.isdir(catalog_item_path):
        verrors.add(schema, "Catalog item must be a directory")
    verrors.check()

    for file_dir in os.listdir(catalog_item_path):
        complete_path = os.path.join(catalog_item_path, file_dir)
        if os.path.isdir(complete_path):
            versions.append(complete_path)
        else:
            files.append(file_dir)

    if not versions:
        verrors.add(f"{schema}.versions", f"No versions found for {item_name} item.")

    if "item.yaml" not in files:
        verrors.add(f"{schema}.item", "Item configuration (item.yaml) not found")
    else:
        with open(os.path.join(catalog_item_path, "item.yaml"), "r") as f:
            item_config = safe_yaml_load(f)

        try:
            parse(ItemConfig, item_config)
        except ParseError as e:
            verrors.add(
                f"{schema}.item_config.{e.path}" if e.path else f"{schema}.item_config",
                e.message,
            )

    cached_version_file_path = os.path.join(catalog_item_path, CACHED_VERSION_FILE_NAME)
    if os.path.exists(cached_version_file_path):
        try:
            with open(cached_version_file_path, "r") as f:
                validate_catalog_item_version_data(
                    json.loads(f.read()),
                    f"{schema}.{CACHED_VERSION_FILE_NAME}",
                    verrors,
                )
        except json.JSONDecodeError:
            verrors.add(
                f"{schema}.{CACHED_VERSION_FILE_NAME}",
                f"{CACHED_VERSION_FILE_NAME!r} is not a valid json file",
            )

    for version_path in versions if validate_versions else []:
        try:
            validate_catalog_item_version(
                version_path,
                f"{schema}.versions.{os.path.basename(version_path)}",
                train_name=train_name,
            )
        except ValidationErrors as e:
            verrors.extend(e)

    verrors.check()
