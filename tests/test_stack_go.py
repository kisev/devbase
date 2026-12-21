"""Offline tests for the Go stack profile, checks, hook, pins and documentation."""

from __future__ import annotations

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
        'test -z "$(gofmt -l .)"',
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
        shutil.copytree(REPO / "stacks" / "core", source / "stacks" / "core")
        shutil.copytree(REPO / "stacks" / "go", source / "stacks" / "go")
        shutil.copytree(
            REPO / "packs" / "licenses",
            source / "packs" / "licenses",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        (source / "templates" / "hooks").mkdir(parents=True)
        shutil.copyfile(
            REPO / "templates" / "hooks" / "go.fmt.yml",
            source / "templates" / "hooks" / "go.fmt.yml",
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
        run_env.pop("DEVBASE_HOME", None)
        if env:
            run_env.update(env)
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
        lines = [
            'required = ["unit-test"]',
            'fast = ["unit-test"]',
            'pre-push = ["unit-test"]',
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

        preset_tasks = (preset_project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        explicit_tasks = (explicit_project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertEqual(preset_tasks, explicit_tasks)
        preset_hooks = (preset_project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        explicit_hooks = (explicit_project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertEqual(preset_hooks, explicit_hooks)
        self.assertIn("name: gofmt", preset_hooks)

        preset_manifest = json.loads(
            (preset_project / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        explicit_manifest = json.loads(
            (explicit_project / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            preset_manifest["components"],
            explicit_manifest["components"],
        )
        for component in GO_COMPONENTS:
            self.assertIn(component, preset_manifest["components"])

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
        taskfile = (project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        for key, (_component, _tool, command, _tiers, task_name) in GO_CHECKS.items():
            with self.subTest(task=key):
                self.assertIn(f"\n  {task_name}:\n", taskfile)
                self.assertIn(f"      - {json.dumps(command)}", taskfile)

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
        rendered = (project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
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
        taskfile = (staticcheck_only / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertIn("dev:check-go-staticcheck:", taskfile)
        self.assertNotIn("dev:check-go-gofmt:", taskfile)
        self.assertNotIn("dev:check-go-vet:", taskfile)
        self.assertNotIn("dev:check-go-govulncheck:", taskfile)
        hooks = (staticcheck_only / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertNotIn("gofmt", hooks)
        manifest = json.loads(
            (staticcheck_only / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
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
        taskfile = (fmt_only / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assertIn("dev:check-go-gofmt:", taskfile)
        self.assertNotIn("dev:check-go-govulncheck:", taskfile)
        hooks = (fmt_only / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertIn("name: gofmt", hooks)

        for excluded, absent_task, present_task in (
            ("go.fmt", "dev:check-go-gofmt:", "dev:check-go-vet:"),
            ("go.vet", "dev:check-go-vet:", "dev:check-go-gofmt:"),
            ("go.staticcheck", "dev:check-go-staticcheck:", "dev:check-go-gofmt:"),
            ("go.govulncheck", "dev:check-go-govulncheck:", "dev:check-go-gofmt:"),
        ):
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
                taskfile = (project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
                self.assertNotIn(absent_task, taskfile)
                self.assertIn(present_task, taskfile)
                manifest = json.loads(
                    (project / ".devbase/manifest.json").read_text(encoding="utf-8")
                )
                self.assertNotIn(excluded, manifest["components"])
                mapping = self.check_mapping(source, ["core", "go"], exclude_components=[excluded])
                self.assertNotIn(excluded, mapping)
                if excluded == "go.fmt":
                    hooks = (project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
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
        for expected in (
            ".editorconfig",
            ".devbase/devbase.py",
            ".devbase/taskfile.yml",
            ".devbase/lefthook.yml",
            ".devbase/manifest.json",
        ):
            self.assertTrue((project / expected).is_file(), expected)
        taskfile = (project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        for key, (_component, _tool, command, _tiers, task_name) in GO_CHECKS.items():
            with self.subTest(task=key):
                self.assertIn(f"\n  {task_name}:\n", taskfile)
                self.assertIn(f"      - {json.dumps(command)}", taskfile)
        hooks = (project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertIn("name: gofmt", hooks)
        self.assertNotIn("govulncheck", hooks)
        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["profiles"], ["core", "go"])
        for component in GO_COMPONENTS:
            self.assertIn(component, manifest["components"])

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


if __name__ == "__main__":
    unittest.main()
