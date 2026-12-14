import dataclasses
from typing import Annotated, ClassVar, Literal

from apps_exceptions import ValidationErrors

from .parse import MinLength, ParseError, parse

IX_NOTES_KEY = "x-notes"
IX_PORTAL_KEY = "x-portals"
IX_ACTION_REQUIRED_KEY = "x-action-required"


def check_path(path: str) -> None:
    if not path.startswith("/"):
        raise ValueError('must start with "/"')


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class Portal:
    # TrueNAS builds the portal URL from exactly these fields
    STRICT: ClassVar[bool] = True

    name: Annotated[str, MinLength(1)]
    scheme: Literal["http", "https"]
    host: str
    port: int
    path: Annotated[str, check_path] = ""


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class PortalsAndNotes:
    """The x-* keys of a rendered compose file, every other key of the file is ignored"""

    action_required: bool | None = dataclasses.field(
        default=None, metadata={"key": IX_ACTION_REQUIRED_KEY}
    )
    portals: list[Portal] = dataclasses.field(
        default_factory=list, metadata={"key": IX_PORTAL_KEY}
    )
    notes: str | None = dataclasses.field(default=None, metadata={"key": IX_NOTES_KEY})


def validate_portals_and_notes(schema, data):
    verrors = ValidationErrors()

    try:
        parse(PortalsAndNotes, data, strict=False)
    except ParseError as e:
        verrors.add(
            f"{schema}.{e.path}" if e.path else schema,
            f"Failed to validate rendered portal config: {e.message}",
        )

    verrors.check()
