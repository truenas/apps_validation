"""
The keys each attr type accepts in the `schema` of a question. Unknown keys are rejected: questions.yaml is only
validated in CI.
"""

import dataclasses
from typing import Any, ClassVar, Literal

TEXT_MAX_LENGTH = 1024 * 1024
TYPE_NAMES = {
    str: "string",
    int: "integer",
    bool: "boolean",
    dict: "object",
    list: "array",
}


class NotSet:
    """Default of the fields where a missing key and `null` mean different things"""

    def __repr__(self):
        return "NOT_SET"


NOT_SET: Any = NotSet()


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class EnumItem:
    STRICT: ClassVar[bool] = True

    value: Any
    description: str | None


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class BaseAttrs:
    # Type of `default` and of the enum values, `None` is also allowed with `null: true`
    VALUE_TYPE: ClassVar[type | None] = None

    type: str
    required: bool = False
    null: bool = False
    default: Any = NOT_SET
    description: str = ""
    title: str = ""
    show_if: list = dataclasses.field(default_factory=list)
    ref: list = dataclasses.field(default_factory=list, metadata={"key": "$ref"})
    ui_ref: list = dataclasses.field(default_factory=list, metadata={"key": "$ui-ref"})
    subquestions: list = NOT_SET
    show_subquestions_if: Any = NOT_SET
    editable: bool = True
    immutable: bool = False
    hidden: bool = False

    def __post_init__(self):
        if self.show_subquestions_if is not NOT_SET and self.subquestions is NOT_SET:
            raise ValueError("subquestions must be specified with show_subquestions_if")

        if self.default is not NOT_SET:
            self.check_value_type("default", self.default)

        for index, item in enumerate(getattr(self, "enum", [])):
            self.check_value_type(f"enum.{index}.value", item.value)

    def check_value_type(self, name: str, value: Any) -> None:
        if (
            self.VALUE_TYPE is None
            or type(value) is self.VALUE_TYPE
            or (value is None and self.null)
        ):
            return

        expected = TYPE_NAMES[self.VALUE_TYPE] + (" or null" if self.null else "")
        raise ValueError(f"{name} must be of type {expected}")


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class BooleanAttrs(BaseAttrs):
    VALUE_TYPE: ClassVar[type | None] = bool


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class IntegerAttrs(BaseAttrs):
    VALUE_TYPE: ClassVar[type | None] = int

    min: int = 0
    max: int = 0
    enum: list[EnumItem] = dataclasses.field(default_factory=list)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class StringAttrs(BaseAttrs):
    """string and the types that are a string with a special meaning (path, hostpath, uri, ipaddr)"""

    VALUE_TYPE: ClassVar[type | None] = str

    min_length: int = 0
    max_length: int = 0
    private: bool = False
    valid_chars: str = ""
    valid_chars_error: str = ""
    enum: list[EnumItem] = dataclasses.field(default_factory=list)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class TextAttrs(StringAttrs):
    language: Literal["yaml", "json", "toml", "text"] = "text"

    def __post_init__(self):
        if self.max_length not in (0, TEXT_MAX_LENGTH):
            raise ValueError(f"max_length of a text must be {TEXT_MAX_LENGTH}")
        BaseAttrs.__post_init__(self)


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class IPAddrAttrs(StringAttrs):
    ipv4: bool = True
    ipv6: bool = True
    cidr: bool = False


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class ListAttrs(BaseAttrs):
    VALUE_TYPE: ClassVar[type | None] = list

    # The items themselves are validated as questions
    items: list
    min: int = 0
    max: int = 0


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class DictAttrs(BaseAttrs):
    VALUE_TYPE: ClassVar[type | None] = dict

    # The attrs themselves are validated as questions
    attrs: list
    additional_attrs: bool = False


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class CronAttrs(BaseAttrs):
    VALUE_TYPE: ClassVar[type | None] = dict
