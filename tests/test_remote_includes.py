import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "devbase.py"
REMOTE_TASKFILE = ROOT / "remote" / "taskfile.yml"
REMOTE_LEFTHOOK = ROOT / "remote" / "lefthook.yml"


def run_cli(*args: str, cwd: Path | None = None, env: dict[str, str] | None = None):
    merged_env = os.environ.copy()
    merged_env.pop("DEVBASE_HOME", None)
    if "--project" in args:
        project = Path(args[args.index("--project") + 1])
        merged_env["XDG_CACHE_HOME"] = str(project.parent / "cache")
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        env=merged_env,
        check=False,
    )


class RemoteIncludesTests(unittest.TestCase):
    def test_remote_taskfile_exposes_setup_and_component_tasks(self):
        text = REMOTE_TASKFILE.read_text(encoding="utf-8")
        for task in (
            "dev:setup:",
            "dev:sync:",
            "dev:check:",
            "dev:gates:",
            "dev:measure:",
            "dev:hook:",
            "dev:hook-check:",
            "dev:staged:",
            "dev:check-*:",
        ):
            self.assertIn(task, text)
        self.assertIn("{{.TASKFILE | shellQuote}}", text)
        self.assertNotIn("DEVBASE_REF", text)
        self.assertIn("DEVBASE_SOURCE", text)
        self.assertEqual(text.count('git("fetch"'), 1)
        self.assertNotIn(".devbase/taskfile.yml", text)
        self.assertIn("--remote", text)
        self.assertIn("{{.ROOT_DIR}}", text)
        self.assertNotIn('source = "../devbase"', text)

    def test_remote_lefthook_guards_component_jobs(self):
        text = REMOTE_LEFTHOOK.read_text(encoding="utf-8")
        self.assertIn("pre-commit:", text)
        self.assertIn("task --offline dev:staged", text)
        self.assertNotIn(".devbase/devbase.py", text)
        self.assertNotIn("remotes:", text)

    def test_setup_creates_config_and_syncs_without_local_checkout(self):
        with tempfile.TemporaryDirectory(prefix="devbase-remote-setup-") as raw:
            project = Path(raw) / "project"
            project.mkdir()
            proc = run_cli("setup", "--project", str(project), "--devbase", str(ROOT), "--remote")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            config = tomllib.loads((project / ".devbase/config.toml").read_text(encoding="utf-8"))
            self.assertNotIn("source", config["devbase"])
            self.assertEqual(config["devbase"]["profiles"], ["core"])
            manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema_version"], 3)
            self.assertEqual(manifest["base_source"]["url"], "https://github.com/kisev/devbase.git")
            self.assertEqual(
                {p.name for p in (project / ".devbase").iterdir()},
                {"manifest.json", "config.toml", "gates.toml"},
            )
            self.assertFalse((project / "devbase").exists())

            check = run_cli("check", "--project", str(project), "--devbase", str(ROOT), "--remote")
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("OK", check.stdout)

            enabled = run_cli("component-enabled", "--project", str(project), "core.lefthook")
            self.assertEqual(enabled.returncode, 0)
            disabled = run_cli("component-enabled", "--project", str(project), "docs.mdformat")
            self.assertEqual(disabled.returncode, 1)

    def test_remote_check_recomputes_fingerprint(self):
        with tempfile.TemporaryDirectory(prefix="devbase-remote-float-") as raw:
            project = Path(raw) / "project"
            project.mkdir()
            proc = run_cli("setup", "--project", str(project), "--devbase", str(ROOT), "--remote")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            manifest_path = project / ".devbase/manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["base_fingerprint"] = "0" * 64
            for entry in manifest["files"].values():
                entry["source"] = "stale/source"
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

            check = run_cli("check", "--project", str(project), "--devbase", str(ROOT), "--remote")
            self.assertNotEqual(check.returncode, 0)
            self.assertIn("STALE_BASE", check.stdout)

            managed = project / "LICENSE"
            managed.write_text(
                managed.read_text(encoding="utf-8") + "\n# local edit\n", encoding="utf-8"
            )
            drift = run_cli("check", "--project", str(project), "--devbase", str(ROOT), "--remote")
            self.assertNotEqual(drift.returncode, 0)
            self.assertIn("MODIFIED LICENSE", drift.stdout)


class GitConsumerFixture(unittest.TestCase):
    """Use native includes with an isolated Git transport and tool caches."""

    upstream_format = "sha1"

    def run_tool(self, *args, fail=False, cwd=None, error=None):
        if args[0] == "task" and getattr(self, "loopback", False):
            args = ("task", "--insecure", *args[1:])
        result = subprocess.run(
            args, cwd=cwd or self.project, env=self.env, text=True, capture_output=True, timeout=30
        )
        self.assertEqual(result.returncode == 0, not fail, result.stdout + result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout.strip()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.base = root / "upstream"
        self.project = root / "consumer"
        self.project.mkdir()
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(root),
            "XDG_CACHE_HOME": str(root / "cache"),
            "TMPDIR": str(root),
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"url.{self.base.as_uri()}.insteadOf",
            "GIT_CONFIG_VALUE_0": "https://github.com/kisev/devbase.git",
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.org",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@example.org",
        }
        self.run_tool("git", "init", "-qb", "main")
        for directory in ("remote", "scripts", "templates", "stacks", "packs", "core"):
            shutil.copytree(
                ROOT / directory,
                self.base / directory,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        self.run_tool(
            "git", "init", "-qb", "main", f"--object-format={self.upstream_format}", cwd=self.base
        )
        self.run_tool("git", "add", ".", cwd=self.base)
        self.run_tool("git", "commit", "-qm", "test: create fixture", cwd=self.base)
        self.sha = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        self.run_tool("git", "tag", "1.0.0", cwd=self.base)
        with (self.base / "packs/licenses/LICENSE.tmpl").open("a") as out:
            out.write("\nNew upstream revision\n")
        self.run_tool("git", "commit", "-qam", "test: advance main", cwd=self.base)
        self.main = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)

    def include(self, ref="main", extra="", raw=None):
        snippets = (ROOT / "README.md").read_text().split("```yaml\n")
        taskfile, hooks = [snippet.split("```")[0] for snippet in snippets[1:3]]
        if raw:
            taskfile = taskfile.replace(
                "https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main", raw
            )
            ref = self.sha
        (self.project / "taskfile.yml").write_text(
            taskfile.replace("ref=main", f"ref={ref}") + extra
        )
        (self.project / "lefthook.yml").write_text(hooks.replace("ref: main", f"ref: {ref}"))
        self.run_tool("task", "-y", "dev:setup")
        self.assertTrue((self.project / ".git/hooks/pre-commit").is_file())
        self.assertFalse(list(self.project.parent.glob("devbase.*")))
        self.run_tool("task", "dev:gates")
        self.assertEqual(self.run_tool("git", "rev-parse", "--show-object-format"), "sha1")
        return json.loads((self.project / ".devbase/manifest.json").read_text())["base_source"][
            "commit"
        ]


class GitConsumerTests(GitConsumerFixture):
    def test_readme(self):
        self.assertEqual(self.include(), self.main)
        for tier in ("fast", "pre-push", "full"):
            self.run_tool("task", tier)
        (self.project / "sample.py").write_text("x=1  \n")
        self.run_tool("git", "add", "sample.py")
        self.run_tool("lefthook", "run", "pre-commit", fail=True)
        (self.project / "sample.py").write_text("x=1\n")
        self.run_tool("git", "add", "sample.py")
        self.run_tool("lefthook", "run", "pre-commit")
        self.env.update(
            CI="true",
            DEVBASE_SOURCE=str(self.base),
            DEVBASE_TASKFILE=str(self.base / "remote/taskfile.yml"),
        )
        self.assertEqual(self.run_tool("task", "dev:sync"), "No changes")
        self.run_tool("task", "dev:check")
        del self.env["CI"], self.env["DEVBASE_SOURCE"], self.env["DEVBASE_TASKFILE"]
        with (self.base / "packs/licenses/LICENSE.tmpl").open("a") as out:
            out.write("\nNext license revision\n")
        self.run_tool("git", "commit", "-qam", "test: update license", cwd=self.base)
        self.run_tool("task", "dev:check")
        self.assertNotIn("Next license revision", (self.project / "LICENSE").read_text())
        config = self.project / ".devbase/config.toml"
        config.write_text(config.read_text().replace("Project Owner", "New Owner"))
        self.assertIn(
            "OUTDATED .devbase/config.toml", self.run_tool("task", "dev:check", fail=True)
        )
        self.run_tool("task", "full", fail=True)
        self.run_tool("task", "dev:sync")
        self.assertIn("New Owner", (self.project / "LICENSE").read_text())
        self.assertIn("Next license revision", (self.project / "LICENSE").read_text())

    def test_existing(self):
        config = self.project / ".devbase/config.toml"
        config.parent.mkdir()
        config.write_text(
            '[devbase]\ncomponents = ["python.ruff"]\n[license]\ncopyright_holder = "Example"\ncopyright_year = "2026"\n'
        )
        extra = "tasks:\n  fast:\n    cmds: [echo mine]\n  test:\n    cmds: [echo tested]\n"
        self.assertEqual(self.include("1.0.0", extra), self.sha)
        gates = self.project / ".devbase/gates.toml"
        gates.write_text(gates.read_text().replace("full = [", 'full = ["test", '))
        before = gates.read_bytes()
        self.run_tool("task", "dev:setup")
        self.assertEqual(gates.read_bytes(), before)
        self.assertEqual(self.run_tool("task", "fast"), "mine")
        self.assertIn("tested", self.run_tool("task", "full"))
        (self.project / "sample.py").write_text("x=1\n")
        self.run_tool("git", "add", "sample.py")
        self.run_tool("lefthook", "run", "pre-commit", fail=True)
        self.run_tool("task", "dev:fast", fail=True)
        self.run_tool("task", "dev:sync", "--", "--devbase", self.base, fail=True)
        self.env.update(CI="true", DEVBASE_SOURCE=str(self.base))
        for task in ("dev:sync", "dev:check"):
            self.run_tool("task", task, fail=True)
        self.assertEqual(
            json.loads((self.project / ".devbase/manifest.json").read_text())["base_source"][
                "commit"
            ],
            self.sha,
        )

    def test_main_checksum_requires_review_when_include_changes(self):
        self.include()
        root = self.project / "taskfile.yml"
        original = root.read_text()
        source = self.base / "remote/taskfile.yml"

        def pin():
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            root.write_text(
                original.replace("flatten: true", f"flatten: true\n    checksum: {digest}")
            )

        pin()
        self.run_tool("task", "dev:check")
        source.write_text(source.read_text() + "\n# Updated include\n")
        self.run_tool("git", "commit", "-qam", "test: change include", cwd=self.base)
        self.run_tool("task", "dev:check", fail=True, error="checksum")
        pin()
        self.run_tool("task", "dev:check")

    def bind_consumer(self):
        git = self.project / ".git"
        self.env.update(
            GIT_DIR=str(git),
            GIT_COMMON_DIR=str(git),
            GIT_INDEX_FILE=str(git / "index"),
            GIT_WORK_TREE=str(self.project),
            GIT_OBJECT_DIRECTORY=str(git / "objects"),
        )

    def test_project_hook_isolates_native_include(self):
        self.include()
        functions = []
        for locale in ("en", "ru"):
            guide = ROOT / f"docs/{locale}/how-to/adopt-components.md"
            blocks = guide.read_text().split("```sh\n")[1:]
            (function,) = (
                block.split("```")[0] for block in blocks if block.startswith("project_task()")
            )
            functions.append(function)
        self.assertEqual(functions[0], functions[1])
        hook = self.project / ".git/hooks/pre-push"
        hook.write_text(
            "#!/bin/sh\nset -eu\n"
            + functions[0]
            + 'project_task dev:gates\ntest "$GIT_INDEX_FILE" = "$PWD/.git/index"\n'
        )
        hook.chmod(0o755)
        self.bind_consumer()
        self.run_tool("git", "hook", "run", "pre-push")

    def test_sha(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_HEAD(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()

            def do_GET(self):
                self.do_HEAD()
                self.wfile.write(REMOTE_TASKFILE.read_bytes())

        with http.server.HTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                self.loopback = True
                raw = f"http://127.0.0.1:{server.server_port}/kisev/devbase/{self.sha}/remote/taskfile.yml"
                self.assertEqual(self.include(raw=raw), self.sha)
                self.run_tool("task", "dev:check")
                # HTTP loads the include without running Git before the task body.
                self.run_tool("git", "add", "taskfile.yml")
                index = self.project / ".git/index"
                head = self.project / ".git/HEAD"
                before = (head.read_bytes(), index.read_bytes())
                self.bind_consumer()
                (self.project / ".devbase/manifest.json").unlink()
                self.run_tool("task", "dev:setup")
                manifest = json.loads((self.project / ".devbase/manifest.json").read_text())
                self.assertEqual(manifest["base_source"]["commit"], self.sha)
                self.assertEqual((head.read_bytes(), index.read_bytes()), before)
            finally:
                server.shutdown()
                thread.join()


class Sha256GitConsumerTests(GitConsumerTests):
    upstream_format = "sha256"


if __name__ == "__main__":
    unittest.main()
