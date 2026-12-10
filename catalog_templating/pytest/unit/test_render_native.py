import json
import sys

import pytest

from catalog_templating.render import render_templates


LIB = {
    '__init__.py': 'from .render import Render\n',
    'render.py': (
        'from .error import RenderError\n'
        '\n'
        '\n'
        'class Render:\n'
        '    def __init__(self, values):\n'
        '        self.values = values\n'
        '        self.services = {}\n'
        '\n'
        '    def add(self, name, image):\n'
        '        if not image:\n'
        '            raise RenderError(f"No image for [{name}]")\n'
        '        self.services[name] = {"image": image}\n'
        '\n'
        '    def render(self):\n'
        '        return {"services": self.services, "x-ids": [id(RenderError)]}\n'
    ),
    'error.py': 'class RenderError(Exception):\n    pass\n',
}

APP = {
    '__init__.py': '',
    'consts.py': 'NAME = "web"\n',
    'app.py': (
        'from .consts import NAME\n'
        '\n'
        'CALLS = []\n'
        '\n'
        '\n'
        'def render(lib, values):\n'
        '    CALLS.append(1)\n'
        '    tpl = lib.Render(values)\n'
        '    tpl.add(NAME, values["image"])\n'
        '    result = tpl.render()\n'
        '    result["x-calls"] = len(CALLS)\n'
        '    return result\n'
    ),
}

STUB = '{{ "jinja" | tojson }}\n'


def write_files(path, files):
    path.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (path / name).write_text(content)


@pytest.fixture
def app_path(tmp_path):
    (tmp_path / 'app.yaml').write_text('name: myapp\ntrain: community\nversion: 1.0.1\nlib_version: 1.0.0\n')
    library = tmp_path / 'templates' / 'library'
    write_files(library / 'base_v1_0_0', LIB)
    # Published twice: the app library for the Jinja stub, templates/lib for the native renderer
    write_files(library / 'community' / 'myapp' / 'v1_0_1', APP)
    write_files(tmp_path / 'templates' / 'lib', APP)
    (tmp_path / 'templates' / 'docker-compose.yaml').write_text(STUB)
    return tmp_path


def test_native_render_output(app_path):
    rendered = render_templates(str(app_path), {'image': 'nginx', 'z': 1})
    assert list(rendered) == ['docker-compose.yaml']
    data = json.loads(rendered['docker-compose.yaml'])
    assert data['services'] == {'web': {'image': 'nginx'}}
    # Same shape as the Jinja stub's tojson
    assert rendered['docker-compose.yaml'] == json.dumps(data, sort_keys=True)


def test_native_render_is_isolated_per_render(app_path):
    first = json.loads(render_templates(str(app_path), {'image': 'nginx'})['docker-compose.yaml'])
    second = json.loads(render_templates(str(app_path), {'image': 'nginx'})['docker-compose.yaml'])
    # Fresh modules each render: no module level state carries over
    assert first['x-calls'] == second['x-calls'] == 1
    assert not [name for name in sys.modules if name.startswith('_tn_render_')]


def test_native_render_lib_errors_keep_their_class(app_path):
    # The lib's relative imports resolve to one RenderError class, unlike the Jinja loader's duplicate modules
    with pytest.raises(Exception, match=r'No image for \[web\]') as exc:
        render_templates(str(app_path), {'image': ''})
    assert type(exc.value).__name__ == 'RenderError'
    assert not [name for name in sys.modules if name.startswith('_tn_render_')]


def test_native_render_without_app_init(app_path):
    (app_path / 'templates' / 'lib' / '__init__.py').unlink()
    data = json.loads(render_templates(str(app_path), {'image': 'nginx'})['docker-compose.yaml'])
    assert data['services'] == {'web': {'image': 'nginx'}}


def test_native_render_ignores_app_library_copy(app_path):
    write_files(app_path / 'templates' / 'library' / 'community' / 'myapp' / 'v1_0_1', {'consts.py': 'NAME = "x"\n'})
    data = json.loads(render_templates(str(app_path), {'image': 'nginx'})['docker-compose.yaml'])
    assert data['services'] == {'web': {'image': 'nginx'}}


def test_jinja_render_without_templates_lib(app_path):
    # The app library copy alone is what releases before the native renderer see: the stub renders it
    (app_path / 'templates' / 'lib' / 'app.py').unlink()
    sys_path = list(sys.path)
    assert render_templates(str(app_path), {'image': 'nginx'}) == {'docker-compose.yaml': '"jinja"'}
    # The Jinja loader removes the library directories it put on sys.path
    assert sys.path == sys_path


def test_no_pycache_left_behind(app_path):
    render_templates(str(app_path), {'image': 'nginx'})
    assert not list(app_path.rglob('__pycache__'))
