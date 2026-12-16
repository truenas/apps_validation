APP_ITEM_JSON_SCHEMA = {
    'type': 'object',
    'properties': {
        'categories': {
            'type': 'array',
            'items': {'type': 'string'},
        },
        'tags': {
            'type': 'array',
            'items': {'type': 'string'},
        },
        'screenshots': {
            'type': 'array',
            'items': {'type': 'string'},
        },
        'icon_url': {'type': 'string'},
    },
    'required': ['categories'],
}

# Elevated privileges the app may enable, generated from the app's library
APP_MIGRATION_SCHEMA = {
    'type': 'array',
    'items': {
        'type': 'object',
        'properties': {
            'app_name': {'type': 'string'},
            'action': {'type': 'string', 'enum': ['move']},
        },
        'required': [
            'app_name',
            'action'
        ],
        'allOf': [
            {
                'if': {
                    'properties': {
                        'action': {
                            'const': 'move',
                        },
                    },
                },
                'then': {
                    'properties': {
                        'old_train': {'type': 'string'},
                        'new_train': {'type': 'string'},
                    },
                    'required': [
                        'new_train',
                        'old_train',
                    ],
                },
            },
        ],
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
RECOMMENDED_APPS_JSON_SCHEMA = {
    'type': 'object',
    'patternProperties': {
        '.*': {
            'type': 'array',
            'items': {'type': 'string'},
        }
    },
}
APP_CONFIG_MIGRATIONS_SCHEMA = {
    'type': 'object',
    'properties': {
        'migrations': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'file': {'type': 'string'},
                    'from': {
                        'type': 'object',
                        'properties': {
                            'min_version': {'type': 'string', 'pattern': r'^\d+\.\d+\.\d+$'},
                            'max_version': {'type': 'string', 'pattern': r'^\d+\.\d+\.\d+$'}
                        },
                        'additionalProperties': True,
                    },
                    'target': {
                        'type': 'object',
                        'properties': {
                            'min_version': {'type': 'string', 'pattern': r'^\d+\.\d+\.\d+$'},
                            'max_version': {'type': 'string', 'pattern': r'^\d+\.\d+\.\d+$'}
                        },
                        'additionalProperties': True,
                    }
                },
                'required': ['file'],
                'additionalProperties': True,
            }
        }
    },
    'required': ['migrations'],
}
DEPRECATED_APPS_SCHEMA = {
    'type': 'array',
    'items': {
        'type': 'object',
        'properties': {
            'scope': {
                'type': 'string',
                'enum': [
                    'partial',
                    'full'
                ]
            },
            'deprecated_date': {
                'type': 'string',
                'pattern': r'^\d{4}-\d{2}-\d{2}$',
            },
            'removal_date': {
                'type': 'string',
                'pattern': r'^\d{4}-\d{2}-\d{2}$',
            },
            'reason': {
                'type': 'string',
            },
            'partial_details': {
                'type': 'object',
                'properties': {
                    'feature': {
                        'type': 'string',
                    },
                    'description': {
                        'type': 'string',
                    },
                    'steps': {
                        'type': 'array',
                        'items': {
                            'type': 'string'
                        }
                    }
                },
                'required': [
                    'feature',
                    'description',
                    'steps'
                ]
            },
            'alternative_app': {
                'type': 'string',
            },
            'migration_guide': {
                'type': 'string',
                'format': 'uri',
            },
        },
        'required': [
            'scope',
            'deprecated_date',
            'removal_date',
        ]
    }
}
