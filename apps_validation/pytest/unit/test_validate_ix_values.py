import textwrap

import pytest

from apps_exceptions import ValidationErrors
from apps_validation.ix_values import RENOVATE_ERROR
from apps_validation.validate_app_version import validate_ix_values_yaml

SCHEMA = "ix-dev.stable.app.values_configuration"
DIGEST = "sha256:" + "a" * 64


def ix_values(*images: tuple[str, str, str]) -> str:
    """ix_values.yaml with `images` written the way renovate expects."""
    text = "images:\n"
    for key, repository, tag in images:
        image = f"""
            {key}:
              repository: {repository}
              tag: {tag}
        """
        text += textwrap.indent(textwrap.dedent(image).lstrip("\n"), "  ")
    return text


@pytest.mark.parametrize(
    "test_yaml, error",
    [
        (
            ix_values(
                ("image", "ghcr.io/org/app", f"1.2.3@{DIGEST}"),
                ("db_image", "quay.io/org/db", "v16-alpine"),
            )
            + "consts:\n  app_container_name: app\n",
            None,
        ),
        (ix_values(("image", "org/app", '"16"')), None),
        (ix_values(("image", "localhost:5000/app", "'1.0'")), None),
        ("images: {}", None),
        (
            """
            image:
              repository: org/app
              tag: latest
            """,
            f"{SCHEMA}.image: is not a known field",
        ),
        ("consts: {}", f"{SCHEMA}.images: is required"),
        ("", f"{SCHEMA}: must be of type object"),
        ("- images", f"{SCHEMA}: must be of type object"),
        ("images: []", f"{SCHEMA}.images: must be of type object"),
        (
            """
            images: {}
            consts: []
            """,
            f"{SCHEMA}.consts: must be of type object",
        ),
        (
            ix_values(("db_image", "org/db", '"16"')),
            f"{SCHEMA}: images.image must be specified for the main image",
        ),
        (
            ix_values(("image", "org/app", '"1"'), ("db", "org/db", '"16"')),
            f"{SCHEMA}.images.db: must be 'image' or end with '_image'",
        ),
        (
            """
            images:
              image: org/app:1
            """,
            f"{SCHEMA}.images.image: must be of type object",
        ),
        (
            """
            images:
              image:
                repository: org/app
            """,
            f"{SCHEMA}.images.image.tag: is required",
        ),
        (
            """
            images:
              image:
                repository: org/app
                tag: "1"
                pull_policy: Always
            """,
            f"{SCHEMA}.images.image.pull_policy: is not a known field",
        ),
        (
            ix_values(("image", "org/app", "16")),
            f"{SCHEMA}.images.image.tag: must be of type string",
        ),
        ("images: [", f"{SCHEMA}: Must be a valid yaml file"),
        # Renovate cannot find these images
        (
            """
            images:
              image:
                tag: latest
                repository: org/app
            """,
            f"{SCHEMA}.images.image: {RENOVATE_ERROR}",
        ),
        (
            """
            images:
             image:
               repository: org/app
               tag: latest
            """,
            f"{SCHEMA}.images.image: {RENOVATE_ERROR}",
        ),
        (
            """
            images:
              image: {repository: org/app, tag: latest}
            """,
            f"{SCHEMA}.images.image: {RENOVATE_ERROR}",
        ),
    ],
)
def test_validate_ix_values_yaml(mocker, test_yaml, error):
    mocker.patch(
        "builtins.open", mocker.mock_open(read_data=textwrap.dedent(test_yaml))
    )

    if error is None:
        assert validate_ix_values_yaml("", SCHEMA) is None
    else:
        with pytest.raises(ValidationErrors) as ve:
            validate_ix_values_yaml("", SCHEMA)
        assert [f"{attr}: {msg}" for attr, msg, _ in ve.value] == [error]
