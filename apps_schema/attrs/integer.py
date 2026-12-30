from .attrs_params import IntegerAttrs
from .base import BaseSchema


class IntegerSchema(BaseSchema):
    ATTRS = IntegerAttrs
    SCHEMA_NAME = "int"

    def __init__(self, data):
        self.min = self.max = self.enum = None
        super().__init__(data=data)
