"""Offline contract tests for the DevBase TypeScript stack profile."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_typescript_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()

EXPECTED_COMPONENTS = (
    "typescript.oxlint",
    "typescript.oxfmt",
    "typescript.tsc",
    "typescript.vitest",
)
EXPECTED_CHECKS: dict[str, tuple[str, str, str, tuple[str, ...]]] = {
    "oxlint": (
        "typescript.oxlint",
        "oxlint",
        "oxlint .",
        ("fast", "full"),
    ),
    "oxfmt-format": (
        "typescript.oxfmt",
        "oxfmt",
        "oxfmt --check .",
        ("fast", "full"),
    ),
    "tsc": (
        "typescript.tsc",
        "tsc",
        "tsc --noEmit",
        ("fast", "full"),
    ),
    "vitest": (
        "typescript.vitest",
        "vitest",
        "vitest run",
        ("pre-push", "full"),
    ),
}
SUPPORTED_PLACEHOLDER_RE = re.compile(
    r"^@@(?:HOOK_JOBS|PROFILE_CHECK_TASKS|CONFIG:[^@\n]+|"
    r"IGNORE_JSON:[A-Za-z0-9_-]+|IGNORE_TOML:[A-Za-z0-9_-]+|"
    r"IGNORE_TOML_SUFFIX:[A-Za-z0-9_-]+)@@$"
)
ANY_PLACEHOLDER_RE = re.compile(r"@@[^@\n]*@@")


def checks_for_profile(profile: str) -> dict[str, tuple[str, str, str, tuple[str, ...]]]:
    data = tomllib.loads((REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8"))
    return {
        check["id"]: (
            check["component"],
            check["tool"],
            check["command"],
            tuple(check["tiers"]),
        )
        for check in data["checks"]
    }


class TypeScriptStackTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-typescript-test-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    # -- helpers ---------------------------------------------------------

    def offline_env(self) -> dict[str, str]:
        env = os.environ.copy()
        unreachable_proxy = "http://127.0.0.1:9"
        for key in (
            "http_proxy",
            "https_proxy",
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "ALL_PROXY",
            "all_proxy",
        ):
            env[key] = unreachable_proxy
        env["NO_PROXY"] = "localhost,127.0.0.1"
        env["no_proxy"] = "localhost,127.0.0.1"
        for key in ("DEVBASE_HOME", "CI", "DEVBASE_SOURCE", "DEVBASE_TASKFILE"):
            env.pop(key, None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["GIT_TERMINAL_PROMPT"] = "0"
        env["XDG_CACHE_HOME"] = str(self.base / "cache")
        return env

    def make_config(
        self,
        profiles: list[str] | None = None,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
        paths: dict[str, list[str]] | None = None,
        exclude: list[str] | None = None,
    ) -> dict:
        return {
            "devbase": {
                "profiles": list(profiles if profiles is not None else ["core"]),
                "components": list(components or []),
                "exclude_components": list(exclude_components or []),
                "source": str(REPO),
                "extensions": [],
            },
            "license": {
                "copyright_holder": "DevBase TypeScript Test",
                "copyright_year": "2026",
                "policy": {"allow": [], "deny": [], "exceptions": []},
            },
            "overrides": {
                "exclude": list(exclude or []),
                "excluded_tools": [],
                "paths": {key: list(value) for key, value in (paths or {}).items()},
            },
        }

    def make_project(self, config: dict, name: str = "project") -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        DEVBASE.dump_config(config, project / ".devbase" / "config.toml")
        return project

    def run_cli(self, command: str, *extra: str, project: Path) -> subprocess.CompletedProcess[str]:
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
            env=self.offline_env(),
            capture_output=True,
            text=True,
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

    def render_hooks(self, project: Path) -> str:
        manifest = self.manifest(project)
        return DEVBASE.render_hooks(REPO, manifest["components"])

    def check_keys(self, project: Path) -> set[str]:
        return set(self.manifest(project)["check_keys"])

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
        *,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        runtime = self.runtime_dir(project)
        run_env = self.offline_env()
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
            env=run_env,
            capture_output=True,
            text=True,
            check=False,
        )

    def snapshot(self, root: Path) -> dict[str, bytes]:
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file()
        }

    def selected_checks(self, config: dict) -> dict[str, str]:
        checks = DEVBASE.load_profile_checks(REPO, None, config)
        return {check.key: check.task_name for check in checks}

    def write_gates(
        self,
        project: Path,
        mapping: dict[str, str],
        tiers_by_key: dict[str, tuple[str, ...]] | None = None,
    ) -> None:
        required = ["unit-test", *mapping.values()]
        fast = ["unit-test"]
        prepush = ["unit-test"]
        full = ["unit-test", *mapping.values()]
        license_task = mapping.get("core.license-policy")
        if license_task and license_task not in prepush:
            prepush.append(license_task)
        if tiers_by_key is not None:
            for key, task in mapping.items():
                tiers = tiers_by_key.get(key, ())
                if "fast" in tiers:
                    fast.append(task)
                if "fast" in tiers or "pre-push" in tiers:
                    prepush.append(task)
        lines = []
        for name, values in (
            ("required", sorted(set(required))),
            ("fast", sorted(set(fast))),
            ("pre-push", sorted(set(prepush))),
            ("full", sorted(set(full))),
        ):
            lines.append(f"{name} = [")
            lines.extend(f"  {json.dumps(value)}," for value in values)
            lines.append("]")
            lines.append("")
        lines.append("[profile_checks]")
        for key in sorted(mapping):
            lines.append(f"{json.dumps(key)} = {json.dumps(mapping[key])}")
        (project / ".devbase" / "gates.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # -- catalog, preset and checks -------------------------------------

    def test_preset_component_equivalence_and_catalog(self) -> None:
        self.assertEqual(DEVBASE.PROFILES[-2:], ("typescript", "go"))
        self.assertEqual(
            tuple(
                component
                for component in DEVBASE.COMPONENTS
                if DEVBASE.COMPONENT_PROFILE[component] == "typescript"
            ),
            EXPECTED_COMPONENTS,
        )
        self.assertEqual(
            DEVBASE.COMPONENT_TOOLS["typescript.oxlint"],
            ("oxlint",),
        )
        self.assertEqual(
            DEVBASE.COMPONENT_TOOLS["typescript.oxfmt"],
            ("oxfmt",),
        )
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["typescript.tsc"], ("tsc",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["typescript.vitest"], ("vitest",))

        preset = self.make_project(self.make_config(profiles=["core", "typescript"]), "preset")
        explicit = self.make_project(
            self.make_config(profiles=["core"], components=list(reversed(EXPECTED_COMPONENTS))),
            "explicit",
        )
        for project in (preset, explicit):
            proc = self.run_cli("sync", project=project)
            self.assertEqual(proc.returncode, 0, self.combined(proc))

        excluded = {".devbase/manifest.json", ".devbase/config.toml"}
        preset_files = {k: v for k, v in self.snapshot(preset).items() if k not in excluded}
        explicit_files = {k: v for k, v in self.snapshot(explicit).items() if k not in excluded}
        self.assertEqual(preset_files, explicit_files)

        preset_manifest = json.loads(
            (preset / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        explicit_manifest = json.loads(
            (explicit / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(preset_manifest["components"], explicit_manifest["components"])
        self.assertEqual(preset_manifest["files"], explicit_manifest["files"])
        self.assertEqual(preset_manifest["base_fingerprint"], explicit_manifest["base_fingerprint"])
        self.assertEqual(preset_manifest["runtime_sha256"], explicit_manifest["runtime_sha256"])
        self.assertEqual(preset_manifest["check_keys"], explicit_manifest["check_keys"])
        for component in EXPECTED_COMPONENTS:
            self.assertIn(component, preset_manifest["components"])
        for project in (preset, explicit):
            self.assert_thin_devbase(project)
            runtime = self.runtime_dir(project)
            for runtime_input in (
                "scripts/devbase.py",
                "scripts/devbase_hooks.py",
                "remote/taskfile.yml",
                "remote/lefthook.yml",
                "stacks/typescript/checks.toml",
                "templates/hooks/typescript.oxlint.yml",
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
        self.assertEqual(
            self.selected_checks(self.make_config(profiles=["core", "typescript"])),
            self.selected_checks(
                self.make_config(profiles=["core"], components=list(EXPECTED_COMPONENTS))
            ),
        )

    def test_checks_tasks_commands_and_tiers(self) -> None:
        self.assertEqual(checks_for_profile("typescript"), EXPECTED_CHECKS)
        config = self.make_config(profiles=["core", "typescript"])
        project = self.make_project(config, "tasks")
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))

        self.assert_thin_devbase(project)
        self.runtime_dir(project)
        manifest = self.manifest(project)
        keys = set(manifest["check_keys"])
        fake_bin = self.base / "bin-typescript-tasks"
        log = self.base / "typescript-tasks-invocations.log"
        self.make_fake_tools(fake_bin, ("oxlint", "oxfmt", "tsc", "vitest"), log)
        check_env = {"PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}
        for check_id, (_component, _tool, command, tiers) in EXPECTED_CHECKS.items():
            task_name = f"dev:check-typescript-{check_id}"
            key = f"typescript.{check_id}"
            with self.subTest(check=check_id):
                self.assertIn(key, keys)
                log.unlink(missing_ok=True)
                result = self.run_check(task_name, project, env=check_env)
                self.assertEqual(result.returncode, 0, self.combined(result))
                lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
                self.assertIn(command, lines)
                check = next(
                    check
                    for check in DEVBASE.load_profile_checks(REPO, None, config)
                    if check.check_id == check_id
                )
                self.assertEqual(check.tiers, tiers)
                self.assertEqual(check.task_name, task_name)
        self.assertFalse(any(key.startswith("node.") for key in keys))
        self.assertTrue(all(f"typescript.{check_id}" in keys for check_id in EXPECTED_CHECKS))
        before = log.read_text(encoding="utf-8") if log.exists() else ""
        unknown = self.run_check("dev:check-typescript-missing", project, env=check_env)
        self.assertNotEqual(unknown.returncode, 0)
        self.assertIn("dev:check-typescript-missing", self.combined(unknown))
        after = log.read_text(encoding="utf-8") if log.exists() else ""
        self.assertEqual(after, before)

    def test_gate_mapping_and_missing_full_rejection(self) -> None:
        config = self.make_config(profiles=["core", "typescript"])
        project = self.make_project(config, "gates")
        mapping = self.selected_checks(config)
        expected_mapping = {
            "typescript.oxlint": "dev:check-typescript-oxlint",
            "typescript.oxfmt-format": "dev:check-typescript-oxfmt-format",
            "typescript.tsc": "dev:check-typescript-tsc",
            "typescript.vitest": "dev:check-typescript-vitest",
        }
        for key, task in expected_mapping.items():
            self.assertEqual(mapping[key], task)
        tiers_by_key = {
            f"typescript.{check_id}": tiers
            for check_id, (_component, _tool, _command, tiers) in EXPECTED_CHECKS.items()
        }
        self.write_gates(project, mapping, tiers_by_key)
        ok = self.run_cli("gates", project=project)
        self.assertEqual(ok.returncode, 0, self.combined(ok))
        self.assertEqual(ok.stdout.strip(), "ok")

        gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
        self.assertIn("dev:check-typescript-vitest", gates["pre-push"])
        self.assertIn("dev:check-typescript-vitest", gates["full"])
        self.assertNotIn("dev:check-typescript-vitest", gates["fast"])
        for check_id, (_component, _tool, _command, tiers) in EXPECTED_CHECKS.items():
            task = f"dev:check-typescript-{check_id}"
            if "fast" in tiers:
                self.assertIn(task, gates["fast"])
            self.assertIn(task, gates["full"])

        for key, task in expected_mapping.items():
            with self.subTest(missing_mapping=key):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                self.write_gates(project, missing_mapping, tiers_by_key)
                missing = self.run_cli("gates", project=project)
                self.assertNotEqual(missing.returncode, 0)
                self.assertIn(key, self.combined(missing))
                self.assertIn("not mapped", self.combined(missing))

            with self.subTest(missing_full=key):
                self.write_gates(project, mapping, tiers_by_key)
                gates_path = project / ".devbase" / "gates.toml"
                gates_data = tomllib.loads(gates_path.read_text(encoding="utf-8"))
                gates_data["full"] = [item for item in gates_data["full"] if item != task]
                lines = []
                for name in ("required", "fast", "pre-push", "full"):
                    lines.append(f"{name} = [")
                    lines.extend(f"  {json.dumps(value)}," for value in gates_data[name])
                    lines.append("]")
                    lines.append("")
                lines.append("[profile_checks]")
                for map_key in sorted(gates_data["profile_checks"]):
                    lines.append(
                        f"{json.dumps(map_key)} = {json.dumps(gates_data['profile_checks'][map_key])}"
                    )
                gates_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                not_full = self.run_cli("gates", project=project)
                self.assertNotEqual(not_full.returncode, 0)
                self.assertIn(key, self.combined(not_full))
                self.assertIn("missing from full tier", self.combined(not_full))

    # -- templates, placeholders and hooks ------------------------------

    def test_templates_use_supported_placeholders_and_render_valid_json(self) -> None:
        template_dir = REPO / "stacks" / "typescript" / "files"
        for name in (".oxlintrc.json.tmpl", ".oxfmtrc.json.tmpl"):
            text = (template_dir / name).read_text(encoding="utf-8")
            for token in ANY_PLACEHOLDER_RE.findall(text):
                with self.subTest(template=name, token=token):
                    self.assertRegex(token, SUPPORTED_PLACEHOLDER_RE)

        config = self.make_config(profiles=["core", "typescript"])
        rendered_lint = DEVBASE.render_template(
            (template_dir / ".oxlintrc.json.tmpl").read_text(encoding="utf-8"),
            "stacks/typescript/files/.oxlintrc.json.tmpl",
            config,
            list(EXPECTED_COMPONENTS),
            REPO,
        )
        self.assertIsNone(ANY_PLACEHOLDER_RE.search(rendered_lint))
        lint_data = json.loads(rendered_lint)
        self.assertEqual(lint_data["plugins"], ["typescript", "unicorn", "oxc"])
        self.assertEqual(lint_data["categories"]["correctness"], "error")
        self.assertEqual(lint_data["ignorePatterns"], [])

        rendered_format = DEVBASE.render_template(
            (template_dir / ".oxfmtrc.json.tmpl").read_text(encoding="utf-8"),
            "stacks/typescript/files/.oxfmtrc.json.tmpl",
            config,
            list(EXPECTED_COMPONENTS),
            REPO,
        )
        self.assertIsNone(ANY_PLACEHOLDER_RE.search(rendered_format))
        format_data = json.loads(rendered_format)
        self.assertEqual(format_data["printWidth"], 100)
        self.assertEqual(format_data["tabWidth"], 2)
        self.assertEqual(format_data["endOfLine"], "lf")

        paths_config = self.make_config(
            profiles=["core", "typescript"],
            paths={"oxlint": ["dist/", "vendor/"]},
            exclude=["global/"],
        )
        project = self.make_project(paths_config, "rendered")
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        oxlint_text = (project / ".oxlintrc.json").read_text(encoding="utf-8")
        oxfmt_text = (project / ".oxfmtrc.json").read_text(encoding="utf-8")
        self.assertIsNone(ANY_PLACEHOLDER_RE.search(oxlint_text))
        self.assertIsNone(ANY_PLACEHOLDER_RE.search(oxfmt_text))
        self.assertEqual(
            json.loads(oxlint_text)["ignorePatterns"],
            ["global/", "dist/", "vendor/"],
        )
        self.assertEqual(json.loads(oxfmt_text)["singleQuote"], False)

    def test_hook_scope_and_absence_for_other_components_and_vitest_fast(self) -> None:
        hook_text = (REPO / "templates" / "hooks" / "typescript.oxlint.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("- name: oxlint", hook_text)
        self.assertIn('glob: "*.{js,jsx,mjs,cjs,ts,tsx,mts,cts}"', hook_text)
        self.assertIn("run: oxlint {staged_files}", hook_text)
        self.assertNotIn("http://", hook_text)
        self.assertNotIn("https://", hook_text)
        for absent_hook in ("oxfmt", "tsc", "vitest"):
            self.assertFalse(
                (REPO / "templates" / "hooks" / f"typescript.{absent_hook}.yml").exists(),
                absent_hook,
            )
        vitest_tiers = EXPECTED_CHECKS["vitest"][3]
        self.assertNotIn("fast", vitest_tiers)
        self.assertEqual(vitest_tiers, ("pre-push", "full"))

        project = self.make_project(self.make_config(profiles=["core", "typescript"]), "hooks")
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.assert_thin_devbase(project)
        rendered_hooks = self.render_hooks(project)
        self.assertEqual(rendered_hooks.count("name: oxlint"), 1)
        for absent_name in ("name: oxfmt", "name: tsc", "name: vitest"):
            self.assertNotIn(absent_name, rendered_hooks)
        self.assertIn("oxlint {staged_files}", rendered_hooks)

    # -- selection, legacy node and collisions --------------------------

    def test_selection_exclusion_and_legacy_node_preservation(self) -> None:
        tsc_only = self.make_project(
            self.make_config(profiles=["core"], components=["typescript.tsc"]),
            "tsc-only",
        )
        proc = self.run_cli("sync", project=tsc_only)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertFalse((tsc_only / ".oxlintrc.json").exists())
        self.assertFalse((tsc_only / ".oxfmtrc.json").exists())
        self.assert_thin_devbase(tsc_only)
        keys = self.check_keys(tsc_only)
        self.assertIn("typescript.tsc", keys)
        self.assertNotIn("typescript.oxlint", keys)
        self.assertNotIn("typescript.oxfmt-format", keys)
        self.assertNotIn("typescript.vitest", keys)
        hooks = self.render_hooks(tsc_only)
        self.assertNotIn("name: oxlint", hooks)

        excluded = self.make_project(
            self.make_config(
                profiles=["core", "typescript"],
                exclude_components=["typescript.vitest"],
            ),
            "exclude-vitest",
        )
        proc = self.run_cli("sync", project=excluded)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assert_thin_devbase(excluded)
        keys = self.check_keys(excluded)
        self.assertIn("typescript.oxlint", keys)
        self.assertIn("typescript.oxfmt-format", keys)
        self.assertIn("typescript.tsc", keys)
        self.assertNotIn("typescript.vitest", keys)
        manifest = self.manifest(excluded)
        self.assertNotIn("typescript.vitest", manifest["components"])
        hooks = self.render_hooks(excluded)
        self.assertNotIn("vitest", hooks)

        excluded_lint = self.make_project(
            self.make_config(
                profiles=["core", "typescript"],
                exclude_components=["typescript.oxlint"],
            ),
            "exclude-oxlint",
        )
        proc = self.run_cli("sync", project=excluded_lint)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertFalse((excluded_lint / ".oxlintrc.json").exists())
        self.assertTrue((excluded_lint / ".oxfmtrc.json").is_file())
        self.assert_thin_devbase(excluded_lint)
        hooks = self.render_hooks(excluded_lint)
        self.assertNotIn("name: oxlint", hooks)
        keys = self.check_keys(excluded_lint)
        self.assertNotIn("typescript.oxlint", keys)
        self.assertIn("typescript.tsc", keys)

        legacy_node = self.make_project(
            self.make_config(profiles=["core", "node"]),
            "legacy-node",
        )
        proc = self.run_cli("sync", project=legacy_node)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        self.assertEqual(checks_for_profile("node")["oxlint"][3], ("fast", "full"))
        self.assertEqual(checks_for_profile("node")["oxfmt"][3], ("fast", "full"))
        self.assert_thin_devbase(legacy_node)
        keys = self.check_keys(legacy_node)
        self.assertIn("node.oxlint", keys)
        self.assertIn("node.oxfmt", keys)
        self.assertFalse(any(key.startswith("typescript.") for key in keys))
        manifest = self.manifest(legacy_node)
        self.assertEqual(
            manifest["files"][".oxlintrc.json"]["source"],
            "stacks/node/files/.oxlintrc.json.tmpl",
        )
        self.assertEqual(
            manifest["files"][".oxfmtrc.json"]["source"],
            "stacks/node/files/.oxfmtrc.json.tmpl",
        )
        hooks = self.render_hooks(legacy_node)
        self.assertIn("name: oxlint", hooks)
        self.assertIn("oxlint {staged_files}", hooks)
        ok = self.run_cli("check", project=legacy_node)
        self.assertEqual(ok.returncode, 0, self.combined(ok))

    def test_node_typescript_collisions_fail_closed_before_writes(self) -> None:
        cases = (
            (
                "profiles",
                self.make_config(profiles=["core", "node", "typescript"]),
                (
                    ".oxlintrc.json",
                    ".oxfmtrc.json",
                    "node.oxlint",
                    "typescript.oxlint",
                    "node.oxfmt",
                    "typescript.oxfmt",
                ),
            ),
            (
                "oxlint-pair",
                self.make_config(
                    profiles=["core"],
                    components=["node.oxlint", "typescript.oxlint"],
                ),
                (".oxlintrc.json", "node.oxlint", "typescript.oxlint"),
            ),
            (
                "oxfmt-pair",
                self.make_config(
                    profiles=["core"],
                    components=["node.oxfmt", "typescript.oxfmt"],
                ),
                (".oxfmtrc.json", "node.oxfmt", "typescript.oxfmt"),
            ),
        )
        for case, config, needles in cases:
            with self.subTest(case=case):
                project = self.make_project(config, f"collision-{case}")
                before = self.snapshot(project)
                for command, extra in (
                    ("sync", ()),
                    ("sync", ("--dry-run",)),
                    ("check", ()),
                ):
                    with self.subTest(case=case, command=command, extra=extra):
                        proc = self.run_cli(command, *extra, project=project)
                        self.assertNotEqual(proc.returncode, 0, self.combined(proc))
                        output = self.combined(proc)
                        self.assertIn("collision", output)
                        for needle in needles:
                            self.assertIn(needle, output)
                        self.assertEqual(self.snapshot(project), before)
                        self.assertFalse((project / ".editorconfig").exists())
                        self.assertFalse((project / ".devbase" / "devbase.py").exists())
                        self.assertFalse((project / ".devbase" / "manifest.json").exists())
                        self.assertFalse((project / ".oxlintrc.json").exists())
                        self.assertFalse((project / ".oxfmtrc.json").exists())

        resolved_node = self.make_project(
            self.make_config(
                profiles=["core", "node", "typescript"],
                exclude_components=["typescript.oxlint", "typescript.oxfmt"],
            ),
            "resolved-node",
        )
        proc = self.run_cli("sync", project=resolved_node)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        manifest = json.loads(
            (resolved_node / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            manifest["files"][".oxlintrc.json"]["source"],
            "stacks/node/files/.oxlintrc.json.tmpl",
        )
        self.assert_thin_devbase(resolved_node)
        keys = self.check_keys(resolved_node)
        self.assertIn("node.oxlint", keys)
        self.assertIn("typescript.tsc", keys)
        self.assertNotIn("typescript.oxlint", keys)

        resolved_typescript = self.make_project(
            self.make_config(
                profiles=["core", "node", "typescript"],
                exclude_components=["node.oxlint", "node.oxfmt"],
            ),
            "resolved-typescript",
        )
        proc = self.run_cli("sync", project=resolved_typescript)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        manifest = json.loads(
            (resolved_typescript / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            manifest["files"][".oxlintrc.json"]["source"],
            "stacks/typescript/files/.oxlintrc.json.tmpl",
        )
        self.assert_thin_devbase(resolved_typescript)
        keys = self.check_keys(resolved_typescript)
        self.assertIn("typescript.oxlint", keys)
        self.assertFalse(any(key.startswith("node.") for key in keys))

        cross = self.make_project(
            self.make_config(
                profiles=["core"],
                components=["node.oxlint", "typescript.oxfmt"],
            ),
            "cross-selection",
        )
        proc = self.run_cli("sync", project=cross)
        self.assertEqual(proc.returncode, 0, self.combined(proc))
        oxlint = json.loads((cross / ".oxlintrc.json").read_text(encoding="utf-8"))
        self.assertEqual(oxlint["plugins"], ["typescript", "unicorn", "oxc"])
        self.assertIs(json.loads((cross / ".oxfmtrc.json").read_text())["semi"], True)
        cross_manifest = json.loads(
            (cross / ".devbase" / "manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            cross_manifest["files"][".oxlintrc.json"]["source"],
            "stacks/node/files/.oxlintrc.json.tmpl",
        )
        self.assertEqual(
            cross_manifest["files"][".oxfmtrc.json"]["source"],
            "stacks/typescript/files/.oxfmtrc.json.tmpl",
        )

    # -- docs and pins ---------------------------------------------------

    def test_readme_documents_runtime_bun_pins_hooks_and_collisions(self) -> None:
        readme = (REPO / "stacks" / "typescript" / "README.md").read_text(encoding="utf-8")
        for needle in (
            "# typescript profile",
            "typescript.oxlint",
            "typescript.oxfmt",
            "typescript.tsc",
            "typescript.vitest",
            "dev:check-typescript-oxlint",
            "dev:check-typescript-oxfmt-format",
            "dev:check-typescript-tsc",
            "dev:check-typescript-vitest",
            "`oxlint .`",
            "`oxfmt --check .`",
            "`tsc --noEmit`",
            "`vitest run`",
            "`fast`, `full`",
            "`pre-push`, `full`",
            "Node LTS `26.15.1`",
            "npm",
            "package-lock.json",
            "`npm:oxlint`",
            "`1.99.0`",
            "`npm:oxfmt`",
            "`0.84.0`",
            "`npm:typescript`",
            "`7.1.2`",
            "`npm:vitest`",
            "`5.1.2`",
            "Bun is optional and user-installed only",
            "NOASSERTION",
            "LGPL",
            "bun.lock",
            "bun.lockb",
            "incomplete advisory report",
            "legacy `node` profile",
            "collision",
            "exclude_components",
            "typescript.oxlint.yml",
            "no hook snippet",
            "stays out of `fast`",
            "`[profile_checks]`",
            "`full`",
            "Oxc",
            "ESLint",
            "Prettier",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, readme)
        lowered = readme.lower()
        self.assertNotIn("bun as the default", lowered)
        self.assertNotIn("pin `bun`", lowered)
        self.assertNotIn("support `bun.lock", lowered)
        self.assertNotIn("bun.lock` support", lowered)

    def test_pin_consistency_from_canonical_metadata(self) -> None:
        canonical = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        mise = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        canonical_tools = canonical["tools"]
        mise_tools = mise["tools"]
        profile_tools = canonical["profile_tools"]
        expected = {
            "node": "26.15.1",
            "npm:oxlint": "1.99.0",
            "npm:oxfmt": "0.84.0",
            "npm:typescript": "7.1.2",
            "npm:vitest": "5.1.2",
        }
        self.assertEqual(
            profile_tools["typescript"],
            ["node", "npm:oxlint", "npm:oxfmt", "npm:typescript", "npm:vitest"],
        )
        for tool, version in expected.items():
            with self.subTest(tool=tool):
                self.assertEqual(canonical_tools[tool], version)
                self.assertEqual(mise_tools[tool], version)
                self.assertIn(tool, profile_tools["typescript"])
        for source_name, tools in (("core/tools.toml", canonical_tools), ("mise.toml", mise_tools)):
            with self.subTest(source=source_name):
                self.assertNotIn("bun", tools)
                self.assertFalse(any(str(tool).startswith("bun") for tool in tools))
        for profile, tools in profile_tools.items():
            with self.subTest(profile=profile):
                self.assertNotIn("bun", tools)
                self.assertFalse(any(str(tool).startswith("bun") for tool in tools))

    # -- isolated offline fixture ---------------------------------------

    def test_isolated_offline_sync_and_check(self) -> None:
        project = self.make_project(
            self.make_config(
                profiles=["core", "typescript"],
                paths={"oxlint": ["generated/"]},
            ),
            "offline",
        )
        sync = self.run_cli("sync", project=project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        for relative in (
            ".oxlintrc.json",
            ".oxfmtrc.json",
            ".devbase/manifest.json",
        ):
            self.assertTrue((project / relative).is_file(), relative)
        for absent in (
            ".devbase/taskfile.yml",
            ".devbase/lefthook.yml",
            ".devbase/devbase.py",
            ".devbase/packs",
        ):
            self.assertFalse((project / absent).exists(), absent)
        self.assert_thin_devbase(project)
        self.runtime_dir(project)

        for relative in (".oxlintrc.json", ".oxfmtrc.json"):
            text = (project / relative).read_text(encoding="utf-8")
            self.assertIsNone(ANY_PLACEHOLDER_RE.search(text), relative)
            json.loads(text)
        self.assertEqual(
            json.loads((project / ".oxlintrc.json").read_text(encoding="utf-8"))["ignorePatterns"],
            ["generated/"],
        )
        manifest = self.manifest(project)
        keys = set(manifest["check_keys"])
        for key in (
            "typescript.oxlint",
            "typescript.oxfmt-format",
            "typescript.tsc",
            "typescript.vitest",
        ):
            self.assertIn(key, keys)
        hooks = self.render_hooks(project)
        self.assertIn("name: oxlint", hooks)
        self.assertNotIn("name: vitest", hooks)
        self.assertEqual(manifest["profiles"], ["core", "typescript"])
        self.assertEqual(
            manifest["files"][".oxlintrc.json"]["source"],
            "stacks/typescript/files/.oxlintrc.json.tmpl",
        )
        self.assertEqual(
            manifest["files"][".oxfmtrc.json"]["source"],
            "stacks/typescript/files/.oxfmtrc.json.tmpl",
        )

        check = self.run_cli("check", project=project)
        self.assertEqual(check.returncode, 0, self.combined(check))
        self.assertIn("OK", check.stdout)

        repeat = self.run_cli("sync", project=project)
        self.assertEqual(repeat.returncode, 0, self.combined(repeat))
        self.assertIn("no changes", repeat.stdout.lower())

    def test_staged_runtime_hooks_run_selected_jobs_offline(self) -> None:
        self.assertIsNotNone(shutil.which("lefthook"), "lefthook must be installed")
        project = self.make_project(
            self.make_config(profiles=["core", "typescript"]), "staged-hooks"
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
        env = self.offline_env()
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
        (project / "sample.ts").write_text("export const value = 1;\n", encoding="utf-8")
        add = subprocess.run(
            ["git", "add", "sample.ts"],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(add.returncode, 0, add.stderr)

        fake_bin = self.base / "bin-ts-staged"
        log = self.base / "ts-staged-invocations.log"
        self.make_fake_tools(fake_bin, ("gitleaks", "oxlint", "oxfmt", "tsc", "vitest"), log)
        hook_env = env.copy()
        hook_env["PATH"] = f"{fake_bin}{os.pathsep}{env.get('PATH', '')}"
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
        self.assertIn("oxlint sample.ts", lines)
        self.assertFalse(
            any("oxfmt" in line or "tsc" in line or "vitest" in line for line in lines)
        )

        self.make_fake_tools(fake_bin, ("oxlint",), log, exit_code=4)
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
            "oxlint sample.ts",
            log.read_text(encoding="utf-8").splitlines() if log.exists() else [],
        )


if __name__ == "__main__":
    unittest.main()
