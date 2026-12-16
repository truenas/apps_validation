import pytest

from apps_schema.attrs import get_schema
from apps_exceptions import ValidationErrors


@pytest.mark.parametrize('schema,should_work', [
    (
        {
            'type': 'dict',
            'attrs': []
        },
        True
    ),
    (
        {
            'type': 'dict',
            'attrs': {}
        },
        False
    ),
    (
        {
            'type': 'list'
        },
        False
    ),
    (
        {
            'type': 'list',
            'items': []
        },
        True
    ),
    (
        {
            'type': 'list',
            'items': {}
        },
        False
    ),
    (
        {
            'type': 'string',
            'editable': True
        },
        True
    ),
    (
        {
            'type': 'string',
            'default': 'hello'
        },
        True
    ),
    (
        {
            'type': 'string',
            'default': 1
        },
        False
    ),
    (
        {
            'type': 'string',
            'editable': 'true'
        },
        False
    ),
    (
        {
            'type': 'string',
            'private': True
        },
        True
    ),
    (
        {
            'type': 'string',
            'private': 'true'
        },
        False
    ),
    (
        {
            'type': 'string',
            'max_length': 233
        },
        True
    ),
    (
        {
            'type': 'string',
            'max_length': '233'
        },
        False
    ),
    (
        {
            'type': 'string',
            'min_length': 233
        },
        True
    ),
    (
        {
            'type': 'string',
            'min_length': '233'
        },
        False
    ),
    (
        {
            'type': 'string',
            'valid_chars': '[a-z]*'
        },
        True
    ),
    (
        {
            'type': 'string',
            'valid_chars': ['a-z']
        },
        False
    ),
    (
        {
            'type': 'string', 'null': True
        },
        True
    ),
    (
        {
            'type': 'string',
            'null': 'true'
        }, False
    ),
    (
        {
            'type': 'string',
            'immutable': True
        },
        True
    ),
    (
        {
            'type': 'string',
            'immutable': 'true'
        },
        False
    ),
    (
        {
            'type': 'string',
            'required': True
        },
        True
    ),
    (
        {
            'type': 'string',
            'required': 'true'
        },
        False
    ),
    (
        {
            'type': 'string',
            'hidden': True
        },
        True
    ),
    (
        {
            'type': 'string',
            'hidden': 'true'
        },
        False
    ),
    (
        {
            'type': 'string',
            'show_if': 'true'
        },
        False
    ),
    (
        {
            'type': 'string',
            'show_if': [['hello', '=', 'world']]
        },
        True
    ),
    (
        {
            'type': 'string',
            'subquestions': []
        },
        True
    ),
    (
        {
            'type': 'string',
            'subquestions': {}
        },
        False
    ),
    (
        {
            'type': 'string',
            'show_subquestions_if': None
        }, False
    ),
    (
        {
            'type': 'string',
            'show_subquestions_if': None,
            'subquestions': []
        },
        True
    ),
    (
        {
            'type': 'string',
            'show_subquestions_if': 1,
            'subquestions': []
        },
        True
    ),
    (
        {
            'type': 'string',
            'show_subquestions_if': 'test',
            'subquestions': []
        },
        True
    ),
    (
        {
            'type': 'string',
            'show_subquestions_if': {},
            'subquestions': []
        },
        True
    ),
    (
        {
            'type': 'string',
            'show_subquestions_if': [],
            'subquestions': []
        },
        True
    ),
    (
        {
            'type': 'string',
            '$ui-ref': []
        },
        True
    ),
    (
        {
            'type': 'string',
            '$ui-ref': {}
        },
        False
    ),
    (
        {
            'type': 'string',
            '$ref': []
        },
        True
    ),
    (
        {
            'type': 'string',
            '$ref': {}
        },
        False
    ),
    (
        {
            'type': 'int',
            'min': 233,
            'max': 2311
        },
        True
    ),
    (
        {
            'type': 'int',
            'min': '233',
            'max': 2311
        },
        False
    ),
    (
        {
            'type': 'int',
            'min': 233,
            'max': '2311'
        },
        False
    ),
    (
        {
            'type': 'int',
            'default': 23
        },
        True
    ),
    (
        {
            'type': 'int',
            'default': '23'
        },
        False
    ),
    (
        {
            'type': 'ipaddr',
            'ipv4': True,
            'ipv6': False,
            'cidr': True
        },
        True
    ),
    (
        {
            'type': 'ipaddr',
            'ipv4': True,
            'ipv6': False,
            'cidr': 'true'
        },
        False
    ),
    (
        {
            'type': 'ipaddr',
            'ipv4': True,
            'ipv6': 'False',
            'cidr': True
        },
        False
    ),
    (
        {
            'type': 'ipaddr',
            'ipv4': 'True',
            'ipv6': False,
            'cidr': True
        },
        False
    ),
    (
        {
            'type': 'string',
            'enum': [{
                'value': 'test',
                'description': 'test'
            }]
        },
        True
    ),
    (
        {
            'type': 'string',
            'enum': [{
                'value': 'test',
                'description': 'test',
                'obj': {}
            }]
        },
        False
    ),
    (
        {
            'type': 'string',
            'enum': [{
                'value': 'test'
            }]
        },
        False
    ),
    (
        {
            'type': 'string',
            'enum': [{
                'key': 'value'
            }]
        },
        False
    ),
    (
        {
            'type': 'string',
            'enum': [{}]
        },
        False
    ),
    (
        {
            'type': 'hostpath'
        },
        True
    ),
    (
        {
            'type': 'hostpath',
            'default': '/root/'
        },
        True
    ),
    (
        {
            'type': 'hostpath',
            'default': 231
        },
        False
    ),
    (
        {
            'type': 'path'
        },
        True
    ),
    (
        {
            'type': 'path',
            'default': '/root/'
        },
        True
    ),
    (
        {
            'type': 'path',
            'default': 231
        },
        False
    ),
    (
        {
            'type': 'boolean'
        },
        True
    ),
    (
        {
            'type': 'boolean',
            'default': True
        },
        True
    ),
    (
        {
            'type': 'boolean',
            'default': 'true'
        },
        False
    ),
    (
        {
            'type': 'cron'
        },
        True
    ),
    (
        {
            'type': 'cron',
            'default': {}
        },
        True
    ),
    (
        {
            'type': 'cron',
            'default': []
        },
        False
    ),
    (
        {
            'type': 'uri'
        },
        True
    ),
    (
        {
            'type': 'uri',
            'default': 'http://www.google.com'
        },
        True
    ),
    (
        {
            'type': 'uri',
            'default': 2133
        },
        False
    ),
    (
        'attribute',
        False
    ),
    (
        {
            'type': 'string',
            '$ref': [123]
        },
        False
    ),
    (
        {
            'type': 'text',
        },
        True
    ),
    (
        {
            'type': 'string',
            'default': 'test',
            'enum': [{
                'value': 'test',
                'description': 'test'
            }]
        },
        True
    ),
    (
        {
            'type': 'string',
            'default': 'invalid',
            'enum': [{
                'value': 'test',
                'description': 'test'
            }]
        },
        False
    ),
])
def test_schema_validation(schema, should_work):
    schema_object = get_schema(schema)
    if not should_work:
        if schema_object is None:
            assert schema_object is None
        else:
            with pytest.raises(ValidationErrors):
                schema_object.validate('')
    else:
        assert schema_object.validate('', schema) is None
        assert schema_object.get_schema_str(schema) == str(schema)+"."

# FIXME: Port validate_question test as well


@pytest.mark.parametrize('schema, error', [
    ({'type': 'string', 'default': 'a', 'enum': [{'value': 'a', 'description': 'A'}]}, None),
    ({'type': 'int', 'null': True, 'default': None}, None),
    ({'type': 'text', 'max_length': 1024 * 1024, 'language': 'yaml'}, None),
    ({'type': 'path', 'valid_chars': '^/.*'}, None),
    ({'type': 'string', 'format': 'uri'}, 'format: Failed to validate schema: is not a known field'),
    ({'type': 'boolean', 'min_length': 1}, 'min_length: Failed to validate schema: is not a known field'),
    ({'type': 'int', 'default': '1'}, 'Failed to validate schema: default must be of type integer'),
    ({'type': 'int', 'default': True}, 'Failed to validate schema: default must be of type integer'),
    ({'type': 'int', 'default': None}, 'Failed to validate schema: default must be of type integer'),
    (
        {'type': 'string', 'null': True, 'enum': [{'value': 1, 'description': 'One'}]},
        'Failed to validate schema: enum.0.value must be of type string or null',
    ),
    (
        {'type': 'string', 'enum': [{'value': 'a'}]},
        'enum.0.description: Failed to validate schema: is required',
    ),
    ({'type': 'text', 'max_length': 10}, 'Failed to validate schema: max_length of a text must be 1048576'),
    (
        {'type': 'text', 'language': 'xml'},
        "language: Failed to validate schema: must be one of 'yaml', 'json', 'toml', 'text'",
    ),
    (
        {'type': 'boolean', 'show_subquestions_if': True},
        'Failed to validate schema: subquestions must be specified with show_subquestions_if',
    ),
    ({'type': 'list'}, 'items: Failed to validate schema: is required'),
    (
        {'type': 'dict', 'attrs': [], 'additional_attrs': 'yes'},
        'additional_attrs: Failed to validate schema: must be of type boolean',
    ),
])
def test_schema_validation_errors(schema, error):
    errors = []
    try:
        get_schema(schema).validate('schema')
    except ValidationErrors as ve:
        errors = [f'{attr.removeprefix("schema").removeprefix(".")}: {msg}'.removeprefix(': ') for attr, msg, _ in ve]
    assert errors == ([error] if error else [])
