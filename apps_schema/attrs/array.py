from .attrs_params import ListAttrs
from .base import BaseSchema


class ListSchema(BaseSchema):
    ATTRS = ListAttrs
    SCHEMA_NAME = "list"

    def __init__(self, data):
        self.items = []
        super().__init__(False, data=data)
        self._skip_data_values = ["items"]

    def initialize_values(self, data):
        from apps_schema.variable import Variable

        super().initialize_values(data)
        self.items = [Variable(d) for d in (data.get("items") or [])]
