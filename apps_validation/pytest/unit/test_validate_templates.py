import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_templates import validate_templates


@pytest.fixture
def rendering(mocker):
    return mocker.patch("apps_validation.validate_templates.validate_template_rendering", return_value=None)


def test_template_file_required_without_app_py(tmp_path, rendering):
    (tmp_path / "templates").mkdir()

    with pytest.raises(ValidationErrors, match="No template files found in templates directory"):
        validate_templates(str(tmp_path), "schema", ValidationErrors())
    rendering.assert_not_called()


def test_template_file_not_required_with_app_py(tmp_path, rendering):
    (tmp_path / "templates/lib").mkdir(parents=True)
    (tmp_path / "templates/lib/app.py").write_text("")

    validate_templates(str(tmp_path), "schema", ValidationErrors())
    rendering.assert_called_once()


def test_template_file_alone_still_renders(tmp_path, rendering):
    (tmp_path / "templates").mkdir()
    (tmp_path / "templates/docker-compose.yaml").write_text("")

    validate_templates(str(tmp_path), "schema", ValidationErrors())
    rendering.assert_called_once()


@pytest.mark.parametrize("template_file", ["lib/app.py", "docker-compose.yaml"])
def test_missing_test_values_fail_when_required(tmp_path, template_file):
    path = tmp_path / "templates" / template_file
    path.parent.mkdir(parents=True)
    path.write_text("")

    with pytest.raises(ValidationErrors, match="Test values directory does not exist"):
        validate_templates(str(tmp_path), "schema", ValidationErrors(), require_test_values=True)
