"""Synthetic Git/Lefthook fixtures for the hook expectation contract."""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import devbase_hooks
from tests.hook_expectations import (
    GIT_BINDINGS,
    HookExpectation,
    clean_git_env,
    preflight,
    verify,
)

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "tests" / "hook_expectations.py"
MARKERS = tuple(f"marker-{index}" for index in range(1, 5))


def _python(code: str, *args: str) -> tuple[str, ...]:
    return (sys.executable, "-c", code, *args)


class SyntheticHookFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="devbase-hook-expectations-")
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.source = self.home / "source-repository"
        self.project = self.home / "consumer"
        self.poison_config = self.home / "poisoned-config"
        self.poison_config.write_text("[user]\nname = Poison\n", encoding="utf-8")
        self.global_config = self.home / "protected-global-config"
        self.global_config.write_bytes(b"# synthetic global config; must remain unchanged\n")
        self._global_config_snapshot = self._snapshot_host_global_configs()
        self._synthetic_config_snapshot = self.global_config.read_bytes()
        self._poison_config_snapshot = self.poison_config.read_bytes()
        self.addCleanup(self._assert_configuration_files_unchanged)
        self.inherited_poison = os.environ.copy()
        for index, name in enumerate(GIT_BINDINGS):
            if name == "GIT_CONFIG":
                value = str(self.poison_config)
            elif name == "GIT_CONFIG_PARAMETERS":
                value = "'user.name=Poison' 'user.email=poison@example.invalid'"
            elif name == "GIT_CONFIG_COUNT":
                value = "1"
            else:
                value = str(self.home / f"poison-{index}")
            self.inherited_poison[name] = value
        self.inherited_poison["GIT_CONFIG_KEY_0"] = "user.name"
        self.inherited_poison["GIT_CONFIG_VALUE_0"] = "Poison"
        self.inherited_poison["GIT_CONFIG_GLOBAL"] = str(self.poison_config)
        self.inherited_poison["GIT_CONFIG_SYSTEM"] = str(self.poison_config)
        closed_env = clean_git_env(self.inherited_poison)
        closed_env.update(
            HOME=str(self.home),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=str(self.global_config),
        )
        self.assertFalse(any(name in closed_env for name in GIT_BINDINGS))
        self.assertFalse(
            any(name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")) for name in closed_env)
        )
        discovery = subprocess.run(
            ["git", "rev-parse", "--local-env-vars"],
            cwd=self.home,
            env=closed_env,
            capture_output=True,
            check=False,
        )
        self.assertEqual(discovery.returncode, 0, discovery.stderr.decode(errors="replace"))
        discovered = tuple(discovery.stdout.decode().splitlines())
        self.assertEqual(set(discovered), set(GIT_BINDINGS))
        self.source.mkdir()
        self.project.mkdir()
        self.trace = self.home / "events.jsonl"
        self.probe = self.home / "probe.json"
        self.report_dir = self.home / "reports"
        self.report_dir.mkdir()
        self.run_number = 0
        self.message = self.home / "commit-message"
        self.message.write_text("test: fixture\n", encoding="utf-8")
        self._init_repo(self.source, "source")
        self._init_repo(self.project, "consumer")
        self._configure_fixture(self.project)
        self._git(self.project, "add", ".")
        self._git(self.project, "commit", "-qm", "seed hook fixture")
        self._configure_push_remote(self.project)
        self._install(self.project)
        (self.project / "sample.txt").write_text("consumer staged\n", encoding="utf-8")
        self._git(self.project, "add", "sample.txt")
        self._source_lifecycle_snapshot = self._source_snapshot()
        self.addCleanup(self._assert_source_unchanged)

    @staticmethod
    def _snapshot_host_global_configs() -> dict[Path, bytes | None]:
        original_home = Path(os.environ.get("HOME", str(Path.home())))
        xdg_home = Path(os.environ.get("XDG_CONFIG_HOME", str(original_home / ".config")))
        candidates = {
            original_home / ".gitconfig",
            xdg_home / "git" / "config",
        }
        configured = os.environ.get("GIT_CONFIG_GLOBAL")
        if configured and configured != "/dev/null":
            candidates.add(Path(configured))
        return {path: path.read_bytes() if path.is_file() else None for path in candidates}

    def _assert_configuration_files_unchanged(self) -> None:
        self.assertEqual(self._snapshot_host_global_configs(), self._global_config_snapshot)
        self.assertEqual(self.global_config.read_bytes(), self._synthetic_config_snapshot)
        self.assertEqual(self.poison_config.read_bytes(), self._poison_config_snapshot)

    def _assert_source_unchanged(self) -> None:
        self.assertEqual(self._source_snapshot(), self._source_lifecycle_snapshot)

    def _base_env(self) -> dict[str, str]:
        env = clean_git_env(self.inherited_poison)
        env.update(
            HOME=str(self.home),
            XDG_CACHE_HOME=str(self.home / "xdg-cache"),
            TASK_REMOTE_CACHE_DIR=str(self.home / "task-remote-cache"),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=str(self.global_config),
            GIT_AUTHOR_NAME="Hook Fixture",
            GIT_COMMITTER_NAME="Hook Fixture",
            GIT_AUTHOR_EMAIL="hook-fixture@example.invalid",
            GIT_COMMITTER_EMAIL="hook-fixture@example.invalid",
        )
        return env

    def _run(
        self,
        command: list[str],
        *,
        cwd: Path,
        env: dict[str, str] | None = None,
        stdin: bytes | None = None,
    ) -> subprocess.CompletedProcess[bytes]:
        sanitized = clean_git_env(env if env is not None else self._base_env())
        self.assertFalse(any(name in sanitized for name in GIT_BINDINGS))
        self.assertFalse(
            any(name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")) for name in sanitized)
        )
        sanitized["GIT_CONFIG_GLOBAL"] = str(self.global_config)
        return subprocess.run(
            command,
            cwd=cwd,
            env=sanitized,
            input=stdin,
            capture_output=True,
            check=False,
        )

    def _git(self, repo: Path, *args: str) -> str:
        result = self._run(["git", "-C", str(repo), *args], cwd=self.home)
        self.assertEqual(
            result.returncode,
            0,
            f"git {' '.join(args)} failed:\n{result.stdout.decode()}{result.stderr.decode()}",
        )
        return result.stdout.decode().strip()

    def _git_with_index(self, repo: Path, index: Path, *args: str) -> str:
        env = clean_git_env(self._base_env())
        env["GIT_CONFIG_GLOBAL"] = str(self.global_config)
        env["GIT_INDEX_FILE"] = str(index)
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            cwd=self.home,
            env=env,
            capture_output=True,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"git {' '.join(args)} with alternate index failed:\n"
            f"{result.stdout.decode()}{result.stderr.decode()}",
        )
        return result.stdout.decode().strip()

    def _configure_push_remote(self, repo: Path) -> None:
        remote = self.home / f"{repo.name}-unused-origin.git"
        remotes = self._git(repo, "remote")
        if "origin" in remotes.splitlines():
            self._git(repo, "remote", "set-url", "origin", str(remote))
        else:
            self._git(repo, "remote", "add", "origin", str(remote))
        head = self._git(repo, "rev-parse", "HEAD")
        self._git(repo, "update-ref", "refs/remotes/origin/main", head)
        self._git(repo, "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        self._git(repo, "config", "branch.main.remote", "origin")
        self._git(repo, "config", "branch.main.merge", "refs/heads/main")

    def _make_push_commit(self, repo: Path) -> None:
        marker = repo / "push-marker.txt"
        marker.write_text("synthetic pushed commit\n", encoding="utf-8")
        self._git(repo, "add", "push-marker.txt")
        self._git(repo, "commit", "--no-verify", "-qm", "test: create pushed commit")

    def _init_repo(self, repo: Path, contents: str) -> None:
        self._git(repo, "init", "-q", "-b", "main")
        self._git(repo, "config", "user.name", "Hook Fixture")
        self._git(repo, "config", "user.email", "hook-fixture@example.invalid")
        (repo / "sample.txt").write_text(f"{contents}\n", encoding="utf-8")
        self._git(repo, "add", "sample.txt")
        self._git(repo, "commit", "-qm", f"seed {contents}")

    def _job_command(
        self,
        group: str,
        hook_id: str,
        command: tuple[str, ...],
        *,
        isolate_git: bool = False,
    ) -> str:
        wrapper = [
            sys.executable,
            str(HELPER),
            "run",
            "--group",
            group,
            "--id",
            hook_id,
        ]
        if isolate_git:
            wrapper.append("--isolate-git")
        return shlex.join([*wrapper, "--", *command])

    def _marker_expectations(self) -> list[HookExpectation]:
        code = (
            "import os,sys; print(sys.argv[1]); "
            "sys.exit(31 if os.getenv('MARKER_FAIL') == sys.argv[1] else 0)"
        )
        return [HookExpectation("pre-commit", marker, _python(code, marker)) for marker in MARKERS]

    def _precommit_expectations(self) -> list[HookExpectation]:
        probe_code = (
            "import json,subprocess,sys; from pathlib import Path; "
            "data={'top':subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip(),"
            "'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),"
            "'staged_oid':subprocess.check_output(['git','rev-parse',':sample.txt'],text=True).strip(),"
            "'staged':subprocess.check_output(['git','show',':sample.txt'],text=True),"
            "'disk':Path('sample.txt').read_text()}; "
            "Path(os.environ['HOOK_PROBE']).write_text(json.dumps(data),encoding='utf-8'); print('probe')"
        ).replace("import json,", "import json,os,")
        nested_code = (
            "import json,os,subprocess; from pathlib import Path; "
            f"assert not any(k in os.environ for k in {GIT_BINDINGS!r}); "
            "data={'top':subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip(),"
            "'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()}; "
            "data['run_id']=os.environ['HOOK_RUN_ID']; "
            "Path(os.environ['HOOK_REPORT_DIR'],'precommit-nested.json').write_text("
            "json.dumps(data),encoding='utf-8')"
        )
        return [
            *self._marker_expectations(),
            HookExpectation("pre-commit", "staged-probe", _python(probe_code)),
            HookExpectation("pre-commit", "project-task", _python(nested_code)),
        ]

    def _stage_fixed_expectation(self) -> HookExpectation:
        fix_code = (
            "from pathlib import Path; p=Path('fix.txt'); "
            "p.write_text(p.read_text().replace('bad staged','good staged'))"
        )
        return HookExpectation("pre-commit", "stage-fixed", _python(fix_code))

    def _project_task_command(
        self,
        task_name: str,
        *,
        clear_git: bool = True,
    ) -> tuple[str, ...]:
        clear = """  unset GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_IMPLICIT_WORK_TREE
  unset GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_QUARANTINE_PATH
  unset GIT_PREFIX GIT_GRAFT_FILE GIT_SHALLOW_FILE GIT_REPLACE_REF_BASE GIT_NAMESPACE
"""
        function = f"""project_task() (
{clear if clear_git else ""}
  exec task "$@"
)
project_task "$1"
"""
        return ("sh", "-c", function, "project-task", task_name)

    @staticmethod
    def _raw_control_command(item: HookExpectation) -> tuple[str, ...]:
        if item.group == "pre-commit" and item.hook_id == "project-task":
            variables = (
                *GIT_BINDINGS,
                "GIT_CONFIG_GLOBAL",
                "GIT_CONFIG_SYSTEM",
                "GIT_CONFIG_KEY_0",
                "GIT_CONFIG_VALUE_0",
            )
            shell = f"unset {' '.join(variables)}; exec {shlex.join(item.command)}"
            return ("sh", "-c", shell)
        return item.command

    def _hook_index_command(self) -> tuple[str, ...]:
        code = (
            "import json,os,subprocess; from pathlib import Path; "
            "data={'top':subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip(),"
            "'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),"
            "'staged_oid':subprocess.check_output(['git','rev-parse',':sample.txt'],text=True).strip(),"
            "'staged':subprocess.check_output(['git','show',':sample.txt'],text=True),"
            "'disk':Path('sample.txt').read_text(),"
            "'index_file':os.environ.get('GIT_INDEX_FILE'),"
            "'run_id':os.environ['HOOK_RUN_ID']}; "
            "assert data['staged']==os.environ['HOOK_INDEX_EXPECTED_STAGED']; "
            "assert data['disk']==os.environ['HOOK_INDEX_EXPECTED_DISK']; "
            "Path(os.environ['HOOK_REPORT_DIR'],'hook-index.json').write_text("
            "json.dumps(data),encoding='utf-8')"
        )
        return _python(code)

    def _task_chain(
        self,
        *,
        write_files: bool = True,
        verify_calls_full: bool = True,
    ) -> tuple[list[HookExpectation], str]:
        call_full = (
            "subprocess.run(['task','--offline','full'],check=True); " if verify_calls_full else ""
        )
        verify_code = (
            "import json,os,subprocess,sys; from pathlib import Path; "
            f"assert not any(k in os.environ for k in {GIT_BINDINGS!r}); "
            f"{call_full}"
            "data={'top':subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip(),"
            "'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),"
            "'staged_oid':subprocess.check_output(['git','rev-parse',':sample.txt'],text=True).strip(),"
            "'staged':subprocess.check_output(['git','show',':sample.txt'],text=True),"
            "'disk':Path('sample.txt').read_text()}; "
            "assert data['staged']==os.environ['HOOK_EXPECTED_STAGED']; "
            "assert data['disk']==os.environ['HOOK_EXPECTED_DISK']; "
            "data['run_id']=os.environ['HOOK_RUN_ID']; "
            "Path(os.environ['HOOK_REPORT_DIR'],'verify.json').write_text("
            "json.dumps(data),encoding='utf-8')"
        )
        full_code = (
            "import json,os,subprocess; from pathlib import Path; "
            f"assert not any(k in os.environ for k in {GIT_BINDINGS!r}); "
            "subprocess.run(['task','--offline','nested'],check=True); "
            "data={'top':subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip(),"
            "'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),"
            "'staged_oid':subprocess.check_output(['git','rev-parse',':sample.txt'],text=True).strip(),"
            "'staged':subprocess.check_output(['git','show',':sample.txt'],text=True),"
            "'disk':Path('sample.txt').read_text()}; "
            "assert data['staged']==os.environ['HOOK_EXPECTED_STAGED']; "
            "assert data['disk']==os.environ['HOOK_EXPECTED_DISK']; "
            "data['run_id']=os.environ['HOOK_RUN_ID']; "
            "Path(os.environ['HOOK_REPORT_DIR'],'full.json').write_text("
            "json.dumps(data),encoding='utf-8')"
        )
        verify_command = _python(verify_code)
        full_command = _python(full_code)
        nested_git = (
            "import json,os,subprocess; from pathlib import Path; "
            f"assert not any(k in os.environ for k in {GIT_BINDINGS!r}); "
            "data={'top':subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip(),"
            "'head':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),"
            "'staged_oid':subprocess.check_output(['git','rev-parse',':sample.txt'],text=True).strip(),"
            "'staged':subprocess.check_output(['git','show',':sample.txt'],text=True),"
            "'disk':Path('sample.txt').read_text(),"
            "'run_id':os.environ['HOOK_RUN_ID']}; "
            "assert data['staged']==os.environ['HOOK_EXPECTED_STAGED']; "
            "assert data['disk']==os.environ['HOOK_EXPECTED_DISK']; "
            "Path(os.environ['HOOK_REPORT_DIR'],'nested.json').write_text(json.dumps(data),encoding='utf-8')"
        )
        nested_command = _python(nested_git)
        expectations = [
            HookExpectation(
                "pre-push",
                "hook-index",
                self._hook_index_command(),
            ),
            HookExpectation(
                "pre-push",
                "project-task-verify",
                self._project_task_command("verify"),
            ),
            HookExpectation("pre-push", "verify", verify_command),
            HookExpectation("pre-push", "full", full_command),
            HookExpectation("pre-push", "nested-git", nested_command),
        ]
        child = (
            "version: '3'\n"
            "tasks:\n"
            "  nested:\n"
            "    silent: true\n"
            "    cmds:\n"
            f"      - {json.dumps(self._job_command('pre-push', 'nested-git', nested_command))}\n"
        )
        taskfile = (
            "version: '3'\n"
            "includes:\n"
            "  child:\n"
            "    taskfile: ./child.yml\n"
            "    flatten: true\n"
            "tasks:\n"
            "  verify:\n"
            "    silent: true\n"
            "    cmds:\n"
            f"      - {json.dumps(self._job_command('pre-push', 'verify', verify_command))}\n"
            "  full:\n"
            "    silent: true\n"
            "    cmds:\n"
            f"      - {json.dumps(self._job_command('pre-push', 'full', full_command))}\n"
        )
        if write_files:
            (self.project / "child.yml").write_text(child, encoding="utf-8")
            (self.project / "taskfile.yml").write_text(taskfile, encoding="utf-8")
        return expectations, taskfile

    def _configure_fixture(
        self,
        project: Path,
        *,
        stage_fixed: bool = False,
        clear_project_task: bool = True,
    ) -> None:
        self._task_chain()
        expectations = self._precommit_expectations()
        rows = ["no_auto_install: true", "pre-commit:", "  jobs:"]
        for item in expectations:
            isolate_git = item.group == "pre-commit" and item.hook_id == "project-task"
            rows.extend(
                (
                    f"    - name: {item.hook_id}",
                    f"      run: {json.dumps(self._job_command(item.group, item.hook_id, item.command, isolate_git=isolate_git))}",
                )
            )
        if stage_fixed:
            fix_code = (
                "from pathlib import Path; p=Path('fix.txt'); "
                "p.write_text(p.read_text().replace('bad staged','good staged'))"
            )
            fix_command = _python(fix_code)
            rows.extend(
                (
                    "    - name: stage-fixed",
                    "      glob: fix.txt",
                    "      stage_fixed: true",
                    f"      run: {json.dumps(self._job_command('pre-commit', 'stage-fixed', fix_command))}",
                )
            )
        commit_code = (
            "import sys; assert sys.argv[1]=='commit-message'; print('message bytes checked')"
        )
        commit_command = _python(commit_code)
        rows.extend(
            (
                "commit-msg:",
                "  jobs:",
                "    - name: message-check",
                f"      run: {json.dumps(self._job_command('commit-msg', 'message-check', commit_command) + ' {1}')}",
                "pre-push:",
                "  jobs:",
                "    - name: hook-index",
                "      use_stdin: true",
                "      run: "
                + json.dumps(
                    self._job_command(
                        "pre-push",
                        "hook-index",
                        self._hook_index_command(),
                    )
                ),
                "    - name: task-verify",
                "      use_stdin: true",
                "      run: "
                + json.dumps(
                    self._job_command(
                        "pre-push",
                        "project-task-verify",
                        self._project_task_command("verify", clear_git=clear_project_task),
                    )
                ),
                "    - name: push-arguments",
                "      use_stdin: true",
            )
        )
        push_code = (
            "import json,os,sys; from pathlib import Path; "
            "data={'args':sys.argv[1:],'stdin':sys.stdin.buffer.read().decode()}; "
            "data['run_id']=os.environ['HOOK_RUN_ID']; "
            "Path(os.environ['HOOK_REPORT_DIR'],'push.json').write_text("
            "json.dumps(data),encoding='utf-8')"
        )
        push_command = _python(push_code)
        rows.append(
            f"      run: {json.dumps(self._job_command('pre-push', 'push-arguments', push_command) + ' {1} {2}')}"
        )
        (project / "lefthook.yml").write_text("\n".join(rows) + "\n", encoding="utf-8")

    def _install(self, project: Path) -> None:
        result = self._run(["lefthook", "install"], cwd=project)
        if result.returncode != 0:
            self.fail(
                "lefthook install failed:\n"
                + result.stdout.decode(errors="replace")
                + result.stderr.decode(errors="replace")
            )

    def _source_snapshot(self) -> tuple[str, str, bytes, bytes]:
        return (
            self._git(self.source, "rev-parse", "HEAD"),
            self._git(self.source, "for-each-ref", "--format=%(refname) %(objectname)"),
            (self.source / ".git/index").read_bytes(),
            (self.source / ".git/config").read_bytes(),
        )

    def _prepare_partial_sample(self, project: Path) -> None:
        target = project / "sample.txt"
        target.write_text("staged blob\n", encoding="utf-8")
        self._git(project, "add", "sample.txt")
        target.write_text("disk bytes\n", encoding="utf-8")

    def _expectations(self, group: str) -> list[HookExpectation]:
        if group == "pre-commit":
            return self._precommit_expectations()
        if group == "commit-msg":
            code = (
                "import sys; assert sys.argv[1]=='commit-message'; print('message bytes checked')"
            )
            return [HookExpectation(group, "message-check", _python(code, "commit-message"))]
        if group == "pre-push":
            task_expectations, _ = self._task_chain(write_files=False)
            push_code = (
                "import json,os,sys; from pathlib import Path; "
                "data={'args':sys.argv[1:],'stdin':sys.stdin.buffer.read().decode()}; "
                "data['run_id']=os.environ['HOOK_RUN_ID']; "
                "Path(os.environ['HOOK_REPORT_DIR'],'push.json').write_text("
                "json.dumps(data),encoding='utf-8')"
            )
            return [
                *task_expectations,
                HookExpectation(
                    group,
                    "push-arguments",
                    _python(push_code, "origin", "remote path"),
                ),
            ]
        raise AssertionError(f"unknown group {group}")

    def _read_events(self) -> list[dict]:
        if not self.trace.exists():
            return []
        return [json.loads(line) for line in self.trace.read_text(encoding="utf-8").splitlines()]

    def _assert_fresh_reports(
        self,
        *,
        reports: dict[str, dict[str, str | None]],
    ) -> None:
        expected_names = {"hook-index", "verify", "full", "nested"}
        self.assertEqual(set(reports), expected_names)
        expected_run_id = f"run-{self.run_number}"
        for name, expected in reports.items():
            path = self.report_dir / f"{name}.json"
            self.assertTrue(path.is_file(), f"missing fresh report: {path}")
            report = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(
                report,
                {
                    "top": expected["top"],
                    "head": expected["head"],
                    "staged_oid": expected["staged_oid"],
                    "staged": expected["staged"],
                    "disk": expected["disk"],
                    **({"index_file": expected["index_file"]} if name == "hook-index" else {}),
                    "run_id": expected_run_id,
                },
                f"incorrect {name} report",
            )

    def _expected_boundary_reports(
        self,
        project: Path,
        *,
        head: str,
        staged: str,
        disk: str,
        hook_index_staged: str | None = None,
        hook_index_disk: str | None = None,
        index_file: Path | None = None,
    ) -> dict[str, dict[str, str | None]]:
        default_oid = self._git(project, "rev-parse", ":sample.txt")
        hook_oid = (
            self._git_with_index(project, index_file, "rev-parse", ":sample.txt")
            if index_file is not None
            else default_oid
        )
        root = str(project)
        reports: dict[str, dict[str, str | None]] = {
            name: {
                "top": root,
                "head": head,
                "staged_oid": oid,
                "staged": contents,
                "disk": disk,
            }
            for name, oid, contents in (
                ("verify", default_oid, staged),
                ("full", default_oid, staged),
                ("nested", default_oid, staged),
            )
        }
        reports["hook-index"] = {
            "top": root,
            "head": head,
            "staged_oid": hook_oid,
            "staged": hook_index_staged if hook_index_staged is not None else staged,
            "disk": hook_index_disk if hook_index_disk is not None else disk,
            "index_file": str(index_file) if index_file is not None else None,
        }
        return reports

    def _control_output(
        self,
        group: str,
        *args: str,
        stdin: bytes | None = None,
        expected_staged: str = "consumer staged\n",
        expected_disk: str = "consumer staged\n",
    ) -> tuple[bytes, bytes]:
        control = self.home / f"control-{group}-{self.run_number}"
        result = self._run(
            ["git", "clone", "-q", str(self.project), str(control)],
            cwd=self.home,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        if group == "pre-push":
            remote_base = self._git(self.project, "rev-parse", "refs/remotes/origin/main")
            self._git(control, "update-ref", "refs/remotes/origin/main", remote_base)
        (control / "sample.txt").write_text(expected_staged, encoding="utf-8")
        self._git(control, "add", "sample.txt")
        (control / "sample.txt").write_text(expected_disk, encoding="utf-8")

        expectations = self._precommit_expectations()
        rows = ["no_auto_install: true", "pre-commit:", "  jobs:"]
        for item in expectations:
            direct_command = self._raw_control_command(item)
            rows.extend(
                (
                    f"    - name: {item.hook_id}",
                    f"      run: {json.dumps(shlex.join(direct_command))}",
                )
            )
        commit_code = (
            "import sys; assert sys.argv[1]=='commit-message'; print('message bytes checked')"
        )
        rows.extend(
            (
                "commit-msg:",
                "  jobs:",
                "    - name: message-check",
                f"      run: {json.dumps(shlex.join(_python(commit_code)) + ' {1}')}",
                "pre-push:",
                "  jobs:",
            )
        )
        task_expectations, _ = self._task_chain(write_files=False)
        for item in task_expectations:
            if item.hook_id == "hook-index":
                rows.extend(
                    (
                        "    - name: hook-index",
                        "      use_stdin: true",
                        f"      run: {json.dumps(shlex.join(item.command))}",
                    )
                )
            elif item.hook_id.startswith("project-task-"):
                name = item.hook_id.removeprefix("project-")
                rows.extend(
                    (
                        f"    - name: {name}",
                        "      use_stdin: true",
                        f"      run: {json.dumps(shlex.join(item.command))}",
                    )
                )
        push_code = (
            "import json,os,sys; from pathlib import Path; "
            "data={'args':sys.argv[1:],'stdin':sys.stdin.buffer.read().decode()}; "
            "data['run_id']=os.environ['HOOK_RUN_ID']; "
            "Path(os.environ['HOOK_REPORT_DIR'],'push.json').write_text("
            "json.dumps(data),encoding='utf-8')"
        )
        rows.extend(
            (
                "    - name: push-arguments",
                "      use_stdin: true",
                f"      run: {json.dumps(shlex.join(_python(push_code)) + ' {1} {2}')}",
            )
        )
        (control / "lefthook.yml").write_text("\n".join(rows) + "\n", encoding="utf-8")

        state_expectations, _ = self._task_chain(write_files=False)
        verify_command = next(
            item.command for item in state_expectations if item.hook_id == "verify"
        )
        full_command = next(item.command for item in state_expectations if item.hook_id == "full")
        nested_command = next(
            item.command for item in state_expectations if item.hook_id == "nested-git"
        )
        (control / "child.yml").write_text(
            "version: '3'\ntasks:\n  nested:\n    silent: true\n    cmds:\n"
            f"      - {json.dumps(shlex.join(nested_command))}\n",
            encoding="utf-8",
        )
        (control / "taskfile.yml").write_text(
            "version: '3'\nincludes:\n  child:\n    taskfile: ./child.yml\n    flatten: true\n"
            "tasks:\n  verify:\n    silent: true\n    cmds:\n"
            f"      - {json.dumps(shlex.join(verify_command))}\n"
            "  full:\n    silent: true\n    cmds:\n"
            f"      - {json.dumps(shlex.join(full_command))}\n",
            encoding="utf-8",
        )
        self._install(control)
        env = self._base_env()
        env.update(
            DEVBASE_HOOK_EXPECTATIONS_TRACE=str(self.home / f"control-{group}.jsonl"),
            HOOK_PROBE=str(self.probe),
            HOOK_REPORT_DIR=str(self.report_dir),
            HOOK_RUN_ID=f"control-{group}",
            HOOK_EXPECTED_STAGED=expected_staged,
            HOOK_EXPECTED_DISK=expected_disk,
            HOOK_INDEX_EXPECTED_STAGED=expected_staged,
            HOOK_INDEX_EXPECTED_DISK=expected_disk,
            MARKER_FAIL="",
        )
        if group == "pre-push":
            refs_path = self.home / f"control-{group}-{self.run_number}-refs"
            refs_path.write_bytes(stdin or b"")
            command = [
                "git",
                "-C",
                str(control),
                "hook",
                "run",
                f"--to-stdin={refs_path}",
                group,
                "--",
                *args,
            ]
        elif group == "commit-msg":
            command = ["git", "-C", str(control), "hook", "run", group, "--", *args]
        else:
            command = ["git", "-C", str(control), "hook", "run", group]
        result = self._run(command, cwd=control, env=env)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        return result.stdout, result.stderr

    @staticmethod
    def _normalize_elapsed_output(data: bytes) -> bytes:
        # Lefthook switches units at one second and pads per-job durations.
        return re.sub(
            rb"( \xc2\xb7 )(?:<1ms|\d+(?:\.\d+)?m?s) *$",
            rb"\1<elapsed>",
            data,
            flags=re.MULTILINE,
        )

    def test_only_elapsed_fields_change_units(self) -> None:
        prefix = b"task output: 100ms and 1s\njob \xc2\xb7 "
        for duration in (b"<1ms", b"862ms ", b"1s", b"1.34s"):
            self.assertEqual(
                self._normalize_elapsed_output(prefix + duration + b"\n"),
                prefix + b"<elapsed>\n",
            )
        self.assertEqual(self._normalize_elapsed_output(b"error in 2s\n"), b"error in 2s\n")

    def _assert_output_matches(
        self,
        actual: subprocess.CompletedProcess[bytes],
        control: tuple[bytes, bytes],
    ) -> None:
        self.assertEqual(
            self._normalize_elapsed_output(actual.stdout),
            self._normalize_elapsed_output(control[0]),
        )
        self.assertEqual(
            self._normalize_elapsed_output(actual.stderr),
            self._normalize_elapsed_output(control[1]),
        )

    def _run_hook(
        self,
        project: Path,
        group: str,
        *,
        fail_marker: str = "",
        stdin: bytes | None = None,
        index_file: Path | None = None,
        poison_with_source: bool = True,
        expectations: list[HookExpectation] | None = None,
        supported_conditions: dict[str, set[str]] | None = None,
        expected_staged: str = "staged blob\n",
        expected_disk: str = "disk bytes\n",
        expected_index_staged: str = "staged blob\n",
        expected_index_disk: str = "disk bytes\n",
    ) -> subprocess.CompletedProcess[bytes]:
        if expectations is None:
            expectations = self._expectations(group)
        declaration_check = preflight(
            expectations,
            supported_conditions=supported_conditions,
        )
        if not declaration_check.accepted:
            return subprocess.CompletedProcess(
                ["git", "hook", "run", group],
                1,
                b"",
                ("\n".join(declaration_check.errors) + "\n").encode(),
            )
        self.trace.unlink(missing_ok=True)
        self.run_number += 1
        run_id = f"run-{self.run_number}"
        for report in self.report_dir.glob("*.json"):
            report.unlink()
        env = self._base_env()
        env.update(
            DEVBASE_HOOK_EXPECTATIONS_TRACE=str(self.trace),
            HOOK_PROBE=str(self.probe),
            HOOK_REPORT_DIR=str(self.report_dir),
            HOOK_RUN_ID=run_id,
            HOOK_EXPECTED_STAGED=expected_staged,
            HOOK_EXPECTED_DISK=expected_disk,
            HOOK_INDEX_EXPECTED_STAGED=expected_index_staged,
            HOOK_INDEX_EXPECTED_DISK=expected_index_disk,
            MARKER_FAIL=fail_marker,
        )
        if poison_with_source:
            source_git = self.source / ".git"
            env.update(
                GIT_DIR=str(source_git),
                GIT_COMMON_DIR=str(source_git),
                GIT_WORK_TREE=str(self.source),
                GIT_INDEX_FILE=str(source_git / "index"),
                GIT_OBJECT_DIRECTORY=str(source_git / "objects"),
                GIT_ALTERNATE_OBJECT_DIRECTORIES=str(source_git / "objects"),
                GIT_PREFIX="foreign/",
            )
        if poison_with_source:
            self.assertEqual(env["GIT_DIR"], str(self.source / ".git"))
        env = clean_git_env(env)
        self.assertFalse(any(name in env for name in GIT_BINDINGS))
        self.assertFalse(
            any(name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")) for name in env)
        )
        env["GIT_CONFIG_GLOBAL"] = str(self.global_config)
        if index_file is not None:
            env["GIT_INDEX_FILE"] = str(index_file)
        if group == "pre-push":
            refs = self.home / "push-refs"
            refs.write_bytes(stdin or b"")
            command = [
                "git",
                "-C",
                str(project),
                "hook",
                "run",
                f"--to-stdin={refs}",
                group,
                "--",
                "origin",
                "remote path",
            ]
        elif group == "commit-msg":
            command = [
                "git",
                "-C",
                str(project),
                "hook",
                "run",
                group,
                "--",
                "commit-message",
            ]
        else:
            command = ["git", "-C", str(project), "hook", "run", group]
        if index_file is not None:
            env["GIT_INDEX_FILE"] = str(index_file)
        return subprocess.run(
            command,
            cwd=project,
            env=env,
            capture_output=True,
            check=False,
        )

    def test_preflight_is_explicit_and_refuses_unsupported_mixed_group_before_execution(
        self,
    ) -> None:
        self.assertFalse(verify(None, []).complete)
        self.assertIn("expectations undeclared", verify(None, []).errors)
        self.assertFalse(verify([], []).complete)
        self.assertIn("expectations empty", verify([], []).errors)
        duplicate = [
            HookExpectation("pre-commit", "same", ("true",)),
            HookExpectation("pre-commit", "same", ("false",)),
        ]
        self.assertIn("duplicate expectation", " ".join(preflight(duplicate).errors))
        declared = [
            HookExpectation("pre-commit", "always", ("true",), "always", True),
            HookExpectation("pre-commit", "conditional", ("true",), "unsupported", False),
        ]
        decision = preflight(declared, supported_conditions={"pre-commit": {"always"}})
        self.assertFalse(decision.accepted)
        self.assertIn("unsupported mandatory mixed group", " ".join(decision.errors))
        self.assertFalse(decision.accepted)
        refused = self._run_hook(
            self.project,
            "pre-commit",
            expectations=declared,
            supported_conditions={"pre-commit": {"always"}},
        )
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn(b"unsupported mandatory mixed group", refused.stderr)
        self.assertFalse(self.trace.exists())

    def test_preflight_rejects_mixed_mandatory_group_even_if_only_optional_condition_is_unsupported(
        self,
    ) -> None:
        declarations = [
            HookExpectation("pre-commit", "required", ("true",), "always", True),
            HookExpectation("pre-commit", "optional", ("true",), "unsupported", False),
        ]
        result = self._run_hook(
            self.project,
            "pre-commit",
            expectations=declarations,
            supported_conditions={"pre-commit": {"always"}},
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"unsupported mandatory mixed group", result.stderr)
        self.assertFalse(self.trace.exists())

    def test_removed_project_command_is_a_missing_start_not_a_pass(self) -> None:
        config = self.project / "lefthook.yml"
        lines = config.read_text(encoding="utf-8").splitlines()
        filtered: list[str] = []
        omit_next = False
        for line in lines:
            if omit_next:
                omit_next = False
                continue
            if line == "    - name: marker-2":
                omit_next = True
                continue
            filtered.append(line)
        config.write_text("\n".join(filtered) + "\n", encoding="utf-8")
        result = self._run_hook(self.project, "pre-commit")
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        verification = verify(self._expectations("pre-commit"), self._read_events())
        marker = next(item for item in verification.results if item.hook_id == "marker-2")
        self.assertEqual(marker.outcome, "missing-start")
        self.assertFalse(verification.complete)

    def test_verifier_rejects_bad_order_skip_after_run_and_missing_observation(self) -> None:
        item = HookExpectation("pre-commit", "marker", ("python3", "-c", "pass"))
        start = {"event": "start", "group": item.group, "id": item.hook_id, "command": item.command}
        finish = {
            "event": "finish",
            "group": item.group,
            "id": item.hook_id,
            "command": item.command,
            "exit_code": 0,
        }
        cases = (
            ([finish, start], "invalid-sequence"),
            (
                [
                    start,
                    finish,
                    {"event": "skip", **{k: start[k] for k in ("group", "id", "command")}},
                ],
                "invalid-sequence",
            ),
            (
                [
                    {
                        "event": "skip",
                        "group": item.group,
                        "id": item.hook_id,
                        "command": item.command,
                    },
                    start,
                ],
                "invalid-sequence",
            ),
            ([], "missing-start"),
        )
        for events, expected in cases:
            with self.subTest(expected=expected):
                result = verify([item], events)
                self.assertEqual(result.results[0].outcome, expected)
                self.assertFalse(result.complete)

        optional = HookExpectation("pre-commit", "optional", ("true",), "matching-files", False)
        missing = verify([optional], [])
        self.assertEqual(missing.results[0].outcome, "missing-start")
        explicit_skip = verify(
            [optional],
            [
                {
                    "event": "skip",
                    "group": optional.group,
                    "id": optional.hook_id,
                    "command": optional.command,
                }
            ],
        )
        self.assertTrue(explicit_skip.complete)
        self.assertEqual(explicit_skip.results[0].outcome, "skip")
        mandatory_skip = verify(
            [HookExpectation("pre-commit", "required", ("true",), mandatory=True)],
            [{"event": "skip", "group": "pre-commit", "id": "required", "command": ("true",)}],
        )
        self.assertEqual(mandatory_skip.results[0].outcome, "unexpected-skip")
        self.assertFalse(mandatory_skip.complete)

        duplicate = verify(
            [item],
            [
                start,
                finish,
                {
                    "event": "start",
                    "group": item.group,
                    "id": item.hook_id,
                    "command": item.command,
                },
                finish,
            ],
        )
        self.assertEqual(duplicate.results[0].outcome, "duplicate")
        missing_finish = verify([item], [start])
        self.assertEqual(missing_finish.results[0].outcome, "missing-finish")

    def test_exec_failure_unknown_id_and_command_mismatch_are_distinct(self) -> None:
        expectation = HookExpectation("pre-commit", "exec-id", ("/not/a/program",))
        events = [
            {
                "event": "start",
                "group": expectation.group,
                "id": expectation.hook_id,
                "command": expectation.command,
            },
            {
                "event": "exec-failure",
                "group": expectation.group,
                "id": expectation.hook_id,
                "command": expectation.command,
                "error": "ENOENT",
            },
        ]
        result = verify([expectation], events)
        self.assertEqual(result.results[0].outcome, "exec-failure")
        self.assertFalse(result.complete)

        unknown = verify(
            [expectation],
            [
                {
                    "event": "start",
                    "group": "pre-commit",
                    "id": "foreign",
                    "command": expectation.command,
                }
            ],
        )
        self.assertIn("unknown execution", " ".join(unknown.errors))
        self.assertEqual(unknown.results[0].outcome, "missing-start")

        mismatch = verify(
            [expectation],
            [
                {
                    "event": "start",
                    "group": expectation.group,
                    "id": expectation.hook_id,
                    "command": ("some-other-command",),
                },
                {
                    "event": "finish",
                    "group": expectation.group,
                    "id": expectation.hook_id,
                    "command": ("some-other-command",),
                    "exit_code": 0,
                },
            ],
        )
        self.assertEqual(mismatch.results[0].outcome, "command-mismatch")

    def test_fixture_runner_records_real_exec_failure_and_explicit_skip(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hook-event-helper-") as directory:
            event_file = Path(directory) / "events.jsonl"
            env = clean_git_env(os.environ.copy())
            env["DEVBASE_HOOK_EXPECTATIONS_TRACE"] = str(event_file)
            command = (
                sys.executable,
                str(HELPER),
                "run",
                "--group",
                "pre-commit",
                "--id",
                "exec-id",
                "--",
                "/not/a/program",
            )
            result = subprocess.run(command, env=env, capture_output=True, check=False)
            self.assertEqual(result.returncode, 127)
            events = [json.loads(line) for line in event_file.read_text().splitlines()]
            expectation = HookExpectation("pre-commit", "exec-id", ("/not/a/program",))
            self.assertEqual(verify([expectation], events).results[0].outcome, "exec-failure")

            event_file.unlink()
            optional = HookExpectation("pre-commit", "optional", ("true",), "matching-files", False)
            skip = subprocess.run(
                (
                    sys.executable,
                    str(HELPER),
                    "skip",
                    "--group",
                    "pre-commit",
                    "--id",
                    "optional",
                    "--command",
                    "true",
                ),
                env=env,
                capture_output=True,
                check=False,
            )
            self.assertEqual(skip.returncode, 0)
            skip_events = [json.loads(line) for line in event_file.read_text().splitlines()]
            self.assertTrue(verify([optional], skip_events).complete)

    def test_real_git_hook_groups_observe_commands_args_stdin_and_stdout(self) -> None:
        control = self._control_output("pre-commit")
        precommit = self._run_hook(self.project, "pre-commit")
        self.assertEqual(precommit.returncode, 0, precommit.stderr.decode(errors="replace"))
        self._assert_output_matches(precommit, control)
        observed = verify(self._expectations("pre-commit"), self._read_events())
        self.assertTrue(observed.complete, observed.errors)
        self.assertEqual(
            [item.hook_id for item in observed.results],
            [*MARKERS, "staged-probe", "project-task"],
        )
        probe = json.loads(self.probe.read_text(encoding="utf-8"))
        self.assertEqual(probe["top"], str(self.project))
        self.assertEqual(probe["staged"], "consumer staged\n")
        self.assertEqual(probe["disk"], "consumer staged\n")
        nested_probe = json.loads((self.report_dir / "precommit-nested.json").read_text())
        self.assertEqual(nested_probe["top"], str(self.project))
        self.assertEqual(nested_probe["run_id"], f"run-{self.run_number}")

        msg_control = self._control_output("commit-msg", "commit-message")
        msg = self._run_hook(self.project, "commit-msg")
        self.assertEqual(msg.returncode, 0, msg.stderr.decode(errors="replace"))
        self._assert_output_matches(msg, msg_control)
        self.assertTrue(verify(self._expectations("commit-msg"), self._read_events()).complete)

        self._make_push_commit(self.project)
        self._prepare_partial_sample(self.project)
        refs = (
            f"refs/heads/main {self._git(self.project, 'rev-parse', 'HEAD')} "
            f"refs/heads/topic {'0' * 40}\n"
        ).encode()
        push_control = self._control_output(
            "pre-push",
            "origin",
            "remote path",
            stdin=refs,
            expected_staged="staged blob\n",
            expected_disk="disk bytes\n",
        )
        push = self._run_hook(self.project, "pre-push", stdin=refs)
        self.assertEqual(push.returncode, 0, push.stderr.decode(errors="replace"))
        self._assert_output_matches(push, push_control)
        checked = verify(self._expectations("pre-push"), self._read_events())
        self.assertTrue(checked.complete, checked.errors)
        self.assertEqual(checked.errors, ())
        result = json.loads((self.report_dir / "push.json").read_text(encoding="utf-8"))
        self.assertEqual(result["args"], ["origin", "remote path"])
        self.assertEqual(result["stdin"], refs.decode())
        self.assertEqual(result["run_id"], f"run-{self.run_number}")

    def test_each_of_four_real_markers_fails_independently(self) -> None:
        baseline = self._run_hook(self.project, "pre-commit")
        self.assertEqual(baseline.returncode, 0, baseline.stderr.decode(errors="replace"))
        baseline_events = self._read_events()
        self.assertTrue(verify(self._precommit_expectations(), baseline_events).complete)
        for failing in MARKERS:
            with self.subTest(marker=failing):
                result = self._run_hook(self.project, "pre-commit", fail_marker=failing)
                self.assertNotEqual(result.returncode, 0)
                outcomes = verify(self._precommit_expectations(), self._read_events())
                events = self._read_events()
                by_id = {item.hook_id: item for item in outcomes.results}
                self.assertEqual(by_id[failing].outcome, "body-failure")
                self.assertEqual(by_id[failing].exit_code, 31)
                self.assertEqual(
                    outcomes.errors,
                    (f"pre-commit/{failing}: body-failure",),
                )
                for marker in MARKERS:
                    marker_events = [event for event in events if event["id"] == marker]
                    self.assertEqual(
                        [event["event"] for event in marker_events],
                        ["start", "finish"],
                    )
                    self.assertEqual(
                        [
                            event.get("exit_code")
                            for event in marker_events
                            if event["event"] == "finish"
                        ],
                        [31 if marker == failing else 0],
                    )
                self.assertFalse(any(event["event"] == "exec-failure" for event in events))

    def test_tainted_parent_env_does_not_change_source_refs_index_or_config(self) -> None:
        before = self._source_snapshot()
        sanitized = clean_git_env(self.inherited_poison)
        self.assertFalse(any(name in sanitized for name in GIT_BINDINGS))
        self.assertFalse(
            any(name.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")) for name in sanitized)
        )
        result = self._run_hook(self.project, "pre-commit", poison_with_source=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertEqual(self._source_snapshot(), before)
        self.assertEqual(self.poison_config.read_bytes(), self._poison_config_snapshot)
        self.assertEqual(self.global_config.read_bytes(), self._synthetic_config_snapshot)
        self._assert_configuration_files_unchanged()

    def test_missing_project_task_boundary_fails_before_task_command(self) -> None:
        self._configure_fixture(self.project, clear_project_task=False)
        self._install(self.project)
        self._make_push_commit(self.project)
        self._prepare_partial_sample(self.project)
        head = self._git(self.project, "rev-parse", "HEAD")
        refs = f"refs/heads/main {head} refs/heads/topic {'0' * 40}\n".encode()
        result = self._run_hook(self.project, "pre-push", stdin=refs)
        self.assertNotEqual(result.returncode, 0)
        events = self._read_events()
        verify_events = [event for event in events if event["id"] == "verify"]
        self.assertEqual([event["event"] for event in verify_events], ["start", "finish"])
        self.assertNotEqual(verify_events[-1]["exit_code"], 0)
        self.assertFalse((self.report_dir / "verify.json").exists())
        self.assertFalse((self.report_dir / "full.json").exists())
        self.assertFalse((self.report_dir / "nested.json").exists())

    def test_task_chain_clears_git_bindings_before_included_taskfile_and_nested_git(self) -> None:
        task = shutil.which("task")
        if task is None:
            self.skipTest("Task is not installed")
        self._make_push_commit(self.project)
        expected_head = self._git(self.project, "rev-parse", "HEAD")
        refs = f"refs/heads/main {expected_head} refs/heads/topic {'0' * 40}\n".encode()
        ordinary = self.project / "sample.txt"
        ordinary.write_text("ordinary staged\n", encoding="utf-8")
        self._git(self.project, "add", "sample.txt")
        ordinary_result = self._run_hook(
            self.project,
            "pre-push",
            stdin=refs,
            expected_staged="ordinary staged\n",
            expected_disk="ordinary staged\n",
            expected_index_staged="ordinary staged\n",
            expected_index_disk="ordinary staged\n",
        )
        self.assertEqual(
            ordinary_result.returncode, 0, ordinary_result.stderr.decode(errors="replace")
        )
        ordinary_check = verify(self._expectations("pre-push"), self._read_events())
        self.assertTrue(ordinary_check.complete, ordinary_check.errors)
        self._assert_fresh_reports(
            reports=self._expected_boundary_reports(
                self.project,
                head=expected_head,
                staged="ordinary staged\n",
                disk="ordinary staged\n",
            )
        )
        ordinary_full = self.report_dir / "full.json"
        original_full = json.loads(ordinary_full.read_text(encoding="utf-8"))
        poisoned_full = {**original_full, "staged_oid": "0" * 40}
        ordinary_full.write_text(json.dumps(poisoned_full), encoding="utf-8")
        with self.assertRaises(AssertionError):
            self._assert_fresh_reports(
                reports=self._expected_boundary_reports(
                    self.project,
                    head=expected_head,
                    staged="ordinary staged\n",
                    disk="ordinary staged\n",
                )
            )
        ordinary_full.write_text(json.dumps(original_full), encoding="utf-8")

        target = self.project / "sample.txt"
        target.write_text("staged blob\n", encoding="utf-8")
        self._git(self.project, "add", "sample.txt")
        target.write_text("disk bytes\n", encoding="utf-8")
        before = self._source_snapshot()
        result = self._run_hook(self.project, "pre-push", stdin=refs)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        checked = verify(self._expectations("pre-push"), self._read_events())
        self.assertTrue(checked.complete, checked.errors)
        self.assertEqual(checked.errors, ())
        expected_reports = self._expected_boundary_reports(
            self.project,
            head=expected_head,
            staged="staged blob\n",
            disk="disk bytes\n",
        )
        self._assert_fresh_reports(reports=expected_reports)
        self.assertEqual(self._source_snapshot(), before)
        events = self._read_events()
        self.assertEqual(
            [(event["id"], event["event"]) for event in events],
            [
                ("hook-index", "start"),
                ("hook-index", "finish"),
                ("project-task-verify", "start"),
                ("verify", "start"),
                ("full", "start"),
                ("nested-git", "start"),
                ("nested-git", "finish"),
                ("full", "finish"),
                ("verify", "finish"),
                ("project-task-verify", "finish"),
                ("push-arguments", "start"),
                ("push-arguments", "finish"),
            ],
        )
        self.assertLess(
            next(
                i
                for i, event in enumerate(events)
                if event["id"] == "project-task-verify" and event["event"] == "start"
            ),
            next(
                i
                for i, event in enumerate(events)
                if event["id"] == "verify" and event["event"] == "start"
            ),
        )
        self.assertEqual(
            [report.stem for report in sorted(self.report_dir.glob("*.json"))],
            ["full", "hook-index", "nested", "push", "verify"],
        )

        expectations, _ = self._task_chain(verify_calls_full=False)
        expectations.append(self._expectations("pre-push")[-1])
        no_full = self._run_hook(self.project, "pre-push", stdin=refs)
        self.assertEqual(no_full.returncode, 0, no_full.stderr.decode(errors="replace"))
        missing_full = verify(expectations, self._read_events())
        self.assertFalse(missing_full.complete)
        self.assertEqual(
            missing_full.errors,
            (
                "pre-push/full: missing-start",
                "pre-push/nested-git: missing-start",
            ),
        )
        self.assertFalse((self.report_dir / "full.json").exists())

    def test_stale_report_cannot_satisfy_missing_nested_git_observation(self) -> None:
        stale = {
            "top": str(self.project),
            "head": self._git(self.project, "rev-parse", "HEAD"),
            "run_id": "stale-run",
        }
        (self.report_dir / "nested.json").write_text(json.dumps(stale), encoding="utf-8")
        (self.project / "child.yml").write_text(
            "version: '3'\ntasks:\n  nested:\n    silent: true\n    cmds:\n      - true\n",
            encoding="utf-8",
        )
        self._make_push_commit(self.project)
        self._prepare_partial_sample(self.project)
        head = self._git(self.project, "rev-parse", "HEAD")
        refs = f"refs/heads/main {head} refs/heads/topic {'0' * 40}\n".encode()
        result = self._run_hook(self.project, "pre-push", stdin=refs)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        checked = verify(self._expectations("pre-push"), self._read_events())
        nested = next(item for item in checked.results if item.hook_id == "nested-git")
        self.assertEqual(nested.outcome, "missing-start")
        self.assertFalse(checked.complete)
        self.assertFalse((self.report_dir / "nested.json").exists())
        for name in ("verify", "full"):
            report = json.loads((self.report_dir / f"{name}.json").read_text(encoding="utf-8"))
            self.assertEqual(report["run_id"], f"run-{self.run_number}")

    def test_second_clone_alternate_index_and_split_index_are_isolated(self) -> None:
        clone = self.home / "second-clone"
        result = self._run(["git", "clone", "-q", str(self.project), str(clone)], cwd=self.home)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self._configure_push_remote(clone)
        self._install(clone)
        self._make_push_commit(clone)
        tracked = clone / "sample.txt"
        tracked.write_text("clone staged\n", encoding="utf-8")
        self._git(clone, "add", "sample.txt")
        tracked.write_text("clone disk\n", encoding="utf-8")
        alternate = self.home / "alternate-index"
        self._git_with_index(clone, alternate, "read-tree", "HEAD")
        tracked.write_text("alternate staged\n", encoding="utf-8")
        self._git_with_index(clone, alternate, "add", "sample.txt")
        tracked.write_text("alternate disk\n", encoding="utf-8")
        alternate_oid = self._git_with_index(clone, alternate, "rev-parse", ":sample.txt")
        default_oid = self._git(clone, "rev-parse", ":sample.txt")
        self.assertNotEqual(alternate_oid, default_oid)
        head = self._git(clone, "rev-parse", "HEAD")
        refs = f"refs/heads/main {head} refs/heads/topic {'0' * 40}\n".encode()

        ignored_alt = self._run_hook(
            clone,
            "pre-push",
            stdin=refs,
            expected_staged="clone staged\n",
            expected_disk="clone disk\n",
            expected_index_staged="alternate staged\n",
            expected_index_disk="alternate disk\n",
        )
        self.assertNotEqual(ignored_alt.returncode, 0)
        ignored_events = self._read_events()
        hook_index = next(
            item
            for item in verify(self._expectations("pre-push"), ignored_events).results
            if item.hook_id == "hook-index"
        )
        self.assertEqual(hook_index.outcome, "body-failure")
        self.assertFalse((self.report_dir / "verify.json").exists())

        result = self._run_hook(
            clone,
            "pre-push",
            stdin=refs,
            index_file=alternate,
            expected_staged="clone staged\n",
            expected_disk="alternate disk\n",
            expected_index_staged="alternate staged\n",
            expected_index_disk="alternate disk\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        checked = verify(self._expectations("pre-push"), self._read_events())
        self.assertTrue(checked.complete, checked.errors)
        alternate_reports = self._expected_boundary_reports(
            clone,
            head=head,
            staged="clone staged\n",
            disk="alternate disk\n",
            hook_index_staged="alternate staged\n",
            hook_index_disk="alternate disk\n",
            index_file=alternate,
        )
        self._assert_fresh_reports(reports=alternate_reports)
        nested_path = self.report_dir / "nested.json"
        nested_original = json.loads(nested_path.read_text(encoding="utf-8"))
        nested_path.write_text(
            json.dumps({**nested_original, "head": "f" * 40}),
            encoding="utf-8",
        )
        with self.assertRaises(AssertionError):
            self._assert_fresh_reports(reports=alternate_reports)
        nested_path.write_text(json.dumps(nested_original), encoding="utf-8")

        tracked.write_text("split staged\n", encoding="utf-8")
        self._git(clone, "add", "sample.txt")
        tracked.write_text("split disk\n", encoding="utf-8")
        self._git(clone, "update-index", "--split-index")
        split_entries = self._git(clone, "ls-files", "--stage", "-z")
        split_oid = self._git(clone, "rev-parse", ":sample.txt")
        split_head = self._git(clone, "rev-parse", "HEAD")
        split_refs = f"refs/heads/main {split_head} refs/heads/topic {'0' * 40}\n".encode()
        result = self._run_hook(
            clone,
            "pre-push",
            stdin=split_refs,
            expected_staged="split staged\n",
            expected_disk="split disk\n",
            expected_index_staged="split staged\n",
            expected_index_disk="split disk\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        checked = verify(self._expectations("pre-push"), self._read_events())
        self.assertTrue(checked.complete, checked.errors)
        self.assertEqual(self._git(clone, "ls-files", "--stage", "-z"), split_entries)
        self.assertEqual(self._git(clone, "rev-parse", ":sample.txt"), split_oid)
        self._assert_fresh_reports(
            reports=self._expected_boundary_reports(
                clone,
                head=split_head,
                staged="split staged\n",
                disk="split disk\n",
            )
        )

    def test_stage_fixed_is_a_separate_native_hook_case(self) -> None:
        self._configure_fixture(self.project, stage_fixed=True)
        self._install(self.project)
        target = self.project / "fix.txt"
        target.write_text("bad staged\n", encoding="utf-8")
        self._git(self.project, "add", "fix.txt")
        target.write_text("bad staged\nlocal change\n", encoding="utf-8")
        result = self._run_hook(self.project, "pre-commit")
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        results = verify(
            [*self._precommit_expectations(), self._stage_fixed_expectation()],
            self._read_events(),
        )
        self.assertTrue(results.complete, results.errors)
        staged = self._git(self.project, "show", ":fix.txt")
        disk = target.read_text(encoding="utf-8")
        self.assertEqual(staged, "good staged")
        self.assertEqual(disk, "good staged\nlocal change\n")

    def test_existing_hook_check_stdout_contract_is_exact(self) -> None:
        project = self.project
        common, hooks = project / ".git", project / ".git/hooks"
        with (
            patch.object(devbase_hooks, "_paths", return_value=(common, hooks)),
            patch.object(devbase_hooks, "_forbidden_exclude_values", return_value=set()),
            patch.object(
                devbase_hooks,
                "_launcher",
                return_value=("", False, ["pre-commit", "pre-push"], True),
            ),
            patch.object(devbase_hooks, "_check_file"),
            patch.object(devbase_hooks, "_shared_compatibility"),
            patch.dict(os.environ, {"DEVBASE_ACTIVE_HOOK": ""}),
        ):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = devbase_hooks.run("hook-check", project, ROOT, "", "")
            self.assertEqual(code, 0)
            self.assertEqual(output.getvalue().encode(), b"")
        with (
            patch.object(devbase_hooks, "_paths", return_value=(common, hooks)),
            patch.object(devbase_hooks, "_forbidden_exclude_values", return_value=set()),
            patch.object(
                devbase_hooks,
                "_launcher",
                return_value=("", False, ["pre-commit", "pre-push"], True),
            ),
            patch.object(devbase_hooks, "_check_file"),
            patch.object(devbase_hooks, "_shared_compatibility"),
            patch.dict(os.environ, {"DEVBASE_ACTIVE_HOOK": "pre-push"}),
        ):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = devbase_hooks.run("hook-check", project, ROOT, "", "")
            self.assertEqual(code, 0)
            self.assertEqual(output.getvalue().encode(), b"--force\n")


if __name__ == "__main__":
    unittest.main()
