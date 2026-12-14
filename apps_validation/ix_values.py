import dataclasses
import itertools
from typing import Annotated, Any

from apps_exceptions import ValidationErrors

from .parse import ParseError, parse

MAIN_IMAGE_KEY = "image"
INDENT = 4 * " "
REPO_LINE = INDENT + "repository: "
TAG_LINE = INDENT + "tag: "
RENOVATE_ERROR = (
    'Renovate cannot find this image, it must be written as "repository: ..." followed by "tag: ..." '
    "and indented by 4 spaces"
)


def check_image_key(key: str) -> None:
    # Renovate only updates images whose key is `image` or ends with `_image`
    if key != MAIN_IMAGE_KEY and not key.endswith("_image"):
        raise ValueError(f"must be {MAIN_IMAGE_KEY!r} or end with '_image'")


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class Image:
    # The repository and tag themselves are checked when CI pulls the image
    repository: str
    tag: str


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class IxValues:
    images: dict[Annotated[str, check_image_key], Image]
    consts: dict[str, Any] = dataclasses.field(default_factory=dict)

    def __post_init__(self):
        if self.images and MAIN_IMAGE_KEY not in self.images:
            raise ValueError(
                f"images.{MAIN_IMAGE_KEY} must be specified for the main image"
            )


def validate_ix_values(schema: str, data: Any) -> IxValues:
    try:
        return parse(IxValues, data)
    except ParseError as e:
        verrors = ValidationErrors()
        verrors.add(f"{schema}.{e.path}" if e.path else schema, e.message)
        raise verrors


def validate_renovate_finds_images(schema: str, ix_values: IxValues, raw: str) -> None:
    """
    Renovate (truenas/apps .github/renovate-config.js) only finds an image written as a 4-space indented
    `repository: ...` line followed by its `tag: ...` line. `raw` is the text of the ix_values.yaml file.
    """
    # Each (repository, tag) written as a repository line directly followed by a tag line, quotes removed
    found = set()

    for line, next_line in itertools.pairwise(raw.splitlines()):
        if line.startswith(REPO_LINE) and next_line.startswith(TAG_LINE):
            repository = line.removeprefix(REPO_LINE)
            tag = next_line.removeprefix(TAG_LINE).strip("\"'")
            found.add((repository, tag))

    verrors = ValidationErrors()
    for key, image in ix_values.images.items():
        if (image.repository, image.tag) not in found:
            verrors.add(f"{schema}.images.{key}", RENOVATE_ERROR)

    verrors.check()
