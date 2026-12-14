import argparse
import contextlib
import json
import os
import shutil
from collections import defaultdict
from collections.abc import Callable

from truenas_os_pyutils.io import atomic_write

from apps_ci.names import CACHED_CATALOG_FILE_NAME, CACHED_VERSION_FILE_NAME
from apps_exceptions import ValidationErrors
from apps_validation.catalog_json import parse_catalog
from apps_validation.parse import ParseError
from apps_validation.validate_app_version import validate_catalog_item_version_data
from catalog_reader.catalog import (
    retrieve_train_names,
    retrieve_trains_data,
    get_apps_in_trains,
)
from catalog_reader.dev_directory import (
    get_app_version,
    get_ci_development_directory,
    get_to_keep_versions,
    OPTIONAL_METADATA_FILES,
    REQUIRED_METADATA_FILES,
    version_has_been_bumped,
)
from catalog_reader.library import copy_app_libraries
from catalog_reader.names import APP_LIBRARY_SOURCE_DIR
from catalog_reader.train_utils import get_train_path


def get_trains(location: str) -> tuple[dict, dict]:
    preferred_trains: list = []
    trains_to_traverse = retrieve_train_names(get_train_path(location))
    catalog_data: dict = {}
    versions_data: dict = {}
    for train_name, train_data in retrieve_trains_data(
        get_apps_in_trains(trains_to_traverse, location),
        location,
        preferred_trains,
        trains_to_traverse,
        normalize_questions=False,
    )[0].items():
        catalog_data[train_name] = {}
        versions_data[train_name] = {}
        for app_name, app_data in train_data.items():
            catalog_data[train_name][app_name] = {}
            versions_data[train_name][app_name] = {}
            for k, v in app_data.items():
                if k == "versions":
                    versions_data[train_name][app_name][k] = v
                else:
                    catalog_data[train_name][app_name][k] = v

            # We will add capabilities, run as context and risks from latest version to catalog data now
            latest_version = app_data.get("latest_version")
            metadata_info: dict[str, list] = {
                "capabilities": [],
                "run_as_context": [],
                "risks": [],
            }
            if latest_version in app_data.get("versions", {}):
                version_metadata_info = app_data["versions"][latest_version].get(
                    "app_metadata", {}
                )
                metadata_info.update(
                    {
                        key: version_metadata_info.get(key, default)
                        for key, default in metadata_info.items()
                    }
                )
            catalog_data[train_name][app_name].update(metadata_info)

    return catalog_data, versions_data


def validate_train_data(train_data):
    verrors = ValidationErrors()
    try:
        parse_catalog(train_data)
    except ParseError as e:
        verrors.add(f"catalog_json.{e.path}" if e.path else "catalog_json", e.message)
    verrors.check()


def validate_versions_data(versions_data):
    verrors = ValidationErrors()
    for train_name, train_data in versions_data.items():
        for app_name, app_version_data in train_data.items():
            validate_catalog_item_version_data(
                app_version_data["versions"], f"{train_name}.{app_name}", verrors
            )
    verrors.check()


def get_apps_to_publish(catalog_path: str) -> dict:
    ci_dev_dir = get_ci_development_directory(catalog_path)
    to_publish_apps = defaultdict(list)
    for train_name in os.listdir(ci_dev_dir):
        train_path = os.path.join(ci_dev_dir, train_name)
        if not os.path.isdir(train_path):
            continue

        for app_name in os.listdir(train_path):
            app_path = os.path.join(train_path, app_name)
            if not os.path.isdir(app_path):
                continue

            app_current_version = get_app_version(app_path)
            if version_has_been_bumped(
                os.path.join(catalog_path, "trains", train_name, app_name),
                app_current_version,
            ):
                to_publish_apps[train_name].append(
                    {"name": app_name, "version": app_current_version}
                )

    return to_publish_apps


def ignore_app_library_source(
    dev_app_path: str,
) -> Callable[[str, list[str]], list[str]]:
    """
    Skip the app's lib/ directory when copying the app to the trains.
    copy_app_libraries publishes its contents under templates/library/<train>/<app>/v<version> instead.
    """

    def ignore(directory: str, names: list[str]) -> list[str]:
        return (
            [APP_LIBRARY_SOURCE_DIR]
            if directory == dev_app_path and APP_LIBRARY_SOURCE_DIR in names
            else []
        )

    return ignore


def publish_updated_apps(catalog_path: str) -> None:
    ci_dev_directory = get_ci_development_directory(catalog_path)
    if not os.path.isdir(ci_dev_directory):
        return

    for train_name, apps in get_apps_to_publish(catalog_path).items():
        dev_train_path = os.path.join(ci_dev_directory, train_name)
        publish_train_path = os.path.join(get_train_path(catalog_path), train_name)
        os.makedirs(publish_train_path, exist_ok=True)

        for app in apps:
            app_name, app_version = app["name"], app["version"]
            dev_app_path = os.path.join(dev_train_path, app_name)
            publish_app_path = os.path.join(publish_train_path, app_name)
            publish_app_version_path = os.path.join(publish_app_path, app_version)
            required_versions = get_to_keep_versions(dev_app_path)
            os.makedirs(publish_app_path, exist_ok=True)

            dev_item_yaml_path = os.path.join(dev_app_path, "item.yaml")
            publish_item_yaml_path = os.path.join(publish_app_path, "item.yaml")

            shutil.copy(dev_item_yaml_path, publish_item_yaml_path)
            shutil.copytree(
                dev_app_path,
                publish_app_version_path,
                ignore=ignore_app_library_source(dev_app_path),
            )
            # Replaces any library copies the dev directory has with ones built from the catalog library and lib/
            copy_app_libraries(catalog_path, dev_app_path, publish_app_version_path)

            for file_name in OPTIONAL_METADATA_FILES + REQUIRED_METADATA_FILES:
                with contextlib.suppress(OSError):
                    os.unlink(os.path.join(publish_app_version_path, file_name))

            ix_values_path = os.path.join(publish_app_version_path, "ix_values.yaml")
            values_path = os.path.join(publish_app_version_path, "values.yaml")
            if not os.path.exists(ix_values_path) and os.path.exists(values_path):
                shutil.move(values_path, ix_values_path)

            for version in os.listdir(publish_app_path):
                version_path = os.path.join(publish_app_path, version)
                if not os.path.isdir(version_path) or version in required_versions:
                    continue

                if version != app_version:
                    shutil.rmtree(version_path)

            print(
                f"[\033[92mOK\x1b[0m]\tPublished {app_name!r} having {app_version!r} version "
                f"to {train_name!r} train successfully!"
            )


def update_catalog_file(location: str) -> None:
    catalog_file_path = os.path.join(location, CACHED_CATALOG_FILE_NAME)
    catalog_data, versions_data = get_trains(location)
    validate_train_data(catalog_data)
    validate_versions_data(versions_data)

    with atomic_write(catalog_file_path, uid=-1, gid=-1) as f:
        f.write(json.dumps(catalog_data, indent=4))

    print(f"[\033[92mOK\x1b[0m]\tUpdated {catalog_file_path!r} successfully!")

    for train_name, train_data in versions_data.items():
        for app_name, app_data in train_data.items():
            version_path = os.path.join(
                get_train_path(location), train_name, app_name, CACHED_VERSION_FILE_NAME
            )
            with atomic_write(version_path, uid=-1, gid=-1) as f:
                f.write(json.dumps(app_data["versions"], indent=4))

            print(f"[\033[92mOK\x1b[0m]\tUpdated {version_path!r} successfully!")


def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(help="sub-command help", dest="action")

    publish_setup = subparsers.add_parser(
        "publish", help="Publish apps of TrueNAS catalog"
    )
    publish_setup.add_argument("--path", help="Specify path of TrueNAS catalog")

    parser_setup = subparsers.add_parser("update", help="Update TrueNAS catalog")
    parser_setup.add_argument("--path", help="Specify path of TrueNAS catalog")

    args = parser.parse_args()
    if args.action == "publish":
        publish_updated_apps(args.path)
    elif args.action == "update":
        # FIXME: I am broken atm due to last update field apparently
        update_catalog_file(args.path)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
