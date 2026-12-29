"""Runtime publication, migration and offline verification with native Task includes."""

import hashlib
import json
import os
import shutil
import stat
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts import devbase
from tests import test_remote_includes as fixtures


class RuntimeTests(fixtures.GitConsumerFixture):
    def test_literal_tools_run_directly_after_runtime_checks(self):
        self.project = self.project.rename(self.project.with_name("consumer with spaces"))
        config = self.project / devbase.CONFIG_REL
        config.parent.mkdir()
        config.write_text(
            '[devbase]\ncomponents = ["python.ruff", "docs.tombi"]\n'
            'exclude_components = ["core.license"]\n'
        )
        self.include()
        task = shutil.which("task") or self.fail("missing task")
        tools = self.project.parent / "bin"
        tools.mkdir()
        for name in ("python3", "git"):
            (tools / name).symlink_to(shutil.which(name) or self.fail(name))
        for name in ("task", "ruff", "tombi"):
            tool = tools / name
            tool.write_text(
                "#!/bin/sh\n"
                'echo "$0 $* $PWD $MARKER" >> "$TRACE"\n'
                'echo "tool stdout"\necho "tool stderr" >&2\nexit "$STATUS"\n'
            )
            tool.chmod(0o755)
        trace = self.project.parent / "calls"

        def invoke(name, status=0, error=False):
            trace.write_text("")
            result = subprocess.run(
                [task, "--offline", f"dev:check-{name}"],
                cwd=self.project,
                env=dict(
                    self.env,
                    PATH=str(tools),
                    MARKER="sentinel",
                    STATUS=str(status),
                    TRACE=str(trace),
                ),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(bool(result.returncode), error, result.stderr)
            return result

        for name, args in (
            ("python-ruff-check", "ruff check ."),
            ("docs-tombi-format", "tombi format --check --offline ."),
        ):
            result = invoke(name)
            self.assertIn("tool stdout", result.stdout)
            self.assertIn("tool stderr", result.stderr)
            self.assertEqual(trace.read_text(), f"{tools}/{args} {self.project} sentinel\n")
        self.assertIn("tool stderr", invoke("python-ruff-check", 17, True).stderr)
        self.assertIn("unselected", invoke("python-ty", error=True).stderr)
        self.assertEqual(trace.read_text(), "")
        (tools / "ruff").unlink()
        self.assertIn("ruff", invoke("python-ruff-check", error=True).stderr)
        self.assertEqual(trace.read_text(), "")
        (self.runtime() / "stacks/docs/checks.toml").write_text("broken")
        self.assertIn("dev:setup", invoke("docs-tombi-format", error=True).stderr)
        self.assertEqual(trace.read_text(), "")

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
        self.run_tool("task", "--offline", "dev:check", fail=True, error="task dev:setup")
        self.assertFalse(marker.exists())
        with (self.base / "packs/licenses/LICENSE.tmpl").open("a") as out:
            out.write("Upstream changed\n")
        self.run_tool("git", "commit", "-qam", "test: advance main again", cwd=self.base)
        self.run_tool("task", "dev:setup")
        self.run_tool("task", "--offline", "dev:check")
        adapter = root / "packs/licenses/license_policy.py"
        adapter_bytes = adapter.read_bytes()
        adapter_target = self.base / "packs/licenses/license_policy.py"
        adapter_target_bytes = adapter_target.read_bytes()
        adapter.unlink()
        adapter.symlink_to(adapter_target)
        manifest = self.project / devbase.MANIFEST_REL
        manifest_before_refusal = manifest.read_bytes()
        self.run_tool(
            "task", "--offline", "dev:check-core-license-policy", fail=True, error="task dev:setup"
        )
        self.run_tool(
            "task",
            "dev:setup",
            fail=True,
            error="refusing to replace DevBase runtime with unknown or unsafe content",
        )
        self.assertTrue(adapter.is_symlink())
        self.assertEqual(adapter.resolve(), adapter_target.resolve())
        self.assertEqual(adapter_target.read_bytes(), adapter_target_bytes)
        self.assertEqual(manifest.read_bytes(), manifest_before_refusal)
        self.assertFalse(marker.exists())

        # The fixture acts as the cache owner: remove the known-path symlink explicitly, then retry.
        adapter.unlink()
        self.run_tool("task", "dev:setup")
        self.assertFalse(adapter.is_symlink())
        self.assertTrue(stat.S_ISREG(adapter.lstat().st_mode))
        self.assertEqual(adapter.read_bytes(), adapter_bytes)
        self.assertEqual(manifest.read_bytes(), manifest_before_refusal)
        self.assertFalse(marker.exists())
        extra = root / "unexpected.py"
        extra.symlink_to(engine)
        extra_target_bytes = engine.read_bytes()
        self.run_tool("task", "--offline", "dev:gates", fail=True, error="task dev:setup")
        self.run_tool(
            "task",
            "dev:setup",
            fail=True,
            error="refusing to replace DevBase runtime with unknown or unsafe content",
        )
        self.assertTrue(extra.is_symlink())
        self.assertEqual(extra.resolve(), engine.resolve())
        self.assertEqual(engine.read_bytes(), extra_target_bytes)
        self.assertEqual(manifest.read_bytes(), manifest_before_refusal)
        self.assertFalse(marker.exists())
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
        lock = root.parent / f".{root.name}.lock"
        lock_info = lock.lstat()
        self.assertTrue(stat.S_ISREG(lock_info.st_mode))
        self.assertEqual(lock_info.st_nlink, 1)
        if hasattr(os, "getuid"):
            self.assertEqual(lock_info.st_uid, os.getuid())
        self.assertFalse(lock_info.st_mode & 0o077)
        self.assertEqual({path.name for path in root.parent.iterdir()}, {root.name, lock.name})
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
        for name in (".devbase/devbase.py", ".devbase/packs/licenses/license-policy.toml"):
            with self.subTest(path=name):
                edited = self.project / name
                edited.write_bytes(b"edited")
                self.run_tool(
                    "task", "dev:sync", "--", "--resolve", "overwrite", fail=True, error="CONFLICT"
                )
                self.assertEqual(path.read_bytes(), old)
                self.assertEqual(edited.read_bytes(), b"edited")
                edited.write_bytes(b"old")
        self.run_tool("task", "dev:sync")
        self.assertFalse(any((self.project / name).exists() for name in devbase.RETIRED))
        self.assertEqual(unrelated.read_bytes(), b"mine")

    def test_default_gates_pass_tombi_on_first_commit(self):
        config = self.project / devbase.CONFIG_REL
        config.parent.mkdir()
        config.write_text(
            '[devbase]\ncomponents = ["docs.tombi"]\n'
            'exclude_components = ["core.prek", "core.license"]\n'
        )
        self.include()
        self.run_tool("tombi", "format", "--check", "--offline", devbase.GATES_REL)
        self.run_tool("git", "add", ".")
        self.run_tool("git", "commit", "-qm", "test: adopt DevBase")
