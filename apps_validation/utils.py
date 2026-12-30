import datetime
from typing import IO, Any

import yaml


def safe_yaml_load(stream: str | IO[str]) -> Any:
    """
    Load YAML data using the C-based safe loader.

    CSafeLoader is functionally identical to SafeLoader but uses a C implementation
    which is significantly faster and releases the GIL during parsing. This is
    particularly important in multi-threaded environments where python-native YAML
    parsing can cause GIL contention and starve the asyncio event loop.
    """
    return yaml.load(stream, Loader=yaml.CSafeLoader)


def check_date(value: str) -> None:
    # strptime accepts a month and day without the leading zero, e.g. 2025-1-1
    try:
        if len(value) != 10:
            raise ValueError
        datetime.datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError("must be a date (YYYY-MM-DD)") from None


def validate_key_value_types(data_to_check, mapping, verrors, schema):
    for key_mapping in mapping:
        key = key_mapping[0]
        value_type = key_mapping[1]
        required = key_mapping[2] if len(key_mapping) == 3 else True

        if required and key not in data_to_check:
            verrors.add(f"{schema}.{key}", f"Missing required {key!r} key.")
        elif key in data_to_check and not isinstance(data_to_check[key], value_type):
            verrors.add(f"{schema}.{key}", f"{key!r} value should be a {value_type.__name__!r}")


def check_version(value: str) -> None:
    # Every catalog version is a plain 1.2.3, TrueNAS sorts versions by parsing them
    parts = value.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise ValueError("must be a version (1.2.3)")
