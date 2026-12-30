import textwrap

import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_deprecated_apps_file import validate_deprecated_apps

SCHEMA = "dev.stable.storj"


DEPRECATION = """
    - scope: partial
      deprecated_date: "2025-12-22"
      removal_date: "2026-03-22"
      reason: Upstream changed the storage
      partial_details:
        feature: Media storage
        description: Merged into data storage
        steps:
          - See the PR
"""


@pytest.mark.parametrize(
    "test_yaml, error",
    [
        (DEPRECATION, None),
        (
            """
            - scope: full
              deprecated_date: "2025-12-22"
              removal_date: "2026-03-22"
              alternative_app: other
            """,
            None,
        ),
        (
            DEPRECATION.replace("scope: partial", "scope: some"),
            "0.scope: must be one of 'partial', 'full'",
        ),
        (
            DEPRECATION.replace('"2026-03-22"', '"22-03-2026"'),
            "0.removal_date: must be a date (YYYY-MM-DD)",
        ),
        (
            DEPRECATION.replace('"2026-03-22"', '"2026-3-22"'),
            "0.removal_date: must be a date (YYYY-MM-DD)",
        ),
        (
            """
            - scope: partial
              deprecated_date: "2025-12-22"
              removal_date: "2026-03-22"
            """,
            "0: partial_details must be specified for a partial deprecation",
        ),
        (DEPRECATION + "      extra: 1\n", "0.extra: is not a known field"),
        (
            DEPRECATION.replace("          - See the PR\n", "          - 1\n"),
            "0.partial_details.steps.0: must be of type string",
        ),
    ],
)
def test_validate_deprecated_apps(mocker, test_yaml, error):
    mocker.patch("builtins.open", mocker.mock_open(read_data=textwrap.dedent(test_yaml)))

    verrors = ValidationErrors()
    validate_deprecated_apps("ix-dev/stable/storj", SCHEMA, verrors)
    assert [f"{attr}: {msg}" for attr, msg, _ in verrors] == ([f"{SCHEMA}.deprecations.yaml.{error}"] if error else [])
