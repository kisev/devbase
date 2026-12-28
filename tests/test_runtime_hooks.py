"""Exercise the native Lefthook 2.3.3 cache and the installed Git entrypoint."""

import errno
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import devbase_hooks

ROOT = Path(__file__).resolve().parents[1]
ENTRY = (
    (ROOT / "templates/bootstrap/_common/lefthook.yml.tmpl")
    .read_text()
    .replace("@@PROJECT_NAME@@", "fixture")
)


def _filesystem_magic_for(path: Path) -> int:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        return devbase_hooks._filesystem_magic(descriptor)
    finally:
        os.close(descriptor)


def _native_migration_candidates() -> list[Path]:
    candidates = []
    for raw in (
        os.environ.get("TMPDIR"),
        tempfile.gettempdir(),
        "/tmp",
        "/var/tmp",
        "/dev/shm",
    ):
        if raw:
            path = Path(raw)
            if path.is_absolute() and path not in candidates:
                candidates.append(path)
    return candidates


def _select_native_migration_base(
    candidates: list[Path] | None = None,
    *,
    magic_for=_filesystem_magic_for,
    access=os.access,
) -> Path | None:
    for base in candidates if candidates is not None else _native_migration_candidates():
        try:
            if not base.is_dir() or not access(base, os.W_OK | os.X_OK):
                continue
            if magic_for(base) not in devbase_hooks.LOCAL_HOOK_FILESYSTEMS:
                continue
            with tempfile.TemporaryDirectory(prefix="devbase-probe-", dir=base) as temporary:
                probe = Path(temporary) / "probe"
                probe.write_bytes(b"#!/bin/sh\nexit 0\n")
                probe.chmod(0o755)
                if not access(probe, os.X_OK):
                    continue
            return base
        except OSError:
            continue
    return None


class RuntimeHooks(unittest.TestCase):
    def setUp(self) -> None:
        self.init_home()

    def init_home(self, base: Path | None = None) -> None:
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory(dir=base)))
        self.project = self.home / "project"
        self.project.mkdir()
        self.trace = self.home / "trace"
        self.enterContext(
            patch.dict(
                os.environ,
                dict(
                    PATH=os.environ["PATH"],
                    HOME=str(self.home),
                    XDG_CACHE_HOME=str(self.home / "cache"),
                    GIT_ALLOW_PROTOCOL="none",
                    GIT_CONFIG_NOSYSTEM="1",
                    GIT_TRACE=str(self.trace),
                    GIT_AUTHOR_NAME="Fixture",
                    GIT_COMMITTER_NAME="Fixture",
                    GIT_AUTHOR_EMAIL="fixture@example.org",
                    GIT_COMMITTER_EMAIL="fixture@example.org",
                ),
                clear=True,
            )
        )
        self.call("git", "init", "-qb", "main")
        self.entry = self.project / "lefthook.yml"
        self.entry.write_text(ENTRY)
        self.hook = self.project / ".git/hooks/pre-commit"
        self.launcher = self.project / ".git/info/lefthook-remotes/devbase-main/remote/lefthook.yml"

    def require_native_migration_home(self) -> None:
        base = _select_native_migration_base()
        if base is None:
            self.skipTest(
                "No supported local filesystem with executable private files is available "
                "for a native stock replacement probe"
            )
        self.init_home(base)

    def call(self, *args: str, fail: bool = False, cwd: Path | None = None) -> str:
        result = subprocess.run(
            args, cwd=cwd or self.project, capture_output=True, text=True, timeout=30
        )
        output = result.stdout + result.stderr
        self.assertEqual(bool(result.returncode), fail, f"{args}: {output}")
        return output

    def tearDown(self) -> None:
        self.assertNotRegex(self.trace.read_text(), r"git (clone|fetch|ls-remote|remote-https)\b")

    def install(self, ref: str = "main") -> None:
        self.assertEqual(devbase_hooks.run("install", self.project, ROOT, ref, ""), 0)

    def test_native_cache_and_git_hook(self) -> None:
        other = self.hook.with_name("pre-push")
        other.write_text("project")
        for ref in ("main", "1.2.3", "a" * 40, "b" * 64):
            with self.subTest(ref=ref):
                self.entry.write_text(ENTRY.replace("ref: main", f"ref: {ref}"))
                self.install(ref)
                self.install(ref)
                path = Path(str(self.launcher).replace("devbase-main", "devbase-" + ref))
                self.assertEqual(path.read_bytes(), (ROOT / devbase_hooks.REMOTE).read_bytes())
                self.assertFalse((path.parents[1] / ".git").exists())
                self.assertTrue(os.access(self.hook, os.X_OK))
                self.assertEqual(other.read_text(), "project")
                self.assertIn("exec task --offline dev:hook", self.hook.read_text())

    def test_ref_cache_key_matches_native_lefthook_encoding(self) -> None:
        refs = (
            "main",
            "0.2.0",
            "test-ref",
            "_leading",
            "a-b_c.d",
            "123--x",
            "a" * 40,
            "b" * 64,
        )
        for ref in refs:
            with self.subTest(ref=ref):
                self.entry.write_text(ENTRY.replace("ref: main", f"ref: {ref}"))
                self.install(ref)
                native = (
                    self.project
                    / ".git/info/lefthook-remotes"
                    / f"devbase-{ref.replace('-', '--')}"
                    / "remote/lefthook.yml"
                )
                self.assertEqual(native.read_bytes(), (ROOT / devbase_hooks.REMOTE).read_bytes())
                self.assertFalse((native.parents[1] / ".git").exists())
                if "-" in ref:
                    legacy = (
                        self.project
                        / ".git/info/lefthook-remotes"
                        / f"devbase-{ref}"
                        / "remote/lefthook.yml"
                    )
                    self.assertFalse(legacy.exists())

    def test_unsupported_ref_refuses_before_shared_writes(self) -> None:
        hooks = self.project / ".git/hooks"
        cache_root = self.project / ".git/info/lefthook-remotes"
        hooks_before = self.snapshot_tree(hooks)
        for command in ("install", "hook", "hook-check", "staged"):
            for ref in ("../main", "a/b", "-main", ".main", "a b", "main\n"):
                with (
                    self.subTest(command=command, ref=ref),
                    self.assertRaisesRegex(ValueError, "Invalid Lefthook ref"),
                ):
                    devbase_hooks.run(command, self.project, ROOT, ref, "")
                self.assertFalse(cache_root.exists())
                self.assertFalse((self.project / ".git/devbase-setup.lock").exists())
                self.assertEqual(hooks_before, self.snapshot_tree(hooks))

    def test_hyphenated_ref_real_setup_dump_hook_check_and_staged(self) -> None:
        self.setup_consumer()
        upstream = self.home / "upstream"
        self.call("git", "branch", "test-ref", self.upstream_commit, cwd=upstream)
        taskfile = self.project / "taskfile.yml"
        taskfile.write_text(
            taskfile.read_text(encoding="utf-8").replace("?ref=main", "?ref=test-ref"),
            encoding="utf-8",
        )
        self.entry.write_text(
            self.entry.read_text(encoding="utf-8").replace("ref: main", "ref: test-ref"),
            encoding="utf-8",
        )
        cache_root = self.project / ".git/info/lefthook-remotes"
        native = cache_root / "devbase-test--ref/remote/lefthook.yml"
        legacy = cache_root / "devbase-test-ref/remote/lefthook.yml"
        legacy.parent.mkdir(parents=True)
        legacy.write_text(
            "pre-commit:\n  jobs:\n    - name: wrong-cache-path\n      run: touch wrong-path-ran\n",
            encoding="utf-8",
        )
        legacy_before = (legacy.read_bytes(), legacy.stat().st_mtime_ns)
        with patch.dict(
            os.environ,
            GIT_ALLOW_PROTOCOL="file",
            GIT_CONFIG_COUNT="1",
            GIT_CONFIG_KEY_0=f"url.{upstream.as_uri()}.insteadOf",
            GIT_CONFIG_VALUE_0=devbase_hooks.URL,
        ):
            self.call("task", "--list", cwd=self.project)
        self.assertFalse(native.exists())
        output = self.call("task", "--offline", "dev:hook-check", fail=True)
        self.assertIn(str(native), output)
        self.assertNotIn(str(legacy), output)
        self.assertEqual((legacy.read_bytes(), legacy.stat().st_mtime_ns), legacy_before)
        self.assertFalse(native.exists())

        self.setup_task()
        self.assertEqual(native.read_bytes(), (ROOT / devbase_hooks.REMOTE).read_bytes())
        self.assertFalse((native.parents[1] / ".git").exists())
        self.assertEqual((legacy.read_bytes(), legacy.stat().st_mtime_ns), legacy_before)
        dump = json.loads(self.call("lefthook", "dump", "--format", "json"))
        names = [job.get("name") for job in dump["pre-commit"]["jobs"]]
        self.assertIn("devbase-guard", names)
        self.assertIn("devbase-staged", names)
        self.assertIn("project", names)
        self.assertNotIn("wrong-cache-path", names)
        self.call("task", "--offline", "dev:hook-check")
        (self.project / "sample.sh").write_text("echo ok\n", encoding="utf-8")
        self.call("git", "add", "sample.sh")
        self.call("task", "--offline", "dev:staged")
        self.assertFalse((self.project / "wrong-path-ran").exists())
        self.assertEqual((legacy.read_bytes(), legacy.stat().st_mtime_ns), legacy_before)

    def test_install_protects_project_paths(self) -> None:
        self.hook.write_text("project")
        with self.assertRaisesRegex(ValueError, "approval cannot replace"):
            self.install()
        self.assertEqual(self.hook.read_text(), "project")
        self.assertFalse(self.launcher.exists())
        self.hook.unlink()
        self.call("git", "config", "core.hooksPath", str(self.home / "shared"))
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse((self.home / "shared").exists())
        self.call("git", "config", "--unset", "core.hooksPath")
        self.launcher.parents[2].symlink_to(self.home)
        with self.assertRaises(ValueError):
            self.install()
        self.launcher.parents[2].unlink()
        checkout = self.launcher.parents[1] / ".git"
        checkout.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "existing Lefthook checkout.*independent clone"):
            self.install()
        self.assertFalse(self.launcher.exists())
        self.assertFalse(self.hook.exists())

    def test_guard_and_remote_must_resolve_once(self) -> None:
        for invalid in (
            ENTRY.replace("true", "false"),
            ENTRY.replace("dev:hook-check", "dev:gates"),
            ENTRY.replace("main", "release"),
            ENTRY + "    - name: devbase-staged\n      skip: true\n      run: echo duplicate\n",
            ENTRY + "  skip: true\n",
        ):
            with self.subTest(entry=invalid), self.assertRaises(ValueError):
                self.entry.write_text(invalid)
                self.install()
        self.assertFalse(self.hook.exists())

    def setup_consumer(self, component: str = "shell.shfmt", *, clone: bool = False) -> Path:
        upstream = self.home / "upstream"
        for name in ("remote", "scripts", "core", "templates/hooks", "stacks", "packs/licenses"):
            shutil.copytree(
                ROOT / name, upstream / name, ignore=shutil.ignore_patterns("__pycache__")
            )
        self.call("git", "init", "-qb", "main", cwd=upstream)
        self.call("git", "add", ".", cwd=upstream)
        self.call("git", "commit", "-qm", "test: create source", cwd=upstream)
        self.upstream_commit = self.call("git", "rev-parse", "HEAD", cwd=upstream).strip()
        digest = hashlib.sha256((upstream / "remote/taskfile.yml").read_bytes()).hexdigest()
        (self.project / "taskfile.yml").write_text(
            "version: '3'\nvars:\n"
            f'  DEVBASE_TASKFILE_SHA256: &devbase_include_sha256 "{digest}"\n'
            "includes:\n  devbase:\n"
            "    taskfile: https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\n"
            "    flatten: true\n"
            "    checksum: *devbase_include_sha256\n"
        )
        self.entry.write_text(ENTRY + "    - name: project\n      run: echo project >> calls\n")
        state = self.project / ".devbase"
        state.mkdir()
        (state / "config.toml").write_text(
            f'[devbase]\ncomponents = ["{component}"]\n'
            'exclude_components = ["core.lefthook", "core.license"]\n'
        )
        if clone:
            with self.entry.open("a") as entry:
                entry.write(
                    "commit-msg:\n  jobs:\n    - name: header\n"
                    "      run: echo message >> calls && grep '^test:' {1}\n"
                    "pre-push:\n  jobs:\n    - name: verification\n      use_stdin: true\n"
                    "      run: echo {1} {2} >> calls && cat >> calls && task --offline verify\n"
                )
            with (self.project / "taskfile.yml").open("a") as tasks:
                tasks.write(
                    "tasks:\n  verify:\n    cmds:\n      - echo verify >> calls && test ! -f reject\n"
                )
            self.call("git", "add", ".")
            self.call("git", "commit", "-qm", "test: create consumer")
            target = self.home / "clone"
            with patch.dict(os.environ, GIT_ALLOW_PROTOCOL="file"):
                self.call("git", "clone", "-q", str(self.project), str(target))
            self.project = target
            self.entry = target / "lefthook.yml"
            self.hook = target / ".git/hooks/pre-commit"
            self.launcher = target / ".git/info/lefthook-remotes/devbase-main/remote/lefthook.yml"
        self.setup_task()
        if clone:
            self.setup_task()
        self.trace.write_text("")
        manifest = json.loads((self.project / ".devbase/manifest.json").read_bytes())
        return (
            self.home
            / "cache/devbase"
            / manifest["base_source"]["commit"]
            / manifest["runtime_sha256"]
        )

    def setup_task(self, *, fail: bool = False, cwd: Path | None = None) -> str:
        with patch.dict(
            os.environ,
            GIT_ALLOW_PROTOCOL="file",
            GIT_CONFIG_COUNT="1",
            GIT_CONFIG_KEY_0=f"url.{(self.home / 'upstream').as_uri()}.insteadOf",
            GIT_CONFIG_VALUE_0=devbase_hooks.URL,
        ):
            try:
                return self.call(
                    "task",
                    "-y",
                    "dev:setup",
                    "--",
                    "--target-commit",
                    self.upstream_commit,
                    fail=fail,
                    cwd=cwd,
                )
            finally:
                self.trace.write_text("")

    PUSH_BODY = """import json, os, sys
from pathlib import Path
event = {
    "entry": os.environ.get("BODY_NAME", ""),
    "argv": sys.argv[1:],
    "stdin": sys.stdin.buffer.read().decode(),
    "code": int(os.environ.get("BODY_CODE", "0")),
}
with (Path(os.environ["HOME"]) / "push-events").open("a", encoding="utf-8") as stream:
    stream.write(json.dumps(event, ensure_ascii=False) + "\\n")
sys.exit(event["code"])
"""

    def startup_push(self, form: str, names: tuple[str, ...] = ("verify",)) -> str:
        self.setup_consumer()
        (self.project / "push_body.py").write_text(self.PUSH_BODY)
        self.push_base = self.entry.read_text()
        self.write_push(form, names)
        self.setup_task()
        self.call("git", "add", ".")
        self.call("git", "commit", "--no-verify", "-qm", "test: seed push")
        head = self.call("git", "rev-parse", "HEAD").strip()
        self.call("git", "remote", "add", "origin", str(self.home / "unused-origin.git"))
        self.call("git", "update-ref", "refs/remotes/origin/main", head)
        self.call("git", "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.call("git", "config", "branch.main.remote", "origin")
        self.call("git", "config", "branch.main.merge", "refs/heads/main")
        return head

    def write_push(self, form: str, names: tuple[str, ...]) -> None:
        lines = ["pre-push:", "  commands:" if form == "commands" else "  jobs:"]
        for name in names:
            if form == "jobs":
                lines.append(f"    - name: {name}")
            else:
                lines.append(f"    {name}:")
            lines.extend(
                (
                    "      use_stdin: true",
                    "      env:",
                    f"        BODY_NAME: {name}",
                    "      fail_text: failed",
                    "      tags: local",
                    "      run: python3 push_body.py {1} {2}",
                )
            )
        self.entry.write_text(self.push_base + "\n".join(lines) + "\n")

    def push_events(self) -> list[dict]:
        path = self.home / "push-events"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def run_push_hook(
        self, refs: str, code: int = 0, args: tuple[str, ...] = ("origin", "remote path")
    ):
        refs_path = self.home / "push-refs"
        refs_path.write_text(refs)
        (self.home / "push-events").unlink(missing_ok=True)
        with patch.dict(os.environ, BODY_CODE=str(code)):
            result = subprocess.run(
                ["git", "hook", "run", f"--to-stdin={refs_path}", "pre-push", "--", *args],
                cwd=self.project,
                capture_output=True,
                text=True,
                timeout=30,
            )
        return result, self.push_events()

    def test_unconditional_push_commands_and_jobs(self) -> None:
        base = self.startup_push("jobs")
        self.call("git", "commit", "--allow-empty", "--no-verify", "-qm", "test: empty ahead")
        head = self.call("git", "rev-parse", "HEAD").strip()
        zero = "0" * 40
        scenarios = {
            "empty": "",
            "equal": f"refs/heads/main {base} refs/heads/main {base}\n",
            "new-ref": f"refs/heads/main {head} refs/heads/topic {zero}\n",
            "empty-ahead": f"refs/heads/main {head} refs/heads/main {base}\n",
            "multiple": (
                f"refs/heads/main {head} refs/heads/alpha {zero}\n"
                f"refs/heads/main {head} refs/heads/beta {zero}\n"
            ),
            "delete": f"(delete) {zero} refs/heads/gone {base}\n",
        }
        for form in ("jobs", "commands"):
            with self.subTest(form=form):
                self.write_push(form, ("verify",))
                for name, refs in scenarios.items():
                    for code in (0, 42):
                        with self.subTest(form=form, scenario=name, code=code):
                            result, events = self.run_push_hook(refs, code)
                            self.assertEqual(result.returncode, 1 if code else 0, result.stderr)
                            self.assertEqual(len(events), 1, (name, code, result.stderr))
                            event = events[0]
                            self.assertEqual(event["entry"], "verify")
                            self.assertEqual(event["argv"], ["origin", "remote path"])
                            self.assertEqual(event["stdin"], refs)
                            self.assertEqual(event["code"], code)
        for form_name, names, expected in (
            ("jobs", ("zeta", "alpha"), ["zeta", "alpha"]),
            ("commands", ("zeta", "alpha"), ["alpha", "zeta"]),
        ):
            with self.subTest(order=form_name):
                self.write_push(form_name, names)
                result, events = self.run_push_hook("")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([event["entry"] for event in events], expected)
                self.assertEqual([event["stdin"] for event in events], ["", ""])
        self.write_push("jobs", ("verify",))
        for excluded in ("verify", "local"):
            with self.subTest(excluded=excluded), patch.dict(os.environ, LEFTHOOK_EXCLUDE=excluded):
                result, events = self.run_push_hook("")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(events, [])

    def test_push_personal_filters_and_glob(self) -> None:
        self.setup_consumer()
        (self.project / "push_body.py").write_text(self.PUSH_BODY)
        self.push_base = self.entry.read_text()
        self.write_push("jobs", ("verify",))
        (self.project / "lefthook-local.yml").write_text(
            "pre-push:\n  jobs:\n    - name: personal\n      glob: '*.rs'\n"
            "      env:\n        BODY_NAME: personal\n"
            "      run: python3 push_body.py {1} {2}\n"
        )
        self.setup_task()
        self.call("git", "add", ".")
        self.call("git", "commit", "--no-verify", "-qm", "test: seed personal")
        seed = self.call("git", "rev-parse", "HEAD").strip()
        self.call("git", "remote", "add", "origin", str(self.home / "unused-origin.git"))
        self.call("git", "update-ref", "refs/remotes/origin/main", seed)
        self.call("git", "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self.call("git", "config", "branch.main.remote", "origin")
        self.call("git", "config", "branch.main.merge", "refs/heads/main")
        result, events = self.run_push_hook("")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(events, [])
        (self.project / "sample.txt").write_text("text\n")
        self.call("git", "add", "sample.txt")
        self.call("git", "commit", "--no-verify", "-qm", "test: changed text")
        result, events = self.run_push_hook("")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([event["entry"] for event in events], ["verify"])
        (self.project / "sample.rs").write_text("fn main() {}\n")
        self.call("git", "add", "sample.rs")
        self.call("git", "commit", "--no-verify", "-qm", "test: changed rust")
        result, events = self.run_push_hook("")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([event["entry"] for event in events], ["verify", "personal"])

    def push_preflight(self) -> tuple[int, str, str]:
        with patch.dict(os.environ, DEVBASE_ACTIVE_HOOK="pre-push"):
            result = subprocess.run(
                ["task", "--offline", "dev:hook-check"],
                cwd=self.project,
                capture_output=True,
                text=True,
                timeout=30,
            )
        return result.returncode, result.stdout.strip(), result.stderr

    def marker_push(self, form: str, extra: tuple[str, ...] = (), *, run: str | None = None) -> str:
        lines = ["pre-push:", "  commands:" if form == "commands" else "  jobs:"]
        if form == "jobs":
            lines.append("    - name: verify")
        else:
            lines.append("    verify:")
        lines.extend(("      env:", "        BODY_NAME: verify"))
        lines.extend(f"      {line}" for line in extra)
        lines.extend(("      run: >-", f"        {run or 'python3 push_body.py {1} {2}'}"))
        return "\n".join(lines) + "\n"

    def test_push_shell_parameters_and_file_templates(self) -> None:
        self.startup_push("jobs")
        shell_calls = self.project / "shell-calls"
        for form in ("jobs", "commands"):
            with self.subTest(form=form, kind="shell-parameter"):
                config = self.marker_push(
                    form,
                    run='echo "${profiles:-prod}" >> shell-calls && python3 push_body.py {1} {2}',
                )
                self.entry.write_text(self.push_base + config)
                code, flags, error = self.push_preflight()
                self.assertEqual((code, flags), (0, "--force"), error)
                shell_calls.unlink(missing_ok=True)
                result, events = self.run_push_hook("", code=42)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual([event["entry"] for event in events], ["verify"])
                self.assertEqual(events[0]["code"], 42)
                self.assertEqual(shell_calls.read_text(), "prod\n")
            templates = (
                (
                    "echo ${push_files} >> shell-calls && python3 push_body.py {1} {2}",
                    [],
                ),
                (
                    'echo "${staged_files}" >> shell-calls && python3 push_body.py {1} {2}',
                    [],
                ),
                (
                    "echo '${all_files}' >> shell-calls && python3 push_body.py {1} {2}",
                    ["verify"],
                ),
                (
                    "echo {files} >> shell-calls && python3 push_body.py {1} {2}",
                    [],
                ),
            )
            for index, (run, expected_entries) in enumerate(templates):
                with self.subTest(form=form, kind="file-template", index=index):
                    self.entry.write_text(self.push_base + self.marker_push(form, run=run))
                    code, flags, error = self.push_preflight()
                    self.assertEqual((code, flags), (0, ""), error)
                    shell_calls.unlink(missing_ok=True)
                    result, events = self.run_push_hook("")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual([event["entry"] for event in events], expected_entries)

    def test_conditional_and_unknown_push_groups_stay_native(self) -> None:
        self.startup_push("jobs")
        self.write_push("jobs", ("verify",))
        code, flags, error = self.push_preflight()
        self.assertEqual((code, flags), (0, "--force"), error)
        result, events = self.run_push_hook("")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([event["entry"] for event in events], ["verify"])
        variants = {
            "glob-command": (self.marker_push("commands", ("glob: '*.rs'",)), "", []),
            "skip-job": (self.marker_push("jobs", ("skip: true",)), "", []),
            "template-job": (
                self.marker_push(
                    "jobs", run="echo {push_files} >> shell-calls && python3 push_body.py {1} {2}"
                ),
                "",
                [],
            ),
            "group-option": (
                "pre-push:\n  exclude_tags: [local]\n  jobs:\n    - name: verify\n"
                "      env:\n        BODY_NAME: verify\n"
                "      run: python3 push_body.py {1} {2}\n",
                "",
                [],
            ),
            "visible-job-option": (self.marker_push("jobs", ("interactive: true",)), "", []),
            "visible-command-option": (self.marker_push("commands", ("timeout: 1s",)), "", []),
            "command-priority-visible": (
                self.marker_push("commands", ("priority: 1",)),
                "",
                [],
            ),
            "job-priority-omitted": (
                self.marker_push("jobs", ("priority: 1",)),
                "--force",
                ["verify"],
            ),
        }
        for name, (config, expected_flags, expected_entries) in variants.items():
            with self.subTest(name=name):
                self.entry.write_text(self.push_base + config)
                code, flags, error = self.push_preflight()
                self.assertEqual((code, flags), (0, expected_flags), error)
                result, events = self.run_push_hook("")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual([event["entry"] for event in events], expected_entries)

    def test_shared_stock_migration(self) -> None:
        self.require_native_migration_home()
        previous_umask = os.umask(0o022)
        try:
            self.setup_consumer(clone=True)
        finally:
            os.umask(previous_umask)
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: shared project")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        # Generate the previous stock files in an unrelated, disposable repository.
        legacy = self.home / "legacy"
        self.call("git", "init", "-q", str(legacy))
        names = ("pre-commit", "commit-msg", "pre-push")
        (legacy / "lefthook.yml").write_text(
            "".join(f"{n}:\n  jobs:\n    - run: echo ok\n" for n in names)
        )
        self.call("lefthook", "install", cwd=legacy)
        paths = [self.hook.with_name(name) for name in names]
        for path in paths:
            shutil.copy2(legacy / ".git/hooks" / path.name, path)
        originals = [p.read_bytes() for p in paths]
        before_hooks = [(p.read_bytes(), p.stat().st_mode, p.stat().st_ino) for p in paths]
        for name in (
            "lefthook.yml",
            "taskfile.yml",
            ".devbase/config.toml",
            ".devbase/manifest.json",
        ):
            target = linked / name
            alias = linked / "alias"
            original_bytes = target.read_bytes()
            alias.hardlink_to(target)
            for current in (self.project, linked):
                for mode in ("", "preview", "approve"):
                    with (
                        self.subTest(name=name, cwd=current, mode=mode),
                        patch.dict(os.environ, DEVBASE_HOOK_MIGRATION=mode),
                    ):
                        output = self.setup_task(cwd=current, fail=True)
                        self.assertIn(name, output)
                        if current == self.project or not name.startswith(".devbase/"):
                            self.assertIn(f"Incompatible shared worktree: {target}", output)
                        self.assertNotIn("Stock Lefthook wrapper", output)
                        self.assertFalse(list(self.hook.parent.glob("devbase-previous-*")))
                        self.assertEqual(
                            before_hooks,
                            [(p.read_bytes(), p.stat().st_mode, p.stat().st_ino) for p in paths],
                        )
                        self.assertTrue(alias.samefile(target))
                        self.assertEqual(target.read_bytes(), original_bytes)
            alias.unlink()
        for mode in ("preview", "approve"):
            for path, original in zip(paths, originals, strict=True):
                with self.subTest(mode=mode, hook=path.name):
                    changed = original.replace(b"call_lefthook()", b"# owner edit\ncall_lefthook()")
                    self.assertNotEqual(original, changed)
                    path.write_bytes(changed)
                    before = [(p.read_bytes(), p.stat().st_mode) for p in paths]
                    with (
                        patch.dict(os.environ, DEVBASE_HOOK_MIGRATION=mode),
                        self.assertRaisesRegex(ValueError, "approval cannot replace") as err,
                    ):
                        self.install()
                    self.assertIn(str(path), str(err.exception))
                    self.assertNotIn("owner edit", str(err.exception))
                    self.assertEqual(before, [(p.read_bytes(), p.stat().st_mode) for p in paths])
                    self.assertFalse(list(self.hook.parent.glob("devbase-previous-*")))
                    path.write_bytes(original)
        self.assertIn("preview", self.setup_task(fail=True))
        self.call("task", "--offline", "dev:hook-check", fail=True)
        with patch.dict(os.environ, DEVBASE_HOOK_MIGRATION="preview"):
            self.assertEqual(self.setup_task().count("migrate "), 3)
            self.assertEqual(self.setup_task(cwd=linked).count("migrate "), 3)
        self.assertEqual(originals, [p.read_bytes() for p in paths])
        with patch.dict(
            os.environ,
            DEVBASE_HOOK_MIGRATION="approve",
            DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
        ):
            sibling = linked / "taskfile.yml"
            sibling.unlink()
            for current in (self.project, linked):
                with self.assertRaisesRegex(ValueError, "missing, linked.*independent clone"):
                    devbase_hooks.run("install", current, ROOT, "main", "")
            sibling.symlink_to(self.project / sibling.name)
            for current in (self.project, linked):
                with self.assertRaisesRegex(ValueError, "missing, linked.*independent clone"):
                    devbase_hooks.run("install", current, ROOT, "main", "")
            sibling.unlink()
            sibling.write_text("version: '3'\n")
            self.assertIn(str(sibling), self.setup_task(fail=True))
            sibling.write_bytes((self.project / sibling.name).read_bytes())
            checkout = self.launcher.parents[1] / ".git"
            checkout.mkdir()
            self.assertIn(str(checkout.parent), self.setup_task(fail=True))
            checkout.rmdir()
            self.assertEqual(originals, [p.read_bytes() for p in paths])
            push = paths[-1]
            push.write_bytes(originals[-1] + b"# custom\n")
            self.assertIn(str(push), self.setup_task(fail=True))
            self.assertEqual(push.read_bytes(), originals[-1] + b"# custom\n")
            push.unlink()
            push.symlink_to(legacy / ".git/hooks/pre-push")
            self.assertIn(str(push), self.setup_task(fail=True))
            self.assertTrue(push.is_symlink())
            push.unlink()
            shutil.copy2(legacy / ".git/hooks/pre-push", push)
            self.assertEqual(originals, [p.read_bytes() for p in paths])
            self.setup_task()
        (backup,) = self.hook.parent.glob("devbase-previous-*")
        self.assertEqual(originals, [(backup / n).read_bytes() for n in names])
        for project in (self.project, linked):
            self.call("task", "--offline", "dev:hook-check", cwd=project)
            self.call("git", "commit", "--allow-empty", "-qm", "test: ready", cwd=project)
            self.call("git", "hook", "run", "pre-push", "--", "fixture", "remote", cwd=project)
            self.assertTrue((project / "calls").read_text().endswith("fixture remote\nverify\n"))

    def stock_hooks_fixture(self) -> tuple[list[Path], list[bytes], list[int]]:
        previous_umask = os.umask(0o022)
        try:
            self.setup_consumer(clone=True)
        finally:
            os.umask(previous_umask)
        legacy = self.home / "legacy-migration"
        self.call("git", "init", "-q", str(legacy))
        names = ("pre-commit", "commit-msg", "pre-push")
        (legacy / "lefthook.yml").write_text(
            "".join(f"{name}:\n  jobs:\n    - run: echo ok\n" for name in names)
        )
        self.call("lefthook", "install", cwd=legacy)
        paths = [self.hook.with_name(name) for name in names]
        for path in paths:
            shutil.copy2(legacy / ".git/hooks" / path.name, path)
        self.assertFalse(stat.S_IMODE(self.hook.parent.stat().st_mode) & 0o022)
        modes = [stat.S_IMODE(path.stat().st_mode) for path in paths]
        self.assertTrue(all(not mode & 0o022 for mode in modes))
        return paths, [path.read_bytes() for path in paths], modes

    def restore_stock_hooks(
        self, paths: list[Path], originals: list[bytes], modes: list[int]
    ) -> None:
        hooks = paths[0].parent
        for path, data, mode in zip(paths, originals, modes, strict=True):
            if path.exists() or path.is_symlink():
                path.unlink()
            path.write_bytes(data)
            path.chmod(mode)
        for backup in hooks.glob("devbase-previous-*"):
            shutil.rmtree(backup)
        for temporary in hooks.glob(".devbase-hook-*"):
            temporary.unlink()
        lock = hooks.parent / "devbase-setup.lock"
        if lock.exists():
            lock.rmdir()

    def assert_hook_backup(
        self,
        backup: Path,
        paths: list[Path],
        originals: list[bytes],
        modes: list[int],
    ) -> None:
        for path, data, mode in zip(paths, originals, modes, strict=True):
            saved = backup / path.name
            self.assertTrue(saved.is_file(), saved)
            self.assertFalse(saved.is_symlink())
            self.assertEqual(saved.read_bytes(), data)
            self.assertEqual(stat.S_IMODE(saved.stat().st_mode), mode)

    def crash_migration(
        self, point: str, index: int, marker: Path
    ) -> subprocess.CompletedProcess[str]:
        code = """
import os
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from scripts import devbase_hooks as hooks

project = Path(sys.argv[2])
point = sys.argv[3]
target_index = int(sys.argv[4])
marker = Path(sys.argv[5])
managed = {"pre-commit", "commit-msg", "pre-push"}
real_replace = os.replace
calls = 0

def replacing(source, destination):
    global calls
    if Path(destination).name in managed:
        calls += 1
        with marker.open("a", encoding="utf-8") as stream:
            stream.write(Path(destination).name + "\\n")
        if calls == target_index:
            if point == "before":
                os._exit(79)
            real_replace(source, destination)
            os._exit(79)
    return real_replace(source, destination)

os.replace = replacing
hooks.run("install", project, Path(sys.argv[1]), "main", "")
"""
        marker.unlink(missing_ok=True)
        env = os.environ.copy()
        env.update(
            DEVBASE_HOOK_MIGRATION="approve",
            DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
        )
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                code,
                str(ROOT),
                str(self.project),
                point,
                str(index),
                str(marker),
            ],
            cwd=self.project,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_interrupted_migration_preserves_active_hooks_and_retries(self) -> None:
        self.require_native_migration_home()
        paths, originals, modes = self.stock_hooks_fixture()
        hooks = self.hook.parent
        lock = self.project / ".git/devbase-setup.lock"
        marker = self.home / "migration-switches"
        seen = set()
        for point in ("before", "after"):
            for index in (1, 2, 3):
                with self.subTest(point=point, index=index):
                    self.restore_stock_hooks(paths, originals, modes)
                    result = self.crash_migration(point, index, marker)
                    self.assertEqual(result.returncode, 79, result.stdout + result.stderr)
                    calls = marker.read_text().splitlines()
                    self.assertEqual(len(calls), index)
                    seen.add(calls[-1])
                    switched = set(calls[:-1])
                    if point == "after":
                        switched.add(calls[-1])
                    self.assertTrue(lock.is_dir())
                    for path, old_data in zip(paths, originals, strict=True):
                        self.assertTrue(path.is_file(), path)
                        self.assertFalse(path.is_symlink())
                        self.assertTrue(os.access(path, os.X_OK), path)
                        expected = (
                            devbase_hooks._wrapper(path.name) if path.name in switched else old_data
                        )
                        self.assertEqual(path.read_bytes(), expected)
                    backups = list(hooks.glob("devbase-previous-*"))
                    self.assertEqual(len(backups), 1)
                    self.assert_hook_backup(backups[0], paths, originals, modes)
                    snapshot = [(p.read_bytes(), p.stat().st_mode) for p in paths]
                    with (
                        patch.dict(
                            os.environ,
                            DEVBASE_HOOK_MIGRATION="approve",
                            DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
                        ),
                        self.assertRaisesRegex(ValueError, "Review concurrent hook installation"),
                    ):
                        self.install()
                    self.assertEqual(snapshot, [(p.read_bytes(), p.stat().st_mode) for p in paths])
                    self.assertEqual(backups, list(hooks.glob("devbase-previous-*")))
                    lock.rmdir()
                    with patch.dict(
                        os.environ,
                        DEVBASE_HOOK_MIGRATION="approve",
                        DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
                    ):
                        self.install()
                    for path in paths:
                        self.assertFalse(path.is_symlink())
                        self.assertEqual(path.read_bytes(), devbase_hooks._wrapper(path.name))
                        self.assertTrue(os.access(path, os.X_OK))
                    self.assert_hook_backup(backups[0], paths, originals, modes)
                    with patch.dict(
                        os.environ, DEVBASE_HOOK_MIGRATION="", DEVBASE_HOOK_MAINTENANCE=""
                    ):
                        self.install()
                    for path in paths:
                        self.assertEqual(path.read_bytes(), devbase_hooks._wrapper(path.name))
        self.assertEqual(seen, {"pre-commit", "commit-msg", "pre-push"})

    def test_started_migration_exception_retains_lock_until_owner_review(self) -> None:
        self.require_native_migration_home()
        paths, originals, modes = self.stock_hooks_fixture()
        hooks = self.hook.parent
        lock = self.project / ".git/devbase-setup.lock"
        real_replace = os.replace
        calls = 0

        def fail_second(source, destination):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError(errno.EIO, "simulated input/output error")
            return real_replace(source, destination)

        with (
            patch.object(devbase_hooks.os, "replace", side_effect=fail_second),
            patch.dict(
                os.environ,
                DEVBASE_HOOK_MIGRATION="approve",
                DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
            ),
            self.assertRaisesRegex(ValueError, "setup lock is retained") as error,
        ):
            self.install()
        self.assertEqual(calls, 2)
        self.assertIn(str(lock), str(error.exception))
        self.assertIn("verify that no hook installer", str(error.exception))
        self.assertTrue(lock.is_dir())
        self.assertEqual(
            [path.read_bytes() for path in paths],
            [devbase_hooks._wrapper("pre-commit"), originals[1], originals[2]],
        )
        self.assertTrue(all(os.access(path, os.X_OK) for path in paths))
        self.assertFalse(list(hooks.glob(".devbase-hook-*")))
        backups = list(hooks.glob("devbase-previous-*"))
        self.assertEqual(len(backups), 1)
        self.assert_hook_backup(backups[0], paths, originals, modes)
        snapshot = [(path.read_bytes(), path.stat().st_mode) for path in paths]
        with (
            patch.dict(
                os.environ,
                DEVBASE_HOOK_MIGRATION="approve",
                DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
            ),
            self.assertRaisesRegex(ValueError, "Review concurrent hook installation"),
        ):
            self.install()
        self.assertEqual(snapshot, [(path.read_bytes(), path.stat().st_mode) for path in paths])
        self.assertEqual(backups, list(hooks.glob("devbase-previous-*")))
        self.assertTrue(lock.is_dir())
        lock.rmdir()
        with patch.dict(
            os.environ,
            DEVBASE_HOOK_MIGRATION="approve",
            DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
        ):
            self.install()
        self.assertFalse(lock.exists())
        self.assert_hook_backup(backups[0], paths, originals, modes)
        for path in paths:
            self.assertEqual(path.read_bytes(), devbase_hooks._wrapper(path.name))
            self.assertTrue(os.access(path, os.X_OK))

    def test_migration_refuses_unverified_trusted_stock_binary_path(self) -> None:
        paths, _, modes = self.stock_hooks_fixture()
        hooks = self.hook.parent
        lock = self.project / ".git/devbase-setup.lock"
        commit_msg = paths[1]
        original = commit_msg.read_bytes()
        binaries = re.findall(
            rb"/[a-zA-Z0-9_./+-]+/installs/(?:aqua-evilmartians-)?lefthook/"
            rb"2\.3\.3/lefthook_2\.3\.3_Linux_x86_64",
            original,
        )
        self.assertEqual(len(binaries), 2)
        self.assertEqual(binaries[0], binaries[1])
        custom = b"/owner-custom/installs/lefthook/2.3.3/lefthook_2.3.3_Linux_x86_64"
        changed = original.replace(binaries[0], custom)
        self.assertNotEqual(changed, original)
        commit_msg.write_bytes(changed)
        commit_msg.chmod(modes[1])
        self.assertTrue(devbase_hooks._stock_data(commit_msg, changed))
        snapshot = [(path.read_bytes(), path.stat().st_mode) for path in paths]
        with (
            patch.dict(
                os.environ,
                DEVBASE_HOOK_MIGRATION="approve",
                DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
            ),
            self.assertRaisesRegex(
                ValueError, "does not reference the verified pinned Lefthook 2.3.3 binary path"
            ) as error,
        ):
            self.install()
        self.assertIn(str(commit_msg), str(error.exception))
        self.assertEqual(snapshot, [(path.read_bytes(), path.stat().st_mode) for path in paths])
        self.assertFalse(list(hooks.glob("devbase-previous-*")))
        self.assertFalse(lock.exists())

    def test_filesystem_magic_allowlist_is_deterministic(self) -> None:
        hooks = self.hook.parent
        for magic in devbase_hooks.LOCAL_HOOK_FILESYSTEMS:
            with (
                self.subTest(allowed_magic=hex(magic)),
                patch.object(devbase_hooks, "_filesystem_magic", return_value=magic),
            ):
                devbase_hooks._require_supported_hooks_filesystem(hooks)
        for magic in (0x6969, 0xFF534D42, 0x65735546, 0x794C7630, 0x12345678):
            with (
                self.subTest(refused_magic=hex(magic)),
                patch.object(devbase_hooks, "_filesystem_magic", return_value=magic),
                self.assertRaisesRegex(
                    ValueError, re.escape(f"unverified filesystem for {hooks}: f_type {magic:#x}")
                ),
            ):
                devbase_hooks._require_supported_hooks_filesystem(hooks)

    def test_native_migration_base_rejects_overlay_and_noexec_tmpfs(self) -> None:
        overlay = self.home / "overlay"
        noexec = self.home / "noexec-tmpfs"
        fallback = self.home / "fallback"
        for path in (overlay, noexec, fallback):
            path.mkdir()
        noexec_root = noexec.resolve()

        def magic(path: Path) -> int:
            if path == overlay:
                return 0x794C7630
            if path in (noexec, fallback):
                return 0x01021994
            return 0x12345678

        def access(path: Path, mode: int) -> bool:
            candidate = Path(path)
            if mode == os.X_OK and candidate.name == "probe":
                return not candidate.resolve().is_relative_to(noexec_root)
            return True

        self.assertIsNone(
            _select_native_migration_base([overlay, noexec], magic_for=magic, access=access)
        )
        self.assertEqual(
            _select_native_migration_base(
                [overlay, noexec, fallback], magic_for=magic, access=access
            ),
            fallback,
        )

    def test_replacement_uses_an_available_supported_filesystem(self) -> None:
        self.require_native_migration_home()
        hooks = self.home / "replacement-hooks"
        hooks.mkdir()
        hooks.chmod(0o755)
        devbase_hooks._require_supported_hooks_filesystem(hooks)
        hook = hooks / "pre-commit"
        hook.write_bytes(b"#!/bin/sh\nexit 0\n")
        hook.chmod(0o755)
        data, mode, identity = devbase_hooks._read_owned_hook_file(hook, executable=True)
        expected = b"#!/bin/sh\nexit 1\n"
        devbase_hooks._atomic_replace_hook(hook, expected, data, mode, identity)
        self.assertEqual(hook.read_bytes(), expected)
        self.assertTrue(stat.S_IMODE(hook.stat().st_mode) & stat.S_IXUSR)

    def test_migration_refuses_without_confirmation_ownership_lock_or_platform(self) -> None:
        paths, originals, modes = self.stock_hooks_fixture()
        hooks = self.hook.parent
        lock = self.project / ".git/devbase-setup.lock"

        def assert_unchanged() -> None:
            for path, data, mode in zip(paths, originals, modes, strict=True):
                self.assertFalse(path.is_symlink())
                self.assertEqual(path.read_bytes(), data)
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), mode)
            self.assertFalse(list(hooks.glob("devbase-previous-*")))
            self.assertFalse(lock.exists())

        with (
            patch.dict(os.environ, DEVBASE_HOOK_MIGRATION="approve", DEVBASE_HOOK_MAINTENANCE=""),
            self.assertRaisesRegex(ValueError, "confirmed maintenance window"),
        ):
            self.install()
        assert_unchanged()
        with (
            patch.dict(
                os.environ,
                DEVBASE_HOOK_MIGRATION="approve",
                DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
            ),
            patch.object(devbase_hooks, "_filesystem_magic", return_value=0xEF53),
        ):
            lock.mkdir()
            with self.assertRaisesRegex(ValueError, "Review concurrent hook installation"):
                self.install()
            lock.rmdir()
            assert_unchanged()
            hooks_mode = stat.S_IMODE(hooks.stat().st_mode)
            for mask in (0o020, 0o002):
                with self.subTest(directory_mask=oct(mask)):
                    hooks.chmod(hooks_mode | mask)
                    try:
                        with self.assertRaisesRegex(ValueError, "Unsafe Git hooks directory"):
                            self.install()
                        self.assertFalse(lock.exists())
                        self.assertFalse(list(hooks.glob("devbase-previous-*")))
                    finally:
                        hooks.chmod(hooks_mode)
            commit_msg = paths[1]
            for mask in (0o020, 0o002):
                with self.subTest(file_mask=oct(mask)):
                    commit_msg.chmod(modes[1] | mask)
                    try:
                        with self.assertRaisesRegex(ValueError, "group or other users can write"):
                            self.install()
                        self.assertFalse(lock.exists())
                        self.assertEqual(commit_msg.read_bytes(), originals[1])
                    finally:
                        commit_msg.chmod(modes[1])
            alias = commit_msg.with_name("commit-msg-alias")
            os.link(commit_msg, alias)
            try:
                with self.assertRaisesRegex(ValueError, "exactly one hard link"):
                    self.install()
                self.assertFalse(lock.exists())
                self.assertEqual(commit_msg.read_bytes(), originals[1])
            finally:
                alias.unlink()
            for magic in (0x6969, 0xFF534D42, 0x65735546, 0x794C7630, 0x12345678):
                with (
                    self.subTest(filesystem_magic=hex(magic)),
                    patch.object(devbase_hooks, "_filesystem_magic", return_value=magic),
                    self.assertRaisesRegex(ValueError, "unverified filesystem"),
                ):
                    self.install()
                assert_unchanged()
            with (
                patch.object(devbase_hooks.sys, "platform", "win32"),
                self.assertRaisesRegex(ValueError, "requires tested Linux x86-64"),
            ):
                self.install()
            assert_unchanged()
            uname = type("Uname", (), {"machine": "aarch64"})()
            with (
                patch.object(devbase_hooks.sys, "platform", "linux"),
                patch.object(devbase_hooks.os, "uname", return_value=uname),
                self.assertRaisesRegex(ValueError, "requires tested Linux x86-64"),
            ):
                self.install()
            assert_unchanged()

    def test_missing_hook_publication_preserves_foreign_file(self) -> None:
        commit_msg = self.hook.with_name("commit-msg")
        if commit_msg.exists() or commit_msg.is_symlink():
            commit_msg.unlink()
        expected = devbase_hooks._wrapper("commit-msg")
        real_link = os.link

        def foreign_link(source, destination, *args, **kwargs):
            foreign = Path(destination)
            foreign.write_text("foreign first install\n")
            foreign.chmod(0o755)
            return real_link(source, destination, *args, **kwargs)

        with (
            patch.object(devbase_hooks.os, "link", side_effect=foreign_link),
            self.assertRaisesRegex(ValueError, "Missing or conflicting"),
        ):
            devbase_hooks._check_file(commit_msg, expected, install=True, executable=True)
        self.assertEqual(commit_msg.read_text(), "foreign first install\n")
        self.assertEqual(stat.S_IMODE(commit_msg.stat().st_mode) & 0o111, 0o111)

    def test_target_change_during_native_migration_preserves_foreign_file(self) -> None:
        self.require_native_migration_home()
        paths, originals, modes = self.stock_hooks_fixture()
        hooks = self.hook.parent
        commit_msg = paths[1]
        real_backup = devbase_hooks._backup_stock_hook

        def backup_then_change(backup, path, data, mode):
            real_backup(backup, path, data, mode)
            if path.name == "commit-msg":
                path.write_text("foreign edit during migration\n")
                path.chmod(0o755)

        with (
            patch.object(devbase_hooks, "_backup_stock_hook", side_effect=backup_then_change),
            patch.dict(
                os.environ,
                DEVBASE_HOOK_MIGRATION="approve",
                DEVBASE_HOOK_MAINTENANCE="all-git-stopped",
            ),
            self.assertRaisesRegex(ValueError, "Hook changed during migration"),
        ):
            self.install()
        self.assertEqual(commit_msg.read_text(), "foreign edit during migration\n")
        self.assertTrue(os.access(commit_msg, os.X_OK))
        self.assertTrue((self.project / ".git/devbase-setup.lock").is_dir())
        backups = list(hooks.glob("devbase-previous-*"))
        self.assertEqual(len(backups), 1)
        self.assert_hook_backup(backups[0], paths, originals, modes)

    def test_clone_dispatch_and_verify(self) -> None:
        runtime = self.setup_consumer(clone=True)
        git = ("git", "hook", "run")
        self.call(*git, "pre-push", "--", "fixture", "unchanged")
        calls = self.project / "calls"
        self.assertEqual(calls.read_text(), "fixture unchanged\nverify\n")
        calls.unlink()
        original = self.entry.read_text()
        self.entry.write_text(original.replace("use_stdin: true", "glob: '*.rs'"))
        self.call(*git, "pre-push", "--", "fixture", "filtered")
        self.assertFalse(calls.exists())
        self.entry.write_text(original)
        self.call("git", "add", ".devbase")
        self.call("git", "commit", "-qm", "test: adopt DevBase")
        message = self.project / "message file"
        message.write_text("test: accept\n")
        self.call(*git, "commit-msg", "--", message.name)
        message.write_text("reject\n")
        self.call(*git, "commit-msg", "--", message.name, fail=True)
        refs = self.project / "refs"
        refs.write_text(
            "refs/heads/main "
            + self.call("git", "rev-parse", "HEAD").strip()
            + " refs/heads/main "
            + "0" * 40
            + "\n"
        )
        push = (*git, f"--to-stdin={refs}", "pre-push", "--", "fixture", "remote path")
        self.call(*push)
        (self.project / "reject").touch()
        self.call(*push, fail=True)
        with patch.dict(os.environ, DEVBASE_ACTIVE_HOOK="pre-push"):
            self.assertIn("Recursive", self.call(*push, fail=True))
        check = ("task", "--offline", "dev:hook-check")
        for name in ("pre-commit", "commit-msg", "pre-push"):
            path = self.hook.with_name(name)
            original = path.read_bytes()
            path.unlink()
            self.assertIn(name, self.call(*check, fail=True))
            path.write_bytes(original + b"# changed\n")
            path.chmod(0o755)
            self.assertIn(name, self.call(*check, fail=True))
            path.write_bytes(original)
            path.chmod(0o644)
            self.assertIn(name, self.call(*check, fail=True))
            path.chmod(0o755)
        self.call(*check)
        shutil.rmtree(runtime)
        self.call(*push, fail=True)
        self.assertEqual(
            (self.project / "calls").read_text(),
            "project\nmessage\nmessage\nmessage\n"
            + ("fixture remote path\n" + refs.read_text() + "verify\n") * 2,
        )

    def test_linked_worktree_empty_commit_and_direct_guard(self) -> None:
        runtime = self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: create project")
        self.assertEqual((self.project / "calls").read_text(), "project\n")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        commit = ("git", "commit", "--allow-empty", "-qm", "test: empty")
        self.call(*commit, cwd=linked)
        self.launcher.unlink()
        self.assertIn("dev:setup", self.call(*commit, cwd=linked, fail=True))
        (linked / "sample").write_text("staged")
        self.call("git", "add", "sample", cwd=linked)
        self.call("lefthook", "run", "pre-commit", cwd=linked, fail=True)
        self.launcher.write_text("pre-commit:\n  jobs:\n    - run: touch unexpected\n")
        self.call("git", "hook", "run", "pre-commit", cwd=linked, fail=True)
        self.assertFalse((linked / "unexpected").exists())
        with self.assertRaises(ValueError):
            self.install()
        self.launcher.unlink()
        self.launcher.symlink_to(runtime / devbase_hooks.REMOTE)
        self.call(*commit, fail=True)
        self.launcher.unlink()
        self.install()
        shutil.rmtree(runtime)
        self.call(*commit, fail=True)

    def test_verbose_hook_inspection(self) -> None:
        with patch.dict(os.environ, LEFTHOOK_VERBOSE="1"):
            self.setup_consumer(clone=True)
        hook = ("git", "hook", "run", "pre-commit")
        path = self.project / "verbose.sh"
        calls = self.project / "calls"
        self.entry.write_text(
            self.entry.read_text().replace(
                "echo project >> calls", "echo ${LEFTHOOK_VERBOSE:-off} >> calls"
            )
        )
        for verbose in ("off", "1"):
            with self.subTest(verbose=verbose), patch.dict(os.environ):
                if verbose == "1":
                    os.environ["LEFTHOOK_VERBOSE"] = verbose
                self.assertEqual(self.call("git", "diff", "--cached", "--name-only"), "")
                self.call("task", "--offline", "dev:hook-check")
                self.call(*hook)
                self.assertFalse(calls.exists())
                path.write_text("echo valid\n")
                self.call("git", "add", path.name)
                output = self.call(*hook)
                self.assertEqual("[lefthook] git:" in output, verbose == "1")
                path.write_text("echo  invalid\n")
                self.call("git", "add", path.name)
                self.assertIn("echo invalid", self.call(*hook, fail=True))
                self.assertEqual(calls.read_text().splitlines(), [verbose] * 2)
                calls.unlink()
                self.call("git", "reset", "-q", "--", path.name)
        with patch.dict(os.environ, LEFTHOOK_VERBOSE="1"):
            self.entry.write_text(self.entry.read_text().replace("devbase-guard", "wrong-guard"))
            self.assertIn("invalid Lefthook job devbase-guard", self.call(*hook, fail=True))
            self.assertFalse(calls.exists())

    def test_invalid_lefthook_dump(self) -> None:
        self.setup_consumer(clone=True)
        binary = self.home / "lefthook"
        with patch.dict(os.environ, PATH=f"{self.home}:{os.environ['PATH']}", LEFTHOOK_VERBOSE="1"):
            for output, code, message in (
                ("trace {}", 0, "Invalid JSON from lefthook dump"),
                ("{", 0, "Invalid JSON from lefthook dump"),
                ("[]", 0, "Expected a JSON object from lefthook dump"),
                ("{}", 1, "Cannot load project Lefthook configuration"),
            ):
                binary.write_text(
                    "#!/bin/sh\n"
                    'test "$*" = "dump --format json" || exit 2\n'
                    'test -z "${LEFTHOOK_VERBOSE+x}" || exit 3\n'
                    f"echo fixture-diagnostic >&2\necho '{output}'\nexit {code}\n"
                )
                binary.chmod(0o755)
                error = self.call("git", "hook", "run", "pre-commit", fail=True)
                self.assertIn(message, error)
                self.assertIn("fixture-diagnostic", error)
                self.assertNotIn("trace {}", error)
                self.assertFalse((self.project / "calls").exists())

    def test_bound_git_index_and_cold_task_cache(self) -> None:
        self.setup_consumer()
        self.entry.write_text(self.entry.read_text().replace(">> calls", '>> "$HOME/calls"'))
        (self.project / "lefthook-local.yml").write_text(
            'pre-commit:\n  jobs:\n    - name: personal\n      run: echo local >> "$HOME/local-calls"\n'
        )
        git = self.project / ".git"
        os.environ.update(
            GIT_DIR=str(git),
            GIT_WORK_TREE=str(self.project),
            GIT_COMMON_DIR=str(git),
            GIT_INDEX_FILE=str(git / "alternate"),
            GIT_OBJECT_DIRECTORY=str(git / "objects"),
        )
        hook = ("git", "hook", "run", "pre-commit")
        path = self.project / "test file.sh"
        path.write_text("echo  test\n")
        self.call("git", "add", path.name)
        path.write_text("echo test\n")
        with patch.dict(os.environ, LEFTHOOK_EXCLUDE="shfmt"):
            self.assertIn("echo test", self.call(*hook, fail=True))
        with patch.dict(os.environ, LEFTHOOK_EXCLUDE="devbase-staged"):
            self.assertIn("Do not exclude", self.call(*hook, fail=True))
        self.call("git", "add", path.name)
        self.call(*hook)
        self.assertEqual((self.home / "calls").read_text(), "project\nproject\n")
        self.assertEqual((self.home / "local-calls").read_text(), "local\nlocal\n")
        config = self.project / ".devbase/config.toml"
        original = config.read_bytes()
        config.write_text("[invalid")
        self.call(*hook, fail=True)
        config.write_bytes(original)
        os.environ["TASK_REMOTE_CACHE_DIR"] = str(self.home / "cold")
        self.call(*hook, fail=True)

    def test_missing_destinations_and_deletions(self) -> None:
        self.setup_consumer("docs.ryl")
        for name in ("removed.yml", "old.yml"):
            (self.project / name).write_text("value: true\n")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed files")
        self.call("git", "rm", "removed.yml")
        self.call("git", "mv", "old.yml", "new name.yml")
        hook = ("git", "hook", "run", "pre-commit")
        self.call(*hook)
        (self.project / "new name.yml").unlink()
        for name in ("second.yml", "present.yml"):
            (self.project / name).write_text("value: true\n")
            self.call("git", "add", name)
        (self.project / "second.yml").unlink()
        for command in (hook, ("task", "--offline", "dev:staged")):
            output = self.call(*command, fail=True)
            for name in ("new name.yml", "second.yml"):
                self.assertIn(f"Missing staged working copy: {name}", output)
            self.assertNotIn("removed.yml", output)

    def test_split_project_and_yaml_on_linked_index(self) -> None:
        self.setup_consumer("docs.ryl")
        self.entry.write_text(
            ENTRY + "    - name: check-script\n      glob: '*.txt'\n"
            "      run: test -x {staged_files} && grep -qx good {staged_files}\n"
        )
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed worktree")
        linked = self.home / "other worktree"
        self.call("git", "worktree", "add", "-qb", "other", str(linked))
        index = self.home / "active"
        default = Path(
            self.call(
                "git", "rev-parse", "--path-format=absolute", "--git-path", "index", cwd=linked
            ).strip()
        )
        shutil.copyfile(default, index)
        original = default.read_bytes()
        os.environ["GIT_INDEX_FILE"] = str(index)
        for name, good, bad in (
            ("two words.txt", "good\n", "bad\n"),
            ("sample.yml", "value: true\n", "value: [\n"),
        ):
            path = linked / name
            for invalid in (True, False):
                path.write_text(bad if invalid else good)
                path.chmod(0o755)
                self.call("git", "add", name, cwd=linked)
                before = index.read_bytes()
                path.write_text(good if invalid else bad)
                path.chmod(0o644)
                self.call("git", "hook", "run", "pre-commit", cwd=linked, fail=invalid)
                self.assertEqual(index.read_bytes(), before)
                self.assertEqual(default.read_bytes(), original)
                self.assertEqual(path.read_text(), good if invalid else bad)
                self.assertFalse(os.access(path, os.X_OK))
            self.call("git", "rm", "-f", name, cwd=linked)

    def test_native_stage_fixed(self) -> None:
        self.setup_consumer()
        self.entry.write_text(
            ENTRY + "    - name: fix\n      glob: '*.txt'\n      stage_fixed: true\n"
            "      run: sed -i s/bad/good/ {staged_files}\n"
        )
        path = self.project / "sample.txt"
        seed = "start\n1\n2\n3\n4\n5\nend\n"
        path.write_text(seed)
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed project")
        path.write_text(seed.replace("start", "bad"))
        self.call("git", "add", path.name)
        path.write_text(path.read_text().replace("end", "local"))
        self.call("git", "hook", "run", "pre-commit")
        fixed = seed.replace("start", "good")
        self.assertEqual(self.call("git", "show", ":sample.txt"), fixed)
        self.assertEqual(path.read_text(), fixed.replace("end", "local"))

    def test_split_tombi_before_first_commit(self) -> None:
        self.setup_consumer("docs.tombi")
        path = self.project / "nested/two words.toml"
        path.parent.mkdir()
        good = "answer = 42\n"
        for bad in ("answer=42\n", "answer = [\n"):
            for invalid in (True, False):
                path.write_text(bad if invalid else good)
                self.call("git", "add", str(path))
                path.write_text(good if invalid else bad)
                for command in (
                    ("git", "hook", "run", "pre-commit"),
                    ("task", "--offline", "dev:staged"),
                ):
                    self.call(*command, fail=invalid)
                    self.assertEqual(path.read_text(), good if invalid else bad)
                    self.assertEqual(
                        self.call("git", "show", ":nested/two words.toml"), bad if invalid else good
                    )

    def test_locked_tombi_jobs_after_main_advances(self) -> None:
        self.setup_consumer("docs.tombi")
        upstream = self.home / "upstream"
        (upstream / "templates/hooks/docs.tombi.yml").write_text("invalid\n")
        self.call("git", "commit", "-qam", "test: advance main", cwd=upstream)
        path = self.project / "nested/two words/example.toml"
        path.parent.mkdir(parents=True)
        path.write_text("answer=42\n")
        self.call("git", "add", str(path))
        original = self.entry.read_text()
        for matcher in ("", "glob_matcher: doublestar\n"):
            self.entry.write_text(matcher + original)
            self.call("git", "add", "lefthook.yml")
            output = self.call("git", "hook", "run", "pre-commit", fail=True)
            self.assertEqual(output.count("is not formatted"), 1, output)

    def snapshot_tree(self, directory: Path) -> dict[str, tuple]:
        result = {}
        if not directory.exists():
            return result
        for path in sorted(directory.iterdir(), key=lambda item: item.name):
            if path.is_symlink():
                result[path.name] = ("link", os.readlink(path))
            elif path.is_dir():
                result[path.name] = ("dir",)
            elif path.is_file():
                info = path.stat()
                try:
                    data = path.read_bytes()
                except OSError:
                    data = None
                result[path.name] = (data, info.st_mode, info.st_ino)
        return result

    def snapshot_launcher(self) -> bytes | None:
        return self.launcher.read_bytes() if self.launcher.exists() else None

    def test_personal_group_mismatch_refuses_and_blocks_hook_check(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        local = self.project / "lefthook-local.yml"
        local.write_text(
            "pre-push:\n  jobs:\n    - name: personal-push\n      run: touch hook-executed\n"
        )
        hooks = self.project / ".git/hooks"
        hooks_before = self.snapshot_tree(hooks)
        launcher_before = self.snapshot_launcher()
        output = self.setup_task(fail=True)
        self.assertIn(str(linked), output)
        self.assertIn("expected hook groups", output)
        self.assertIn("pre-push", output)
        self.assertIn(str(local), output)
        self.assertFalse((self.project / "hook-executed").exists())
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        output = self.call("task", "--offline", "dev:hook-check", cwd=linked, fail=True)
        self.assertIn(str(local), output)
        self.assertIn("expected hook groups", output)
        self.assertFalse((self.project / "hook-executed").exists())
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        local.unlink()
        self.setup_task()
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())

    def test_shared_relative_and_worktree_hooks_path_refuse(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        hooks = self.project / ".git/hooks"
        user_hook = hooks / "post-checkout"
        user_hook.write_text("#!/bin/sh\necho preserved\n")
        user_hook.chmod(0o755)
        hooks_before = self.snapshot_tree(hooks)
        launcher_before = self.snapshot_launcher()
        self.call("git", "config", "core.hooksPath", ".git/hooks")
        output = self.setup_task(fail=True)
        self.assertIn(str(linked), output)
        self.assertIn("Incompatible shared worktree", output)
        self.assertIn("core.hooksPath", output)
        self.assertIn(".git/hooks", output)
        self.assertIn(".git/config", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        output = self.call("task", "--offline", "dev:hook-check", fail=True)
        self.assertIn(str(linked), output)
        self.assertIn("core.hooksPath", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        self.call("git", "config", "--unset", "core.hooksPath")
        self.call("git", "config", "extensions.worktreeConfig", "true")
        custom = self.home / "worktree-hooks"
        self.call("git", "config", "--worktree", "core.hooksPath", str(custom), cwd=linked)
        output = self.setup_task(fail=True)
        self.assertIn(str(linked), output)
        self.assertIn(str(custom), output)
        self.assertIn("worktree", output)
        self.assertIn("core.hooksPath", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())

    def test_extra_known_wrappers_refuse_without_removal(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        hooks = self.project / ".git/hooks"
        launcher_before = self.snapshot_launcher()
        extra = hooks / "pre-push"
        extra.write_bytes(devbase_hooks._wrapper("pre-push"))
        extra.chmod(0o755)
        hooks_before = self.snapshot_tree(hooks)
        output = self.call("task", "--offline", "dev:hook-check", fail=True)
        self.assertIn(str(extra), output)
        self.assertIn("Unexpected known DevBase Git hook wrapper", output)
        self.assertIn("pre-push", output)
        self.assertIn("preserve it for owner review", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        output = self.setup_task(fail=True)
        self.assertIn(str(extra), output)
        self.assertIn("Unexpected known DevBase Git hook wrapper", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        extra.unlink()
        legacy = self.home / "legacy"
        legacy.mkdir()
        (legacy / "lefthook.yml").write_text(
            "no_auto_install: true\ncommit-msg:\n  jobs:\n    - run: echo ok\n"
        )
        self.call("git", "init", "-qb", "main", cwd=legacy)
        self.call("lefthook", "install", cwd=legacy)
        stock = hooks / "commit-msg"
        shutil.copy2(legacy / ".git/hooks/commit-msg", stock)
        hooks_before = self.snapshot_tree(hooks)
        output = self.call("task", "--offline", "dev:hook-check", fail=True)
        self.assertIn(str(stock), output)
        self.assertIn("Unexpected known stock Lefthook Git hook wrapper", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        output = self.setup_task(fail=True)
        self.assertIn(str(stock), output)
        self.assertIn("Unexpected known stock Lefthook Git hook wrapper", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())

    def test_single_project_compatible_preserves_user_hook(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed single")
        hooks = self.project / ".git/hooks"
        custom = hooks / "post-checkout"
        custom.write_text("#!/bin/sh\necho user\n")
        custom.chmod(0o755)
        custom_before = self.snapshot_tree(hooks)["post-checkout"]
        local = self.project / "lefthook-local.yml"
        local.write_text(
            "pre-push:\n  jobs:\n    - name: personal-push\n      run: echo personal\n"
        )
        self.setup_task()
        after_first = self.snapshot_tree(hooks)
        launcher_first = self.snapshot_launcher()
        self.assertIn("pre-push", after_first)
        self.assertEqual(after_first["post-checkout"], custom_before)
        self.setup_task()
        self.assertEqual(after_first, self.snapshot_tree(hooks))
        self.assertEqual(launcher_first, self.snapshot_launcher())
        self.call("task", "--offline", "dev:hook-check")

    def test_compatible_shared_repeat_preserves_user_events(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        hooks = self.project / ".git/hooks"
        custom = hooks / "post-commit"
        custom.write_text("#!/bin/sh\necho user event\n")
        custom.chmod(0o755)
        custom_before = self.snapshot_tree(hooks)["post-commit"]
        self.setup_task()
        after = self.snapshot_tree(hooks)
        launcher_after = self.snapshot_launcher()
        self.assertEqual(after["post-commit"], custom_before)
        self.setup_task(cwd=linked)
        self.assertEqual(after, self.snapshot_tree(hooks))
        self.assertEqual(launcher_after, self.snapshot_launcher())
        self.call("task", "--offline", "dev:hook-check", cwd=linked)

    def test_conflicting_launcher_and_expected_hook_refuse_before_write(self) -> None:
        self.setup_consumer(clone=True)
        hooks = self.project / ".git/hooks"
        cache = self.launcher.parents[1]
        shutil.rmtree(cache)
        custom = hooks / "commit-msg"
        custom.write_text("#!/bin/sh\nexit 1\n")
        custom.chmod(0o755)
        hooks_before = self.snapshot_tree(hooks)
        with patch.dict(os.environ, DEVBASE_HOOK_MIGRATION="preview"):
            output = self.setup_task(fail=True)
        self.assertIn("Unrecognized or unsafe Git hook", output)
        self.assertIn(str(custom), output)
        self.assertFalse(self.launcher.exists())
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.launcher.parent.mkdir(parents=True)
        self.launcher.write_text("conflicting launcher\n")
        wrong = self.launcher.read_bytes()
        launcher_mtime = self.launcher.stat().st_mtime_ns
        output = self.setup_task(fail=True)
        self.assertIn("Missing or conflicting", output)
        self.assertIn(str(self.launcher), output)
        self.assertEqual(wrong, self.launcher.read_bytes())
        self.assertEqual(launcher_mtime, self.launcher.stat().st_mtime_ns)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))

    def test_race_between_preflight_and_lock_refuses_without_shared_changes(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        hooks = self.project / ".git/hooks"
        shutil.rmtree(self.launcher.parents[1])
        hooks_before = self.snapshot_tree(hooks)
        launcher_before = self.snapshot_launcher()
        self.assertIsNone(launcher_before)
        real_lock = devbase_hooks._acquire_lock

        def racing_lock(common: Path) -> Path:
            (linked / "lefthook-local.yml").write_text(
                "pre-push:\n  jobs:\n    - name: personal-push\n      run: echo personal\n"
            )
            return real_lock(common)

        with (
            patch.object(devbase_hooks, "_acquire_lock", side_effect=racing_lock),
            self.assertRaisesRegex(ValueError, "expected hook groups"),
        ):
            devbase_hooks.run("install", self.project, ROOT, "main", "")
        self.assertFalse((self.project / ".git/devbase-setup.lock").exists())
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        self.assertFalse(list(hooks.glob("devbase-previous-*")))
        (linked / "lefthook-local.yml").unlink()
        sibling_entry = linked / "lefthook.yml"
        original_entry = sibling_entry.read_bytes()

        def shared_file_race(common: Path) -> Path:
            sibling_entry.write_bytes(original_entry + b"# changed during race\n")
            return real_lock(common)

        with (
            patch.object(devbase_hooks, "_acquire_lock", side_effect=shared_file_race),
            self.assertRaisesRegex(ValueError, "Incompatible shared worktree"),
        ):
            devbase_hooks.run("install", self.project, ROOT, "main", "")
        self.assertFalse((self.project / ".git/devbase-setup.lock").exists())
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())

    def test_inventory_tools_ignore_linked_relative_path(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        real = {}
        for name in ("git", "lefthook", "task", "python3", "sh"):
            found = shutil.which(name)
            if found:
                real[name] = Path(found).resolve()
        directories = list(dict.fromkeys(str(path.parent) for path in real.values()))
        for directory in ("/usr/bin", "/bin"):
            if directory not in directories:
                directories.append(directory)
        for label, tree in (("main", self.project), ("linked", linked)):
            bin_dir = tree / "bin"
            bin_dir.mkdir(exist_ok=True)
            for name in ("git", "lefthook"):
                marker = self.home / f"{label}-{name}"
                wrapper = bin_dir / name
                wrapper.write_text(
                    f'#!/bin/sh\necho {label} >> "{marker}"\nexec "{real[name]}" "$@"\n'
                )
                wrapper.chmod(0o755)

        def markers(label: str, name: str) -> bool:
            return (self.home / f"{label}-{name}").exists()

        relative_path = os.pathsep.join(["", "bin", *directories])
        with patch.dict(os.environ, PATH=relative_path):
            self.call("task", "--offline", "dev:hook-check")
        self.assertTrue(markers("main", "git"))
        self.assertTrue(markers("main", "lefthook"))
        self.assertFalse(markers("linked", "git"))
        self.assertFalse(markers("linked", "lefthook"))
        for name in ("git", "lefthook"):
            (self.home / f"main-{name}").unlink(missing_ok=True)
            (self.home / f"linked-{name}").unlink(missing_ok=True)
        with patch.dict(os.environ, PATH=relative_path):
            self.call("task", "--offline", "dev:hook-check", cwd=linked)
        self.assertTrue(markers("linked", "git"))
        self.assertTrue(markers("linked", "lefthook"))
        self.assertFalse(markers("main", "git"))
        self.assertFalse(markers("main", "lefthook"))

    def test_lefthook_config_override_refuses_before_shared_writes(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        hooks = self.project / ".git/hooks"
        hooks_before = self.snapshot_tree(hooks)
        launcher_before = self.snapshot_launcher()
        override = self.project / "lefthook-alt.yml"
        override.write_text("pre-push:\n  jobs:\n    - run: echo hidden\n")
        for name, value in (("absolute", str(override)), ("relative", override.name)):
            with self.subTest(kind=name), patch.dict(os.environ, LEFTHOOK_CONFIG=value):
                output = self.setup_task(fail=True)
                self.assertIn("Refusing LEFTHOOK_CONFIG override", output)
                self.assertEqual(hooks_before, self.snapshot_tree(hooks))
                self.assertEqual(launcher_before, self.snapshot_launcher())
                output = self.call("task", "--offline", "dev:hook-check", cwd=linked, fail=True)
                self.assertIn("Refusing LEFTHOOK_CONFIG override", output)
                self.assertEqual(hooks_before, self.snapshot_tree(hooks))
                self.assertEqual(launcher_before, self.snapshot_launcher())
        self.call("task", "--offline", "dev:hook-check", cwd=linked)

    def test_pre_commit_exclude_tags_cannot_suppress_mandatory_jobs(self) -> None:
        self.setup_consumer("shell.shfmt")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        hooks = self.project / ".git/hooks"
        hooks_before = self.snapshot_tree(hooks)
        launcher_before = self.snapshot_launcher()
        local = linked / "lefthook-local.yml"
        for excluded in (
            "devbase-guard, devbase-staged",
            "devbase-runtime",
            "shfmt",
        ):
            with self.subTest(excluded=excluded):
                local.write_text(f"pre-commit:\n  exclude_tags: [{excluded}]\n")
                for cwd in (self.project, linked):
                    output = self.setup_task(fail=True, cwd=cwd)
                    self.assertIn("cannot exclude mandatory DevBase pre-commit jobs", output)
                    self.assertEqual(hooks_before, self.snapshot_tree(hooks))
                    self.assertEqual(launcher_before, self.snapshot_launcher())
                for command in (
                    ("task", "--offline", "dev:hook-check"),
                    ("task", "--offline", "dev:staged"),
                ):
                    output = self.call(*command, cwd=linked, fail=True)
                    self.assertIn("cannot exclude mandatory DevBase pre-commit jobs", output)
                output = self.call("git", "hook", "run", "pre-commit", cwd=linked, fail=True)
                self.assertIn("cannot exclude mandatory DevBase pre-commit jobs", output)
        entry = self.entry.read_text().replace(
            "    - name: project\n      run: echo project >> calls\n",
            "    - name: project\n      tags: [project]\n      run: echo project >> calls\n",
        )
        self.entry.write_text(entry)
        (linked / "lefthook.yml").write_text(entry)
        local.write_text("pre-commit:\n  exclude_tags: [project]\n")
        for cwd in (self.project, linked):
            self.setup_task(cwd=cwd)
            self.call("task", "--offline", "dev:hook-check", cwd=linked)
        bad = linked / "bad.sh"
        bad.write_text("echo  bad\n")
        self.call("git", "add", bad.name, cwd=linked)
        output = self.call("git", "hook", "run", "pre-commit", cwd=linked, fail=True)
        self.assertIn("shfmt", output)
        self.assertIn("bad.sh", output)
        self.assertEqual(hooks_before["pre-commit"], self.snapshot_tree(hooks)["pre-commit"])

    def test_partial_index_single_snapshot_hook_check(self) -> None:
        self.setup_consumer("docs.ryl")
        self.entry.write_text(
            ENTRY + "    - name: check-script\n      glob: '*.txt'\n"
            "      run: test -x {staged_files} && grep -qx good {staged_files}\n"
        )
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed single")
        default = self.project / ".git/index"
        index = self.home / "active-index"
        shutil.copyfile(default, index)
        original = default.read_bytes()
        os.environ["GIT_INDEX_FILE"] = str(index)
        path = self.project / "sample.txt"
        for invalid in (False, True):
            path.write_text("bad\n" if invalid else "good\n")
            path.chmod(0o755)
            self.call("git", "add", path.name)
            before = index.read_bytes()
            path.write_text("good\n" if invalid else "bad\n")
            path.chmod(0o644)
            self.call("git", "hook", "run", "pre-commit", fail=invalid)
            self.assertEqual(index.read_bytes(), before)
            self.assertEqual(default.read_bytes(), original)

    def test_user_files_stock_post_commit_and_symlink_safety(self) -> None:
        self.setup_consumer()
        self.entry.write_text(
            self.entry.read_text() + "post-commit:\n  jobs:\n    - run: echo post\n"
        )
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        hooks = self.project / ".git/hooks"
        legacy = self.home / "legacy"
        legacy.mkdir()
        (legacy / "lefthook.yml").write_text(
            "no_auto_install: true\npost-commit:\n  jobs:\n    - run: echo post\n"
        )
        self.call("git", "init", "-qb", "main", cwd=legacy)
        self.call("lefthook", "install", cwd=legacy)
        stock = hooks / "post-commit"
        shutil.copy2(legacy / ".git/hooks/post-commit", stock)
        note = hooks / "save.note"
        note.write_bytes(b"foreign\n")
        note.chmod(0o000)
        backup = hooks / "pre-push.backup"
        backup.write_bytes(b"x" * (1024 * 1024))
        backup.chmod(0o755)
        hooks_before = self.snapshot_tree(hooks)
        self.call("task", "--offline", "dev:hook-check")
        self.setup_task()
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        opened = []

        def tracking_open(path, *args, **kwargs):
            opened.append(str(path))
            return os.open(path, *args, **kwargs)

        with patch.object(devbase_hooks.os, "open", side_effect=tracking_open):
            devbase_hooks._check_extra_known_wrappers(hooks, ["pre-commit"])
        self.assertFalse(any(path.endswith(("save.note", "pre-push.backup")) for path in opened))
        target = self.home / "pre-push-copy"
        target.write_bytes(devbase_hooks._wrapper("pre-push"))
        target.chmod(0o755)
        symlink = hooks / "pre-push"
        symlink.symlink_to(target)
        with_symlink = self.snapshot_tree(hooks)
        output = self.call("task", "--offline", "dev:hook-check", fail=True)
        self.assertIn(str(symlink), output)
        self.assertIn("Refusing linked Git hook for managed event", output)
        self.assertEqual(with_symlink, self.snapshot_tree(hooks))
        output = self.setup_task(fail=True)
        self.assertIn(str(symlink), output)
        self.assertIn("Refusing linked Git hook for managed event", output)
        self.assertEqual(with_symlink, self.snapshot_tree(hooks))
        self.call("git", "hook", "run", "pre-push", "--", "fixture", "remote", fail=True)

    def test_false_neighbor_with_duplicate_git_dir_and_index(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        alias = self.home / "alias"
        alias.mkdir()
        (alias / ".git").write_text((linked / ".git").read_text())
        shutil.copy2(self.project / "taskfile.yml", alias / "taskfile.yml")
        shutil.copy2(self.project / "lefthook.yml", alias / "lefthook.yml")
        (alias / ".devbase").mkdir()
        shutil.copy2(self.project / ".devbase/config.toml", alias / ".devbase/config.toml")
        shutil.copy2(self.project / ".devbase/manifest.json", alias / ".devbase/manifest.json")
        admin = self.project / ".git/worktrees/alias"
        admin.mkdir()
        (admin / "gitdir").write_text(str(alias) + "\n")
        hooks = self.project / ".git/hooks"
        hooks_before = self.snapshot_tree(hooks)
        launcher_before = self.snapshot_launcher()
        output = self.setup_task(fail=True)
        self.assertIn("shares actual Git directory", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        output = self.call("task", "--offline", "dev:hook-check", fail=True)
        self.assertIn("shares actual Git directory", output)

    def test_unregistered_snapshot_copy_refuses(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        (linked / "lefthook-local.yml").write_text(
            "pre-commit:\n  jobs:\n    - name: owner-check\n      run: sh -c 'exit 42'\n"
        )
        (linked / "sample.txt").write_text("staged\n")
        self.call("git", "add", "sample.txt", cwd=linked)
        self.call("task", "--offline", "dev:hook-check", cwd=linked)
        self.call("git", "hook", "run", "pre-commit", cwd=linked, fail=True)
        copied = self.home / "copied"
        shutil.copytree(
            linked, copied, symlinks=True, ignore=shutil.ignore_patterns("lefthook-local.yml")
        )
        linked_index = Path(
            self.call(
                "git", "rev-parse", "--path-format=absolute", "--git-path", "index", cwd=linked
            ).strip()
        )
        for env in ({}, {"GIT_INDEX_FILE": str(linked_index)}):
            with self.subTest(env=env), patch.dict(os.environ, env):
                output = self.call("task", "--offline", "dev:hook-check", cwd=copied, fail=True)
                self.assertIn("Cannot inventory current Git worktree", output)
                output = self.call("git", "hook", "run", "pre-commit", cwd=copied, fail=True)
                self.assertIn("Cannot inventory current Git worktree", output)

    def test_hardlinked_index_between_worktrees_refuses(self) -> None:
        self.setup_consumer()
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "test: seed shared")
        linked = self.home / "linked"
        self.call("git", "worktree", "add", "-q", str(linked))
        linked_index = Path(
            self.call(
                "git", "rev-parse", "--path-format=absolute", "--git-path", "index", cwd=linked
            ).strip()
        )
        linked_index.unlink()
        self.call("task", "--offline", "dev:hook-check")
        self.setup_task()
        os.link(self.project / ".git/index", linked_index)
        self.assertTrue(os.path.samefile(self.project / ".git/index", linked_index))
        hooks = self.project / ".git/hooks"
        hooks_before = self.snapshot_tree(hooks)
        launcher_before = self.snapshot_launcher()
        output = self.setup_task(fail=True)
        self.assertIn("shares actual index", output)
        self.assertEqual(hooks_before, self.snapshot_tree(hooks))
        self.assertEqual(launcher_before, self.snapshot_launcher())
        output = self.call("task", "--offline", "dev:hook-check", fail=True)
        self.assertIn("shares actual index", output)
