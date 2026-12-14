from typing import ClassVar

from apps_exceptions import ValidationErrors
from apps_validation.parse import ParseError, parse

from .attrs_params import BaseAttrs
from .utils import ATTRIBUTES_SCHEMA


class SchemaMeta(type):
    def __new__(cls, name, bases, dct):
        klass = type.__new__(cls, name, bases, dct)
        if klass.__name__ != "BaseSchema" and not klass.SCHEMA_NAME:  # type: ignore[attr-defined]
            raise ValueError(f"{name!r} attr schema does not has SCHEMA_NAME defined")

        ATTRIBUTES_SCHEMA[klass.SCHEMA_NAME] = klass  # type: ignore[attr-defined, assignment]
        return klass


class BaseSchema(metaclass=SchemaMeta):
    SCHEMA_NAME: ClassVar[str] = ""
    # The keys this type accepts
    ATTRS: ClassVar[type[BaseAttrs]] = BaseAttrs

    def __init__(self, include_subquestions_attrs=True, data=None):
        self.required = self.null = self.show_if = self.ref = self.ui_ref = (
            self.type
        ) = self.editable = self.hidden = self.default = self._schema_data = None
        self._skip_data_values = []
        if include_subquestions_attrs:
            self.subquestions = self.show_subquestions_if = None
        if data:
            self.initialize_values(data)

    def initialize_values(self, data):
        self._schema_data = data
        for key, value in filter(
            lambda k: hasattr(self, k[0]) and k[0] not in self._skip_data_values,
            data.items(),
        ):
            setattr(self, key, value)

    def get_schema_str(self, schema):
        if schema:
            return f"{schema}."
        return ""

    def validate(self, schema, data=None):
        if data:
            self.initialize_values(data)

        if not self._schema_data:
            raise Exception("Schema data must be initialized before validating schema")

        verrors = ValidationErrors()
        try:
            parse(self.ATTRS, self._schema_data)
        except ParseError as e:
            verrors.add(
                f"{schema}.{e.path}" if e.path else schema,
                f"Failed to validate schema: {e.message}",
            )

        verrors.check()

        if "$ref" in self._schema_data:
            from apps_schema.features import FEATURES

            for index, ref in enumerate(self._schema_data["$ref"]):
                if not isinstance(ref, str):
                    verrors.add(f"{schema}.$ref.{index}", "Must be a string")
                    continue

                if not (feature_klass := FEATURES.get(ref)):
                    continue
                try:
                    feature_klass().validate(self, f"{schema}.$ref.{index}")
                except ValidationErrors as e:
                    verrors.extend(e)

        if "default" in self._schema_data and "enum" in self._schema_data:
            enum_values = [enum["value"] for enum in self._schema_data["enum"]]
            if self._schema_data["default"] not in enum_values:
                verrors.add(f"{schema}.default", "Default value is not in enum list")

        verrors.check()
