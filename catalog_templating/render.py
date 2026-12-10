import collections
import contextlib
import importlib
import importlib.util
import json
import os
import shutil
import sys
import types
import uuid

from jinja2 import Environment, FileSystemLoader

from apps_exceptions import ValidationError
from catalog_reader.app_utils import get_app_basic_details
from catalog_reader.names import (
    NATIVE_APP_LIBRARY_DIR,
    NATIVE_RENDER_FILE,
    get_app_library_dir_name_from_version,
    get_base_library_dir_name_from_version,
)


NATIVE_RENDER_OUTPUT = "docker-compose.yaml"


def render_templates(app_version_path: str, test_values: dict) -> dict:
    app_details = get_app_basic_details(app_version_path)
    if not app_details:
        raise ValidationError(
            "app_version_path",
            "Unable to retrieve app metadata from specified app version path",
        )

    template_path = os.path.join(app_version_path, "templates")
    if not os.path.isdir(os.path.join(template_path, "library")):
        return {}

    library_path = os.path.join(template_path, "library")
    base_lib = get_global_library_path(library_path, app_details)
    native_app_lib = os.path.join(template_path, NATIVE_APP_LIBRARY_DIR)
    if os.path.isfile(os.path.join(native_app_lib, NATIVE_RENDER_FILE)) and os.path.isdir(base_lib):
        return render_native(base_lib, native_app_lib, test_values)

    # Apps not migrated to app.py yet. Drop this path (and the jinja2 dependency) once every app renders natively
    return render_jinja(template_path, library_path, app_details, test_values)


# FIXME: Drop with Jinja support, together with import_library, import_app_modules, get_app_library_path
#  and the jinja2 dependency
def render_jinja(
    template_path: str, library_path: str, app_details: dict, values: dict
) -> dict:
    """Render every templates/*.yaml through Jinja, with the libraries exposed as `ix_lib`."""
    template_libs = import_library(library_path, app_details)
    file_loader = FileSystemLoader(template_path)
    env = Environment(
        loader=file_loader,
        extensions=["jinja2.ext.do", "jinja2.ext.loopcontrols", "jinja2.ext.debug"],
    )
    rendered_templates = {}
    with os.scandir(template_path) as sdir:
        for i in filter(lambda x: x.is_file() and x.name.endswith(".yaml"), sdir):
            # TODO: Let's look to adding dynamic filter support in the future
            # env.filters['make_capital'] = lambda st: st.upper()
            rendered_templates[i.name] = env.get_template(i.name).render(
                {"ix_lib": template_libs, "values": values}
            )

    return rendered_templates


def get_global_library_path(library_path: str, app_config: dict) -> str:
    """The base library the app uses (base_v1_0_0)."""
    return os.path.join(library_path, get_base_library_dir_name_from_version(app_config["lib_version"]))


# FIXME: Drop with Jinja support (only import_library uses it, the native renderer reads templates/lib)
def get_app_library_path(library_path: str, app_config: dict) -> str:
    """The app's own library (<train>/<app>/v1_0_1)."""
    return os.path.join(
        library_path,
        app_config["train"],
        app_config["name"],
        get_app_library_dir_name_from_version(app_config["version"]),
    )


def render_native(base_lib: str, app_lib: str, values: dict) -> dict:
    """
    Render an app whose library has an `app.py` with `render(lib, values) -> dict`, without Jinja.

    Its templates/docker-compose.yaml stays a one-line Jinja stub calling the same function, for TrueNAS releases
    whose renderer predates this path. The output matches the stub's `tojson`: JSON with sorted keys.
    Both libraries are loaded as real packages under per-render names, so relative imports resolve within them
    (no duplicate modules) and apps rendered in one process never share module state.
    """
    prefix = f"_tn_render_{uuid.uuid4().hex}"
    try:
        lib = import_package(f"{prefix}_base", base_lib)
        app = importlib.import_module(
            f"{import_package(f'{prefix}_app', app_lib).__name__}.app"
        )
        rendered = app.render(lib, values)
    finally:
        for name in [name for name in sys.modules if name.startswith(prefix)]:
            del sys.modules[name]
        remove_pycache(base_lib)
        remove_pycache(app_lib)

    return {NATIVE_RENDER_OUTPUT: json.dumps(rendered, sort_keys=True)}


def import_package(name: str, path: str) -> types.ModuleType:
    init_file = os.path.join(path, "__init__.py")
    if not os.path.isfile(init_file):
        # No __init__.py: an empty package whose submodules come from path
        module = types.ModuleType(name)
        module.__path__ = [path]
        sys.modules[name] = module
        return module

    spec = importlib.util.spec_from_file_location(
        name, init_file, submodule_search_locations=[path]
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Registered before running it, so its own relative imports find it
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# FIXME: Drop with Jinja support (only render_jinja uses it)
def import_library(library_path: str, app_config) -> dict:
    modules_context: dict[str, dict] = collections.defaultdict(dict)
    # 2 dirs which we want to import from
    global_base_lib = get_global_library_path(library_path, app_config)
    app_lib = get_app_library_path(library_path, app_config)
    additional_package_syspath = []
    if app_config["lib_version"] and os.path.isdir(global_base_lib):
        modules_context["base"] = import_app_modules(
            global_base_lib, os.path.basename(global_base_lib)
        )  # base_v1_0_0
        additional_package_syspath.append(global_base_lib)
    if os.path.isdir(app_lib):
        modules_context[app_config["train"]] = {
            app_config["name"]: import_app_modules(
                app_lib, os.path.basename(app_lib), additional_package_syspath
            )  # v1_0_1
        }

    return modules_context


# FIXME: Drop with Jinja support (only import_library uses it)
def import_app_modules(
    modules_path: str,
    parent_module_name: str,
    additional_package_syspath: list | None = None,
) -> dict:

    def import_module_context(module_name, file_path):
        try:
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            assert spec is not None
            assert spec.loader is not None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        except Exception as e:
            raise Exception(
                f"Unable to import module {module_name!r} from {file_path!r}: {e!r}.\n\n"
                "This could be due to various reasons with primary being:\n1) The module is not a valid python module "
                "which can be imported i.e might have syntax errors\n2) The module has already been imported and "
                "then has been changed but the version for the module has not been bumped."
            )
        return module

    additional_package_syspath = (additional_package_syspath or []) + [modules_path]
    sub_modules_context = {}
    try:
        sys.path.extend(
            [os.path.dirname(entry) for entry in additional_package_syspath]
        )
        with os.scandir(modules_path) as sdir:
            for i in filter(lambda x: x.is_file() and x.name.endswith(".py"), sdir):
                sub_modules = i.name.removesuffix(".py")
                sub_modules_context[sub_modules] = import_module_context(
                    f"{parent_module_name}.{sub_modules}",
                    os.path.join(modules_path, i.name),
                )
    finally:
        for entry in additional_package_syspath:
            # The parent directory is what was added above, removing entry itself left it on sys.path for good
            with contextlib.suppress(ValueError):
                sys.path.remove(os.path.dirname(entry))

            remove_pycache(entry)

    return sub_modules_context


def remove_pycache(library_path: str):
    shutil.rmtree(os.path.join(library_path, "__pycache__"), ignore_errors=True)
