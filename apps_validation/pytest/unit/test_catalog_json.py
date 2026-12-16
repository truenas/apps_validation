import pytest

from apps_validation.catalog_json import parse_catalog
from apps_validation.parse import ParseError


def catalog_app(**changes):
    """An app of catalog.json as apps_catalog_update writes it."""
    return {
        'name': 'storj',
        'categories': ['storage'],
        'location': '/trains/stable/storj',
        'healthy': True,
        'healthy_error': None,
        'icon_url': 'https://example.com/icon.png',
        'latest_version': '1.0.4',
        'latest_app_version': '1.0.0',
        'latest_human_version': '1.0.0_1.0.4',
        'last_update': '2025-04-08 10:00:00',
        'recommended': False,
        'maintainers': [{'name': 'truenas', 'email': 'dev@truenas.com', 'url': None}],
        'home': 'https://storj.io',
        'tags': [],
        'sources': [],
        'screenshots': [],
        'run_as_context': [{'description': 'Runs as 568', 'uid': 568, 'gid': 568}],
        'capabilities': [],
        'risks': [{'key': 'host_network', 'label': 'Host Networking'}],
    } | changes


@pytest.mark.parametrize(
    'data, error',
    [
        ({'stable': {'storj': catalog_app()}}, None),
        ({}, None),
        # TrueNAS reads this file, so a field added later must not break older releases
        ({'stable': {'storj': catalog_app(new_field=1)}}, None),
        (
            {'stable': {'storj': catalog_app(recommended='no')}},
            'stable.storj.recommended: must be of type boolean',
        ),
        ({'stable': []}, 'stable: must be of type object'),
        # TrueNAS skips a null last_update, and parses a string one with LAST_UPDATE_FORMAT
        ({'stable': {'storj': catalog_app(last_update=None)}}, None),
        (
            {'stable': {'storj': catalog_app(last_update='2025-04-08T10:00:00')}},
            'stable.storj.last_update: must be a date and time (YYYY-MM-DD HH:MM:SS)',
        ),
        (
            {'stable': {'storj': catalog_app(maintainers=[{'name': 'truenas'}])}},
            'stable.storj.maintainers.0.email: is required',
        ),
        (
            {'stable': {'storj': catalog_app(risks=[{'key': 'host_network'}])}},
            'stable.storj.risks.0.label: is required',
        ),
    ],
)
def test_parse_catalog(data, error):
    if error is None:
        parse_catalog(data)
    else:
        with pytest.raises(ParseError) as e:
            parse_catalog(data)
        assert str(e.value) == error
