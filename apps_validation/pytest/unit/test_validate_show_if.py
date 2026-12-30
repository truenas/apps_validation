import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_questions import validate_questions_yaml, validate_show_if


def question(variable, show_if=None, **schema):
    schema.setdefault("type", "string")
    if show_if is not None:
        schema["show_if"] = show_if
    return {"variable": variable, "label": variable, "schema": schema}


def nested(*attrs):
    """Same questions at the top level, in a dict and in a dict of a list"""
    return [
        (list(attrs), "questions"),
        ([question("parent", type="dict", attrs=list(attrs))], "questions.0.schema.attrs"),
        (
            [question("parent", type="list", items=[question("item", type="dict", attrs=list(attrs))])],
            "questions.0.schema.items.0.schema.attrs",
        ),
    ]


@pytest.mark.parametrize(
    "show_if",
    [
        [],
        [["a", "=", "x"]],
        [["a", "!=", None]],
        [["a", "=", "x"], ["c", "!=", ""]],
    ],
)
def test_valid_show_if(show_if):
    for questions, _ in nested(question("a"), question("b", show_if), question("c")):
        verrors = ValidationErrors()
        validate_show_if(questions, "questions", verrors)
        assert verrors.errors == []


@pytest.mark.parametrize(
    "condition, error",
    [
        (["missing", "=", "x"], "Variable 'missing' is not a sibling of 'b'"),
        (["parent", "=", "x"], "Variable 'parent' is not a sibling of 'b'"),
        (["parent.a", "=", "x"], "Variable 'parent.a' is not a sibling of 'b'"),
        (["b", "=", "x"], "Variable 'b' is not a sibling of 'b'"),
        ([["a"], "=", "x"], "Variable ['a'] is not a sibling of 'b'"),
        (["a", "in", ["x"]], "Operator 'in' must be one of =, !="),
        (["a", "="], "Must be a list of [variable, operator, value]"),
        ("a=x", "Must be a list of [variable, operator, value]"),
    ],
)
def test_invalid_show_if(condition, error):
    for questions, path in nested(question("a"), question("b", [["a", "=", "x"], condition])):
        verrors = ValidationErrors()
        validate_show_if(questions, "questions", verrors)
        assert [(e.attribute, e.errmsg) for e in verrors.errors] == [(f"{path}.1.schema.show_if.1", error)]


def test_show_if_on_list_item():
    questions = [question("a"), question("list", type="list", items=[question("item", [["a", "=", "x"]])])]
    verrors = ValidationErrors()
    validate_show_if(questions, "questions", verrors)
    assert [e.attribute for e in verrors.errors] == ["questions.1.schema.items.0.schema.show_if.0"]


@pytest.mark.parametrize(
    "variable, should_work",
    [
        ("host_network", True),
        ("hostNetwork", False),
    ],
)
def test_questions_yaml_show_if(tmp_path, variable, should_work):
    path = tmp_path / "questions.yaml"
    path.write_text(f'''
groups:
  - name: Network
    description: Network
questions:
  - variable: network
    label: Network
    group: Network
    schema:
      type: dict
      attrs:
        - variable: host_network
          label: Host Network
          schema:
            type: boolean
        - variable: port
          label: Port
          schema:
            type: int
            show_if: [["{variable}", "=", false]]
''')
    if should_work:
        validate_questions_yaml(str(path), "schema")
    else:
        with pytest.raises(ValidationErrors) as ve:
            validate_questions_yaml(str(path), "schema")
        assert [e.attribute for e in ve.value.errors] == ["schema.questions.0.schema.attrs.1.schema.show_if.0"]
