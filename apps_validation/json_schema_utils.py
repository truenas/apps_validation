APP_CAPABILITIES_SCHEMA = {
    'type': 'array',
    'items': {
        'type': 'object',
        'properties': {
            'description': {'type': 'string'},
            'name': {'type': 'string'},
        },
        'required': ['description', 'name'],
    },
}

APP_RUN_AS_CONTEXT_SCHEMA = {
    'type': 'array',
    'items': {
        'type': 'object',
        'properties': {
            'description': {'type': 'string'},
            'gid': {'type': 'integer'},
            'group_name': {'type': 'string'},
            'user_name': {'type': 'string'},
            'uid': {'type': 'integer'},
        },
        'required': ['description'],
    },
}

# Elevated privileges the app may enable, generated from the app's library
APP_RISKS_SCHEMA = {
    'type': 'array',
    'items': {
        'type': 'object',
        'properties': {
            'key': {'type': 'string'},
            'label': {'type': 'string'},
        },
        'required': ['key', 'label'],
    },
}

BASE_LIBRARIES_JSON_SCHEMA = {
    'type': 'object',
    'patternProperties': {
        '[0-9]+.[0-9]+.[0-9]+': {
            'type': 'string',
        },
    },
}
CATALOG_JSON_SCHEMA = {
    'type': 'object',
    'patternProperties': {
        '.*': {
            'type': 'object',
            'title': 'Train',
            'patternProperties': {
                '.*': {
                    'type': 'object',
                    'title': 'Item',
                    'properties': {
                        'name': {
                            'type': 'string',
                            'title': 'Name',
                        },
                        'categories': {
                            'type': 'array',
                            'items': {
                                'type': 'string'
                            },
                        },
                        'app_readme': {
                            'type': 'string',
                        },
                        'location': {
                            'type': 'string',
                        },
                        'healthy': {
                            'type': 'boolean',
                        },
                        'healthy_error': {
                            'type': ['string', 'null'],
                        },
                        'last_update': {
                            'type': 'string',
                            'pattern': r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$',
                        },
                        'latest_version': {
                            'type': 'string',
                        },
                        'latest_app_version': {
                            'type': 'string',
                        },
                        'latest_human_version': {
                            'type': 'string',
                        },
                        'description': {
                            'type': ['string', 'null'],
                        },
                        'title': {
                            'type': 'string',
                        },
                        'icon_url': {
                            'type': ['string', 'null'],
                        },
                        'run_as_context': APP_RUN_AS_CONTEXT_SCHEMA,
                        'capabilities': APP_CAPABILITIES_SCHEMA,
                        'risks': APP_RISKS_SCHEMA,
                        'maintainers': {
                            'type': 'array',
                            'items': {
                                'type': 'object',
                                'properties': {
                                    'name': {'type': 'string'},
                                    'url': {'type': ['string', 'null']},
                                    'email': {'type': 'string'}
                                },
                                'required': ['name', 'email'],
                            }
                        },
                        'home': {
                            'type': 'string',
                        },
                        'tags': {
                            'type': 'array',
                            'items': {
                                'type': 'string',
                            }
                        },
                        'screenshots': {
                            'type': 'array',
                            'items': {
                                'type': 'string',
                            }
                        },
                        'sources': {
                            'type': 'array',
                            'items': {
                                'type': 'string',
                            }
                        },
                    },
                    'required': [
                        'name', 'categories', 'location', 'healthy', 'icon_url',
                        'latest_version', 'latest_app_version', 'latest_human_version',
                        'last_update', 'recommended', 'healthy_error', 'maintainers',
                        'home', 'tags', 'sources', 'screenshots',
                    ],
                }
            }

        }
    }
}
RECOMMENDED_APPS_JSON_SCHEMA = {
    'type': 'object',
    'patternProperties': {
        '.*': {
            'type': 'array',
            'items': {'type': 'string'},
        }
    },
}
