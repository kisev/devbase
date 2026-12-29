"""Pair a cold native Git include with a warm, offline push task on Linux."""

import json
import os
import shutil
import stat
import subprocess
import sys
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from scripts import devbase
from tests import test_remote_includes as fixtures


@unittest.skipUnless(sys.platform == "linux", "Linux Task cache isolation")
class IsolatedRuntime(fixtures.GitConsumerFixture):
    upstream_format = "sha256"

    def setUp(self):
        super().setUp()
        self.assertEqual(self.include(), self.main)
        self.helper = self.base / "scripts/task_isolated.py"
        self.manifest = self.project / ".devbase/manifest.json"
        cache = Path(self.env["XDG_CACHE_HOME"])
        runtime_digest = json.loads(self.manifest.read_bytes())["runtime_sha256"]
        self.runtime = cache / "devbase" / self.main / runtime_digest
        self.manifest_data = json.loads(self.manifest.read_bytes())
        self.config = devbase.load_config(self.project / ".devbase/config.toml")
        self.desired = devbase.build_desired(self.project, self.base, self.config, None)
        self.inputs = devbase.runtime_inputs(
            self.base, self.desired, devbase.effective_components(self.config), self.config
        )

    def publish_runtime(self, *, restore=True):
        with mock.patch.dict(os.environ, self.env, clear=True):
            devbase._publish_runtime(
                self.project,
                self.base,
                self.inputs,
                self.manifest_data,
                restore=restore,
            )

    def cache_matches(self):
        return devbase._cache_matches(
            self.runtime, self.inputs, self.manifest_data["base_fingerprint"]
        )

    def snapshot_runtime(self):
        def capture(path):
            info = path.lstat()
            mode = stat.S_IMODE(info.st_mode)
            if stat.S_ISLNK(info.st_mode):
                return ("symlink", os.readlink(path))
            if stat.S_ISDIR(info.st_mode):
                return ("dir", mode, info.st_ino, info.st_mtime_ns)
            if stat.S_ISREG(info.st_mode):
                return ("file", mode, path.read_bytes(), info.st_ino, info.st_mtime_ns)
            return ("other", stat.S_IFMT(info.st_mode))

        result = {".": capture(self.runtime)}
        for path in sorted(self.runtime.rglob("*")):
            result[path.relative_to(self.runtime).as_posix()] = capture(path)
        return result

    def run_child_publish(self, mode, *, timeout=10):
        script = """
import json
import os
import sys
from pathlib import Path
from scripts import devbase

mode, project_name, source_name, manifest_name = sys.argv[1:]
project = Path(project_name)
source = Path(source_name)
manifest = json.loads(Path(manifest_name).read_bytes())
config = devbase.load_config(project / ".devbase/config.toml")
desired = devbase.build_desired(project, source, config, None)
inputs = devbase.runtime_inputs(
    source, desired, devbase.effective_components(config), config
)
if mode in ("die-before-exchange", "die-after-exchange"):
    exchange = devbase._exchange_runtime_paths
    def injected(left, right):
        if mode == "die-after-exchange":
            exchange(left, right)
            os._exit(81)
        os._exit(80)
    devbase._exchange_runtime_paths = injected
devbase._publish_runtime(project, source, inputs, manifest, restore=True)
"""
        environment = dict(self.env)
        environment["OWNER14_MARKER"] = str(self.project.parent / "corrupt-runtime-launched")
        return subprocess.run(
            [
                sys.executable,
                "-c",
                script,
                mode,
                str(self.project),
                str(self.base),
                str(self.manifest),
            ],
            cwd=fixtures.ROOT,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

    def run_guarded_task(self, *, timeout=15):
        environment = dict(self.env)
        environment["OWNER14_MARKER"] = str(self.project.parent / "corrupt-runtime-launched")
        return subprocess.run(
            ["task", "--offline", "dev:check"],
            cwd=self.project,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

    def test_isolated_check_with_offline_push_task(self):
        before = self.manifest.read_bytes()
        trace = self.project.parent / "offline.trace"
        with (self.project / "taskfile.yml").open("a") as tasks:
            tasks.write(
                "tasks:\n  pre-push:\n    cmds:\n"
                "      - git rev-parse --show-toplevel\n"
                "      - task --offline dev:pre-push\n"
            )

        def push_task():
            return self.run_tool(
                "env",
                "GIT_ALLOW_PROTOCOL=none",
                f"GIT_TRACE={trace}",
                "task",
                "--offline",
                "pre-push",
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            for _ in range(4):
                check = pool.submit(self.run_tool, sys.executable, self.helper, "dev:check")
                self.assertIn(str(self.project), push_task())
                check.result()
        self.assertIn("git rev-parse --show-toplevel", trace.read_text())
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

    def test_valid_runtime_is_reused_without_mutation(self):
        self.assertTrue(self.cache_matches())
        before = self.snapshot_runtime()
        self.publish_runtime(restore=False)
        self.publish_runtime(restore=True)
        self.assertEqual(self.snapshot_runtime(), before)
        self.assertTrue(self.cache_matches())

    def test_unknown_attachment_is_preserved_and_recovery_refuses(self):
        engine = self.runtime / "scripts/devbase.py"
        engine.write_text("raise SystemExit('damaged known runtime')\n", encoding="utf-8")
        unknown = self.runtime / "owner14-unknown.bin"
        unknown_bytes = b"owner14-unknown-attachment\x00\r\n\xff\xfe\n"
        unknown.write_bytes(unknown_bytes)
        before = self.snapshot_runtime()

        with self.assertRaises(devbase.DevbaseError):
            self.publish_runtime(restore=True)

        self.assertEqual(self.snapshot_runtime(), before)
        self.assertEqual(unknown.read_bytes(), unknown_bytes)
        self.assertFalse(self.cache_matches())

    def test_runtime_links_and_symlink_key_are_not_replaced(self):
        external = self.project.parent / "owner14-external.bin"
        external.write_bytes(b"external owner data")
        link = self.runtime / "owner14-link"
        link.symlink_to(external)
        before = self.snapshot_runtime()
        with self.assertRaises(devbase.DevbaseError):
            self.publish_runtime(restore=True)
        self.assertEqual(self.snapshot_runtime(), before)
        self.assertEqual(external.read_bytes(), b"external owner data")

        link.unlink()
        hardlink = self.runtime / "owner14-hardlink"
        os.link(external, hardlink)
        before = self.snapshot_runtime()
        with self.assertRaises(devbase.DevbaseError):
            self.publish_runtime(restore=True)
        self.assertEqual(self.snapshot_runtime(), before)
        self.assertEqual(external.read_bytes(), b"external owner data")

        hardlink.unlink()
        shutil.rmtree(self.runtime)
        outside = self.project.parent / "owner14-runtime-target"
        outside.mkdir(mode=0o700)
        (outside / "keep").write_text("preserve", encoding="utf-8")
        self.runtime.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(devbase.DevbaseError):
            self.publish_runtime(restore=True)
        self.assertTrue(self.runtime.is_symlink())
        self.assertEqual((outside / "keep").read_text(encoding="utf-8"), "preserve")

    def test_atomic_exchange_interruption_keeps_key_and_retry_recovers(self):
        engine = self.runtime / "scripts/devbase.py"
        original = engine.read_bytes()
        engine.write_text("damaged known runtime\n", encoding="utf-8")

        damaged = self.snapshot_runtime()
        before = self.run_child_publish("die-before-exchange")
        self.assertEqual(before.returncode, 80, before.stdout + before.stderr)
        self.assertEqual(self.snapshot_runtime(), damaged)
        self.assertFalse(self.cache_matches())

        # A separate process must acquire the lock released by the terminated writer.
        retry_before = self.run_child_publish("normal", timeout=10)
        self.assertEqual(retry_before.returncode, 0, retry_before.stdout + retry_before.stderr)
        self.assertTrue(self.cache_matches())
        self.assertEqual(engine.read_bytes(), original)

        engine.write_text("damaged known runtime again\n", encoding="utf-8")
        after = self.run_child_publish("die-after-exchange")
        self.assertEqual(after.returncode, 81, after.stdout + after.stderr)
        self.assertTrue(self.runtime.is_dir())
        self.assertTrue(self.cache_matches())
        after_crash = self.snapshot_runtime()
        self.assertEqual(engine.read_bytes(), original)

        retry_after = self.run_child_publish("normal", timeout=10)
        self.assertEqual(retry_after.returncode, 0, retry_after.stdout + retry_after.stderr)
        self.assertEqual(self.snapshot_runtime(), after_crash)

    def test_concurrent_restore_writers_and_reader_see_no_missing_key(self):
        engine = self.runtime / "scripts/devbase.py"
        marker = self.project.parent / "corrupt-runtime-launched"
        engine.write_text(
            "from pathlib import Path\n"
            f"Path({str(marker)!r}).write_text('corrupt runtime executed')\n",
            encoding="utf-8",
        )
        refused = self.run_guarded_task()
        self.assertNotEqual(refused.returncode, 0, refused.stdout + refused.stderr)
        self.assertIn("Missing or invalid DevBase runtime", refused.stderr)
        self.assertFalse(marker.exists())

        exchange_entered = threading.Event()
        allow_exchange_return = threading.Event()
        second_requested_lock = threading.Event()
        second_acquired_lock = threading.Event()
        acquired = []
        errors = []
        order_lock = threading.Lock()
        original_lock = devbase._runtime_key_lock
        original_exchange = devbase._exchange_runtime_paths

        @contextmanager
        def observed_lock(parent, digest):
            name = threading.current_thread().name
            if name == "owner14-writer-2":
                second_requested_lock.set()
            with original_lock(parent, digest):
                with order_lock:
                    acquired.append(name)
                if name == "owner14-writer-2":
                    second_acquired_lock.set()
                yield

        def controlled_exchange(left, right):
            original_exchange(left, right)
            exchange_entered.set()
            if not allow_exchange_return.wait(20):
                raise AssertionError("test did not release atomic exchange")

        def writer():
            try:
                devbase._publish_runtime(
                    self.project,
                    self.base,
                    self.inputs,
                    self.manifest_data,
                    restore=True,
                )
            except BaseException as exc:  # captured so cleanup always releases the peer
                errors.append(exc)

        first = threading.Thread(target=writer, name="owner14-writer-1", daemon=True)
        second = threading.Thread(target=writer, name="owner14-writer-2", daemon=True)
        with (
            mock.patch.dict(os.environ, self.env, clear=True),
            mock.patch.object(devbase, "_runtime_key_lock", observed_lock),
            mock.patch.object(devbase, "_exchange_runtime_paths", controlled_exchange),
        ):
            first.start()
            try:
                self.assertTrue(exchange_entered.wait(5), "first writer did not reach exchange")
                second.start()
                self.assertTrue(second_requested_lock.wait(5), "second writer did not request lock")
                self.assertEqual(acquired, ["owner14-writer-1"])
                self.assertTrue(self.runtime.is_dir())
                self.assertTrue(self.cache_matches())

                # This invokes the real remote Task wrapper and its validation
                # immediately before it launches the runtime engine.
                during_exchange = self.run_guarded_task()
                self.assertEqual(
                    during_exchange.returncode,
                    0,
                    during_exchange.stdout + during_exchange.stderr,
                )
                self.assertFalse(marker.exists())
                self.assertTrue(first.is_alive(), "writer released lock before reader finished")
                self.assertFalse(
                    second_acquired_lock.is_set(),
                    "second writer acquired the lock before the reader finished",
                )
            finally:
                allow_exchange_return.set()
                first.join(timeout=8)
                if second.ident is not None:
                    second.join(timeout=8)
            self.assertFalse(first.is_alive(), "first writer did not stop in bounded time")
            self.assertFalse(second.is_alive(), "second writer did not stop in bounded time")

        self.assertEqual(errors, [])
        self.assertEqual(
            acquired.count("owner14-writer-1") + acquired.count("owner14-writer-2"),
            2,
            acquired,
        )
        self.assertTrue(self.cache_matches())
        self.assertFalse(marker.exists())

    def test_inventory_permission_error_refuses_without_losing_unknown_data(self):
        unknown = self.runtime / "scripts/owner14-hidden.bin"
        unknown_bytes = b"unreadable unknown attachment must survive"
        unknown.write_bytes(unknown_bytes)
        engine = self.runtime / "scripts/devbase.py"
        engine.write_text("damaged known runtime\n", encoding="utf-8")
        protected_directory = unknown.parent
        runtime_inode = self.runtime.stat().st_ino
        protected_directory.chmod(0o300)
        original_scandir = os.scandir

        def fail_scandir(path):
            if Path(path) == protected_directory:
                raise PermissionError("injected unreadable runtime directory")
            return original_scandir(path)

        try:
            with (
                mock.patch.object(devbase.os, "scandir", side_effect=fail_scandir),
                self.assertRaisesRegex(
                    devbase.DevbaseError,
                    "cannot enumerate runtime cache directory",
                ),
            ):
                self.publish_runtime(restore=True)
        finally:
            protected_directory.chmod(0o700)

        self.assertEqual(self.runtime.stat().st_ino, runtime_inode)
        self.assertEqual(unknown.read_bytes(), unknown_bytes)
        copies = [
            path
            for path in self.runtime.parent.rglob("*")
            if path.is_file() and not path.is_symlink() and path.read_bytes() == unknown_bytes
        ]
        self.assertEqual(copies, [unknown])

    def test_inventory_root_entry_and_fingerprint_errors_are_explicit(self):
        original_lstat = Path.lstat

        def fail_root_lstat(path):
            if path == self.runtime:
                raise PermissionError("injected runtime root lstat failure")
            return original_lstat(path)

        with (
            mock.patch.object(Path, "lstat", fail_root_lstat),
            self.assertRaisesRegex(
                devbase.DevbaseError,
                "cannot inspect runtime cache entry",
            ),
        ):
            self.cache_matches()

        protected_directory = self.runtime / "scripts"
        original_scandir = os.scandir

        class FailingEntry:
            path = str(protected_directory / "devbase.py")

            def stat(self, *, follow_symlinks):
                raise PermissionError("injected runtime entry stat failure")

        class FailingScan:
            def __enter__(self):
                return iter((FailingEntry(),))

            def __exit__(self, exc_type, exc_value, traceback):
                return False

        def fail_entry_stat(path):
            if Path(path) == protected_directory:
                return FailingScan()
            return original_scandir(path)

        with (
            mock.patch.object(devbase.os, "scandir", side_effect=fail_entry_stat),
            self.assertRaisesRegex(
                devbase.DevbaseError,
                "cannot inspect runtime cache entry",
            ),
        ):
            self.cache_matches()

        original_read_bytes = Path.read_bytes

        def fail_fingerprint_read(path):
            if path == self.runtime / "scripts/devbase.py":
                raise PermissionError("injected runtime content read failure")
            return original_read_bytes(path)

        with (
            mock.patch.object(Path, "read_bytes", fail_fingerprint_read),
            self.assertRaisesRegex(
                devbase.DevbaseError,
                "cannot fingerprint runtime cache entry",
            ),
        ):
            self.cache_matches()

        engine = self.runtime / "scripts/devbase.py"
        engine.write_text("damaged known runtime\n", encoding="utf-8")
        target_lstat_calls = 0

        def fail_target_lstat(path):
            nonlocal target_lstat_calls
            if path == self.runtime:
                target_lstat_calls += 1
                if target_lstat_calls == 2:
                    raise PermissionError("injected publish target lstat failure")
            return original_lstat(path)

        with (
            mock.patch.object(Path, "lstat", fail_target_lstat),
            self.assertRaisesRegex(
                devbase.DevbaseError,
                "cannot inspect runtime cache entry",
            ),
        ):
            self.publish_runtime(restore=True)
        self.assertEqual(target_lstat_calls, 2)
        self.assertEqual(engine.read_text(encoding="utf-8"), "damaged known runtime\n")

    def test_failed_post_exchange_validation_never_exchanges_back(self):
        engine = self.runtime / "scripts/devbase.py"
        marker = self.project.parent / "rollback-corrupt-runtime-launched"
        corrupt_code = (
            "from pathlib import Path\n"
            f"Path({str(marker)!r}).write_text('corrupt runtime executed')\n"
        )
        control = self.project.parent / "rollback-corrupt-positive-control.py"
        control.write_text(corrupt_code, encoding="utf-8")
        positive = subprocess.run(
            [sys.executable, "-I", "-B", str(control)],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(positive.returncode, 0, positive.stdout + positive.stderr)
        self.assertTrue(marker.exists())
        marker.unlink()
        engine.write_text(corrupt_code, encoding="utf-8")
        original_matches = devbase._cache_matches
        original_exchange = devbase._exchange_runtime_paths
        target_checks = []
        exchanges = []

        def reject_target_checks(path, inputs, fingerprint):
            if path == self.runtime:
                target_checks.append(path)
                return False
            return original_matches(path, inputs, fingerprint)

        def record_exchange(left, right):
            original_exchange(left, right)
            exchanges.append((left, right))

        with (
            mock.patch.object(devbase, "_cache_matches", reject_target_checks),
            mock.patch.object(devbase, "_exchange_runtime_paths", record_exchange),
            self.assertRaisesRegex(
                devbase.DevbaseError,
                "failed verification and was left in place",
            ),
        ):
            self.publish_runtime(restore=True)

        self.assertEqual(len(target_checks), 2)
        self.assertEqual(len(exchanges), 1)
        self.assertTrue(
            original_matches(self.runtime, self.inputs, self.manifest_data["base_fingerprint"])
        )
        self.assertFalse(marker.exists())
        guarded = self.run_guarded_task()
        self.assertEqual(guarded.returncode, 0, guarded.stdout + guarded.stderr)
        self.assertFalse(marker.exists())

    def test_missing_known_runtime_file_is_repaired(self):
        missing = self.runtime / "remote/taskfile.yml"
        missing.unlink()
        self.assertFalse(self.cache_matches())
        self.publish_runtime(restore=True)
        self.assertTrue(self.cache_matches())
        self.assertTrue(missing.is_file())

    def test_runtime_lock_wait_is_bounded_and_descriptors_always_close(self):
        parent = self.project.parent / "owner14-lock-test"
        parent.mkdir(mode=0o700)
        digest = "a" * 64

        with (
            devbase._runtime_key_lock(parent, digest),
            mock.patch.object(devbase, "RUNTIME_LOCK_TIMEOUT_SECONDS", 0.05),
            mock.patch.object(devbase.os, "close", wraps=os.close) as close,
        ):
            started = time.monotonic()
            with (
                self.assertRaisesRegex(devbase.DevbaseError, "timed out waiting"),
                devbase._runtime_key_lock(parent, digest),
            ):
                self.fail("the second writer unexpectedly acquired the lock")
            self.assertLess(time.monotonic() - started, 1)
            close.assert_called_once()

        unsafe_parent = self.project.parent / "owner14-unsafe-lock"
        unsafe_parent.mkdir(mode=0o700)
        lock_path = unsafe_parent / f".{digest}.lock"
        lock_path.write_text("owner-controlled mode mismatch\n", encoding="utf-8")
        lock_path.chmod(0o644)
        with (
            mock.patch.object(devbase.os, "close", wraps=os.close) as close,
            self.assertRaisesRegex(devbase.DevbaseError, "unsafe runtime lock"),
            devbase._runtime_key_lock(unsafe_parent, digest),
        ):
            self.fail("unsafe lock file unexpectedly acquired")
        close.assert_called_once()
        self.assertTrue(self.cache_matches())
