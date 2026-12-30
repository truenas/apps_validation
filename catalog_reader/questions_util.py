ACL_QUESTION = [
    {
        "variable": "path",
        "label": "Host Path",
        "description": "Host Path to perform ACL",
        "schema": {
            "type": "hostpath",
            "required": True,
            "empty": False,
        },
    },
    {
        "variable": "entries",
        "label": "ACL Entries",
        "description": "ACL Entries",
        "schema": {
            "type": "list",
            "items": [
                {
                    "variable": "acl_entry",
                    "label": "ACL Entry",
                    "schema": {
                        "type": "dict",
                        "attrs": [
                            {
                                "variable": "id_type",
                                "label": "ID Type",
                                "schema": {
                                    "type": "string",
                                    "enum": [
                                        {"value": "USER", "description": "Entry is for a USER"},
                                        {"value": "GROUP", "description": "Entry is for a GROUP"},
                                    ],
                                    "default": "USER",
                                },
                            },
                            {
                                "variable": "id",
                                "label": "ID",
                                "description": "Make sure to check the ID value is correct and aligns with "
                                "RunAs user context of the application",
                                "schema": {
                                    "type": "int",
                                    "required": True,
                                    "min": 0,
                                },
                            },
                            {
                                "variable": "access",
                                "label": "Access",
                                "schema": {
                                    "type": "string",
                                    "enum": [
                                        {"value": "READ", "description": "Read Access"},
                                        {"value": "MODIFY", "description": "Modify Access"},
                                        {"value": "FULL_CONTROL", "description": "FULL_CONTROL Access"},
                                    ],
                                },
                            },
                        ],
                    },
                }
            ],
        },
    },
    {
        "variable": "options",
        "label": "ACL Options",
        "schema": {
            "type": "dict",
            "attrs": [
                {
                    "variable": "force",
                    "label": "Force Flag",
                    "description": "Enabling `Force` applies ACL even if the path has existing data",
                    "schema": {
                        "type": "boolean",
                        "default": False,
                    },
                },
            ],
        },
    },
]
IX_VOLUMES_ACL_QUESTION = [
    {
        "variable": "path",
        "label": "Path",
        "description": "Path to perform ACL",
        "schema": {"type": "string", "hidden": True},
    },
    ACL_QUESTION[1],
    {
        "variable": "options",
        "label": "ACL Options",
        "schema": {
            "type": "dict",
            "hidden": True,
            "attrs": [
                {
                    "variable": "force",
                    "label": "Force Flag",
                    "description": "Enabling `Force` applies ACL even if the path has existing data",
                    "schema": {
                        "type": "boolean",
                        "default": True,
                    },
                },
            ],
        },
    },
]
