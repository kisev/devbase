import json
import unittest

from scripts.devbase import serialize_manifest
from tests import test_remote_includes as fixtures


class ManifestLayout(unittest.TestCase):
    def test_complete_line_width(self):
        for key in ("profiles", "components", "check_keys"):
            for comma in ("", ","):
                for width in (99, 100, 101):
                    with self.subTest(key=key, comma=comma, width=width):
                        prefix = f'  "{key}": '
                        size = width - len(prefix + '["z", ""]' + comma)
                        items = ["z", "a" * size]
                        data: dict[str, object] = {"schema_version": 3} if comma else {}
                        data[key] = items
                        text = serialize_manifest(data)
                        expected = prefix + json.dumps(items) + comma
                        self.assertEqual(len(expected), width)
                        self.assertEqual(expected in text.splitlines(), width <= 100)
                        self.assertEqual(json.loads(text), data)
                        self.assertEqual(serialize_manifest(json.loads(text)), text)

    def test_preserve_nested_sorting_and_escaping(self):
        data = {"profiles": [], "files": {'a"b': {"tool": "λ\n", "source": "a\\b"}}}
        self.assertEqual(
            serialize_manifest(data),
            json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
        )


class ConsumerLayout(fixtures.GitConsumerFixture):
    upstream_format = "sha256"

    def test_consumer_manifest(self):
        config = self.project / ".devbase/config.toml"
        config.parent.mkdir()
        config.write_text(
            '[devbase]\nprofiles = ["core"]\n'
            'components = ["shell.shfmt", "python.uv", "ci.zizmor"]\n'
            'exclude_components = ["core.editorconfig", "core.license"]\nextensions = []\n'
        )
        self.assertEqual(self.include(), self.main)
        manifest = self.project / ".devbase/manifest.json"
        before = manifest.read_text()
        self.assertIn('  "profiles": ["core"],\n', before)
        self.assertIn('  "components": [\n', before)
        self.assertIn('  "check_keys": [\n', before)
        self.assertEqual(self.run_tool("task", "dev:sync", "--", "--dry-run"), "No changes")
        self.assertEqual(manifest.read_text(), before)
