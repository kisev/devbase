import hashlib
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HELPER = "scripts/task_isolated.py"
URL = "https://github.com/kisev/devbase.git"


@pytest.mark.skipif(sys.platform != "linux", reason="Linux user cache semantics")
class TestIsolatedTask:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path):
        root = tmp_path
        upstream = root / "upstream"
        self.project = root / "consumer"
        self.temp = root / "temporary files"
        self.temp.mkdir()
        (self.project / "scripts").mkdir(parents=True)
        shutil.copyfile(ROOT / HELPER, self.project / HELPER)
        (upstream / "remote").mkdir(parents=True)
        source = (ROOT / "remote/taskfile.yml").read_bytes()
        (upstream / "remote/taskfile.yml").write_bytes(source)
        self.original = root / "shared"
        self.marker = self.original / "task/task-git-repos/keep"
        self.marker.parent.mkdir(parents=True)
        self.marker.touch()
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(root),
            "TMPDIR": str(self.temp),
            "XDG_CACHE_HOME": str(self.original),
            "TASK_REMOTE_CACHE_DIR": str(root / "ordinary"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"url.{upstream.as_uri()}.insteadOf",
            "GIT_CONFIG_VALUE_0": URL,
        }
        for args in (
            ["init", "-qb", "main"],
            ["add", "remote"],
            [
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.org",
                "commit",
                "-qm",
                "test: fixture",
            ],
        ):
            subprocess.run(["git", *args], cwd=upstream, env=self.env, check=True)
        self.digest = hashlib.sha256(source).hexdigest()
        self.taskfile = self.project / "taskfile.yml"
        self.taskfile.write_text(
            f"""version: '3'
includes:
  base:
    taskfile: {URL}//remote/taskfile.yml?ref=main
    flatten: true
    checksum: {self.digest}
tasks:
  probe:
    silent: true
    cmds:
      - |
        echo "$XDG_CACHE_HOME"
        echo "$TASK_REMOTE_CACHE_DIR"
        echo "$DEVBASE_ORIGINAL_CACHE_HOME"
        echo {{{{.CLI_ARGS}}}}
  failure:
    cmds: ['exit 17']
"""
        )

    def launch(self, *args):
        return subprocess.run(
            [sys.executable, HELPER, *args],
            cwd=self.project,
            env=self.env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def teardown_method(self):
        assert self.marker.exists()
        assert list(self.temp.iterdir()) == []
        assert not (self.project / ".task/remote").exists()

    def test_concurrent_discovery(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(self.launch, ["--list-all"] * 12))
        for result in results:
            assert result.returncode == 0, result.stderr
            assert "dev:setup" in result.stdout
        assert not Path(self.env["TASK_REMOTE_CACHE_DIR"]).exists()
        for lang in ("en", "ru"):
            guide = (ROOT / f"docs/{lang}/how-to/adopt-components.md").read_text()
            assert f"python3 {HELPER} --list-all" in guide
            assert f"https://raw.githubusercontent.com/kisev/devbase/<SHA>/{HELPER}" in guide
            assert "DEVBASE_ORIGINAL_CACHE_HOME" in guide

    def test_child_environment_arguments_and_status(self):
        result = self.launch("probe", "--", "--remote-cache-dir", "two words")
        assert result.returncode == 0, result.stderr
        xdg, remote, original, args = result.stdout.splitlines()
        assert original == str(self.original)
        assert args == "--remote-cache-dir two words"
        assert Path(xdg).parent == Path(remote).parent
        assert Path(xdg).parent.parent == self.temp
        assert self.launch("--exit-code", "failure").returncode == 17
        for option in (["--remote-cache-dir", "other"], ["--remote-cache-dir=other"]):
            assert "launcher owns" in self.launch(*option, "probe").stderr

    def test_checksum_rejected_before_task(self):
        self.taskfile.write_text(self.taskfile.read_text().replace(self.digest, "a" * 64))
        result = self.launch("probe")
        assert result.returncode != 0
        assert "checksum" in result.stderr.lower()
        assert result.stdout == ""

    def test_offline_preserves_ordinary_cache(self):
        def ordinary(*args):
            subprocess.run(
                ["task", *args, "--list-all"],
                cwd=self.project,
                env={**self.env, "XDG_CACHE_HOME": str(self.project / "ordinary-xdg")},
                check=True,
                capture_output=True,
            )

        ordinary()
        result = self.launch("--offline", "--list-all")
        assert result.returncode != 0
        assert "cache" in result.stderr.lower()
        ordinary("--offline")
