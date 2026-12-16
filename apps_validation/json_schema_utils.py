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
