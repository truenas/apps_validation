import textwrap

import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_app import validate_catalog_item

SCHEMA = "trains.stable.storj"
ITEM_YAML = """
    categories:
      - storage
    icon_url: https://example.com/icon.png
    screenshots:
      - https://example.com/screenshot.png
    tags:
      - backup
"""


@pytest.mark.parametrize(
    "test_yaml, error",
    [
        (ITEM_YAML, None),
        ("categories: []", None),
        (
            ITEM_YAML + "    unknown: 1\n",
            f"{SCHEMA}.item_config.unknown: is not a known field",
        ),
        (
            "icon_url: https://example.com/icon.png",
            f"{SCHEMA}.item_config.categories: is required",
        ),
        (
            "categories: storage",
            f"{SCHEMA}.item_config.categories: must be of type array",
        ),
        (
            """
            categories: []
            tags: [1]
            """,
            f"{SCHEMA}.item_config.tags.0: must be of type string",
        ),
        ("- categories", f"{SCHEMA}.item_config: must be of type object"),
    ],
)
def test_validate_item_yaml(mocker, test_yaml, error):
    mocker.patch(
        "os.path.isdir", side_effect=lambda path: not path.endswith("item.yaml")
    )
    mocker.patch("os.listdir", return_value=["item.yaml"])
    mocker.patch("os.path.exists", return_value=False)
    mocker.patch(
        "builtins.open", mocker.mock_open(read_data=textwrap.dedent(test_yaml))
    )

    errors = []
    try:
        validate_catalog_item(
            "/trains/stable/storj", SCHEMA, "stable", validate_versions=False
        )
    except ValidationErrors as ve:
        errors = [
            f"{attr}: {msg}"
            for attr, msg, _ in ve
            if attr.startswith(f"{SCHEMA}.item_config")
        ]
    assert errors == ([error] if error else [])
