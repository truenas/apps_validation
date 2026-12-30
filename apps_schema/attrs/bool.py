from .attrs_params import BooleanAttrs
from .base import BaseSchema


class BooleanSchema(BaseSchema):
    ATTRS = BooleanAttrs
    SCHEMA_NAME = 'boolean'
