from .array import ListSchema
from .bool import BooleanSchema
from .dictionary import CronSchema, DictSchema
from .integer import IntegerSchema
from .string import (
    HostPathDirSchema,
    HostPathFileSchema,
    HostPathSchema,
    IPAddrSchema,
    PathSchema,
    StringSchema,
    TextFieldSchema,
    URISchema,
)
from .utils import ATTRIBUTES_SCHEMA

__all__ = [
    "ATTRIBUTES_SCHEMA",
    "BooleanSchema",
    "CronSchema",
    "DictSchema",
    "HostPathDirSchema",
    "HostPathFileSchema",
    "HostPathSchema",
    "IPAddrSchema",
    "IntegerSchema",
    "ListSchema",
    "PathSchema",
    "StringSchema",
    "TextFieldSchema",
    "URISchema",
    "get_schema",
]


def get_schema(schema_data):
    schema = None
    if not isinstance(schema_data, dict):
        return schema

    if schema_klass := ATTRIBUTES_SCHEMA.get(schema_data.get("type")):  # type: ignore[arg-type]
        schema = schema_klass(data=schema_data)

    return schema
