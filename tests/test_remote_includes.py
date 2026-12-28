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
    for key in ("CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
        merged_env.pop(key, None)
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
            commit = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
            ).strip()
            digest = hashlib.sha256((ROOT / "remote" / "taskfile.yml").read_bytes()).hexdigest()
            proc = run_cli(
                "setup",
                "--project",
                str(project),
                "--devbase",
                str(ROOT),
                "--remote",
                "--expected-commit",
                commit,
                "--expected-include-sha256",
                digest,
            )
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
            commit = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
            ).strip()
            digest = hashlib.sha256((ROOT / "remote" / "taskfile.yml").read_bytes()).hexdigest()
            proc = run_cli(
                "setup",
                "--project",
                str(project),
                "--devbase",
                str(ROOT),
                "--remote",
                "--expected-commit",
                commit,
                "--expected-include-sha256",
                digest,
            )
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

    def run_tool(self, *args, fail=False, cwd=None, error=None, env=None):
        if args[0] == "task" and getattr(self, "loopback", False):
            args = ("task", "--insecure", *args[1:])
        run_env = self.env if env is None else {**self.env, **env}
        result = subprocess.run(
            args, cwd=cwd or self.project, env=run_env, text=True, capture_output=True, timeout=30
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
        digest = hashlib.sha256((self.base / "remote" / "taskfile.yml").read_bytes()).hexdigest()
        if "<sha256-of-reviewed-remote-taskfile>" in taskfile:
            taskfile = taskfile.replace("<sha256-of-reviewed-remote-taskfile>", digest)
        else:
            taskfile = taskfile.replace(
                "version: '3'\n",
                "version: '3'\n\nvars:\n"
                f'  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "{digest}"\n',
                1,
            )
            taskfile = taskfile.replace(
                "flatten: true",
                "flatten: true\n    checksum: *devbase_include_sha256",
                1,
            )
        (self.project / "taskfile.yml").write_text(
            taskfile.replace("ref=main", f"ref={ref}") + extra
        )
        (self.project / "lefthook.yml").write_text(hooks.replace("ref: main", f"ref: {ref}"))
        if raw or ref == self.main:
            target = self.sha if raw else self.main
        else:
            target = self.run_tool("git", "rev-parse", f"{ref}^{{commit}}", cwd=self.base)
        self.run_tool("task", "-y", "dev:setup", "--", "--target-commit", target)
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
        updated = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        self.run_tool("task", "dev:check")
        self.assertNotIn("Next license revision", (self.project / "LICENSE").read_text())
        config = self.project / ".devbase/config.toml"
        config.write_text(config.read_text().replace("Project Owner", "New Owner"))
        self.assertIn(
            "OUTDATED .devbase/config.toml", self.run_tool("task", "dev:check", fail=True)
        )
        self.run_tool("task", "full", fail=True)
        self.run_tool("task", "dev:sync", "--", "--target-commit", updated)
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

    def test_ci_rejects_missing_incomplete_mismatched_pair_before_engine_or_writes(self):
        extra = "\ntasks:\n  project:\n    cmds:\n      - printf 'project-ran\\n'\n"
        self.include(extra=extra)
        manifest = self.project / ".devbase/manifest.json"

        def snapshot():
            return {
                p.relative_to(self.project).as_posix(): p.read_bytes()
                for p in self.project.rglob("*")
                if p.is_file() and ".git" not in p.parts and ".task" not in p.parts
            }

        before = snapshot()
        self.assertEqual(
            self.run_tool("task", "--offline", "project", env={"CI": "true"}),
            "project-ran",
        )
        self.assertEqual(snapshot(), before)
        outside = self.base.parent / "outside-taskfile.yml"
        shutil.copyfile(self.base / "remote" / "taskfile.yml", outside)
        missing = "CI requires a verified DEVBASE_SOURCE and DEVBASE_TASKFILE pair"
        mismatch = "DEVBASE_TASKFILE must match DEVBASE_SOURCE/remote/taskfile.yml"
        cases = (
            ("missing", {"CI": "true"}, missing),
            (
                "source-only",
                {"CI": "true", "DEVBASE_SOURCE": str(self.base)},
                missing,
            ),
            (
                "taskfile-only",
                {
                    "CI": "true",
                    "DEVBASE_TASKFILE": str(self.base / "remote/taskfile.yml"),
                },
                missing,
            ),
            (
                "mismatch",
                {
                    "CI": "true",
                    "DEVBASE_SOURCE": str(self.base),
                    "DEVBASE_TASKFILE": str(outside),
                },
                mismatch,
            ),
        )
        for label, env, error in cases:
            with self.subTest(label=label):
                for task in ("dev:setup", "dev:sync", "dev:check", "dev:gates", "dev:measure"):
                    self.run_tool("task", "--offline", task, fail=True, env=env, error=error)
                    self.assertEqual(snapshot(), before)

        original_manifest = manifest.read_bytes()
        old_commit = json.loads(original_manifest)["base_source"]["commit"]
        self.run_tool(
            "git", "commit", "--allow-empty", "-qm", "test: advance upstream", cwd=self.base
        )
        new_commit = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        self.assertNotEqual(old_commit, new_commit)
        self.run_tool(
            "task",
            "--offline",
            "dev:sync",
            fail=True,
            env={"CI": "true"},
            error=missing,
        )
        self.assertEqual(manifest.read_bytes(), original_manifest)
        self.assertEqual(snapshot(), before)

    def test_ci_verified_self_hosted_pair_preserves_pinned_behavior(self):
        self.include()
        pair = {
            "CI": "true",
            "DEVBASE_SOURCE": str(self.base),
            "DEVBASE_TASKFILE": str(self.base / "remote" / "taskfile.yml"),
        }

        def snapshot():
            return {
                p.relative_to(self.project).as_posix(): p.read_bytes()
                for p in self.project.rglob("*")
                if p.is_file() and ".git" not in p.parts and ".task" not in p.parts
            }

        before = snapshot()
        self.assertEqual(
            self.run_tool("task", "--offline", "dev:sync", env=pair),
            "No changes",
        )
        self.assertEqual(snapshot(), before)
        self.assertIn("OK", self.run_tool("task", "--offline", "dev:check", env=pair))
        self.run_tool(
            "task",
            "--offline",
            "dev:setup",
            fail=True,
            env=pair,
            error="CI requires the pinned DEVBASE_TASKFILE and DEVBASE_SOURCE",
        )
        self.assertEqual(snapshot(), before)

        managed = self.project / ".editorconfig"
        managed.write_text("root = true\n# local drift\n", encoding="utf-8")
        before_drift = snapshot()
        self.run_tool(
            "task",
            "--offline",
            "dev:sync",
            fail=True,
            env=pair,
            error="pinned CI sync requires a clean no-op state",
        )
        self.assertEqual(snapshot(), before_drift)

    def test_main_checksum_requires_review_when_include_changes(self):
        self.include()
        root = self.project / "taskfile.yml"
        original = root.read_text()
        source = self.base / "remote/taskfile.yml"

        def pin():
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            old = original.split('&devbase_include_sha256 "', 1)[1].split('"', 1)[0]
            root.write_text(original.replace(old, digest))

        pin()
        self.run_tool("task", "dev:check")
        source.write_text(source.read_text() + "\n# Updated include\n")
        self.run_tool("git", "commit", "-qam", "test: change include", cwd=self.base)
        self.run_tool("task", "dev:check", fail=True, error="checksum")
        pin()
        self.run_tool("task", "dev:check")

    def test_target_and_include_mismatch_never_executes_candidate_or_writes(self):
        self.include()
        manifest = self.project / ".devbase/manifest.json"
        before_manifest = manifest.read_bytes()
        before_files = {
            p.relative_to(self.project).as_posix(): p.read_bytes()
            for p in self.project.rglob("*")
            if p.is_file() and ".git" not in p.parts and ".task" not in p.parts
        }
        marker = self.project.parent / "candidate-executed"
        source = self.base / "scripts/devbase.py"
        marker_code = f"\nopen({str(marker)!r}, 'w').close()\n"
        source.write_text(
            source.read_text(encoding="utf-8").replace(
                "from __future__ import annotations\n",
                "from __future__ import annotations\n" + marker_code,
                1,
            )
        )
        control = subprocess.run(
            [sys.executable, "-I", "-B", str(source), "--help"],
            cwd=self.project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(control.returncode, 0, control.stderr)
        self.assertTrue(marker.exists())
        marker.unlink()
        (self.base / "remote/taskfile.yml").write_text(
            (self.base / "remote/taskfile.yml").read_text(encoding="utf-8")
            + "\n# Synthetic moving include\n"
        )
        self.run_tool("git", "commit", "-qam", "test: moving include and marker", cwd=self.base)
        changed = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        self.run_tool(
            "task",
            "--offline",
            "dev:sync",
            "--",
            "--target-commit",
            changed,
            fail=True,
            error="digest mismatch",
        )
        self.assertFalse(marker.exists())
        self.assertEqual(manifest.read_bytes(), before_manifest)
        after_files = {
            p.relative_to(self.project).as_posix(): p.read_bytes()
            for p in self.project.rglob("*")
            if p.is_file() and ".git" not in p.parts and ".task" not in p.parts
        }
        self.assertEqual(after_files, before_files)

    def test_declared_digest_without_native_checksum_is_refused(self):
        upstream = (self.base / "remote/taskfile.yml").read_bytes()
        digest = hashlib.sha256(upstream).hexdigest()
        project = self.project.parent / "no-checksum"
        project.mkdir()
        (project / "taskfile.yml").write_text(
            "version: '3'\n\nvars:\n"
            f'  DEVBASE_TASKFILE_SHA256: "{digest}"\n'
            "includes:\n  devbase:\n"
            "    taskfile: 'https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main'\n"
            "    flatten: true\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            ["task", "-y", "dev:setup"],
            cwd=project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Cannot verify root Taskfile", result.stderr + result.stdout)
        self.assertFalse((project / ".devbase").exists())

    def test_tag_move_applies_exact_planned_or_explicit_target(self):
        tag = "0.2"
        planned = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        self.run_tool("git", "tag", tag, planned, cwd=self.base)
        self.assertEqual(self.include(tag), planned)
        self.run_tool(
            "task", "--offline", "dev:sync", "--", "--dry-run", "--target-commit", planned
        )
        self.run_tool("git", "commit", "--allow-empty", "-qm", "test: move tag", cwd=self.base)
        moved = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        self.run_tool("git", "tag", "-f", tag, moved, cwd=self.base)
        manifest = self.project / ".devbase/manifest.json"
        before_files = {
            p.relative_to(self.project).as_posix(): p.read_bytes()
            for p in self.project.rglob("*")
            if p.is_file() and ".git" not in p.parts and ".task" not in p.parts and p != manifest
        }
        self.assertEqual(
            self.run_tool("task", "dev:sync", "--", "--target-commit", planned), "No changes"
        )
        self.assertEqual(
            json.loads(manifest.read_text(encoding="utf-8"))["base_source"]["commit"], planned
        )
        self.run_tool("task", "dev:sync", "--", "--target-commit", moved)
        self.assertEqual(
            json.loads(manifest.read_text(encoding="utf-8"))["base_source"]["commit"], moved
        )
        self.assertEqual(
            {
                p.relative_to(self.project).as_posix(): p.read_bytes()
                for p in self.project.rglob("*")
                if p.is_file()
                and ".git" not in p.parts
                and ".task" not in p.parts
                and p != manifest
            },
            before_files,
        )
        self.assertEqual(
            self.run_tool("task", "dev:sync", "--", "--target-commit", moved), "No changes"
        )

    def test_old_loader_without_target_refuses_before_writes(self):
        self.include()
        manifest = self.project / ".devbase/manifest.json"
        before = manifest.read_bytes()
        base_commit = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        proc = run_cli(
            "sync", "--project", str(self.project), "--devbase", str(self.base), "--remote"
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("verified target", proc.stderr + proc.stdout)
        self.assertEqual(manifest.read_bytes(), before)
        self.assertFalse((self.project / "candidate-executed").exists())
        self.assertTrue(base_commit and digest)

    def test_raw_sha_requires_checksum_and_matching_lefthook(self):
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
                digest = hashlib.sha256(REMOTE_TASKFILE.read_bytes()).hexdigest()
                project = self.project.parent / "raw-missing-checksum"
                project.mkdir()
                (project / "taskfile.yml").write_text(
                    "version: '3'\nincludes:\n  devbase:\n"
                    f"    taskfile: '{raw}'\n    flatten: true\n",
                    encoding="utf-8",
                )
                result = subprocess.run(
                    ["task", "--insecure", "-y", "dev:setup"],
                    cwd=project,
                    env=self.env,
                    text=True,
                    capture_output=True,
                    timeout=30,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("verified include checksum", result.stderr + result.stdout)
                self.assertFalse((project / ".devbase").exists())

                project2 = self.project.parent / "raw-wrong-lefthook"
                project2.mkdir()
                (project2 / "taskfile.yml").write_text(
                    "version: '3'\nvars:\n"
                    f'  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "{digest}"\n'
                    "includes:\n  devbase:\n"
                    f"    taskfile: '{raw}'\n    flatten: true\n"
                    "    checksum: *devbase_include_sha256\n",
                    encoding="utf-8",
                )
                (project2 / "lefthook.yml").write_text(
                    "no_auto_install: true\nremotes:\n"
                    "  - git_url: https://github.com/kisev/devbase.git\n"
                    "    ref: main\n    configs: [remote/lefthook.yml]\n",
                    encoding="utf-8",
                )
                result = subprocess.run(
                    ["task", "--insecure", "-y", "dev:setup"],
                    cwd=project2,
                    env=self.env,
                    text=True,
                    capture_output=True,
                    timeout=30,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("same ref in Lefthook", result.stderr + result.stdout)
                self.assertFalse((project2 / ".devbase").exists())

                project3 = self.project.parent / "raw-two-remotes"
                project3.mkdir()
                (project3 / "taskfile.yml").write_text(
                    (project2 / "taskfile.yml").read_text(), encoding="utf-8"
                )
                (project3 / "lefthook.yml").write_text(
                    "no_auto_install: true\nremotes:\n"
                    "  - git_url: https://github.com/kisev/devbase.git\n"
                    "    ref: main\n    configs: [remote/lefthook.yml]\n"
                    "  - git_url: https://example.invalid/other.git\n"
                    f"    ref: {self.sha}\n    configs: [other.yml]\n",
                    encoding="utf-8",
                )
                result = subprocess.run(
                    ["task", "--insecure", "-y", "dev:setup"],
                    cwd=project3,
                    env=self.env,
                    text=True,
                    capture_output=True,
                    timeout=30,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("same ref in Lefthook", result.stderr + result.stdout)
                self.assertFalse((project3 / ".devbase").exists())

                project4 = self.project.parent / "raw-wrong-configs"
                project4.mkdir()
                (project4 / "taskfile.yml").write_text(
                    (project2 / "taskfile.yml").read_text(), encoding="utf-8"
                )
                (project4 / "lefthook.yml").write_text(
                    "no_auto_install: true\nremotes:\n"
                    "  - git_url: https://github.com/kisev/devbase.git\n"
                    f"    ref: {self.sha}\n    configs: [other.yml]\n",
                    encoding="utf-8",
                )
                result = subprocess.run(
                    ["task", "--insecure", "-y", "dev:setup"],
                    cwd=project4,
                    env=self.env,
                    text=True,
                    capture_output=True,
                    timeout=30,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("remote/lefthook.yml", result.stderr + result.stdout)
                self.assertFalse((project4 / ".devbase").exists())
            finally:
                server.shutdown()
                thread.join()

    def test_fresh_adoption_requires_exact_target_and_does_not_reresolve(self):
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        source = self.base / "scripts/devbase.py"
        marker = self.project.parent / "fresh-marker"
        original = source.read_text(encoding="utf-8")
        injected = original.replace(
            "from __future__ import annotations\n",
            f"from __future__ import annotations\nopen({str(marker)!r}, 'w').write('A')\n",
            1,
        )
        source.write_text(injected, encoding="utf-8")
        (self.base / "remote/taskfile.yml").write_text(
            (self.base / "remote/taskfile.yml").read_text(encoding="utf-8")
            + "\n# same include bytes\n"
        )
        self.run_tool("git", "commit", "-qam", "test: fresh A", cwd=self.base)
        commit_a = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        snippets = (ROOT / "README.md").read_text().split("```yaml\n")
        taskfile, hooks = [snippet.split("```")[0] for snippet in snippets[1:3]]
        (self.project / "taskfile.yml").write_text(
            taskfile.replace("<sha256-of-reviewed-remote-taskfile>", digest), encoding="utf-8"
        )
        (self.project / "lefthook.yml").write_text(hooks, encoding="utf-8")
        (self.project / ".devbase").mkdir()
        (self.project / ".devbase/config.toml").write_text(
            '[devbase]\nprofiles = ["core"]\ncomponents = []\nexclude_components = []\n'
            'extensions = []\n[license]\ncopyright_holder = "Fixture"\n'
            'copyright_year = "2026"\n[overrides]\nexclude = []\nexcluded_tools = []\n'
            "[overrides.paths]\n",
            encoding="utf-8",
        )
        before = {
            p.relative_to(self.project).as_posix(): p.read_bytes()
            for p in self.project.rglob("*")
            if p.is_file() and ".git" not in p.parts and ".task" not in p.parts
        }
        for args in (
            ("task", "-y", "dev:sync", "--", "--dry-run"),
            ("task", "-y", "dev:setup"),
        ):
            result = subprocess.run(
                args, cwd=self.project, env=self.env, text=True, capture_output=True, timeout=30
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Fresh adoption requires", result.stderr + result.stdout)
            self.assertFalse(marker.exists())
            self.assertFalse((self.project / ".devbase/manifest.json").exists())
        result = subprocess.run(
            ["task", "-y", "dev:sync", "--", "--dry-run", "--target-commit", commit_a],
            cwd=self.project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(marker.read_text(), "A")
        self.assertFalse((self.project / ".devbase/manifest.json").exists())
        source.write_text(injected.replace("write('A')", "write('B')"), encoding="utf-8")
        self.run_tool("git", "commit", "-qam", "test: fresh B same include", cwd=self.base)
        commit_b = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        marker.unlink()
        for args in (
            ("task", "-y", "dev:sync", "--", "--dry-run"),
            ("task", "-y", "dev:setup"),
        ):
            result = subprocess.run(
                args, cwd=self.project, env=self.env, text=True, capture_output=True, timeout=30
            )
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(marker.exists())
            self.assertFalse((self.project / ".devbase/manifest.json").exists())
        result = subprocess.run(
            ["task", "-y", "dev:setup", "--", "--target-commit", commit_b],
            cwd=self.project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(marker.read_text(), "B")
        manifest = json.loads((self.project / ".devbase/manifest.json").read_text())
        self.assertEqual(manifest["base_source"]["commit"], commit_b)
        after = {
            p.relative_to(self.project).as_posix(): p.read_bytes()
            for p in self.project.rglob("*")
            if p.is_file()
            and ".git" not in p.parts
            and ".task" not in p.parts
            and p.relative_to(self.project).as_posix() != "taskfile.yml"
            and p.relative_to(self.project).as_posix() != "lefthook.yml"
            and p.relative_to(self.project).as_posix() != ".devbase/manifest.json"
        }
        for path, content in before.items():
            if path in ("taskfile.yml", "lefthook.yml"):
                continue
            if path in after:
                self.assertEqual(after[path], content, path)

    def test_root_taskfile_checksum_uses_actual_root_and_nesting(self):
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        target = self.main
        project = self.project.parent / "alt-root"
        project.mkdir()
        canonical = (
            "version: '3'\n\nvars:\n"
            f'  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "{digest}"\n'
            "includes:\n  devbase:\n"
            "    taskfile: 'https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main'\n"
            "    flatten: true\n    checksum: *devbase_include_sha256\n"
        )
        (project / "taskfile.yml").write_text(canonical, encoding="utf-8")
        (project / "lefthook.yml").write_text(
            "no_auto_install: true\nremotes:\n  - git_url: https://github.com/kisev/devbase.git\n"
            "    ref: main\n    configs: [remote/lefthook.yml]\n",
            encoding="utf-8",
        )
        alt = canonical.replace("    checksum: *devbase_include_sha256\n", "")
        (project / "alt.yml").write_text(alt, encoding="utf-8")
        result = subprocess.run(
            ["task", "-t", "alt.yml", "-y", "dev:setup", "--", "--target-commit", target],
            cwd=project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Cannot verify root Taskfile", result.stderr + result.stdout)
        self.assertFalse((project / ".devbase").exists())
        nested = canonical
        (project / "taskfile.yml").write_text(
            canonical.replace("    checksum: *devbase_include_sha256\n", "").replace(
                "    flatten: true\n",
                "    flatten: true\n      checksum: *devbase_include_sha256\n",
            ),
            encoding="utf-8",
        )
        result = subprocess.run(
            ["task", "-y", "dev:setup", "--", "--target-commit", target],
            cwd=project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((project / ".devbase").exists())
        self.assertNotEqual(nested, "")

        env_project = self.project.parent / "env-override"
        env_project.mkdir()
        subprocess.run(["git", "init", "-qb", "main"], cwd=env_project, env=self.env, check=True)
        (env_project / "taskfile.yml").write_text(canonical, encoding="utf-8")
        snippets = (ROOT / "README.md").read_text().split("```yaml\n")
        hooks = snippets[2].split("```")[0]
        (env_project / "lefthook.yml").write_text(hooks, encoding="utf-8")
        env = dict(self.env, DEVBASE_TASKFILE_SHA256="0" * 64)
        result = subprocess.run(
            ["task", "-y", "dev:setup", "--", "--target-commit", target],
            cwd=env_project,
            env=env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        manifest = json.loads((env_project / ".devbase/manifest.json").read_text())
        self.assertEqual(manifest["base_source"]["commit"], target)

    def test_root_checksum_binding_follows_executed_include_and_allows_neighbor(self):
        remote_bytes = (self.base / "remote" / "taskfile.yml").read_bytes()
        remote_digest = hashlib.sha256(remote_bytes).hexdigest()
        marker = self.project.parent / "binding-marker"
        source = self.base / "scripts" / "devbase.py"
        source.write_text(
            source.read_text(encoding="utf-8").replace(
                "from __future__ import annotations\n",
                f"from __future__ import annotations\nopen({str(marker)!r}, 'w').write('C')\n",
                1,
            ),
            encoding="utf-8",
        )
        self.run_tool("git", "commit", "-qam", "test: target C marker", cwd=self.base)
        target = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        reviewed = remote_bytes.replace(b"# Include with flatten: true.", b"# Reviewed A")
        (self.project / "reviewed.yml").write_bytes(reviewed)
        reviewed_digest = hashlib.sha256(reviewed).hexdigest()
        bad = self.project.parent / "bad-binding"
        bad.mkdir()
        (bad / "reviewed.yml").write_bytes(reviewed)
        (bad / "taskfile.yml").write_text(
            "version: '3'\nvars:\n"
            f'  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "{reviewed_digest}"\n'
            "includes:\n  devbase:\n"
            "    taskfile: ./reviewed.yml\n"
            "    checksum: *devbase_include_sha256\n"
            "  actual:\n"
            "    taskfile: 'https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main'\n"
            "    flatten: true\n",
            encoding="utf-8",
        )
        before_bad = {
            p.relative_to(bad).as_posix(): p.read_bytes()
            for p in bad.rglob("*")
            if p.is_file() and ".task" not in p.parts
        }
        result = subprocess.run(
            ["task", "-y", "dev:sync", "--", "--target-commit", target],
            cwd=bad,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("devbase include", result.stderr + result.stdout)
        self.assertFalse(marker.exists())
        self.assertFalse((bad / ".devbase").exists())
        self.assertEqual(
            {
                p.relative_to(bad).as_posix(): p.read_bytes()
                for p in bad.rglob("*")
                if p.is_file() and ".task" not in p.parts
            },
            before_bad,
        )

        good = self.project.parent / "good-binding"
        good.mkdir()
        (good / "project.yml").write_text(
            "version: '3'\ntasks:\n  neighbor:\n    cmds: ['true']\n", encoding="utf-8"
        )
        (good / "taskfile.yml").write_text(
            "version: '3'\nvars:\n"
            f'  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "{remote_digest}"\n'
            "includes:\n  devbase:\n"
            "    taskfile: '{{.DEVBASE_TASKFILE | default "
            '"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main"}}\'\n'
            "    flatten: true\n"
            "    checksum: *devbase_include_sha256\n"
            "  project:\n"
            "    taskfile: ./project.yml\n"
            "    flatten: true\n",
            encoding="utf-8",
        )
        (good / ".devbase").mkdir()
        (good / ".devbase/config.toml").write_text(
            '[devbase]\nprofiles = ["core"]\ncomponents = []\nexclude_components = []\n'
            'extensions = []\n[license]\ncopyright_holder = "Fixture"\n'
            'copyright_year = "2026"\n[overrides]\nexclude = []\nexcluded_tools = []\n'
            "[overrides.paths]\n",
            encoding="utf-8",
        )
        before_good = {
            p.relative_to(good).as_posix(): p.read_bytes()
            for p in good.rglob("*")
            if p.is_file() and ".task" not in p.parts
        }
        result = subprocess.run(
            ["task", "-y", "dev:sync", "--", "--dry-run", "--target-commit", target],
            cwd=good,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(marker.read_text(), "C")
        self.assertEqual(
            {
                p.relative_to(good).as_posix(): p.read_bytes()
                for p in good.rglob("*")
                if p.is_file() and ".task" not in p.parts
            },
            before_good,
        )

    def test_setup_restore_uses_manifest_and_old_cli_without_new_flags(self):
        real = (self.base / "scripts/devbase.py").read_text(encoding="utf-8")
        inject = (
            "\nfrom pathlib import Path as _LegacyPath\n"
            "_LegacyPath('legacy-argv.txt').write_text(repr(__import__('sys').argv))\n"
            "if '--expected-commit' in __import__('sys').argv or "
            "'--expected-include-sha256' in __import__('sys').argv:\n"
            "    raise SystemExit(201)\n"
        )
        old_engine = real.replace(
            "from __future__ import annotations\n",
            "from __future__ import annotations\n" + inject,
            1,
        )
        (self.base / "scripts/devbase.py").write_text(old_engine, encoding="utf-8")
        (self.base / "remote/taskfile.yml").write_text(
            (self.base / "remote/taskfile.yml").read_text(encoding="utf-8") + "\n# old cli\n"
        )
        self.run_tool("git", "commit", "-qam", "test: old cli commit", cwd=self.base)
        old_commit = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        project = self.project.parent / "old-restore"
        project.mkdir()
        subprocess.run(["git", "init", "-qb", "main"], cwd=project, env=self.env, check=True)
        (project / "taskfile.yml").write_text(
            "version: '3'\nvars:\n"
            f'  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "{digest}"\n'
            "includes:\n  devbase:\n"
            "    taskfile: 'https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main'\n"
            "    flatten: true\n    checksum: *devbase_include_sha256\n",
            encoding="utf-8",
        )
        snippets = (ROOT / "README.md").read_text().split("```yaml\n")
        hooks = snippets[2].split("```")[0]
        (project / "lefthook.yml").write_text(hooks, encoding="utf-8")
        proc = run_cli(
            "setup",
            "--project",
            str(project),
            "--devbase",
            str(self.base),
            "--remote",
            "--expected-commit",
            old_commit,
            "--expected-include-sha256",
            digest,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        manifest_path = project / ".devbase/manifest.json"
        before_manifest = manifest_path.read_bytes()
        cache = project.parent / "cache" / "devbase"
        shutil.rmtree(cache)
        result = subprocess.run(
            ["task", "-y", "dev:setup", "--", "--target-commit", old_commit],
            cwd=project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("--expected-commit", (project / "legacy-argv.txt").read_text())
        self.assertNotIn("--expected-include-sha256", (project / "legacy-argv.txt").read_text())
        self.assertEqual(manifest_path.read_bytes(), before_manifest)
        check = subprocess.run(
            ["task", "--offline", "dev:check"],
            cwd=project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertIn("OK", check.stdout)

        # A mismatch between verified loaded include and manifest restore target refuses before launch.
        (self.base / "remote/taskfile.yml").write_text(
            (self.base / "remote/taskfile.yml").read_text(encoding="utf-8") + "\n# transition\n"
        )
        self.run_tool("git", "commit", "-qam", "test: changed include", cwd=self.base)
        new_digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        root = project / "taskfile.yml"
        root.write_text(root.read_text().replace(digest, new_digest), encoding="utf-8")
        (project / "legacy-argv.txt").unlink()
        mismatch = subprocess.run(
            ["task", "-y", "dev:setup", "--", "--target-commit", old_commit],
            cwd=project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertNotEqual(mismatch.returncode, 0, mismatch.stdout + mismatch.stderr)
        self.assertIn("restore include digest mismatch", mismatch.stderr + mismatch.stdout)
        self.assertFalse((project / "legacy-argv.txt").exists())
        self.assertEqual(manifest_path.read_bytes(), before_manifest)

        # Explicit transition through a reviewed new sync then locked check.
        (self.base / "scripts/devbase.py").write_text(real, encoding="utf-8")
        self.run_tool("git", "commit", "-qam", "test: new cli commit", cwd=self.base)
        new_commit = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        sync = subprocess.run(
            ["task", "dev:sync", "--", "--target-commit", new_commit],
            cwd=project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(sync.returncode, 0, sync.stdout + sync.stderr)
        manifest = json.loads(manifest_path.read_text())
        self.assertEqual(manifest["base_source"]["commit"], new_commit)
        check = subprocess.run(
            ["task", "--offline", "dev:check"],
            cwd=project,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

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
