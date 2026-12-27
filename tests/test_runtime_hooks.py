"""Exercise the native Lefthook 2.3.3 cache and the installed Git entrypoint."""

import json
import os
import shutil
import subprocess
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


class RuntimeHooks(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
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
        (self.project / "taskfile.yml").write_text(
            "version: '3'\nincludes:\n  devbase:\n"
            "    taskfile: https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\n"
            "    flatten: true\n"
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
                return self.call("task", "-y", "dev:setup", fail=fail, cwd=cwd)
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
        self.setup_consumer(clone=True)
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
        with patch.dict(os.environ, DEVBASE_HOOK_MIGRATION="approve"):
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
