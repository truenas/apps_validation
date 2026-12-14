import os

from jsonschema import ValidationError as JsonValidationError
from jsonschema import validate as json_schema_validate
import yaml

from apps_validation.json_schema_utils import RECOMMENDED_APPS_JSON_SCHEMA
from apps_validation.utils import safe_yaml_load

from .names import RECOMMENDED_APPS_FILENAME


def retrieve_recommended_apps(catalog_location: str) -> dict[str, list]:
    try:
        with open(os.path.join(catalog_location, RECOMMENDED_APPS_FILENAME)) as f:
            data: dict[str, list] = safe_yaml_load(f)
            json_schema_validate(data, RECOMMENDED_APPS_JSON_SCHEMA)
    except (FileNotFoundError, JsonValidationError, yaml.YAMLError):
        return {}
    else:
        return data
