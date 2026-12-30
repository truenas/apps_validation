import textwrap

import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_migrations import validate_migration_config

SCHEMA = 'dev.stable.storj'


@pytest.mark.parametrize(
    'test_yaml, error',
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
        ('migrations: [{file: migrate_1}]', None),
        # TrueNAS reads this file, so a field added later must not break older releases
        ('migrations: [{file: migrate_1, new_field: 1}]\nnew_field: 1', None),
        ('{}', f'{SCHEMA}.migrations: is required'),
        ('migrations: [{from: {}}]', f'{SCHEMA}.migrations.0.file: is required'),
        (
            """
            migrations:
              - file: migrate_1
                from:
                  max_version: "1.0"
            """,
            f'{SCHEMA}.migrations.0.from.max_version: must be a version (1.2.3)',
        ),
    ],
)
def test_validate_migration_config(mocker, test_yaml, error):
    mocker.patch('builtins.open', mocker.mock_open(read_data=textwrap.dedent(test_yaml)))

    errors = []
    try:
        validate_migration_config('app_migrations.yaml', SCHEMA)
    except ValidationErrors as ve:
        errors = [f'{attr}: {msg}' for attr, msg, _ in ve]
    assert errors == ([error] if error else [])
