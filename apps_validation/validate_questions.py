import yaml

from apps_exceptions import ValidationErrors
from apps_schema.variable import Variable

from .utils import safe_yaml_load, validate_key_value_types

# The only operators the UI supports
SHOW_IF_OPERATORS = ("=", "!=")


def validate_questions_yaml(questions_yaml_path: str, schema: str):
    verrors = ValidationErrors()

    with open(questions_yaml_path) as f:
        try:
            questions_config = safe_yaml_load(f)
        except yaml.YAMLError:
            verrors.add(schema, "Must be a valid yaml file")
            raise verrors from None
        else:
            if not isinstance(questions_config, dict):
                verrors.add(schema, "Must be a dictionary")

    verrors.check()

    validate_key_value_types(questions_config, (("groups", list), ("questions", list)), verrors, schema)

    verrors.check()

    groups = []
    for index, group in enumerate(questions_config["groups"]):
        if not isinstance(group, dict):
            verrors.add(f"{schema}.groups.{index}", "Type of group should be a dictionary.")
            continue

        if group.get("name"):
            groups.append(group["name"])

        validate_key_value_types(group, (("name", str), ("description", str)), verrors, f"{schema}.group.{index}")

    validate_variable_uniqueness(questions_config["questions"], f"{schema}.questions", verrors)
    for index, question in enumerate(questions_config["questions"]):
        validate_question(question, f"{schema}.questions.{index}", verrors, (("group", str),))
        if question.get("group") and question["group"] not in groups:
            verrors.add(f"{schema}.questions.{index}.group", f'Please specify a group declared in "{schema}.groups"')

    verrors.check()

    validate_show_if(questions_config["questions"], f"{schema}.questions", verrors)

    verrors.check()


def validate_show_if(questions: list[dict], schema: str, verrors: ValidationErrors):
    """`questions` are siblings, a `show_if` can only read the value of a sibling"""
    for index, question in enumerate(questions):
        question_schema = question["schema"]
        siblings = [q["variable"] for q in questions if q is not question]

        for condition_index, condition in enumerate(question_schema.get("show_if", [])):
            error_schema = f"{schema}.{index}.schema.show_if.{condition_index}"
            if not isinstance(condition, list) or len(condition) != 3:
                verrors.add(error_schema, "Must be a list of [variable, operator, value]")
                continue

            variable, operator, _ = condition
            if variable not in siblings:
                verrors.add(error_schema, f"Variable {variable!r} is not a sibling of {question['variable']!r}")
            if operator not in SHOW_IF_OPERATORS:
                verrors.add(error_schema, f"Operator {operator!r} must be one of {', '.join(SHOW_IF_OPERATORS)}")

        for key in ("attrs", "items"):
            validate_show_if(question_schema.get(key, []), f"{schema}.{index}.schema.{key}", verrors)


def validate_question(
    question_data: dict, schema: str, verrors: ValidationErrors, validate_top_level_attrs: tuple | None = None
):
    if not isinstance(question_data, dict):
        verrors.add(schema, "Question must be a valid dictionary.")
        return

    validate_top_level_attrs = validate_top_level_attrs or tuple()
    validate_key_value_types(
        question_data, (("variable", str), ("label", str), ("schema", dict)) + validate_top_level_attrs, verrors, schema
    )
    if not isinstance(question_data.get("schema"), dict):
        return

    try:
        Variable(question_data).validate(schema)
    except ValidationErrors as ve:
        verrors.extend(ve)
        return

    schema_data = question_data["schema"]
    variable_type = schema_data["type"]

    for condition, key, schema_str in (
        (variable_type == "list", "items", f"{schema}.schema.items"),
        (variable_type == "dict", "attrs", f"{schema}.schema.attrs"),
    ):
        if not (condition and isinstance(schema_data.get(key), list)):
            continue

        if variable_type == "dict":
            validate_variable_uniqueness(schema_data[key], f"{schema}.{schema_str}", verrors)

        for index, item in enumerate(schema_data[key]):
            validate_question(item, f"{schema_str}.{index}", verrors)


def validate_variable_uniqueness(data: dict, schema: str, verrors: ValidationErrors):
    variables = []
    for index, question in enumerate(data):
        if question["variable"] in variables:
            verrors.add(
                f"{schema}.{index}", f"Variable name {question['variable']!r} has been used again which is not allowed"
            )
        else:
            variables.append(question["variable"])

    verrors.check()
