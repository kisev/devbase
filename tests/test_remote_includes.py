"""Exercise the published include with Task, private Git transport and disposable projects."""

import hashlib
import http.server
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

from scripts import devbase

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/devbase.py"
REMOTE_TASKFILE = ROOT / "remote/taskfile.yml"
PUBLIC = "https://github.com/kisev/devbase.git"


class GitConsumerFixture:
    """Use native includes with an isolated Git transport and tool caches."""

    upstream_format = "sha1"

    def run_tool(self, *args, fail=False, cwd=None, error=None, env=None):
        if args[0] == "task" and getattr(self, "loopback", False):
            args = ("task", "--insecure", *args[1:])
        run_env = self.env if env is None else {**self.env, **env}
        result = subprocess.run(
            args, cwd=cwd or self.project, env=run_env, text=True, capture_output=True, timeout=30
        )
        assert (result.returncode == 0) == (not fail), result.stdout + result.stderr
        if error:
            assert error in result.stderr
        return result.stdout.strip()

    @pytest.fixture(autouse=True)
    def git_consumer(self, tmp_path):
        root = tmp_path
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
        self.run_tool("git", "commit", "--allow-empty", "-qm", "test: advance main", cwd=self.base)
        self.main = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        self.taskfile = self.project / "taskfile.yml"
        self.pair = {
            "DEVBASE_SOURCE": str(self.base),
            "DEVBASE_TASKFILE": str(self.base / "remote/taskfile.yml"),
        }

    def write_root(
        self,
        ref="main",
        extra="",
        raw=None,
        *,
        components=(),
        exclude=("core.gates",),
        overrides=None,
        profiles=(),
        commit=None,
    ):
        target = commit or self.run_tool("git", "rev-parse", f"{ref}^{{commit}}", cwd=self.base)
        url = raw or f"{PUBLIC}//remote/taskfile.yml?ref={ref}"
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        self.taskfile.write_text(
            "version: '3'\nvars:\n"
            f"  DEVBASE_REPO: {PUBLIC}\n"
            f'  DEVBASE_COMMIT: "{target}"\n'
            f'  DEVBASE_TASKFILE_SHA256: &digest "{digest}"\n'
            f"  DEVBASE_PROFILES: {json.dumps(profiles)}\n"
            f"  DEVBASE_COMPONENTS: {json.dumps(components)}\n"
            f"  DEVBASE_EXCLUDE_COMPONENTS: {json.dumps(exclude)}\n"
            f"  DEVBASE_OVERRIDES: {{map: {json.dumps(overrides or {})}}}\n"
            "  DEVBASE_LICENSE: {map: {copyright_holder: Fixture, copyright_year: '2026'}}\n"
            "includes:\n  devbase:\n"
            "    taskfile: '{{.DEVBASE_TASKFILE | default \"" + url + "\"}}'\n"
            "    flatten: true\n    checksum: *digest\n" + extra
        )
        return target

    def include(self, ref="main", extra="", raw=None, *, expect_hooks=True, **kwargs):
        target = self.write_root(ref, extra, raw, **kwargs)
        self.run_tool("task", "-y", "dev:setup")
        assert os.access(self.project / ".git/hooks/pre-commit", os.X_OK) == expect_hooks
        assert not list(self.project.parent.glob("devbase.*"))
        assert not (self.project / ".devbase").exists()
        self.run_tool("task", "--offline", "dev:gates")
        assert self.run_tool("git", "rev-parse", "--show-object-format") == "sha1"
        return target

    def runtime_path(self, commit=None):
        cache = Path(self.env["XDG_CACHE_HOME"]) / "devbase"
        return cache / (commit or self.main) / devbase.runtime_fingerprint(self.base)

    def snapshot(self):
        return {
            p.relative_to(self.project).as_posix(): p.read_bytes()
            for p in self.project.rglob("*")
            if p.is_file() and not {".git", ".task", ".ruff_cache"}.intersection(p.parts)
        }


class TestGitConsumer(GitConsumerFixture):
    def test_exact_commit_survives_tag_move_and_offline_checkout(self):
        self.write_root("1.0.0")
        self.run_tool("git", "tag", "-f", "1.0.0", self.main, cwd=self.base)
        self.run_tool("task", "-y", "dev:setup")
        assert (self.runtime_path(self.sha) / "scripts/devbase.py").is_file()
        assert not self.runtime_path(self.main).exists()
        assert self.run_tool("git", "rev-parse", "--show-object-format") == "sha1"
        assert not list(self.project.parent.glob("devbase.*"))
        self.env["GIT_ALLOW_PROTOCOL"] = "none"
        self.run_tool("task", "--offline", "dev:check")
        listed = self.run_tool("task", "--offline", "--list-all")
        for task in ("setup", "sync", "check", "gates", "measure", "check-*"):
            assert f"dev:{task}" in listed
        assert "dev:full" not in listed
        assert not (self.project / ".devbase").exists()

    def test_native_include_checksum_and_executed_root(self):
        self.write_root()
        text = self.taskfile.read_text()
        alt = self.project / "alt.yml"
        alt.write_text(text.replace("    checksum: *digest\n", ""))
        self.run_tool("task", "-t", "alt.yml", "-y", "dev:setup", fail=True, error="checksum")
        self.taskfile.write_text(text.replace("checksum: *digest", 'checksum: "' + "0" * 64 + '"'))
        self.run_tool("task", "-y", "dev:setup", fail=True, error="checksum")
        assert not (self.project / "LICENSE").exists()
        assert not self.runtime_path().exists()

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
        assert functions[0] == functions[1]
        hook = self.project / ".git/hooks/pre-push"
        hook.write_text(
            "#!/bin/sh\nset -eu\n"
            + functions[0]
            + 'project_task dev:gates\ntest "$GIT_INDEX_FILE" = "$PWD/.git/index"\n'
        )
        hook.chmod(0o755)
        self.env["GIT_INDEX_FILE"] = str(self.project / ".git/index")
        self.run_tool("git", "hook", "run", "pre-push")

    def test_raw_include_binds_the_url_and_ignores_hook_git_bindings(self):
        # Only the disposable upstream serves the raw include on loopback.
        loader = self.base / "remote/taskfile.yml"

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_HEAD(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()

            def do_GET(self):
                self.do_HEAD()
                self.wfile.write(loader.read_bytes())

        with http.server.HTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
            thread.start()
            try:
                self.loopback = True
                origin = f"http://127.0.0.1:{server.server_port}"
                loader.write_text(
                    loader.read_text().replace("https://raw.githubusercontent.com", origin)
                )
                self.run_tool(
                    "git", "commit", "-qam", "test: use loopback raw transport", cwd=self.base
                )
                target = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
                raw = f"{origin}/kisev/devbase/{target}/remote/taskfile.yml"
                self.write_root(raw=raw, commit=self.main)
                self.run_tool("task", "-y", "dev:setup", fail=True, error="Raw URL")
                assert not (self.project / "LICENSE").exists()
                self.write_root(raw=raw, commit=target)
                self.run_tool("git", "add", "taskfile.yml")
                self.run_tool("git", "commit", "-qm", "test: pin source")
                git = self.project / ".git"
                before = ((git / "index").read_bytes(), self.run_tool("git", "rev-parse", "HEAD"))
                bindings = {
                    "GIT_DIR": str(git),
                    "GIT_COMMON_DIR": str(git),
                    "GIT_WORK_TREE": str(self.project),
                    "GIT_INDEX_FILE": str(git / "index"),
                    "GIT_OBJECT_DIRECTORY": str(git / "objects"),
                }
                self.run_tool("task", "-y", "dev:setup", env=bindings)
                assert before == (
                    (git / "index").read_bytes(),
                    self.run_tool("git", "rev-parse", "HEAD"),
                )
                self.run_tool("task", "--offline", "dev:check", env={"GIT_ALLOW_PROTOCOL": "none"})
                assert self.runtime_path(target).is_dir()
                assert not list(self.project.parent.glob("devbase.*"))
            finally:
                server.shutdown()
                thread.join()

    def test_mismatched_target_never_executes_engine(self):
        self.write_root()
        loader = self.base / "remote/taskfile.yml"
        loader.write_text(loader.read_text() + "\n# Different loader\n")
        (self.base / "scripts/devbase.py").write_text("open('executed', 'w').close()\n")
        self.run_tool("git", "commit", "-qam", "test: unrelated engine", cwd=self.base)
        target = self.run_tool("git", "rev-parse", "HEAD", cwd=self.base)
        self.taskfile.write_text(
            self.taskfile.read_text().replace(self.main, target).replace("ref=main", "ref=1.0.0")
        )
        before = self.snapshot()
        for command in ("dev:setup", "dev:sync"):
            self.run_tool("task", "-y", command, fail=True, error="include mismatch")
            assert self.snapshot() == before
            assert not self.runtime_path(target).exists()

    def test_missing_include_cache_fails_without_network(self):
        self.write_root()
        trace = self.project.parent / "offline.trace"
        self.run_tool(
            "task",
            "--offline",
            "dev:check",
            fail=True,
            env={"GIT_ALLOW_PROTOCOL": "none", "GIT_TRACE": str(trace)},
        )
        assert not trace.exists() or "fetch" not in trace.read_text()
        assert not self.runtime_path().exists()


class TestSha256GitConsumer(TestGitConsumer):
    upstream_format = "sha256"
