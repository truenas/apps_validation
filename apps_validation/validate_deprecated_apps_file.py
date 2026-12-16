import dataclasses
import os
import yaml

from typing import Annotated, Literal

from apps_exceptions import ValidationErrors
from catalog_reader.names import DEPRECATED_APPS_FILENAME

from .parse import ParseError, parse
from .utils import check_date, safe_yaml_load


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class PartialDetails:
    feature: str
    description: str
    steps: list[str]


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class Deprecation:
    scope: Literal['partial', 'full']
    deprecated_date: Annotated[str, check_date]
    removal_date: Annotated[str, check_date]
    reason: str = ''
    partial_details: PartialDetails | None = None
    alternative_app: str = ''
    migration_guide: str = ''

    def __post_init__(self):
        if self.scope == 'partial' and self.partial_details is None:
            raise ValueError('partial_details must be specified for a partial deprecation')


def validate_deprecated_apps(app_dir_path: str, schema: str, verrors: ValidationErrors):
    deprecated_apps_file_path = os.path.join(app_dir_path, DEPRECATED_APPS_FILENAME)

    try:
        with open(deprecated_apps_file_path, 'r') as f:
            data = safe_yaml_load(f)
            parse(list[Deprecation], data)
    except FileNotFoundError:
        return
    except yaml.YAMLError:
        verrors.add(f'{schema}.{DEPRECATED_APPS_FILENAME}', 'Invalid yaml format')
    except ParseError as e:
        file_schema = f'{schema}.{DEPRECATED_APPS_FILENAME}'
        verrors.add(f'{file_schema}.{e.path}' if e.path else file_schema, e.message)
