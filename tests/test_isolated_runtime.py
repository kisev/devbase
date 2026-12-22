"""Pair a cold native Git include with a warm, offline hook on Linux."""

import hashlib
import json
import shutil
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tests import test_remote_includes as fixtures


@unittest.skipUnless(sys.platform == "linux", "Linux Task cache isolation")
class IsolatedRuntime(fixtures.GitConsumerFixture):
    upstream_format = "sha256"

    def setUp(self):
        super().setUp()
        self.assertEqual(self.include(), self.main)
        taskfile = self.project / "taskfile.yml"
        digest = hashlib.sha256((self.base / "remote/taskfile.yml").read_bytes()).hexdigest()
        taskfile.write_text(
            taskfile.read_text().replace("flatten: true", f"flatten: true\n    checksum: {digest}")
        )
        self.helper = self.base / "scripts/task_isolated.py"
        self.manifest = self.project / ".devbase/manifest.json"
        cache = Path(self.env["XDG_CACHE_HOME"])
        runtime_digest = json.loads(self.manifest.read_bytes())["runtime_sha256"]
        self.runtime = cache / "devbase" / self.main / runtime_digest

    def test_isolated_check_with_offline_hook(self):
        before = self.manifest.read_bytes()
        trace = self.project.parent / "offline.trace"

        def hook():
            return self.run_tool(
                "env",
                "GIT_ALLOW_PROTOCOL=none",
                f"GIT_TRACE={trace}",
                "task",
                "--offline",
                "dev:hook-check",
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            for _ in range(4):
                check = pool.submit(self.run_tool, sys.executable, self.helper, "dev:check")
                hook()
                check.result()
        self.assertNotRegex(trace.read_text(), r"git (clone|fetch|ls-remote|remote-https)\b")
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertFalse(list(self.project.parent.glob("devbase-task-*")))

    def test_runtime_checks_still_apply(self):
        def rejected():
            self.run_tool(
                sys.executable,
                self.helper,
                "dev:check",
                fail=True,
                error="Missing or invalid DevBase runtime",
            )

        self.runtime.chmod(0o755)
        rejected()
        self.runtime.chmod(0o700)
        marker = self.project / "executed"
        engine = self.runtime / "scripts/devbase.py"
        engine.write_text("open('executed', 'w').close()\n")
        rejected()
        self.assertFalse(marker.exists())
        shutil.rmtree(self.runtime)
        rejected()
        self.assertFalse(self.runtime.exists())

    def test_isolated_sync_publishes_to_original_cache(self):
        shutil.rmtree(self.runtime)
        self.run_tool(sys.executable, self.helper, "dev:sync")
        self.assertTrue(self.runtime.is_dir())
        self.run_tool("task", "--offline", "dev:check")
