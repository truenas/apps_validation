import os

import yaml

from apps_exceptions import ValidationErrors
from catalog_reader.names import RECOMMENDED_APPS_FILENAME
from catalog_reader.recommended_apps import RecommendedApps

from .parse import ParseError, parse
from .utils import safe_yaml_load


def validate_recommended_apps_file(catalog_location: str) -> None:
    verrors = ValidationErrors()
    try:
        with open(os.path.join(catalog_location, RECOMMENDED_APPS_FILENAME), "r") as f:
            data = safe_yaml_load(f)
        parse(RecommendedApps, data)
    except FileNotFoundError:
        return
    except yaml.YAMLError:
        verrors.add(RECOMMENDED_APPS_FILENAME, "Must be a valid yaml file")
    except ParseError as e:
        verrors.add(
            f"{RECOMMENDED_APPS_FILENAME}.{e.path}"
            if e.path
            else RECOMMENDED_APPS_FILENAME,
            e.message,
        )

    verrors.check()
