import textwrap

import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_dev_directory import validate_keep_versions

SCHEMA = "dev.stable.storj"
PUBLISHED_APP_PATH = "trains/stable/storj"
PUBLISHED_VERSIONS = {"1.0.3", "1.0.4"}
# The version in the dev app.yaml, it is published when the PR is merged
CURRENT_VERSION = "1.0.5"


@pytest.mark.parametrize(
    "test_yaml, error",
    [
        (
            """
            - 1.0.3
            - 1.0.4
            """,
            None,
        ),
        ("[]", None),
        ("- 1.0.5", None),
        (
            "- 1.0.2",
            f"{SCHEMA}.to_keep_versions.yaml.0: Version 1.0.2 is not published",
        ),
        (
            """
            - 1.0.4
            - 1.0.6
            """,
            f"{SCHEMA}.to_keep_versions.yaml.1: Version 1.0.6 is not published",
        ),
        ("1.0.4", f"{SCHEMA}.to_keep_versions.yaml: must be of type array"),
        ("- '1.0'", f"{SCHEMA}.to_keep_versions.yaml.0: must be a version (1.2.3)"),
        (
            """
            - 1.0.4
            - 2
            """,
            f"{SCHEMA}.to_keep_versions.yaml.1: must be of type string",
        ),
        ("- [", f"{SCHEMA}.to_keep_versions.yaml: Invalid yaml format"),
    ],
)
def test_validate_keep_versions(mocker, test_yaml, error):
    mocker.patch("os.path.exists", return_value=True)
    mocker.patch(
        "os.path.isdir",
        side_effect=lambda path: (
            path in {f"{PUBLISHED_APP_PATH}/{v}" for v in PUBLISHED_VERSIONS}
        ),
    )
    mocker.patch(
        "builtins.open", mocker.mock_open(read_data=textwrap.dedent(test_yaml))
    )

    verrors = ValidationErrors()
    validate_keep_versions(
        "ix-dev/stable/storj", SCHEMA, CURRENT_VERSION, PUBLISHED_APP_PATH, verrors
    )
    assert [f"{attr}: {msg}" for attr, msg, _ in verrors] == ([error] if error else [])
