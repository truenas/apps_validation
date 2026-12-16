import os
import yaml

from apps_validation.parse import ParseError, parse
from apps_validation.utils import safe_yaml_load

from .names import RECOMMENDED_APPS_FILENAME


# Train name -> names of the recommended apps in that train
RecommendedApps = dict[str, list[str]]


def retrieve_recommended_apps(catalog_location: str) -> RecommendedApps:
    try:
        with open(os.path.join(catalog_location, RECOMMENDED_APPS_FILENAME), 'r') as f:
            data = safe_yaml_load(f)
        return parse(RecommendedApps, data)
    except (FileNotFoundError, ParseError, yaml.YAMLError):
        return {}
