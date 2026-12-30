import textwrap

import pytest
import yaml

from apps_exceptions import ValidationErrors
from apps_validation.validate_library import validate_library_hashes


@pytest.mark.parametrize(
    "hashes_yaml, errors",
    [
        (
            """
        2.3.22: 9e1c926d174eeac7c158a956a7aa3e2d87b01c2e99c733dd500f388468e95213
        2.3.23: 949ebc23c5cae2ee0782dd88c4a4c7dd41de0f423a298b05806ac925954e07ce
        """,
            [],
        ),
        ("{}", []),
        ("- 2.3.22", ["library.hashes: Must be a mapping of library versions to their hashes"]),
        (
            """
        2.3.22: 9e1c926d174eeac7c158a956a7aa3e2d87b01c2e99c733dd500f388468e95213
        latest: 949ebc23c5cae2ee0782dd88c4a4c7dd41de0f423a298b05806ac925954e07ce
        """,
            ["library.hashes.latest: 'latest' must be a version (1.2.3)"],
        ),
        # Not quoted, so YAML reads it as a number
        (
            "2.3: 949ebc23c5cae2ee0782dd88c4a4c7dd41de0f423a298b05806ac925954e07ce",
            [
                "library.hashes.2.3: 2.3 must be a version (1.2.3)",
            ],
        ),
        ("2.3.22: [abc]", ["library.hashes.2.3.22: Hash must be a string"]),
    ],
)
def test_validate_library_hashes(hashes_yaml, errors):
    verrors = ValidationErrors()
    validate_library_hashes(yaml.safe_load(textwrap.dedent(hashes_yaml)), verrors)
    assert [f"{attr}: {msg}" for attr, msg, _ in verrors] == errors
