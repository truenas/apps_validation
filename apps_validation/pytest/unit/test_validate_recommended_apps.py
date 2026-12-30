import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_recommended_apps import validate_recommended_apps_file


@pytest.mark.parametrize(
    "recommended_apps, should_work",
    [
        (
            """
        plex:
            - emby
            - photoprism
        palworld:
            - terraria
            - minecraft
        """,
            True,
        ),
        (
            """
        plex
            - emby
            - photoprism
        minio:
            - syncthing
            - qbittorent
        """,
            False,
        ),
        ("", False),
    ],
)
def test_recommended_apps_file(mocker, recommended_apps, should_work):
    mock_file = mocker.mock_open(read_data=recommended_apps)
    mocker.patch("builtins.open", mock_file)

    if should_work:
        assert validate_recommended_apps_file("") is None  # type: ignore[func-returns-value]
    else:
        with pytest.raises(ValidationErrors):
            validate_recommended_apps_file("")


@pytest.mark.parametrize(
    "recommended_apps, error",
    [
        ("stable: [plex, emby]", None),
        ("- plex", "recommended_apps.yaml: must be of type object"),
        ("stable: plex", "recommended_apps.yaml.stable: must be of type array"),
        ("stable: [plex, 1]", "recommended_apps.yaml.stable.1: must be of type string"),
    ],
)
def test_recommended_apps_file_errors(mocker, recommended_apps, error):
    mocker.patch("builtins.open", mocker.mock_open(read_data=recommended_apps))

    errors = []
    try:
        validate_recommended_apps_file("")
    except ValidationErrors as ve:
        errors = [f"{attr}: {msg}" for attr, msg, _ in ve]
    assert errors == ([error] if error else [])
