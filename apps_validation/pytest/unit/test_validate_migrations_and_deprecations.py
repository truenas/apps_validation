import textwrap

import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_deprecated_apps_file import validate_deprecated_apps
from apps_validation.validate_migrations import validate_migration_config

SCHEMA = "dev.stable.storj"


def errors_of(ve: ValidationErrors) -> list[str]:
    return [f"{attr}: {msg}" for attr, msg, _ in ve]


@pytest.mark.parametrize(
    "test_yaml, error",
    [
        (
            """
            migrations:
              - file: migrate_1
                from:
                  max_version: 1.0.0
                target:
                  min_version: 1.0.1
            """,
            None,
        ),
        ("migrations: [{file: migrate_1}]", None),
        # TrueNAS reads this file, so a field added later must not break older releases
        ("migrations: [{file: migrate_1, new_field: 1}]\nnew_field: 1", None),
        ("{}", f"{SCHEMA}.migrations: is required"),
        ("migrations: [{from: {}}]", f"{SCHEMA}.migrations.0.file: is required"),
        (
            """
            migrations:
              - file: migrate_1
                from:
                  max_version: "1.0"
            """,
            f"{SCHEMA}.migrations.0.from.max_version: must be a version (1.2.3)",
        ),
    ],
)
def test_validate_migration_config(mocker, test_yaml, error):
    mocker.patch(
        "builtins.open", mocker.mock_open(read_data=textwrap.dedent(test_yaml))
    )

    errors = []
    try:
        validate_migration_config("app_migrations.yaml", SCHEMA)
    except ValidationErrors as ve:
        errors = errors_of(ve)
    assert errors == ([error] if error else [])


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
    mocker.patch(
        "builtins.open", mocker.mock_open(read_data=textwrap.dedent(test_yaml))
    )

    verrors = ValidationErrors()
    validate_deprecated_apps("ix-dev/stable/storj", SCHEMA, verrors)
    assert errors_of(verrors) == (
        [f"{SCHEMA}.deprecations.yaml.{error}"] if error else []
    )
