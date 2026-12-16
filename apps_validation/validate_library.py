import contextlib
import pathlib
import yaml

from collections import defaultdict

from apps_exceptions import ValidationErrors
from catalog_reader.dev_directory import get_ci_development_directory
from catalog_reader.library import get_library_hashes, get_hashes_of_base_lib_versions
from catalog_reader.names import get_library_path, get_library_hashes_path

from .utils import check_version, safe_yaml_load


def validate_used_library_versions(catalog_path: str, verrors: ValidationErrors) -> None:
    """
    Every dev app's lib_version has to exist in the library, validation and publish copy it from there.
    Only changed apps get validated, so a removed version would otherwise fail a later PR changing one of its apps
    """
    library_path = pathlib.Path(get_library_path(catalog_path))
    missing_versions = defaultdict(list)
    for app_config_path in sorted(pathlib.Path(get_ci_development_directory(catalog_path)).glob('*/*/app.yaml')):
        # A broken app.yaml is reported by the validation of that app
        with contextlib.suppress(yaml.YAMLError):
            with open(app_config_path, 'r') as f:
                app_config = safe_yaml_load(f)
            lib_version = app_config.get('lib_version') if isinstance(app_config, dict) else None
            if lib_version and not (library_path / str(lib_version)).is_dir():
                missing_versions[str(lib_version)].append(f'{app_config_path.parts[-3]}/{app_config_path.parts[-2]}')

    for lib_version, apps in missing_versions.items():
        verrors.add(f'library.{lib_version}', f'Library version is used by {", ".join(apps)} but does not exist')


def validate_library_hashes(hashes, verrors: ValidationErrors) -> None:
    # A malformed file never matches the generated hashes, this only points at the malformed entries
    if not isinstance(hashes, dict):
        verrors.add('library.hashes', 'Must be a mapping of library versions to their hashes')
        return

    for version, version_hash in hashes.items():
        try:
            # YAML reads an unquoted 2.3 as a number, which is not a version either
            check_version(str(version))
        except ValueError as e:
            verrors.add(f'library.hashes.{version}', f'{version!r} {e}')
            continue

        if not isinstance(version_hash, str):
            verrors.add(f'library.hashes.{version}', 'Hash must be a string')


def validate_base_libraries(catalog_path: str, verrors: ValidationErrors) -> None:
    library_path = get_library_path(catalog_path)
    library_path_obj = pathlib.Path(library_path)
    if not library_path_obj.exists():
        return

    found_libs = False
    for entry in filter(lambda e: e.is_dir(), library_path_obj.iterdir()):
        try:
            check_version(entry.name)
        except ValueError:
            verrors.add(
                f'library.{entry.name}', 'Library version folder should conform to semantic versioning i.e 1.0.0'
            )
        else:
            found_libs = True

    if found_libs and not pathlib.Path(get_library_hashes_path(library_path)).exists():
        verrors.add('library', 'Library hashes file is missing')

    validate_used_library_versions(catalog_path, verrors)

    verrors.check()

    get_local_hashes_contents = get_library_hashes(library_path)
    validate_library_hashes(get_local_hashes_contents, verrors)
    verrors.check()

    try:
        hashes = get_hashes_of_base_lib_versions(catalog_path)
    except Exception as e:
        verrors.add('library', f'Error while generating hashes for library versions: {e}')
    else:
        if hashes != get_local_hashes_contents:
            verrors.add(
                'library',
                'Generated hashes for library versions do not match with the existing '
                'hashes file and need to be updated'
            )

    verrors.check()
