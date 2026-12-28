"""Runtime publication, migration and offline verification with native Task includes."""

import hashlib
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts import devbase
from tests import test_remote_includes as fixtures


class RuntimeTests(fixtures.GitConsumerFixture):
    def runtime(self):
        manifest = json.loads((self.project / devbase.MANIFEST_REL).read_bytes())
        cache = Path(self.env["XDG_CACHE_HOME"]) / "devbase"
        return cache / manifest["base_source"]["commit"] / manifest["runtime_sha256"]

    def test_restore_exact_revision_and_reject_corruption_before_execution(self):
        self.include()
        root = self.runtime()
        old = (self.project / devbase.MANIFEST_REL).read_bytes()
        marker = self.project / "executed"
        engine = root / "scripts/devbase.py"
        engine.write_text("open('executed', 'w').close()\n")
        self.run_tool("task", "--offline", "dev:hook", fail=True, error="task dev:setup")
        self.assertFalse(marker.exists())
        with (self.base / "packs/licenses/LICENSE.tmpl").open("a") as out:
            out.write("Upstream changed\n")
        self.run_tool("git", "commit", "-qam", "test: advance main again", cwd=self.base)
        self.run_tool("task", "dev:setup")
        self.run_tool("task", "--offline", "dev:check")
        policy = root / "packs/licenses/license-policy.toml"
        policy.unlink()
        policy.symlink_to(self.base / "packs/licenses/license-policy.toml")
        self.run_tool(
            "task", "--offline", "dev:check-core-license-policy", fail=True, error="task dev:setup"
        )
        self.run_tool("task", "dev:setup")
        self.assertFalse(policy.is_symlink())
        extra = root / "unexpected.py"
        extra.symlink_to(engine)
        self.run_tool("task", "--offline", "dev:gates", fail=True, error="task dev:setup")
        shutil.rmtree(root)
        self.run_tool("task", "--offline", "dev:check", fail=True, error="task dev:setup")
        self.env["GIT_ALLOW_PROTOCOL"] = ""
        self.run_tool("task", "--offline", "dev:setup", fail=True)
        self.assertFalse(root.exists())
        self.assertEqual((self.project / devbase.MANIFEST_REL).read_bytes(), old)
        self.env["GIT_ALLOW_PROTOCOL"] = "file"
        self.run_tool("task", "dev:setup")
        self.assertTrue(engine.is_file())
        self.assertEqual((self.project / devbase.MANIFEST_REL).read_bytes(), old)
        self.run_tool("task", "--offline", "dev:check-core-license-policy")
        self.run_tool("task", "--offline", "dev:check-python-ty", fail=True, error="unselected")

    def test_concurrent_publication(self):
        self.include()
        root = self.runtime()
        shutil.rmtree(root)
        projects = []
        for i in range(4):
            project = self.project.parent / f"project-{i}"
            shutil.copytree(self.project / ".devbase", project / ".devbase")
            projects.append(project)

        def publish(project):
            self.run_tool(
                "python3",
                "-I",
                "-B",
                self.base / "scripts/devbase.py",
                "sync",
                "--remote",
                "--devbase",
                str(self.base),
                "--expected-commit",
                self.main,
                "--expected-include-sha256",
                hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest(),
                cwd=project,
            )

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(publish, projects))
        self.assertEqual(list(root.parent.iterdir()), [root])
        self.run_tool("task", "--offline", "dev:check")

    def test_migration_protects_modified_legacy_files_even_with_force(self):
        self.include()
        path = self.project / devbase.MANIFEST_REL
        manifest = json.loads(path.read_bytes())
        del manifest["runtime_sha256"]
        for name, source in devbase.RETIRED.items():
            file = self.project / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"old")
            manifest["files"][name] = {
                "profile": "core",
                "source": source,
                "tool": {
                    ".devbase/lefthook.yml": "lefthook",
                    ".devbase/taskfile.yml": "taskfile",
                }.get(name, "devbase-script"),
                "sha256": hashlib.sha256(b"old").hexdigest(),
            }
        unrelated = self.project / ".devbase/packs/local"
        unrelated.write_bytes(b"mine")
        path.write_text(json.dumps(manifest))
        old = path.read_bytes()
        engine = self.project / ".devbase/devbase.py"
        engine.write_bytes(b"edited")
        self.run_tool(
            "task", "dev:sync", "--", "--resolve", "overwrite", fail=True, error="CONFLICT"
        )
        self.assertEqual(path.read_bytes(), old)
        self.assertEqual(engine.read_bytes(), b"edited")
        engine.write_bytes(b"old")
        self.run_tool("task", "dev:sync")
        self.assertFalse(any((self.project / name).exists() for name in devbase.RETIRED))
        self.assertEqual(unrelated.read_bytes(), b"mine")

    def test_default_gates_pass_tombi_on_first_commit(self):
        config = self.project / devbase.CONFIG_REL
        config.parent.mkdir()
        config.write_text(
            '[devbase]\ncomponents = ["docs.tombi"]\n'
            'exclude_components = ["core.lefthook", "core.license"]\n'
        )
        self.include()
        self.run_tool("tombi", "format", "--check", "--offline", devbase.GATES_REL)
        self.run_tool("git", "add", ".")
        self.run_tool("git", "commit", "-qm", "test: adopt DevBase")
