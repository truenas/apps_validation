import dataclasses
import typing

import pytest

from apps_validation.parse import MinLength, ParseError, parse


def check_version(value):
    if len(value.split(".")) != 3 or not all(part.isdigit() for part in value.split(".")):
        raise ValueError("must be a version")


def check_label(value):
    if not value.islower():
        raise ValueError("must be lowercase")


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class Child:
    port: int


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class StrictChild:
    STRICT: typing.ClassVar[bool] = True

    port: int


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class Parent:
    name: typing.Annotated[str, MinLength(1)]
    child: Child | None
    children: list[Child] = dataclasses.field(default_factory=list)
    strict_child: StrictChild | None = None
    scheme: typing.Literal["http", "https"] = "http"
    version: typing.Annotated[str, check_version] = "1.0.0"
    labels: dict[typing.Annotated[str, check_label], str] = dataclasses.field(
        default_factory=dict
    )
    ref: list[str] = dataclasses.field(default_factory=list, metadata={"key": "$ref"})
    value: str | int | None = None
    anything: typing.Any = None

    def __post_init__(self):
        if self.scheme == "https" and self.child is None:
            raise ValueError("child is required with https")


def test__parse__valid():
    assert parse(
        Parent,
        {
            "name": "a",
            "child": {"port": 80},
            "children": [{"port": 443}],
            "scheme": "https",
            "version": "10.2.3",
            "labels": {"abc": "x"},
            "$ref": ["definitions/port"],
            "value": 1,
            "anything": {"a": [1]},
        },
    ) == Parent(
        name="a",
        child=Child(port=80),
        children=[Child(port=443)],
        scheme="https",
        version="10.2.3",
        labels={"abc": "x"},
        ref=["definitions/port"],
        value=1,
        anything={"a": [1]},
    )


@pytest.mark.parametrize(
    "value,error",
    [
        ([], "must be of type object"),
        ({"child": None}, "name: is required"),
        ({"name": "", "child": None}, "name: must be at least 1 characters long"),
        ({"name": "a", "child": None, "extra": 1}, "extra: is not a known field"),
        ({"name": 1, "child": None}, "name: must be of type string"),
        ({"name": "a", "child": {"port": True}}, "child.port: must be of type integer"),
        ({"name": "a", "child": {"port": 1.0}}, "child.port: must be of type integer"),
        (
            {"name": "a", "child": None, "children": None},
            "children: must be of type array",
        ),
        (
            {"name": "a", "child": None, "children": [{}]},
            "children.0.port: is required",
        ),
        (
            {"name": "a", "child": None, "scheme": "ftp"},
            "scheme: must be one of 'http', 'https'",
        ),
        ({"name": "a", "child": None, "version": "1.2.3a"}, r"^version: must be a version$"),
        ({"name": "a", "child": None, "version": "1a2b3"}, r"^version: must be a version$"),
        ({"name": "a", "child": None, "labels": {"A": "x"}}, "labels.A: must be lowercase"),
        ({"name": "a", "child": None, "$ref": "x"}, r"\$ref: must be of type array"),
        (
            {"name": "a", "child": None, "value": True},
            "value: must be of type string or integer or null",
        ),
        (
            {"name": "a", "child": None, "scheme": "https"},
            "^child is required with https$",
        ),
    ],
)
def test__parse__invalid(value, error):
    with pytest.raises(ParseError, match=error):
        parse(Parent, value)


def test__parse__path_prefix():
    with pytest.raises(
        ParseError, match=r"^app\.child\.port: must be of type integer$"
    ):
        parse(Parent, {"name": "a", "child": {"port": "80"}}, "app")


def test__parse__lenient_ignores_unknown_fields():
    assert parse(
        Parent, {"name": "a", "child": {"port": 1, "new": 1}, "new": 1}, strict=False
    ) == Parent(
        name="a",
        child=Child(port=1),
    )


def test__parse__strict_class_rejects_unknown_fields_when_lenient():
    with pytest.raises(ParseError, match=r"strict_child\.new: is not a known field"):
        parse(
            Parent,
            {"name": "a", "child": None, "strict_child": {"port": 1, "new": 1}},
            strict=False,
        )
