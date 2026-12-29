import json

from scripts.devbase import serialize_manifest
from tests import test_remote_includes as fixtures


class TestManifestLayout:
    def test_complete_line_width(self, subtests):
        for key in ("profiles", "components", "check_keys"):
            for comma in ("", ","):
                for width in (99, 100, 101):
                    with subtests.test(key=key, comma=comma, width=width):
                        prefix = f'  "{key}": '
                        size = width - len(prefix + '["z", ""]' + comma)
                        items = ["z", "a" * size]
                        data: dict[str, object] = {"schema_version": 3} if comma else {}
                        data[key] = items
                        text = serialize_manifest(data)
                        expected = prefix + json.dumps(items) + comma
                        assert len(expected) == width
                        assert (expected in text.splitlines()) == (width <= 100)
                        assert json.loads(text) == data
                        assert serialize_manifest(json.loads(text)) == text

    def test_preserve_nested_sorting_and_escaping(self):
        data = {"profiles": [], "files": {'a"b': {"tool": "λ\n", "source": "a\\b"}}}
        assert (
            serialize_manifest(data)
            == json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
        )


class TestConsumerLayout(fixtures.GitConsumerFixture):
    upstream_format = "sha256"

    def test_consumer_manifest(self):
        config = self.project / ".devbase/config.toml"
        config.parent.mkdir()
        config.write_text(
            '[devbase]\nprofiles = ["core"]\n'
            'components = ["shell.shfmt", "python.uv", "ci.zizmor"]\n'
            'exclude_components = ["core.editorconfig", "core.license"]\nextensions = []\n'
        )
        assert self.include() == self.main
        manifest = self.project / ".devbase/manifest.json"
        before = manifest.read_text()
        assert '  "profiles": ["core"],\n' in before
        assert '  "components": [\n' in before
        assert '  "check_keys": [\n' in before
        assert self.run_tool("task", "dev:sync", "--", "--dry-run") == "No changes"
        assert manifest.read_text() == before
