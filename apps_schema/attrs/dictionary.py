from .attrs_params import CronAttrs, DictAttrs
from .base import BaseSchema


class DictSchema(BaseSchema):
    ATTRS = DictAttrs
    SCHEMA_NAME = "dict"

    def __init__(self, data):
        self.attrs = []
        self.additional_attrs = None
        super().__init__(data=data)
        self._skip_data_values = ["attrs"]

    def initialize_values(self, data):
        from apps_schema.variable import Variable

        super().initialize_values(data)
        self.attrs = [Variable(d) for d in (data.get("attrs") or [])]


class CronSchema(BaseSchema):
    ATTRS = CronAttrs
    SCHEMA_NAME = "cron"
