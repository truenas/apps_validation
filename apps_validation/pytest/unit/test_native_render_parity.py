import sys

import pytest

from apps_exceptions import ValidationErrors
from apps_validation.validate_templates import validate_native_render_parity


LIB = {
    '__init__.py': 'from .render import Render\n',
    'render.py': (
        'class Render:\n'
        '    def __init__(self, values):\n'
        '        self.values = values\n'
        '        self.services = {}\n'
        '\n'
        '    def add(self, name, image):\n'
        '        self.services[name] = {"image": image}\n'
        '\n'
        '    def render(self):\n'
        '        return {"services": self.services, "x-notes": "notes"}\n'
    ),
}

APP = (
    'NAME = "web"\n'
    '\n'
    '\n'
    'def render(lib, values):\n'
    '    tpl = lib.Render(values)\n'
    '    tpl.add(NAME, values["image"])\n'
    '    return tpl.render()\n'
)

STUB = '{{ ix_lib.community["myapp"].app.render(ix_lib.base["__init__"], values) | tojson }}\n'


def write_files(path, files):
    path.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (path / name).write_text(content)


@pytest.fixture(autouse=True)
def forget_stub_imports():
    # The Jinja loader's relative imports cache the library packages by their bare directory names,
    # and it leaves the directories it added on sys.path
    sys_path = list(sys.path)
    yield
    sys.path[:] = sys_path
    for name in [name for name in sys.modules if name.split('.')[0] in ('base_v1_0_0', 'v1_0_1')]:
        del sys.modules[name]


@pytest.fixture
def app_path(tmp_path):
    (tmp_path / 'app.yaml').write_text('name: myapp\ntrain: community\nversion: 1.0.1\nlib_version: 1.0.0\n')
    (tmp_path / 'ix_values.yaml').write_text('{}\n')
    templates = tmp_path / 'templates'
    write_files(templates / 'library' / 'base_v1_0_0', LIB)
    # Published twice: the app library for the Jinja stub, templates/lib for the native renderer
    write_files(templates / 'library' / 'community' / 'myapp' / 'v1_0_1', {'app.py': APP})
    write_files(templates / 'lib', {'app.py': APP})
    write_files(templates / 'test_values', {'basic-values.yaml': 'image: nginx\n', 'other-values.yaml': 'image: x\n'})
    (templates / 'docker-compose.yaml').write_text(STUB)
    return tmp_path


def errors(app_path) -> list[str]:
    verrors = ValidationErrors()
    validate_native_render_parity(str(app_path), 'app.templates', verrors)
    return [f'{attribute}: {message}' for attribute, message, _ in verrors]


def test_same_render(app_path):
    assert errors(app_path) == []


def differ(values_file: str, where: str) -> str:
    return f'app.templates.parity: Native and stub renders differ using {values_file!r} in {where}'


def test_different_render(app_path):
    (app_path / 'templates' / 'lib' / 'app.py').write_text(APP.replace('"web"', '"other"'))
    assert errors(app_path) == [
        differ('basic-values.yaml', 'docker-compose.yaml:services'),
        differ('other-values.yaml', 'docker-compose.yaml:services'),
    ]


def test_extra_template_file(app_path):
    (app_path / 'templates' / 'extra.yaml').write_text('a: 1\n')
    assert errors(app_path) == [
        differ('basic-values.yaml', 'extra.yaml'),
        differ('other-values.yaml', 'extra.yaml'),
    ]


def test_render_failure(app_path):
    (app_path / 'templates' / 'lib' / 'app.py').write_text('def render(lib, values):\n    raise ValueError("boom")\n')
    found = errors(app_path)
    assert len(found) == 2
    assert all('Failed to render natively and through the stub' in error and 'boom' in error for error in found)


def test_jinja_only_app_is_skipped(app_path):
    (app_path / 'templates' / 'lib' / 'app.py').unlink()
    (app_path / 'templates' / 'docker-compose.yaml').write_text('{{ broken\n')
    assert errors(app_path) == []
