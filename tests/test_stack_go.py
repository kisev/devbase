"""Offline tests for the Go stack profile, checks, hook, pins and documentation."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests.remote_target import fixture_env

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


class TestGoStack:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.base = tmp_path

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
            env=fixture_env(),
            capture_output=True,
            text=True,
            check=True,
        )

    def make_source(self) -> Path:
        source = self.base / "fixture-source"
        source.mkdir()
        (source / "scripts").mkdir()
        shutil.copyfile(SCRIPT, source / "scripts" / "devbase.py")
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
        run_env = fixture_env()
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
                ["git", "-C", str(source), "rev-parse", "HEAD"], text=True, env=fixture_env()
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
        assert manifest["schema_version"] == 3
        assert re.search(r"^[0-9a-f]{64}$", manifest["runtime_sha256"]) is not None
        runtime = (
            self.base
            / "cache"
            / "devbase"
            / manifest["base_source"]["commit"]
            / manifest["runtime_sha256"]
        )
        assert runtime.is_dir(), f"missing verified runtime cache {runtime}"
        return runtime

    def assert_thin_devbase(self, project: Path) -> None:
        entries = {
            path.relative_to(project / ".devbase").as_posix()
            for path in (project / ".devbase").rglob("*")
            if path.is_file()
        }
        assert entries <= {"config.toml", "gates.toml", "manifest.json"}
        assert not (project / ".devbase" / "devbase.py").exists()
        assert not (project / ".devbase" / "taskfile.yml").exists()
        assert not (project / ".devbase" / "lefthook.yml").exists()
        assert not (project / ".devbase" / "packs").exists()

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
        run_env = fixture_env()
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

        assert DEVBASE.effective_components(preset_config) == DEVBASE.effective_components(
            explicit_config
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
        assert preset_checks == explicit_checks
        assert [item[1] for item in preset_checks] == list(GO_COMPONENTS)

        preset_project = self.make_project(preset_config, name="preset")
        explicit_project = self.make_project(explicit_config, name="explicit")
        for project in (preset_project, explicit_project):
            sync = self.run_cli("sync", project=project)
            assert sync.returncode == 0, self.combined(sync)

        preset_manifest = self.manifest(preset_project)
        explicit_manifest = self.manifest(explicit_project)
        assert preset_manifest["components"] == explicit_manifest["components"]
        assert preset_manifest["files"] == explicit_manifest["files"]
        assert preset_manifest["check_keys"] == explicit_manifest["check_keys"]
        assert preset_manifest["runtime_sha256"] == explicit_manifest["runtime_sha256"]
        assert preset_manifest["base_fingerprint"] == explicit_manifest["base_fingerprint"]
        for component in GO_COMPONENTS:
            assert component in preset_manifest["components"]
        for project in (preset_project, explicit_project):
            self.assert_thin_devbase(project)
            runtime = self.runtime_dir(project)
            for runtime_input in (
                "scripts/devbase.py",
                "remote/taskfile.yml",
                "stacks/go/checks.toml",
                "templates/hooks/go.fmt.yml",
                "packs/licenses/license_policy.py",
            ):
                assert (runtime / runtime_input).is_file(), runtime_input
            assert not (runtime / "packs/licenses/license-policy.toml").exists()
            for absent in (
                ".devbase/devbase.py",
                ".devbase/taskfile.yml",
                ".devbase/lefthook.yml",
                ".devbase/packs/licenses/license_policy.py",
            ):
                assert absent not in self.manifest(project)["files"]
        preset_hooks = self.render_hooks(source, preset_project)
        explicit_hooks = self.render_hooks(source, explicit_project)
        assert preset_hooks == explicit_hooks
        assert "name: gofmt" in preset_hooks

    def test_go_check_contract_tasks_tiers_and_gates(self, subtests) -> None:
        source = self.make_source()
        raw_checks = tomllib.loads(
            (REPO / "stacks" / "go" / "checks.toml").read_text(encoding="utf-8")
        )["checks"]
        assert len(raw_checks) == len(GO_CHECKS)
        raw_by_key = {f"go.{entry['id']}": entry for entry in raw_checks}
        for key, (component, tool, command, tiers, _task) in GO_CHECKS.items():
            with subtests.test(check=key):
                entry = raw_by_key[key]
                assert entry["component"] == component
                assert entry["tool"] == tool
                assert entry["command"] == command
                assert tuple(entry["tiers"]) == tiers

        config = self.make_config(source, profiles=["core", "go"])
        checks = {
            check.key: check
            for check in DEVBASE.load_profile_checks(source, ["core", "go"], config)
        }
        for key, (component, tool, command, tiers, task_name) in GO_CHECKS.items():
            with subtests.test(check=key):
                check = checks[key]
                assert check.component == component
                assert check.tool == tool
                assert check.command == command
                assert check.tiers == tiers
                assert check.task_name == task_name

        project = self.make_project(config, name="go-gates")
        sync = self.run_cli("sync", project=project)
        assert sync.returncode == 0, self.combined(sync)
        self.assert_thin_devbase(project)
        self.runtime_dir(project)
        check_keys = self.check_keys(project)
        fake_bin = self.base / "bin-go-gates"
        log = self.base / "go-gates-invocations.log"
        self.make_fake_tools(fake_bin, ("go", "gofmt", "staticcheck", "govulncheck"), log)
        check_env = {"PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}
        for key, (_component, _tool, command, _tiers, task_name) in GO_CHECKS.items():
            with subtests.test(task=key):
                assert key in check_keys
                log.unlink(missing_ok=True)
                result = self.run_check(task_name, project, source, env=check_env)
                assert result.returncode == 0, self.combined(result)
                lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
                expected_line = {
                    "go.gofmt": "gofmt -l .",
                    "go.vet": "go vet ./...",
                    "go.staticcheck": "staticcheck ./...",
                    "go.govulncheck": "govulncheck ./...",
                }[key]
                assert expected_line in lines
                assert command is not None
        before = log.read_text(encoding="utf-8") if log.exists() else ""
        unknown = self.run_check("dev:check-go-missing", project, source, env=check_env)
        assert unknown.returncode != 0
        assert "dev:check-go-missing" in self.combined(unknown)
        after = log.read_text(encoding="utf-8") if log.exists() else ""
        assert after == before

        mapping = self.check_mapping(source, ["core", "go"])
        for key, (_component, _tool, _command, _tiers, task_name) in GO_CHECKS.items():
            assert mapping[key] == task_name
        assert mapping["core.license-policy"] == "dev:check-core-license-policy"
        self.write_gates(project, mapping)
        gates = self.run_cli("gates", project=project)
        assert gates.returncode == 0, self.combined(gates)
        assert gates.stdout.strip() == "ok"

        for key, (_component, _tool, _command, _tiers, task_name) in GO_CHECKS.items():
            with subtests.test(missing_mapping=key):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                self.write_gates(project, mapping, profile_checks=missing_mapping)
                missing = self.run_cli("gates", project=project)
                assert missing.returncode != 0, self.combined(missing)
                assert key in self.combined(missing)
                assert "not mapped" in self.combined(missing)

            with subtests.test(missing_full=key):
                bad_full = [task for task in mapping.values() if task != task_name]
                self.write_gates(project, mapping, full=["unit-test", *bad_full])
                not_full = self.run_cli("gates", project=project)
                assert not_full.returncode != 0, self.combined(not_full)
                assert key in self.combined(not_full)
                assert "missing from full tier" in self.combined(not_full)

    def test_gofmt_failure_cases_through_native_task_and_tiers(self, subtests) -> None:
        task_path = shutil.which("task")
        assert task_path is not None, "task must be installed"
        assert task_path is not None
        task_bin = Path(task_path).resolve().parent

        source = self.make_source()
        config = self.make_config(
            source,
            profiles=["core"],
            components=["go.fmt"],
            exclude_components=["core.prek", "core.license-policy"],
        )
        project = self.make_project(config, name="gofmt-consumer")
        checks = {check.key: check for check in DEVBASE.load_profile_checks(source, None, config)}
        assert set(checks) == {"core.sync-check", "go.gofmt"}
        (project / "taskfile.yml").write_text(
            "version: '3'\nincludes:\n  base:\n    taskfile: '{{.DEVBASE_TASKFILE}}'\n    flatten: true\n"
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
        env["DEVBASE_SOURCE"] = str(source)
        env["DEVBASE_TASKFILE"] = str(source / "remote/taskfile.yml")
        for binary in ("git", "python3"):
            (fake_bin / binary).symlink_to(shutil.which(binary) or pytest.fail(binary))
        sync = self.run_cli("sync", project=project, env=env)
        assert sync.returncode == 0, self.combined(sync)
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
            with subtests.test(case=case_name):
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
                    with subtests.test(case=case_name, route=route):
                        log.unlink(missing_ok=True)
                        if route == "component":
                            result = subprocess.run(
                                [str(task_path), "--offline", "dev:check-go-gofmt"],
                                cwd=project,
                                env=env,
                                capture_output=True,
                                text=True,
                                check=False,
                            )
                        else:
                            result = self.run_cli(route, project=project, env=env)
                        if not failure_fragments:
                            assert result.returncode == 0, self.combined(result)
                        else:
                            assert result.returncode != 0, self.combined(result)
                            for fragment in failure_fragments:
                                assert fragment in result.stderr, self.combined(result)
                            if diagnostic:
                                assert diagnostic.strip() not in result.stdout
                        if case_name == "missing-gofmt":
                            assert not log.exists(), "fake gofmt ran despite missing tool"
                        else:
                            assert log.is_file(), "fake gofmt was not invoked"
                            assert log.read_text(encoding="utf-8") == "-l ."

    def test_gofmt_hook_scope_and_govulncheck_absence_from_hooks_and_prepush(
        self, subtests
    ) -> None:
        hook_path = REPO / "templates" / "hooks" / "go.fmt.yml"
        hook_text = hook_path.read_text(encoding="utf-8")
        assert "- id: gofmt" in hook_text
        assert r"\.go$" in hook_text
        assert hook_text.count("- id:") == 1
        run_lines = [line for line in hook_text.splitlines() if line.strip().startswith("entry:")]
        assert len(run_lines) == 1
        assert "gofmt -l" in run_lines[0]
        assert '"$@"' in run_lines[0]
        assert "test -z" in run_lines[0]

        for component in ("go.vet", "go.staticcheck", "go.govulncheck"):
            with subtests.test(component=component):
                assert not (REPO / "templates" / "hooks" / f"{component}.yml").exists()

        source = self.make_source()
        config = self.make_config(source, profiles=["core", "go"])
        checks = {
            check.key: check
            for check in DEVBASE.load_profile_checks(source, ["core", "go"], config)
        }
        assert checks["go.govulncheck"].tiers == (("full",))
        for tier in ("fast", "pre-push"):
            assert tier not in checks["go.govulncheck"].tiers

        project = self.make_project(config, name="hook-scope")
        sync = self.run_cli("sync", project=project)
        assert sync.returncode == 0, self.combined(sync)
        self.assert_thin_devbase(project)
        rendered = self.render_hooks(source, project)
        assert "name: gofmt" in rendered
        assert r"\.go$" in rendered
        assert 'gofmt -l -- "$@"' in rendered
        assert "govulncheck" not in rendered
        assert "staticcheck" not in rendered
        assert "go vet" not in rendered
        assert "pre-push" not in rendered

    def test_go_components_are_selectable_and_excludable(self, subtests) -> None:
        source = self.make_source()

        staticcheck_only = self.make_project(
            self.make_config(source, profiles=["core"], components=["go.staticcheck"]),
            name="staticcheck-only",
        )
        sync = self.run_cli("sync", project=staticcheck_only)
        assert sync.returncode == 0, self.combined(sync)
        self.assert_thin_devbase(staticcheck_only)
        keys = self.check_keys(staticcheck_only)
        assert "go.staticcheck" in keys
        for absent in ("go.gofmt", "go.vet", "go.govulncheck"):
            assert absent not in keys
        hooks = self.render_hooks(source, staticcheck_only)
        assert "gofmt" not in hooks
        manifest = self.manifest(staticcheck_only)
        assert "go.staticcheck" in manifest["components"]
        for component in ("go.fmt", "go.vet", "go.govulncheck"):
            assert component not in manifest["components"]
        mapping = self.check_mapping(source, ["core"], components=["go.staticcheck"])
        assert "go.staticcheck" in mapping
        for key in ("go.gofmt", "go.vet", "go.govulncheck"):
            assert key not in mapping

        fmt_only = self.make_project(
            self.make_config(source, profiles=["core"], components=["go.fmt"]),
            name="fmt-only",
        )
        sync = self.run_cli("sync", project=fmt_only)
        assert sync.returncode == 0, self.combined(sync)
        keys = self.check_keys(fmt_only)
        assert "go.gofmt" in keys
        assert "go.govulncheck" not in keys
        hooks = self.render_hooks(source, fmt_only)
        assert "name: gofmt" in hooks

        for excluded in ("go.fmt", "go.vet", "go.staticcheck", "go.govulncheck"):
            with subtests.test(excluded=excluded):
                project = self.make_project(
                    self.make_config(
                        source,
                        profiles=["core", "go"],
                        exclude_components=[excluded],
                    ),
                    name=f"exclude-{excluded.replace('.', '-')}",
                )
                sync = self.run_cli("sync", project=project)
                assert sync.returncode == 0, self.combined(sync)
                keys = self.check_keys(project)
                excluded_key = {component: key for key, (component, *_rest) in GO_CHECKS.items()}[
                    excluded
                ]
                assert excluded_key not in keys
                for other in set(GO_CHECKS) - {excluded_key}:
                    assert other in keys
                manifest = self.manifest(project)
                assert excluded not in manifest["components"]
                mapping = self.check_mapping(source, ["core", "go"], exclude_components=[excluded])
                assert excluded not in mapping
                if excluded == "go.fmt":
                    hooks = self.render_hooks(source, project)
                    assert "gofmt" not in hooks

    def test_go_pins_match_canonical_metadata_and_mise_mirror(self, subtests) -> None:
        canonical = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        mise = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        canonical_tools = canonical["tools"]
        mise_tools = mise["tools"]

        for pin, version in GO_PINS.items():
            with subtests.test(pin=pin):
                assert canonical_tools[pin] == version
                assert mise_tools[pin] == version

        assert "go:golang.org/x/vuln/cmd/govulncheck" in canonical_tools
        for unbundled in ("gofmt", "go-vet", "vet"):
            assert unbundled not in canonical_tools
            assert unbundled not in mise_tools

        go_tools = canonical["profile_tools"]["go"]
        assert go_tools == ["go", "staticcheck", "go:golang.org/x/vuln/cmd/govulncheck"]
        for tool in go_tools:
            with subtests.test(profile_tool=tool):
                assert tool in canonical_tools
                assert tool in mise_tools
                assert mise_tools[tool] == canonical_tools[tool]

        assert DEVBASE.COMPONENT_TOOLS["go.fmt"] == (("go",))
        assert DEVBASE.COMPONENT_TOOLS["go.vet"] == (("go",))
        assert DEVBASE.COMPONENT_TOOLS["go.staticcheck"] == (("staticcheck",))
        assert DEVBASE.COMPONENT_TOOLS["go.govulncheck"] == (("govulncheck",))

    def test_go_readme_documents_bundled_tooling_stdlib_and_govulncheck_caveat(
        self, subtests
    ) -> None:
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
            with subtests.test(needle=needle):
                assert needle.lower() in lowered
        assert "profile.toml" not in text
        assert "go.govulncheck" in text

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
        assert sync.returncode == 0, self.combined(sync)
        for expected in (".editorconfig", ".devbase/manifest.json"):
            assert (project / expected).is_file(), expected
        for absent in (
            ".devbase/devbase.py",
            ".devbase/taskfile.yml",
            ".devbase/lefthook.yml",
            ".devbase/packs",
        ):
            assert not (project / absent).exists(), absent
        self.assert_thin_devbase(project)
        self.runtime_dir(project)
        manifest = self.manifest(project)
        assert manifest["profiles"] == ["core", "go"]
        for component in GO_COMPONENTS:
            assert component in manifest["components"]
        keys = set(manifest["check_keys"])
        for key in GO_CHECKS:
            assert key in keys
        assert "core.license-policy" in keys
        hooks = self.render_hooks(source, project)
        assert "name: gofmt" in hooks
        assert "govulncheck" not in hooks
        assert "staticcheck" not in hooks

        check = self.run_cli("check", project=project, env=env)
        assert check.returncode == 0, self.combined(check)
        assert check.stdout.strip() == "OK"

        dry_run = self.run_cli("sync", "--dry-run", project=project, env=env)
        assert dry_run.returncode == 0, self.combined(dry_run)
        assert "No changes" in dry_run.stdout

        mapping = self.check_mapping(source, ["core", "go"])
        self.write_gates(project, mapping)
        gates = self.run_cli("gates", project=project, env=env)
        assert gates.returncode == 0, self.combined(gates)
        assert gates.stdout.strip() == "ok"

        assert not log_path.exists(), (
            log_path.read_text(encoding="utf-8") if log_path.exists() else ""
        )

    def test_staged_runtime_hooks_run_selected_jobs_offline(self) -> None:
        assert shutil.which("prek") is not None, "prek must be installed"
        source = self.make_source()
        project = self.make_project(
            self.make_config(source, profiles=["core", "go"]), name="staged-hooks"
        )
        sync = self.run_cli("sync", project=project)
        assert sync.returncode == 0, self.combined(sync)
        env = fixture_env()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        for key in ("CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            env.pop(key, None)
        env["XDG_CACHE_HOME"] = str(self.base / "cache")
        for command in (
            ["git", "init", "-qb", "main"],
            ["git", "config", "user.name", "DevBase Stack Test"],
            ["git", "config", "user.email", "devbase-test@example.invalid"],
        ):
            result = subprocess.run(
                command, cwd=project, env=env, capture_output=True, text=True, check=False
            )
            assert result.returncode == 0, result.stderr
        (project / "sample.go").write_text("package fixture\n", encoding="utf-8")
        add = subprocess.run(
            ["git", "add", "sample.go"],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert add.returncode == 0, add.stderr

        fake_bin = self.base / "bin-go-staged"
        log = self.base / "go-staged-invocations.log"
        self.make_fake_tools(
            fake_bin, ("gitleaks", "gofmt", "go", "staticcheck", "govulncheck"), log
        )
        hook_env = env.copy()
        hook_env["PATH"] = f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"
        staged = subprocess.run(
            ["prek", "run"],
            cwd=project,
            env=hook_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert staged.returncode == 0, self.combined(staged)
        lines = log.read_text(encoding="utf-8").splitlines()
        assert "gofmt -l -- sample.go" in lines
        assert not (
            any(
                "govulncheck" in line or "staticcheck" in line or "go vet" in line for line in lines
            )
        )

        self.make_fake_tools(fake_bin, ("gofmt",), log, exit_code=9)
        log.unlink(missing_ok=True)
        failure = subprocess.run(
            ["prek", "run"],
            cwd=project,
            env=hook_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert failure.returncode != 0
        assert "gofmt -l -- sample.go" in (
            log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        )
