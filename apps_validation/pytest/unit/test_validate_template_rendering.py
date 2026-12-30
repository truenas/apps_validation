import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_templates import validate_template_rendering


def test_missing_test_values_fail_when_required(tmp_path):
    (tmp_path / "templates").mkdir()

    with pytest.raises(ValidationErrors, match="Test values directory does not exist"):
        validate_template_rendering(str(tmp_path), "app", ValidationErrors(), require_test_values=True)


def test_missing_test_values_skip_rendering_for_published_apps(tmp_path):
    # Apps are published without their test values
    (tmp_path / "templates").mkdir()
    verrors = ValidationErrors()

    validate_template_rendering(str(tmp_path), "app", verrors)

    assert not list(verrors)


@pytest.mark.parametrize("require_test_values", [True, False])
def test_empty_test_values_fail(tmp_path, require_test_values):
    (tmp_path / "templates/test_values").mkdir(parents=True)

    with pytest.raises(ValidationErrors, match="No test values files found"):
        validate_template_rendering(str(tmp_path), "app", ValidationErrors(), require_test_values=require_test_values)
