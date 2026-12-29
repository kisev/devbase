"""Offline tests for the Go stack profile, checks, hook, pins and documentation."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"

GO_COMPONENTS = ("go.fmt", "go.vet", "go.staticcheck", "go.govulncheck")
GO_CHECKS = {
    "go.gofmt": (
        "go.fmt",
        "go",
        'files=$(gofmt -l .) && test -z "$files"',
        ("fast", "full"),
        "dev:check-go-gofmt",
    ),
    "go.vet": (
        "go.vet",
        "go",
        "go vet ./...",
        ("fast", "full"),
        "dev:check-go-vet",
    ),
    "go.staticcheck": (
        "go.staticcheck",
        "staticcheck",
        "staticcheck ./...",
        ("fast", "full"),
        "dev:check-go-staticcheck",
    ),
    "go.govulncheck": (
        "go.govulncheck",
        "govulncheck",
        "govulncheck ./...",
        ("full",),
        "dev:check-go-govulncheck",
    ),
}
GO_PINS = {
    "go": "1.27.5",
    "staticcheck": "2026.2.2",
    "go:golang.org/x/vuln/cmd/govulncheck": "1.11.0",
}


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_stack_go_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()


class GoStackTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-go-test-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    def _git(self, repo: Path, *args: str) -> None:
        subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=DevBase Go Test",
                "-c",
                "user.email=devbase-go-test@example.invalid",
                *args,
            ],
            capture_output=True,
            text=True,
            check=True,
        )

    def make_source(self) -> Path:
        source = self.base / "fixture-source"
        source.mkdir()
        (source / "scripts").mkdir()
        shutil.copyfile(SCRIPT, source / "scripts" / "devbase.py")
        shutil.copyfile(
            REPO / "scripts" / "devbase_hooks.py", source / "scripts" / "devbase_hooks.py"
        )
        shutil.copytree(REPO / "remote", source / "remote")
        shutil.copytree(REPO / "stacks" / "core", source / "stacks" / "core")
        shutil.copytree(REPO / "stacks" / "go", source / "stacks" / "go")
        shutil.copytree(
            REPO / "packs" / "licenses",
            source / "packs" / "licenses",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        shutil.copytree(
            REPO / "templates" / "hooks",
            source / "templates" / "hooks",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        (source / "core").mkdir()
        shutil.copyfile(REPO / "core" / "tools.toml", source / "core" / "tools.toml")
        self._git(source, "init")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-m", "go stack fixture")
        return source

    def make_config(
        self,
        source: Path,
        profiles: list[str] | None = None,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
    ) -> dict:
        return {
            "devbase": {
                "profiles": list(profiles if profiles is not None else ["core"]),
                "components": list(components or []),
                "exclude_components": list(exclude_components or []),
                "source": str(source),
                "extensions": [],
            },
            "license": {
                "copyright_holder": "DevBase Go Test",
                "copyright_year": "2026",
                "policy": {"allow": [], "deny": [], "exceptions": []},
            },
            "overrides": {
                "exclude": [],
                "excluded_tools": [],
                "paths": {},
            },
        }

    def make_project(self, config: dict, name: str = "project") -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        DEVBASE.dump_config(config, project / ".devbase" / "config.toml")
        return project

    def run_cli(
        self,
        command: str,
        *extra: str,
        project: Path,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        run_env = os.environ.copy()
        run_env["PYTHONDONTWRITEBYTECODE"] = "1"
        for key in ("DEVBASE_HOME", "CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            run_env.pop(key, None)
        run_env["XDG_CACHE_HOME"] = str(self.base / "cache")
        if env:
            run_env.update(env)
        if command == "sync" and "--remote" not in extra:
            extra = (*extra, "--remote")
        if (
            command in ("sync", "setup")
            and "--remote" in extra
            and "--expected-commit" not in extra
        ):
            source = None
            if "--devbase" in extra:
                source = Path(extra[extra.index("--devbase") + 1])
            else:
                cfg = project / ".devbase/config.toml"
                if cfg.is_file():
                    import tomllib

                    source = Path(
                        tomllib.loads(cfg.read_text(encoding="utf-8"))["devbase"]["source"]
                    )
            if source is None:
                source = REPO
            commit = subprocess.check_output(
                ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
            ).strip()
            digest = hashlib.sha256((source / "remote/taskfile.yml").read_bytes()).hexdigest()
            extra = (*extra, "--expected-commit", commit, "--expected-include-sha256", digest)
        return subprocess.run(
            [sys.executable, str(SCRIPT), command, "--project", str(project), *extra],
            cwd=str(project),
            capture_output=True,
            text=True,
            env=run_env,
            check=False,
        )

    def combined(self, proc: subprocess.CompletedProcess[str]) -> str:
        return (proc.stdout or "") + (proc.stderr or "")

    def manifest(self, project: Path) -> dict:
        return json.loads((project / ".devbase" / "manifest.json").read_text(encoding="utf-8"))

    def runtime_dir(self, project: Path) -> Path:
        manifest = self.manifest(project)
        self.assertEqual(manifest["schema_version"], 3)
        self.assertRegex(manifest["runtime_sha256"], r"^[0-9a-f]{64}$")
        runtime = (
            self.base
            / "cache"
            / "devbase"
            / manifest["base_source"]["commit"]
            / manifest["runtime_sha256"]
        )
        self.assertTrue(runtime.is_dir(), f"missing verified runtime cache {runtime}")
        return runtime

    def assert_thin_devbase(self, project: Path) -> None:
        entries = {
            path.relative_to(project / ".devbase").as_posix()
            for path in (project / ".devbase").rglob("*")
            if path.is_file()
        }
        self.assertLessEqual(entries, {"config.toml", "gates.toml", "manifest.json"})
        self.assertFalse((project / ".devbase" / "devbase.py").exists())
        self.assertFalse((project / ".devbase" / "taskfile.yml").exists())
        self.assertFalse((project / ".devbase" / "lefthook.yml").exists())
        self.assertFalse((project / ".devbase" / "packs").exists())

    def render_hooks(self, source: Path, project: Path) -> str:
        manifest = self.manifest(project)
        return DEVBASE.render_hooks(source, manifest["components"])

    def check_keys(self, project: Path) -> set[str]:
        return set(self.manifest(project)["check_keys"])

    def task_key(self, task_name: str) -> str:
        rest = task_name.removeprefix("dev:check-")
        profile, check_id = rest.split("-", 1)
        return f"{profile}.{check_id}"

    def make_fake_tools(
        self, directory: Path, names: tuple[str, ...], log: Path, *, exit_code: int = 0
    ) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            tool = directory / name
            tool.write_text(
                "#!/bin/sh\n"
                f"printf '%s\\n' \"{name} $*\" >> {json.dumps(str(log))}\n"
                f"exit {exit_code}\n",
                encoding="utf-8",
            )
            tool.chmod(0o755)

    def run_check(
        self,
        task_name: str,
        project: Path,
        source: Path | None = None,
        *,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        del source
        runtime = self.runtime_dir(project)
        run_env = os.environ.copy()
        run_env["PYTHONDONTWRITEBYTECODE"] = "1"
        for key in ("DEVBASE_HOME", "CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            run_env.pop(key, None)
        run_env["XDG_CACHE_HOME"] = str(self.base / "cache")
        if env:
            run_env.update(env)
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(runtime / "scripts" / "devbase.py"),
                "run-check",
                task_name,
                "--project",
                str(project),
                "--devbase",
                str(runtime),
            ],
            cwd=str(project),
            capture_output=True,
            text=True,
            env=run_env,
            check=False,
        )

    def check_mapping(
        self,
        source: Path,
        profiles: list[str],
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
    ) -> dict[str, str]:
        config = self.make_config(
            source,
            profiles=profiles,
            components=components,
            exclude_components=exclude_components,
        )
        canonical = DEVBASE.canonical_profiles(config)
        checks = DEVBASE.load_profile_checks(source, canonical, config)
        return {check.key: check.task_name for check in checks}

    def write_gates(
        self,
        project: Path,
        mapping: dict[str, str],
        *,
        full: list[str] | None = None,
        profile_checks: dict[str, str] | None = None,
    ) -> None:
        used_mapping = mapping if profile_checks is None else profile_checks
        full_tasks = ["unit-test", *mapping.values()] if full is None else full
        prepush = ["unit-test"]
        license_task = used_mapping.get("core.license-policy")
        if license_task and license_task in full_tasks:
            prepush.append(license_task)
        lines = [
            'required = ["unit-test"]',
            'fast = ["unit-test"]',
            f"pre-push = {json.dumps(prepush)}",
            f"full = {json.dumps(full_tasks)}",
            "",
            "[profile_checks]",
        ]
        for key in sorted(used_mapping):
            lines.append(f"{json.dumps(key)} = {json.dumps(used_mapping[key])}")
        path = project / ".devbase" / "gates.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_go_preset_equals_explicit_components(self) -> None:
        source = self.make_source()
        preset_config = self.make_config(source, profiles=["core", "go"])
        explicit_config = self.make_config(
            source, profiles=["core"], components=list(GO_COMPONENTS)
        )

        self.assertEqual(
            DEVBASE.effective_components(preset_config),
            DEVBASE.effective_components(explicit_config),
        )
        preset_checks = [
            (check.key, check.component, check.task_name, check.command, check.tiers)
            for check in DEVBASE.load_profile_checks(source, ["core", "go"], preset_config)
            if check.profile == "go"
        ]
        explicit_checks = [
            (check.key, check.component, check.task_name, check.command, check.tiers)
            for check in DEVBASE.load_profile_checks(source, ["core"], explicit_config)
            if check.profile == "go"
        ]
        self.assertEqual(preset_checks, explicit_checks)
        self.assertEqual(
            [item[1] for item in preset_checks],
            list(GO_COMPONENTS),
        )

        preset_project = self.make_project(preset_config, name="preset")
        explicit_project = self.make_project(explicit_config, name="explicit")
        for project in (preset_project, explicit_project):
            sync = self.run_cli("sync", project=project)
            self.assertEqual(sync.returncode, 0, self.combined(sync))

        preset_manifest = self.manifest(preset_project)
        explicit_manifest = self.manifest(explicit_project)
        self.assertEqual(preset_manifest["components"], explicit_manifest["components"])
        self.assertEqual(preset_manifest["files"], explicit_manifest["files"])
        self.assertEqual(preset_manifest["check_keys"], explicit_manifest["check_keys"])
        self.assertEqual(preset_manifest["runtime_sha256"], explicit_manifest["runtime_sha256"])
        self.assertEqual(preset_manifest["base_fingerprint"], explicit_manifest["base_fingerprint"])
        for component in GO_COMPONENTS:
            self.assertIn(component, preset_manifest["components"])
        for project in (preset_project, explicit_project):
            self.assert_thin_devbase(project)
            runtime = self.runtime_dir(project)
            for runtime_input in (
                "scripts/devbase.py",
                "scripts/devbase_hooks.py",
                "remote/taskfile.yml",
                "remote/lefthook.yml",
                "stacks/go/checks.toml",
                "templates/hooks/go.fmt.yml",
                "packs/licenses/license_policy.py",
            ):
                self.assertTrue((runtime / runtime_input).is_file(), runtime_input)
            self.assertFalse((runtime / "packs/licenses/license-policy.toml").exists())
            for absent in (
                ".devbase/devbase.py",
                ".devbase/taskfile.yml",
                ".devbase/lefthook.yml",
                ".devbase/packs/licenses/license_policy.py",
            ):
                self.assertNotIn(absent, self.manifest(project)["files"])
        preset_hooks = self.render_hooks(source, preset_project)
        explicit_hooks = self.render_hooks(source, explicit_project)
        self.assertEqual(preset_hooks, explicit_hooks)
        self.assertIn("name: gofmt", preset_hooks)

    def test_go_check_contract_tasks_tiers_and_gates(self) -> None:
        source = self.make_source()
        raw_checks = tomllib.loads(
            (REPO / "stacks" / "go" / "checks.toml").read_text(encoding="utf-8")
        )["checks"]
        self.assertEqual(len(raw_checks), len(GO_CHECKS))
        raw_by_key = {f"go.{entry['id']}": entry for entry in raw_checks}
        for key, (component, tool, command, tiers, _task) in GO_CHECKS.items():
            with self.subTest(check=key):
                entry = raw_by_key[key]
                self.assertEqual(entry["component"], component)
                self.assertEqual(entry["tool"], tool)
                self.assertEqual(entry["command"], command)
                self.assertEqual(tuple(entry["tiers"]), tiers)

        config = self.make_config(source, profiles=["core", "go"])
        checks = {
            check.key: check
            for check in DEVBASE.load_profile_checks(source, ["core", "go"], config)
        }
        for key, (component, tool, command, tiers, task_name) in GO_CHECKS.items():
            with self.subTest(check=key):
                check = checks[key]
                self.assertEqual(check.component, component)
                self.assertEqual(check.tool, tool)
                self.assertEqual(check.command, command)
                self.assertEqual(check.tiers, tiers)
                self.assertEqual(check.task_name, task_name)

        project = self.make_project(config, name="go-gates")
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assert_thin_devbase(project)
        self.runtime_dir(project)
        check_keys = self.check_keys(project)
        fake_bin = self.base / "bin-go-gates"
        log = self.base / "go-gates-invocations.log"
        self.make_fake_tools(fake_bin, ("go", "gofmt", "staticcheck", "govulncheck"), log)
        check_env = {"PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}
        for key, (_component, _tool, command, _tiers, task_name) in GO_CHECKS.items():
            with self.subTest(task=key):
                self.assertIn(key, check_keys)
                log.unlink(missing_ok=True)
                result = self.run_check(task_name, project, source, env=check_env)
                self.assertEqual(result.returncode, 0, self.combined(result))
                lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
                expected_line = {
                    "go.gofmt": "gofmt -l .",
                    "go.vet": "go vet ./...",
                    "go.staticcheck": "staticcheck ./...",
                    "go.govulncheck": "govulncheck ./...",
                }[key]
                self.assertIn(expected_line, lines)
                self.assertIsNotNone(command)
        before = log.read_text(encoding="utf-8") if log.exists() else ""
        unknown = self.run_check("dev:check-go-missing", project, source, env=check_env)
        self.assertNotEqual(unknown.returncode, 0)
        self.assertIn("dev:check-go-missing", self.combined(unknown))
        after = log.read_text(encoding="utf-8") if log.exists() else ""
        self.assertEqual(after, before)

        mapping = self.check_mapping(source, ["core", "go"])
        for key, (_component, _tool, _command, _tiers, task_name) in GO_CHECKS.items():
            self.assertEqual(mapping[key], task_name)
        self.assertEqual(mapping["core.license-policy"], "dev:check-core-license-policy")
        self.write_gates(project, mapping)
        gates = self.run_cli("gates", project=project)
        self.assertEqual(gates.returncode, 0, self.combined(gates))
        self.assertEqual(gates.stdout.strip(), "ok")

        for key, (_component, _tool, _command, _tiers, task_name) in GO_CHECKS.items():
            with self.subTest(missing_mapping=key):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                self.write_gates(project, mapping, profile_checks=missing_mapping)
                missing = self.run_cli("gates", project=project)
                self.assertNotEqual(missing.returncode, 0, self.combined(missing))
                self.assertIn(key, self.combined(missing))
                self.assertIn("not mapped", self.combined(missing))

            with self.subTest(missing_full=key):
                bad_full = [task for task in mapping.values() if task != task_name]
                self.write_gates(project, mapping, full=["unit-test", *bad_full])
                not_full = self.run_cli("gates", project=project)
                self.assertNotEqual(not_full.returncode, 0, self.combined(not_full))
                self.assertIn(key, self.combined(not_full))
                self.assertIn("missing from full tier", self.combined(not_full))

    def test_gofmt_failure_cases_through_native_task_and_tiers(self) -> None:
        task_path = shutil.which("task")
        self.assertIsNotNone(task_path, "task must be installed")
        assert task_path is not None
        task_bin = Path(task_path).resolve().parent

        source = self.make_source()
        config = self.make_config(
            source,
            profiles=["core"],
            components=["go.fmt"],
            exclude_components=["core.lefthook", "core.license-policy"],
        )
        project = self.make_project(config, name="gofmt-consumer")
        checks = {check.key: check for check in DEVBASE.load_profile_checks(source, None, config)}
        self.assertEqual(set(checks), {"core.sync-check", "go.gofmt"})
        gofmt_body = DEVBASE.render_profile_check_tasks([checks["go.gofmt"]], "")
        native_taskfile = f"version: '3'\ntasks:\n{gofmt_body}\n"
        (project / "taskfile.yml").write_text(
            native_taskfile
            + "\n"
            + "  dev:check-core-sync-check:\n"
            + '    desc: "Synthetic consumer tier placeholder"\n'
            + '    dir: "{{.ROOT_DIR}}"\n'
            + "    cmds:\n"
            + '      - ":"\n',
            encoding="utf-8",
        )
        (project / ".devbase" / "gates.toml").write_text(
            "\n".join(
                (
                    'required = ["dev:check-core-sync-check", "dev:check-go-gofmt"]',
                    'fast = ["dev:check-core-sync-check", "dev:check-go-gofmt"]',
                    'pre-push = ["dev:check-core-sync-check", "dev:check-go-gofmt"]',
                    'full = ["dev:check-core-sync-check", "dev:check-go-gofmt"]',
                    "",
                    "[profile_checks]",
                    '"core.sync-check" = "dev:check-core-sync-check"',
                    '"go.gofmt" = "dev:check-go-gofmt"',
                    "",
                )
            ),
            encoding="utf-8",
        )

        native_dir = self.base / "gofmt-native-task"
        native_dir.mkdir()
        fake_bin = self.base / "gofmt-fake-bin"
        fake_bin.mkdir()
        log = self.base / "gofmt-invocations.log"
        isolated_home = self.base / "gofmt-home"
        for relative in ("cache", "config", "data", "tmp"):
            (isolated_home / relative).mkdir(parents=True)
        env = {
            "HOME": str(isolated_home),
            "XDG_CACHE_HOME": str(isolated_home / "cache"),
            "XDG_CONFIG_HOME": str(isolated_home / "config"),
            "XDG_DATA_HOME": str(isolated_home / "data"),
            "TMPDIR": str(isolated_home / "tmp"),
            "PATH": f"{fake_bin}{os.pathsep}{task_bin}",
            "PYTHONDONTWRITEBYTECODE": "1",
            "LC_ALL": "C",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
        }
        cases = (
            ("formatted", "", 0, ()),
            ("unformatted", "main.go\n", 0, ("Failed to run task", "exit status 1")),
            (
                "syntax-error",
                "main.go:1:1: expected 'package', found 'EOF'\n",
                2,
                ("main.go:1:1: expected 'package', found 'EOF'", "exit status 2"),
            ),
            ("missing-gofmt", "", 127, ("executable file not found", "exit status 127")),
        )

        for case_name, diagnostic, exit_code, failure_fragments in cases:
            with self.subTest(case=case_name):
                fake_gofmt = fake_bin / "gofmt"
                if case_name == "missing-gofmt":
                    fake_gofmt.unlink(missing_ok=True)
                else:
                    fake_gofmt.write_text(
                        f"#!{sys.executable}\n"
                        "import sys\n"
                        "from pathlib import Path\n"
                        f"Path({json.dumps(str(log))}).write_text("
                        "' '.join(sys.argv[1:]), encoding='utf-8')\n"
                        + (
                            f"sys.stdout.write({json.dumps(diagnostic)})\n"
                            if case_name == "unformatted"
                            else ""
                        )
                        + (
                            f"sys.stderr.write({json.dumps(diagnostic)})\n"
                            if case_name == "syntax-error"
                            else ""
                        )
                        + f"sys.exit({exit_code})\n",
                        encoding="utf-8",
                    )
                    fake_gofmt.chmod(0o755)
                for route in ("component", "fast", "full"):
                    with self.subTest(case=case_name, route=route):
                        log.unlink(missing_ok=True)
                        if route == "component":
                            result = subprocess.run(
                                [
                                    str(task_path),
                                    "--offline",
                                    "--taskfile",
                                    "-",
                                    "dev:check-go-gofmt",
                                ],
                                cwd=native_dir,
                                env=env,
                                input=native_taskfile,
                                capture_output=True,
                                text=True,
                                check=False,
                            )
                        else:
                            result = self.run_cli(route, project=project, env=env)
                        if not failure_fragments:
                            self.assertEqual(result.returncode, 0, self.combined(result))
                        else:
                            self.assertNotEqual(result.returncode, 0, self.combined(result))
                            for fragment in failure_fragments:
                                self.assertIn(fragment, result.stderr, self.combined(result))
                            if diagnostic:
                                self.assertNotIn(diagnostic.strip(), result.stdout)
                        if case_name == "missing-gofmt":
                            self.assertFalse(log.exists(), "fake gofmt ran despite missing tool")
                        else:
                            self.assertTrue(log.is_file(), "fake gofmt was not invoked")
                            self.assertEqual(log.read_text(encoding="utf-8"), "-l .")

    def test_gofmt_hook_scope_and_govulncheck_absence_from_hooks_and_prepush(self) -> None:
        hook_path = REPO / "templates" / "hooks" / "go.fmt.yml"
        hook_text = hook_path.read_text(encoding="utf-8")
        self.assertIn("- name: gofmt", hook_text)
        self.assertIn('glob: "*.go"', hook_text)
        self.assertEqual(hook_text.count("- name:"), 1)
        run_lines = [line for line in hook_text.splitlines() if line.strip().startswith("run:")]
        self.assertEqual(len(run_lines), 1)
        self.assertIn("gofmt -l", run_lines[0])
        self.assertIn("{staged_files}", run_lines[0])
        self.assertIn("test -z", run_lines[0])

        for component in ("go.vet", "go.staticcheck", "go.govulncheck"):
            with self.subTest(component=component):
                self.assertFalse((REPO / "templates" / "hooks" / f"{component}.yml").exists())

        source = self.make_source()
        config = self.make_config(source, profiles=["core", "go"])
        checks = {
            check.key: check
            for check in DEVBASE.load_profile_checks(source, ["core", "go"], config)
        }
        self.assertEqual(checks["go.govulncheck"].tiers, ("full",))
        for tier in ("fast", "pre-push"):
            self.assertNotIn(tier, checks["go.govulncheck"].tiers)

        project = self.make_project(config, name="hook-scope")
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assert_thin_devbase(project)
        rendered = self.render_hooks(source, project)
        self.assertIn("name: gofmt", rendered)
        self.assertIn('glob: "*.go"', rendered)
        self.assertIn("gofmt -l {staged_files}", rendered)
        self.assertNotIn("govulncheck", rendered)
        self.assertNotIn("staticcheck", rendered)
        self.assertNotIn("go vet", rendered)
        self.assertNotIn("pre-push", rendered)

    def test_go_components_are_selectable_and_excludable(self) -> None:
        source = self.make_source()

        staticcheck_only = self.make_project(
            self.make_config(source, profiles=["core"], components=["go.staticcheck"]),
            name="staticcheck-only",
        )
        sync = self.run_cli("sync", project=staticcheck_only)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assert_thin_devbase(staticcheck_only)
        keys = self.check_keys(staticcheck_only)
        self.assertIn("go.staticcheck", keys)
        for absent in ("go.gofmt", "go.vet", "go.govulncheck"):
            self.assertNotIn(absent, keys)
        hooks = self.render_hooks(source, staticcheck_only)
        self.assertNotIn("gofmt", hooks)
        manifest = self.manifest(staticcheck_only)
        self.assertIn("go.staticcheck", manifest["components"])
        for component in ("go.fmt", "go.vet", "go.govulncheck"):
            self.assertNotIn(component, manifest["components"])
        mapping = self.check_mapping(source, ["core"], components=["go.staticcheck"])
        self.assertIn("go.staticcheck", mapping)
        for key in ("go.gofmt", "go.vet", "go.govulncheck"):
            self.assertNotIn(key, mapping)

        fmt_only = self.make_project(
            self.make_config(source, profiles=["core"], components=["go.fmt"]),
            name="fmt-only",
        )
        sync = self.run_cli("sync", project=fmt_only)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        keys = self.check_keys(fmt_only)
        self.assertIn("go.gofmt", keys)
        self.assertNotIn("go.govulncheck", keys)
        hooks = self.render_hooks(source, fmt_only)
        self.assertIn("name: gofmt", hooks)

        for excluded in ("go.fmt", "go.vet", "go.staticcheck", "go.govulncheck"):
            with self.subTest(excluded=excluded):
                project = self.make_project(
                    self.make_config(
                        source,
                        profiles=["core", "go"],
                        exclude_components=[excluded],
                    ),
                    name=f"exclude-{excluded.replace('.', '-')}",
                )
                sync = self.run_cli("sync", project=project)
                self.assertEqual(sync.returncode, 0, self.combined(sync))
                keys = self.check_keys(project)
                excluded_key = {component: key for key, (component, *_rest) in GO_CHECKS.items()}[
                    excluded
                ]
                self.assertNotIn(excluded_key, keys)
                for other in set(GO_CHECKS) - {excluded_key}:
                    self.assertIn(other, keys)
                manifest = self.manifest(project)
                self.assertNotIn(excluded, manifest["components"])
                mapping = self.check_mapping(source, ["core", "go"], exclude_components=[excluded])
                self.assertNotIn(excluded, mapping)
                if excluded == "go.fmt":
                    hooks = self.render_hooks(source, project)
                    self.assertNotIn("gofmt", hooks)

    def test_go_pins_match_canonical_metadata_and_mise_mirror(self) -> None:
        canonical = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        mise = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        canonical_tools = canonical["tools"]
        mise_tools = mise["tools"]

        for pin, version in GO_PINS.items():
            with self.subTest(pin=pin):
                self.assertEqual(canonical_tools[pin], version)
                self.assertEqual(mise_tools[pin], version)

        self.assertTrue("go:golang.org/x/vuln/cmd/govulncheck" in canonical_tools)
        for unbundled in ("gofmt", "go-vet", "vet"):
            self.assertNotIn(unbundled, canonical_tools)
            self.assertNotIn(unbundled, mise_tools)

        go_tools = canonical["profile_tools"]["go"]
        self.assertEqual(
            go_tools,
            ["go", "staticcheck", "go:golang.org/x/vuln/cmd/govulncheck"],
        )
        for tool in go_tools:
            with self.subTest(profile_tool=tool):
                self.assertIn(tool, canonical_tools)
                self.assertIn(tool, mise_tools)
                self.assertEqual(mise_tools[tool], canonical_tools[tool])

        self.assertEqual(DEVBASE.COMPONENT_TOOLS["go.fmt"], ("go",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["go.vet"], ("go",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["go.staticcheck"], ("staticcheck",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["go.govulncheck"], ("govulncheck",))

    def test_go_readme_documents_bundled_tooling_stdlib_and_govulncheck_caveat(self) -> None:
        text = (REPO / "stacks" / "go" / "README.md").read_text(encoding="utf-8")
        lowered = text.lower()
        for needle in (
            '`go = "1.27.5"`',
            '`staticcheck = "2026.2.2"`',
            '"go:golang.org/x/vuln/cmd/govulncheck" = "1.11.0"',
            "gofmt",
            "go vet",
            "ship with",
            "standard library",
            "`flag`",
            "third-party",
            "vulnerability database",
            "network access",
            "offline",
            "module cache",
            "local vulnerability database",
            "`-db`",
            "mirror",
            "unreachable",
            "failure",
            "`full`",
            "`pre-push`",
            "no hook",
            "never invoke `govulncheck`",
            "no network access",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle.lower(), lowered)
        self.assertNotIn("profile.toml", text)
        self.assertIn("go.govulncheck", text)

    def test_isolated_fixture_sync_check_and_no_tool_or_network_invocation(self) -> None:
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core", "go"]),
            name="isolated-go-project",
        )
        sentinel_bin = self.base / "sentinel-bin"
        sentinel_bin.mkdir()
        log_path = self.base / "tool-invocations.log"
        for binary in ("go", "gofmt", "govulncheck", "staticcheck", "curl", "wget"):
            script = sentinel_bin / binary
            script.write_text(
                "#!/bin/sh\n"
                f"printf '%s\\n' {shlex.quote(binary)} >> {shlex.quote(str(log_path))}\n"
                "exit 97\n",
                encoding="utf-8",
            )
            script.chmod(0o755)
        unreachable_proxy = "http://127.0.0.1:9"
        env = {
            "PATH": f"{sentinel_bin}{os.pathsep}{os.environ.get('PATH', '')}",
            "http_proxy": unreachable_proxy,
            "https_proxy": unreachable_proxy,
            "HTTP_PROXY": unreachable_proxy,
            "HTTPS_PROXY": unreachable_proxy,
            "ALL_PROXY": unreachable_proxy,
            "all_proxy": unreachable_proxy,
            "NO_PROXY": "localhost,127.0.0.1",
            "no_proxy": "localhost,127.0.0.1",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
        }

        sync = self.run_cli("sync", project=project, env=env)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        for expected in (".editorconfig", ".devbase/manifest.json"):
            self.assertTrue((project / expected).is_file(), expected)
        for absent in (
            ".devbase/devbase.py",
            ".devbase/taskfile.yml",
            ".devbase/lefthook.yml",
            ".devbase/packs",
        ):
            self.assertFalse((project / absent).exists(), absent)
        self.assert_thin_devbase(project)
        self.runtime_dir(project)
        manifest = self.manifest(project)
        self.assertEqual(manifest["profiles"], ["core", "go"])
        for component in GO_COMPONENTS:
            self.assertIn(component, manifest["components"])
        keys = set(manifest["check_keys"])
        for key in GO_CHECKS:
            self.assertIn(key, keys)
        self.assertIn("core.license-policy", keys)
        hooks = self.render_hooks(source, project)
        self.assertIn("name: gofmt", hooks)
        self.assertNotIn("govulncheck", hooks)
        self.assertNotIn("staticcheck", hooks)

        check = self.run_cli("check", project=project, env=env)
        self.assertEqual(check.returncode, 0, self.combined(check))
        self.assertEqual(check.stdout.strip(), "OK")

        dry_run = self.run_cli("sync", "--dry-run", project=project, env=env)
        self.assertEqual(dry_run.returncode, 0, self.combined(dry_run))
        self.assertIn("No changes", dry_run.stdout)

        mapping = self.check_mapping(source, ["core", "go"])
        self.write_gates(project, mapping)
        gates = self.run_cli("gates", project=project, env=env)
        self.assertEqual(gates.returncode, 0, self.combined(gates))
        self.assertEqual(gates.stdout.strip(), "ok")

        self.assertFalse(
            log_path.exists(),
            log_path.read_text(encoding="utf-8") if log_path.exists() else "",
        )

    def test_staged_runtime_hooks_run_selected_jobs_offline(self) -> None:
        self.assertIsNotNone(shutil.which("lefthook"), "lefthook must be installed")
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core", "go"]), name="staged-hooks"
        )
        (project / "remote").mkdir(parents=True)
        (project / "remote" / "lefthook.yml").write_bytes(
            (REPO / "remote" / "lefthook.yml").read_bytes()
        )
        (project / "lefthook.yml").write_text(
            "no_auto_install: true\n"
            "extends: [remote/lefthook.yml]\n"
            "\n"
            "pre-commit:\n"
            "  jobs:\n"
            "    - name: devbase-guard\n"
            "      run: task --offline dev:hook-check\n",
            encoding="utf-8",
        )
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        runtime = self.runtime_dir(project)
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        for key in ("CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            env.pop(key, None)
        env["XDG_CACHE_HOME"] = str(self.base / "cache")
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        for command in (
            ["git", "init", "-qb", "main"],
            ["git", "config", "user.name", "DevBase Stack Test"],
            ["git", "config", "user.email", "devbase-test@example.invalid"],
        ):
            result = subprocess.run(
                command, cwd=project, env=env, capture_output=True, text=True, check=False
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        (project / "sample.go").write_text("package fixture\n", encoding="utf-8")
        add = subprocess.run(
            ["git", "add", "sample.go"],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(add.returncode, 0, add.stderr)

        fake_bin = self.base / "bin-go-staged"
        log = self.base / "go-staged-invocations.log"
        self.make_fake_tools(
            fake_bin, ("gitleaks", "gofmt", "go", "staticcheck", "govulncheck"), log
        )
        hook_env = env.copy()
        hook_env["PATH"] = f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"
        staged = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(runtime / "scripts" / "devbase.py"),
                "staged",
                "--project",
                str(project),
                "--devbase",
                str(runtime),
            ],
            cwd=project,
            env=hook_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(staged.returncode, 0, self.combined(staged))
        lines = log.read_text(encoding="utf-8").splitlines()
        self.assertIn("gofmt -l sample.go", lines)
        self.assertFalse(
            any(
                "govulncheck" in line or "staticcheck" in line or "go vet" in line for line in lines
            )
        )

        self.make_fake_tools(fake_bin, ("gofmt",), log, exit_code=9)
        log.unlink(missing_ok=True)
        failure = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(runtime / "scripts" / "devbase.py"),
                "staged",
                "--project",
                str(project),
                "--devbase",
                str(runtime),
            ],
            cwd=project,
            env=hook_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn(
            "gofmt -l sample.go",
            log.read_text(encoding="utf-8").splitlines() if log.exists() else [],
        )


if __name__ == "__main__":
    unittest.main()
