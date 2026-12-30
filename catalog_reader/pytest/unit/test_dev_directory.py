import pytest

from catalog_reader.dev_directory import version_has_been_bumped


@pytest.mark.parametrize(
    "published, new_version, bumped",
    [
        (None, "1.0.0", True),
        ([], "1.0.0", True),
        (["1.0.9", "1.0.10"], "1.0.11", True),
        (["1.0.9", "1.0.10"], "1.1.0", True),
        # Compared as numbers, 1.0.10 is newer than 1.0.9
        (["1.0.9", "1.0.10"], "1.0.10", False),
        (["1.0.9", "1.0.10"], "1.0.9", False),
    ],
)
def test_version_has_been_bumped(tmp_path, published, new_version, bumped):
    app_path = tmp_path / "app"
    if published is not None:
        app_path.mkdir()
        # Files next to the version directories are not versions
        (app_path / "app_versions.json").write_text("{}")
        for version in published:
            (app_path / version).mkdir()

    assert version_has_been_bumped(str(app_path), new_version) is bumped
