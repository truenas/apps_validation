import copy
import os
import pathlib
import re

import yaml

from apps_exceptions import ValidationErrors
from apps_validation.utils import safe_yaml_load
from catalog_reader.app_utils import get_app_basic_details, get_values
from catalog_reader.names import NATIVE_APP_LIBRARY_DIR, NATIVE_RENDER_FILE
from catalog_templating.render import (
    get_global_library_path,
    render_jinja,
    render_native,
    render_templates,
)

from .names import get_test_values_dir_path, get_test_values_from_test_dir
from .portals import validate_portals_and_notes

RE_APP_VERSION = re.compile(r"^v\d+_\d+_\d+$")
RE_BASE_LIB_VERSION = re.compile(r"^base_v\d+_\d+_\d+$")


def validate_templates(
    app_path: str, schema: str, verrors: ValidationErrors, require_test_values: bool = False
) -> None:
    templates_dir = pathlib.Path(os.path.join(app_path, "templates"))
    if not templates_dir.exists():
        verrors.add(schema, "Templates directory does not exist")
    elif not templates_dir.is_dir():
        verrors.add(schema, "Templates is not a directory")
    else:
        if (library_path := templates_dir / "library").is_dir():
            validate_library(app_path, f"{schema}.library", verrors)
        elif library_path.exists():
            verrors.add(f"{schema}.library", "Library is not a directory")

        if (templates_dir / NATIVE_APP_LIBRARY_DIR / NATIVE_RENDER_FILE).is_file():
            # Native apps render from templates/lib/app.py, their template files are only stubs for older releases
            validate_template_rendering(app_path, schema, verrors, require_test_values)
        else:
            # FIXME: Drop with Jinja support. Every app renders natively then, so this branch becomes an error:
            #  verrors.add(schema, f'{NATIVE_APP_LIBRARY_DIR}/{NATIVE_RENDER_FILE} not found in templates directory')
            found_compose_file = False
            for entry in templates_dir.iterdir():
                if entry.name.endswith(".yaml"):
                    if not entry.is_file():
                        verrors.add(schema, f"{entry.name!r} template file is not a file")
                    else:
                        found_compose_file = True

            if not found_compose_file:
                verrors.add(schema, "No template files found in templates directory")
            else:
                validate_template_rendering(app_path, schema, verrors, require_test_values)

    verrors.check()


def validate_template_rendering(
    app_path: str, schema: str, verrors: ValidationErrors, require_test_values: bool = False
) -> None:
    test_values_files = []
    if not pathlib.Path(get_test_values_dir_path(app_path)).exists():
        # Apps are published without their test values, only the dev directory has to have them
        if require_test_values:
            verrors.add(
                f"{schema}.test_values",
                f"Test values directory does not exist at {get_test_values_dir_path(app_path)!r}",
            )

    elif not (test_values_files := get_test_values_from_test_dir(app_path)):
        verrors.add(f"{schema}.test_values", "No test values files found")

    verrors.check()

    rendered_config = {}
    for test_values_file in test_values_files:
        try:
            rendered = render_templates(
                app_path,
                get_values(os.path.join(get_test_values_dir_path(app_path), test_values_file))
                | get_values(os.path.join(app_path, "ix_values.yaml")),
            )
        except Exception as e:
            verrors.add(schema, f"Failed to render templates using {test_values_file!r}: {e}")
        else:
            if not rendered:
                verrors.add(schema, f"No templates were rendered with {test_values_file!r}")
            else:
                for file_name, rendered_template in rendered.items():
                    try:
                        rendered_config.update(safe_yaml_load(rendered_template))
                    except yaml.YAMLError as e:
                        verrors.add(
                            f"{schema}.{file_name}",
                            f"Failed to verify rendered template is a valid yaml file using {test_values_file!r}: {e}",
                        )

        if rendered_config:
            try:
                validate_portals_and_notes(schema, rendered_config)
            except ValidationErrors as ve:
                verrors.extend(ve)


# FIXME: Drop with Jinja support, there is no stub left to compare with
def validate_native_render_parity(app_path: str, schema: str, verrors: ValidationErrors) -> None:
    """
    A native app is published twice: templates/lib for the native renderer and the app library for the Jinja stub
    of older releases. Both have to render the same compose file with every test values file.
    Only for the dev directory in CI, middleware never renders an app twice.
    """
    template_path = os.path.join(app_path, "templates")
    native_app_lib = os.path.join(template_path, NATIVE_APP_LIBRARY_DIR)
    if not os.path.isfile(os.path.join(native_app_lib, NATIVE_RENDER_FILE)):
        return

    library_path = os.path.join(template_path, "library")
    app_details = get_app_basic_details(app_path)
    base_lib = get_global_library_path(library_path, app_details)
    # Sorted, so the errors come out in the same order on every filesystem
    for test_values_file in sorted(get_test_values_from_test_dir(app_path)):
        values = get_values(os.path.join(get_test_values_dir_path(app_path), test_values_file)) | get_values(
            os.path.join(app_path, "ix_values.yaml")
        )
        try:
            native = render_native(base_lib, native_app_lib, copy.deepcopy(values))
            stub = render_jinja(template_path, library_path, app_details, copy.deepcopy(values))
        except Exception as e:
            verrors.add(
                f"{schema}.parity", f"Failed to render natively and through the stub using {test_values_file!r}: {e}"
            )
            continue

        if differing := get_rendered_differences(parse_rendered(native), parse_rendered(stub)):
            verrors.add(
                f"{schema}.parity",
                f"Native and stub renders differ using {test_values_file!r} in {', '.join(differing)}",
            )


# FIXME: Drop with Jinja support, there is no stub left to compare with
def parse_rendered(rendered: dict[str, str]) -> dict[str, dict]:
    return {file_name: safe_yaml_load(content) or {} for file_name, content in rendered.items()}


# FIXME: Drop with Jinja support, there is no stub left to compare with
def get_rendered_differences(first: dict[str, dict], second: dict[str, dict]) -> list[str]:
    """Rendered files only one side has, then <file>:<top level key> for the keys that differ."""
    differences = sorted(first.keys() ^ second.keys())
    for file_name in sorted(first.keys() & second.keys()):
        a, b = first[file_name], second[file_name]
        differences.extend(f"{file_name}:{key}" for key in sorted(a.keys() | b.keys()) if a.get(key) != b.get(key))
    return differences


def validate_library(app_path: str, schema: str, verrors: ValidationErrors) -> None:
    library_dir = pathlib.Path(os.path.join(app_path, "templates/library"))
    library_contents = list(library_dir.iterdir())
    if not library_contents:
        return
    elif len(library_contents) > 2:
        verrors.add(schema, "Library directory should only contain library version from the catalog or the app")

    app_config = get_app_basic_details(app_path)
    app_library = pathlib.Path(
        os.path.join(
            library_dir.name, app_config["train"], app_config["name"], f"v{app_config['version'].replace('.', '_')}"
        )
    )
    # We expect 2 paths here, one for the base library and one for the app library
    for entry in library_contents:
        if RE_BASE_LIB_VERSION.findall(entry.name):
            if not entry.is_dir():
                verrors.add(schema, f"Base library {entry.name!r} is not a directory")
        elif entry.name == app_config["train"]:
            if app_library.exists() and not app_library.is_dir():
                verrors.add(schema, f"App library {app_library.name!r} is not a directory")
        else:
            verrors.add(schema, f"Unexpected library found: {entry.name!r}")
