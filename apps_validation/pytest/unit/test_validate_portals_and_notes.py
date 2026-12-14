import pytest

from apps_exceptions import ValidationErrors
from apps_validation.portals import validate_portals_and_notes


@pytest.mark.parametrize(
    "data, should_work",
    [
        (
            {
                "x-portals": [
                    {
                        "host": "0.0.0.0",
                        "name": "Web UI",
                        "path": "/web",
                        "port": 32400,
                        "scheme": "http",
                    }
                ],
                "x-notes": "# A test note",
            },
            True,
        ),
        (
            {
                "x-portals": [
                    {
                        "host": "0.0.0.0",
                        "name": "Web UI",
                        "path": "/web",
                        "scheme": "http",
                    }
                ],
                "x-notes": "# A test note",
            },
            False,
        ),
        (
            {
                "x-portals": [
                    {
                        "host": "0.0.0.0",
                        "name": "Web UI",
                        "path": "/web",
                        "port": 32400,
                        "scheme": "http",
                    }
                ]
            },
            True,
        ),
        (
            {
                "x-portals": [
                    {
                        "host": "0.0.0.0",
                        "name": "Web UI",
                        "path": "/web",
                        "port": 32400,
                        "scheme": "http",
                    }
                ],
                "x-notes": 123,
            },
            False,
        ),
        (
            {
                "x-portals": [
                    {
                        "host": "0.0.0.0",
                        "name": "Web UI",
                        "path": "/web",
                        "port": "32400",
                        "scheme": "http",
                    }
                ],
                "x-notes": "# A test note",
            },
            False,
        ),
    ],
)
def test_validate_portals_and_notes(data, should_work):
    if should_work:
        assert validate_portals_and_notes("test", data) is None
    else:
        with pytest.raises(ValidationErrors):
            validate_portals_and_notes("test", data)


PORTAL = {"name": "Web UI", "scheme": "http", "host": "0.0.0.0", "port": 80}


@pytest.mark.parametrize(
    "data, error",
    [
        (
            {
                "services": {},
                "x-portals": [PORTAL],
                "x-notes": None,
                "x-action-required": True,
            },
            None,
        ),
        ({"services": {}}, None),
        (
            {"x-portals": [PORTAL | {"path": "web"}]},
            'test.x-portals.0.path: must start with "/"',
        ),
        (
            {"x-portals": [PORTAL | {"name": ""}]},
            "test.x-portals.0.name: must be at least 1 characters long",
        ),
        (
            {"x-portals": [PORTAL | {"scheme": "ftp"}]},
            "test.x-portals.0.scheme: must be one of 'http', 'https'",
        ),
        (
            {"x-portals": [PORTAL | {"extra": 1}]},
            "test.x-portals.0.extra: is not a known field",
        ),
        (
            {"x-action-required": "yes"},
            "test.x-action-required: must be of type boolean",
        ),
    ],
)
def test_validate_portals_and_notes_errors(data, error):
    errors = []
    try:
        validate_portals_and_notes("test", data)
    except ValidationErrors as ve:
        errors = [
            f"{attr}: {msg.removeprefix('Failed to validate rendered portal config: ')}"
            for attr, msg, _ in ve
        ]
    assert errors == ([error] if error else [])
