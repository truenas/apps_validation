import dataclasses
import re
import types
import typing

__all__ = ["MinLength", "ParseError", "Pattern", "parse"]


TYPE_NAMES = {
    bool: "boolean",
    dict: "object",
    int: "integer",
    list: "array",
    str: "string",
    type(None): "null",
}


class ParseError(ValueError):
    def __init__(self, path: str, message: str) -> None:
        self.path = path
        self.message = message
        super().__init__(f"{path}: {message}" if path else message)


@dataclasses.dataclass(frozen=True, slots=True)
class Pattern:
    """`Annotated[str, Pattern(...)]`: the whole string must match `regex`."""

    regex: str

    def __call__(self, value: str) -> None:
        if not re.fullmatch(self.regex, value):
            raise ValueError(f"must match {self.regex!r}")


@dataclasses.dataclass(frozen=True, slots=True)
class MinLength:
    """`Annotated[str, MinLength(...)]`: the string must have at least `length` characters."""

    length: int

    def __call__(self, value: str) -> None:
        if len(value) < self.length:
            raise ValueError(f"must be at least {self.length} characters long")


def parse(tp, value, path: str = "", *, strict: bool = True):
    """
    Check that `value` decoded from YAML or JSON matches `tp` and return it built as `tp`.

    `tp` can be:
    * `str`, `int`, `bool`, `dict` or `list`: the value must be exactly of that type (`True` is not an `int`)
    * `typing.Any`: any value
    * `Literal[...]`: one of the listed values
    * `Annotated[X, check, ...]`: `X`, then each check is called with the value and raises `ValueError` if it fails
    * `list[X]` or `dict[K, V]`
    * a union such as `X | None` or `str | int`
    * a dataclass: a field that has a default is optional, a field reads another key with
      `dataclasses.field(metadata={'key': ...})` for keys that are not identifiers (`$ref`, `x-portals`), and
      `__post_init__` can raise `ValueError` for rules across fields

    With `strict` a dataclass rejects keys it does not define. Pass `strict=False` for data that TrueNAS reads at
    runtime, so a field added to the catalog later does not break a released version. A dataclass that defines
    `STRICT: ClassVar[bool] = True` rejects unknown keys either way.

    Raises `ParseError` with the dotted path of the first value that does not match.
    """
    if tp is typing.Any:
        return value

    origin = typing.get_origin(tp)
    if origin is typing.Annotated:
        base, *checks = typing.get_args(tp)
        value = parse(base, value, path, strict=strict)
        for check in checks:
            try:
                check(value)
            except ValueError as e:
                raise ParseError(path, str(e)) from None
        return value

    if origin is typing.Literal:
        options = typing.get_args(tp)
        # Compare types too, `True == 1`
        if not any(
            type(value) is type(option) and value == option for option in options
        ):
            raise ParseError(path, f"must be one of {', '.join(map(repr, options))}")
        return value

    if origin in (typing.Union, types.UnionType):
        options = typing.get_args(tp)
        if value is None and type(None) in options:
            return None

        options = tuple(option for option in options if option is not type(None))
        if len(options) == 1:
            return parse(options[0], value, path, strict=strict)

        for option in options:
            try:
                return parse(option, value, path, strict=strict)
            except ParseError:
                continue

        raise ParseError(
            path,
            f"must be of type {' or '.join(type_name(option) for option in typing.get_args(tp))}",
        )

    if origin is list:
        if type(value) is not list:
            raise ParseError(path, "must be of type array")

        (item_tp,) = typing.get_args(tp)
        return [
            parse(item_tp, item, join(path, i), strict=strict)
            for i, item in enumerate(value)
        ]

    if origin is dict:
        if type(value) is not dict:
            raise ParseError(path, "must be of type object")

        key_tp, value_tp = typing.get_args(tp)
        return {
            parse(key_tp, key, join(path, key), strict=strict): parse(
                value_tp, item, join(path, key), strict=strict
            )
            for key, item in value.items()
        }

    if dataclasses.is_dataclass(tp):
        return parse_dataclass(tp, value, path, strict)

    if tp in TYPE_NAMES:
        if type(value) is not tp:
            raise ParseError(path, f"must be of type {TYPE_NAMES[tp]}")
        return value

    raise TypeError(f"{tp!r} is not supported")


def parse_dataclass(tp, value, path: str, strict: bool):
    if type(value) is not dict:
        raise ParseError(path, "must be of type object")

    fields = {f.metadata.get("key", f.name): f for f in dataclasses.fields(tp)}
    if strict or getattr(tp, "STRICT", False):
        for key in value:
            if key not in fields:
                raise ParseError(join(path, key), "is not a known field")

    hints = typing.get_type_hints(tp, include_extras=True)
    kwargs = {}
    for key, f in fields.items():
        if key in value:
            kwargs[f.name] = parse(
                hints[f.name], value[key], join(path, key), strict=strict
            )
        elif (
            f.default is dataclasses.MISSING
            and f.default_factory is dataclasses.MISSING
        ):
            raise ParseError(join(path, key), "is required")

    try:
        return tp(**kwargs)
    except ParseError:
        raise
    except ValueError as e:
        # Raised by `__post_init__`
        raise ParseError(path, str(e)) from None


def join(path: str, key) -> str:
    return f"{path}.{key}" if path else str(key)


def type_name(tp) -> str:
    if tp in TYPE_NAMES:
        return TYPE_NAMES[tp]
    if dataclasses.is_dataclass(tp) or typing.get_origin(tp) is dict:
        return "object"
    if typing.get_origin(tp) is list:
        return "array"
    return str(tp)
