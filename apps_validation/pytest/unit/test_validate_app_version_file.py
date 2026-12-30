import textwrap

import pytest

from apps_exceptions import ValidationErrors
from apps_validation.app_version import validate_app_version_file
from apps_validation.validate_app_version import validate_catalog_item_version_data

SCHEMA = "dev.stable.storj"
APP_YAML = """
    name: storj
    train: stable
    version: 1.0.4
    app_version: 1.0.0.8395
    date_added: "2025-04-08"
    title: storj
    description: Test description
    home: https://storj.io
    sources: [https://storj.io]
    maintainers:
      - name: truenas
        email: dev@truenas.com
        url: https://www.truenas.com/
    run_as_context: []
    capabilities: []
    host_mounts: []
"""


@pytest.mark.parametrize(
    "test_yaml, error",
    [
        (APP_YAML, None),
        (
            APP_YAML
            + """
    lib_version: 2.3.22
    lib_version_hash: abc
    icon: https://example.com/icon.png
    changelog_url: https://example.com/changelog
    annotations:
      min_scale_version: "25.04"
      disallow_multiple_instances: true
    risks:
      - key: host_network
        label: Host Networking
    """,
            None,
        ),
        (APP_YAML + "    unknown: 1\n", f"{SCHEMA}.unknown: is not a known field"),
        (APP_YAML.replace("    title: storj\n", ""), f"{SCHEMA}.title: is required"),
        (APP_YAML.replace('    date_added: "2025-04-08"\n', ""), f"{SCHEMA}.date_added: is required"),
        (
            APP_YAML.replace('"2025-04-08"', '"2025-13-01"'),
            f"{SCHEMA}.date_added: must be a date (YYYY-MM-DD)",
        ),
        (
            APP_YAML.replace('"2025-04-08"', '"2025-4-8"'),
            f"{SCHEMA}.date_added: must be a date (YYYY-MM-DD)",
        ),
        (
            APP_YAML + "    lib_version: 2.3.22\n",
            f"{SCHEMA}: lib_version_hash must be specified with lib_version",
        ),
        (
            APP_YAML.replace("        email: dev@truenas.com\n", ""),
            f"{SCHEMA}.maintainers.0.email: is required",
        ),
        (
            APP_YAML
            + """
    annotations:
      disallow_multiple_instances: "yes"
    """,
            f"{SCHEMA}.annotations.disallow_multiple_instances: must be of type boolean",
        ),
        (
            APP_YAML
            + """
    risks:
      - key: host_network
    """,
            f"{SCHEMA}.risks.0.label: is required",
        ),
        (
            APP_YAML.replace("version: 1.0.4", "version: 1.0.4.1"),
            f"{SCHEMA}.version: must be a version (1.2.3)",
        ),
        (
            APP_YAML.replace("name: storj", "name: other"),
            f'{SCHEMA}.item_name: Item name not correctly set in "app.yaml"',
        ),
    ],
)
def test_validate_app_version_file(mocker, test_yaml, error):
    mocker.patch("builtins.open", mocker.mock_open(read_data=textwrap.dedent(test_yaml)))
    mocker.patch("os.path.exists", return_value=True)

    verrors = validate_app_version_file(ValidationErrors(), "app.yaml", SCHEMA, "storj")
    assert [f"{attr}: {msg}" for attr, msg, _ in verrors] == ([error] if error else [])


def app_version(**changes):
    """An app_versions.json entry as apps_catalog_update writes it."""
    app_metadata = {
        "name": "storj",
        "train": "stable",
        "version": "1.0.4",
        "app_version": "1.0.0",
        "date_added": "2025-04-08",
        "title": "storj",
        "description": "Test",
        "home": "https://storj.io",
        "sources": [],
        "maintainers": [],
        "run_as_context": [],
        "capabilities": [],
        "host_mounts": [],
    }
    return {
        "healthy": True,
        "supported": True,
        "healthy_error": None,
        "location": "/trains/stable/storj/1.0.4",
        "last_update": "2025-04-08 10:00:00",
        "required_features": [],
        "human_version": "1.0.0_1.0.4",
        "version": "1.0.4",
        "app_metadata": app_metadata,
        "chart_metadata": app_metadata,
        "schema": {
            "groups": [{"name": "Storj", "description": "Storj"}],
            "questions": [],
        },
        "readme": "",
        "changelog": None,
    } | changes


@pytest.mark.parametrize(
    "version_data, error",
    [
        ({"1.0.4": app_version()}, None),
        # Released TrueNAS versions validate this file with the schema they ship, which allows unknown fields but
        # requires every field it knows (truenas/apps#7228). CI is strict so that a new field is a deliberate change.
        ({"1.0.4": app_version(new_field=1)}, "storj.1.0.4.new_field: is not a known field"),
        # Released TrueNAS versions require a copy of app_metadata in chart_metadata (truenas/apps#7228)
        (
            {"1.0.4": app_version(chart_metadata={"annotations": {"min_scale_version": "24.10.2.2"}})},
            "storj.1.0.4.chart_metadata.name: is required",
        ),
        (
            {"1.0.4": {k: v for k, v in app_version().items() if k != "chart_metadata"}},
            "storj.1.0.4.chart_metadata: is required",
        ),
        (
            {"1.0.4": app_version(healthy="yes")},
            "storj.1.0.4.healthy: must be of type boolean",
        ),
        (
            {"1.0.4": app_version(schema={"groups": []})},
            "storj.1.0.4.schema.questions: is required",
        ),
        (
            {"1.0.4-rc.1": app_version()},
            "storj.1.0.4-rc.1: must be a version (1.2.3)",
        ),
        (
            {"1.0.4": app_version(version="1.0")},
            "storj.1.0.4.version: must be a version (1.2.3)",
        ),
        (
            {"1.0.4": app_version(app_metadata={"name": "storj"})},
            "storj.1.0.4.app_metadata.train: is required",
        ),
    ],
)
def test_validate_catalog_item_version_data(version_data, error):
    verrors = validate_catalog_item_version_data(version_data, "storj", ValidationErrors())
    assert [f"{attr}: {msg}" for attr, msg, _ in verrors] == ([error] if error else [])


def test_validate_catalog_item_version_data_unhealthy_versions():
    # What the catalog update writes for a version that fails validation
    def unhealthy_version(version, healthy_error):
        return {
            "healthy": False,
            "supported": False,
            "healthy_error": healthy_error,
            "location": f"/trains/stable/storj/{version}",
            "last_update": "2025-04-08 10:00:00",
            "required_features": [],
            "human_version": version,
            "version": version,
        }

    version_data = {
        "1.0.4": app_version(healthy="yes"),
        "1.0.3": unhealthy_version("1.0.3", "Following error(s) were found with 'storj.1.0.3':\ntemplates: Failed"),
        "1.0.2": unhealthy_version("1.0.2", None),
    }
    verrors = validate_catalog_item_version_data(version_data, "storj", ValidationErrors())
    assert [f"{attr}: {msg}" for attr, msg, _ in verrors] == [
        "storj.1.0.2: Version is not healthy",
        "storj.1.0.3: Following error(s) were found with 'storj.1.0.3':\ntemplates: Failed",
        # Healthy versions are still checked
        "storj.1.0.4.healthy: must be of type boolean",
    ]
