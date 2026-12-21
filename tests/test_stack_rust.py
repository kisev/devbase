"""Offline contract tests for the expanded Rust stack components."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"
RUST_DIR = REPO / "stacks" / "rust"
DENY_TEMPLATE = RUST_DIR / "files" / "deny.toml.tmpl"
CHECKS_FILE = RUST_DIR / "checks.toml"
README = RUST_DIR / "README.md"
CORE_CHECKS_FILE = REPO / "stacks" / "core" / "checks.toml"
CANONICAL_TOOLS = REPO / "core" / "tools.toml"
MISE_TOOLS = REPO / "mise.toml"
CRATES_IO_INDEX = "https://github.com/rust-lang/crates.io-index"

RUST_COMPONENTS = (
    "rust.rustfmt",
    "rust.clippy",
    "rust.nextest",
    "rust.deny",
)

RUST_CHECK_KEYS = {
    "rust.rustfmt": "dev:check-rust-rustfmt",
    "rust.clippy": "dev:check-rust-clippy",
    "rust.nextest": "dev:check-rust-nextest",
    "rust.deny": "dev:check-rust-deny",
}

CORE_PROFILE_CHECKS = {
    "core.sync-check": "dev:check-core-sync-check",
    "core.lefthook-validate": "dev:check-core-lefthook-validate",
    "core.license-policy": "dev:check-core-license-policy",
}

CORE_COMPONENTS = (
    "core.sync",
    "core.taskfile",
    "core.lefthook",
    "core.editorconfig",
    "core.license",
    "core.license-policy",
)


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_rust_stack_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()


def task_block(text: str, task_name: str) -> str:
    pattern = re.compile(rf"(?m)^  {re.escape(task_name)}:\s*$")
    match = pattern.search(text)
    if match is None:
        raise AssertionError(f"task {task_name} not found in taskfile")
    rest = text[match.end() :]
    next_task = re.search(r"(?m)^  \S[^\n]*:\s*$", rest)
    end = next_task.start() if next_task else len(rest)
    return match.group(0) + "\n" + rest[:end]


def command_variants(command: str) -> tuple[str, ...]:
    escaped = json.dumps(command)[1:-1]
    return (command, escaped, json.dumps(command), command.replace("'", "''"))


class RustStackContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="devbase-rust-stack-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    # -- fixture helpers -------------------------------------------------

    def make_project(
        self,
        *,
        name: str = "project",
        profiles: list[str] | None = None,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
    ) -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        profile_list = ["core", "rust"] if profiles is None else profiles
        lines = [
            "[devbase]",
            "profiles = " + json.dumps(profile_list),
            "components = " + json.dumps(components or []),
            "exclude_components = " + json.dumps(exclude_components or []),
            "source = " + json.dumps(str(REPO)),
            "extensions = []",
            "",
            "[license]",
            'copyright_holder = "DevBase Test"',
            'copyright_year = "2026"',
            "",
            "[overrides]",
            "exclude = []",
            "",
        ]
        (project / ".devbase").mkdir(parents=True, exist_ok=True)
        (project / ".devbase" / "config.toml").write_text("\n".join(lines), encoding="utf-8")
        return project

    def run_cli(
        self,
        command: str,
        project: Path,
        *extra: str,
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.pop("DEVBASE_HOME", None)
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                command,
                "--project",
                str(project),
                *extra,
            ],
            cwd=str(project),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=90,
        )

    def combined(self, proc: subprocess.CompletedProcess[str]) -> str:
        return (proc.stdout or "") + (proc.stderr or "")

    def write_gates(
        self,
        project: Path,
        *,
        mapping: dict[str, str] | None = None,
        drop_from_full: str | None = None,
    ) -> None:
        checks = {**CORE_PROFILE_CHECKS, **RUST_CHECK_KEYS}
        if mapping is not None:
            checks = mapping
        tasks = list(dict.fromkeys(checks.values()))
        full = ["test", *tasks]
        if drop_from_full is not None:
            full = [task for task in full if task != drop_from_full]
        pre_push = ["test", *tasks]
        fast = [
            task
            for task in (
                "test",
                checks.get("core.sync-check"),
                checks.get("core.lefthook-validate"),
                checks.get("rust.rustfmt"),
            )
            if task is not None
        ]
        lines = [
            "required = [",
            *[f"  {json.dumps(task)}," for task in ["test", *tasks]],
            "]",
            "",
            "fast = [",
            *[f"  {json.dumps(task)}," for task in fast],
            "]",
            "",
            "pre-push = [",
            *[f"  {json.dumps(task)}," for task in pre_push],
            "]",
            "",
            "full = [",
            *[f"  {json.dumps(task)}," for task in full],
            "]",
            "",
            "[profile_checks]",
            *[f"{json.dumps(key)} = {json.dumps(value)}" for key, value in checks.items()],
            "",
        ]
        (project / ".devbase" / "gates.toml").write_text("\n".join(lines), encoding="utf-8")

    def snapshot(self, root: Path, exclude: set[str] | None = None) -> dict[str, bytes]:
        ignored = exclude or set()
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and path.relative_to(root).as_posix() not in ignored
        }

    def assert_task_command(self, taskfile: str, task_name: str, command: str) -> None:
        block = task_block(taskfile, task_name)
        self.assertTrue(
            any(variant in block for variant in command_variants(command)),
            f"{task_name} does not include command {command!r}:\n{block}",
        )

    # -- static contract -------------------------------------------------

    def test_checks_extension_preserves_rustfmt_and_clippy(self) -> None:
        checks = tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        by_id = {check["id"]: check for check in checks}

        self.assertEqual(
            set(by_id),
            {"rustfmt", "clippy", "nextest", "deny"},
        )
        self.assertEqual(by_id["rustfmt"]["component"], "rust.rustfmt")
        self.assertEqual(by_id["rustfmt"]["tool"], "rustfmt")
        self.assertEqual(by_id["rustfmt"]["command"], "cargo fmt --all -- --check")
        self.assertEqual(by_id["rustfmt"]["tiers"], ["fast", "full"])
        self.assertEqual(by_id["clippy"]["component"], "rust.clippy")
        self.assertEqual(by_id["clippy"]["tool"], "clippy")
        self.assertEqual(
            by_id["clippy"]["command"],
            "cargo clippy --all-targets --all-features -- -D warnings",
        )
        self.assertEqual(by_id["clippy"]["tiers"], ["pre-push", "full"])

        self.assertEqual(by_id["nextest"]["component"], "rust.nextest")
        self.assertEqual(by_id["nextest"]["tool"], "cargo-nextest")
        self.assertEqual(by_id["nextest"]["command"], "cargo nextest run")
        self.assertEqual(by_id["nextest"]["tiers"], ["pre-push", "full"])

        self.assertEqual(by_id["deny"]["component"], "rust.deny")
        self.assertEqual(by_id["deny"]["tool"], "cargo-deny")
        self.assertEqual(by_id["deny"]["command"], "cargo deny --offline check bans sources")
        self.assertEqual(by_id["deny"]["tiers"], ["pre-push", "full"])

        for check_id in ("clippy", "nextest", "deny"):
            self.assertNotIn("fast", by_id[check_id]["tiers"], check_id)

    def test_deny_template_is_valid_minimal_bans_and_sources_config(self) -> None:
        text = DENY_TEMPLATE.read_text(encoding="utf-8")
        self.assertNotIn("@@", text)
        self.assertNotIn("[licenses]", text)
        self.assertNotIn("[advisories]", text)
        lowered = text.lower()
        self.assertNotIn("advisory", lowered)
        urls = re.findall(r"https?://[^\s\"'\]]+", text)
        self.assertEqual(urls, [CRATES_IO_INDEX])

        parsed = tomllib.loads(text)
        self.assertEqual(set(parsed), {"bans", "sources"})
        self.assertNotIn("licenses", parsed)
        self.assertNotIn("advisories", parsed)
        self.assertEqual(set(parsed["bans"]), {"multiple-versions", "wildcards"})
        self.assertEqual(parsed["bans"]["multiple-versions"], "warn")
        self.assertEqual(parsed["bans"]["wildcards"], "allow")
        self.assertEqual(
            set(parsed["sources"]),
            {"unknown-registry", "unknown-git", "allow-registry", "allow-git"},
        )
        self.assertEqual(parsed["sources"]["unknown-registry"], "deny")
        self.assertEqual(parsed["sources"]["unknown-git"], "deny")
        self.assertEqual(parsed["sources"]["allow-registry"], [CRATES_IO_INDEX])
        self.assertEqual(parsed["sources"]["allow-git"], [])

    def test_readme_documents_nextest_deny_clap_and_license_boundary(self) -> None:
        canonical = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))["tools"]
        nextest_pin = canonical["cargo-nextest"]
        deny_pin = canonical["cargo-deny"]
        text = README.read_text(encoding="utf-8")
        for needle in (
            "rust.rustfmt",
            "rust.clippy",
            "rust.nextest",
            "rust.deny",
            "cargo nextest run",
            "cargo deny --offline check bans sources",
            "dev:check-rust-nextest",
            "dev:check-rust-deny",
            "deny.toml",
            "clap",
            "core.license-policy",
            "dev:check-core-license-policy",
            "authoritative",
            "pre-push",
            "full",
            "offline",
            "[bans]",
            "[sources]",
            'multiple-versions = "warn"',
            'wildcards = "allow"',
            'unknown-registry = "deny"',
            'unknown-git = "deny"',
            "allow-git = []",
            f'cargo-nextest = "{nextest_pin}"',
            f'cargo-deny = "{deny_pin}"',
            "no hook snippet",
        ):
            self.assertIn(needle, text, f"README missing {needle!r}")
        lowered = text.lower()
        self.assertIn("must not duplicate", lowered)
        self.assertIn("weaken", lowered)
        self.assertIn("bypass", lowered)
        for stale in (
            "stacks/rust/components/",
            "core/license-policy.toml",
            "core.secrets",
            "core.vulnerabilities",
        ):
            self.assertNotIn(stale, text, f"README contains stale reference {stale!r}")

    def test_pin_backend_metadata_is_consistent(self) -> None:
        canonical_data = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))
        mise_data = tomllib.loads(MISE_TOOLS.read_text(encoding="utf-8"))
        canonical_tools = canonical_data["tools"]
        mise_tools = mise_data["tools"]
        profile_tools = canonical_data["profile_tools"]

        nextest_pin = canonical_tools["cargo-nextest"]
        deny_pin = canonical_tools["cargo-deny"]
        self.assertEqual(nextest_pin, "0.9.154")
        self.assertEqual(deny_pin, "0.22.3")
        for key, version in (
            ("cargo-nextest", nextest_pin),
            ("cargo-deny", deny_pin),
        ):
            with self.subTest(tool=key):
                self.assertEqual(mise_tools[key], version)
                self.assertNotIn(":", key, "cargo-nextest/cargo-deny use mise registry backend")
        self.assertEqual(profile_tools["rust"], ["rust", "cargo-nextest", "cargo-deny"])
        self.assertIn("cargo-nextest", profile_tools["rust"])
        self.assertIn("cargo-deny", profile_tools["rust"])

        self.assertEqual(DEVBASE.COMPONENT_TOOLS["rust.nextest"], ("cargo-nextest",))
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["rust.deny"], ("cargo-deny",))
        deny_artifacts = [
            artifact for artifact in DEVBASE.CATALOG if artifact.component == "rust.deny"
        ]
        self.assertEqual(len(deny_artifacts), 1)
        self.assertEqual(deny_artifacts[0].source, "stacks/rust/files/deny.toml.tmpl")
        self.assertEqual(deny_artifacts[0].destination, "deny.toml")
        self.assertEqual(deny_artifacts[0].tool, "cargo-deny")
        nextest_artifacts = [
            artifact for artifact in DEVBASE.CATALOG if artifact.component == "rust.nextest"
        ]
        self.assertEqual(nextest_artifacts, [])

        checks = {
            check["id"]: check
            for check in tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        }
        self.assertEqual(checks["nextest"]["tool"], "cargo-nextest")
        self.assertEqual(checks["deny"]["tool"], "cargo-deny")

    # -- engine integration ---------------------------------------------

    def test_preset_equals_explicit_components_and_existing_checks_remain(self) -> None:
        preset = self.make_project(name="preset")
        explicit = self.make_project(
            name="explicit",
            profiles=["core"],
            components=list(RUST_COMPONENTS),
        )

        for project in (preset, explicit):
            proc = self.run_cli("sync", project)
            self.assertEqual(proc.returncode, 0, self.combined(proc))

        ignored = {".devbase/config.toml", ".devbase/manifest.json"}
        self.assertEqual(
            self.snapshot(preset, ignored),
            self.snapshot(explicit, ignored),
            "rust preset files must match explicit component selection",
        )

        preset_manifest = json.loads(
            (preset / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        explicit_manifest = json.loads(
            (explicit / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(preset_manifest["components"], explicit_manifest["components"])
        self.assertEqual(preset_manifest["files"], explicit_manifest["files"])
        self.assertEqual(preset_manifest["base_fingerprint"], explicit_manifest["base_fingerprint"])
        for component in RUST_COMPONENTS:
            self.assertIn(component, preset_manifest["components"])
        for core_component in CORE_COMPONENTS:
            self.assertIn(core_component, preset_manifest["components"])
        self.assertIn("deny.toml", preset_manifest["files"])
        self.assertEqual(preset_manifest["files"]["deny.toml"]["tool"], "cargo-deny")
        self.assertEqual(
            preset_manifest["files"]["deny.toml"]["source"],
            "stacks/rust/files/deny.toml.tmpl",
        )
        self.assertIn("rustfmt.toml", preset_manifest["files"])
        self.assertIn("clippy.toml", preset_manifest["files"])
        self.assertIn(".devbase/packs/licenses/license_policy.py", preset_manifest["files"])
        self.assertIn(".devbase/packs/licenses/license-policy.toml", preset_manifest["files"])

        taskfile = (preset / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        for task_name, command in (
            ("dev:check-rust-rustfmt", "cargo fmt --all -- --check"),
            ("dev:check-rust-clippy", "cargo clippy --all-targets --all-features -- -D warnings"),
            ("dev:check-rust-nextest", "cargo nextest run"),
            ("dev:check-rust-deny", "cargo deny --offline check bans sources"),
            (
                "dev:check-core-license-policy",
                "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
            ),
        ):
            with self.subTest(task=task_name):
                self.assert_task_command(taskfile, task_name, command)

        hook_text = (preset / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertIn("name: rustfmt", hook_text)
        self.assertIn("rustfmt --check {staged_files}", hook_text)
        for tier_only in (
            "name: nextest",
            "name: deny",
            "cargo nextest",
            "cargo deny",
            "dev:check-rust-nextest",
            "dev:check-rust-deny",
        ):
            self.assertNotIn(tier_only, hook_text)

        for component in ("rust.nextest", "rust.deny"):
            self.assertFalse(
                (REPO / "templates" / "hooks" / f"{component}.yml").exists(),
                f"tier-only component {component} must not have a hook snippet",
            )

        rendered_deny = tomllib.loads((preset / "deny.toml").read_text(encoding="utf-8"))
        self.assertEqual(set(rendered_deny), {"bans", "sources"})
        self.assertEqual(rendered_deny["bans"]["multiple-versions"], "warn")
        self.assertEqual(rendered_deny["bans"]["wildcards"], "allow")
        self.assertEqual(rendered_deny["sources"]["unknown-registry"], "deny")
        self.assertEqual(rendered_deny["sources"]["unknown-git"], "deny")
        self.assertEqual(rendered_deny["sources"]["allow-registry"], [CRATES_IO_INDEX])
        self.assertEqual(rendered_deny["sources"]["allow-git"], [])
        self.assertNotIn("licenses", rendered_deny)
        self.assertNotIn("advisories", rendered_deny)
        self.assertEqual(
            (preset / "deny.toml").read_bytes(),
            (explicit / "deny.toml").read_bytes(),
        )

        for project in (preset, explicit):
            self.write_gates(project)
            gates = self.run_cli("gates", project)
            self.assertEqual(gates.returncode, 0, self.combined(gates))
            check = self.run_cli("check", project)
            self.assertEqual(check.returncode, 0, self.combined(check))

    def test_generated_tasks_and_gates_require_nextest_and_deny_in_full(self) -> None:
        project = self.make_project(name="gates")
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        self.write_gates(project)
        gates = self.run_cli("gates", project)
        self.assertEqual(gates.returncode, 0, self.combined(gates))
        check = self.run_cli("check", project)
        self.assertEqual(check.returncode, 0, self.combined(check))

        for missing_component in ("rust.nextest", "rust.deny"):
            with self.subTest(missing_mapping=missing_component):
                mapping = {**CORE_PROFILE_CHECKS, **RUST_CHECK_KEYS}
                del mapping[missing_component]
                self.write_gates(project, mapping=mapping)
                missing = self.run_cli("gates", project)
                self.assertNotEqual(missing.returncode, 0)
                self.assertIn(missing_component, self.combined(missing))
                self.assertIn("not mapped", self.combined(missing))

        for component, task in (
            ("rust.nextest", "dev:check-rust-nextest"),
            ("rust.deny", "dev:check-rust-deny"),
            ("core.license-policy", "dev:check-core-license-policy"),
        ):
            with self.subTest(not_in_full=component):
                self.write_gates(project, drop_from_full=task)
                not_full = self.run_cli("gates", project)
                self.assertNotEqual(not_full.returncode, 0)
                self.assertIn(component, self.combined(not_full))
                self.assertIn("full", self.combined(not_full).lower())
                check_failed = self.run_cli("check", project)
                self.assertNotEqual(check_failed.returncode, 0)
                self.assertIn("GATES:", self.combined(check_failed))

        self.write_gates(project)
        restored = self.run_cli("gates", project)
        self.assertEqual(restored.returncode, 0, self.combined(restored))

    def test_component_selection_and_exclusion(self) -> None:
        individual = self.make_project(
            name="nextest-only",
            profiles=["core"],
            components=["rust.nextest"],
        )
        sync = self.run_cli("sync", individual)
        self.assertEqual(sync.returncode, 0, self.combined(sync))
        for absent in ("rustfmt.toml", "clippy.toml", "deny.toml"):
            self.assertFalse((individual / absent).exists(), absent)
        individual_taskfile = (individual / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assert_task_command(individual_taskfile, "dev:check-rust-nextest", "cargo nextest run")
        for absent_task in (
            "dev:check-rust-rustfmt:",
            "dev:check-rust-clippy:",
            "dev:check-rust-deny:",
        ):
            self.assertNotIn(absent_task, individual_taskfile)
        individual_manifest = json.loads(
            (individual / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        for component in CORE_COMPONENTS:
            self.assertIn(component, individual_manifest["components"])
        self.assertIn("rust.nextest", individual_manifest["components"])
        for absent_component in ("rust.rustfmt", "rust.clippy", "rust.deny"):
            self.assertNotIn(absent_component, individual_manifest["components"])
        individual_hooks = (individual / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertNotIn("name: rustfmt", individual_hooks)
        self.write_gates(
            individual,
            mapping={**CORE_PROFILE_CHECKS, "rust.nextest": "dev:check-rust-nextest"},
        )
        individual_gates = self.run_cli("gates", individual)
        self.assertEqual(individual_gates.returncode, 0, self.combined(individual_gates))
        individual_check = self.run_cli("check", individual)
        self.assertEqual(individual_check.returncode, 0, self.combined(individual_check))

        deny_only = self.make_project(
            name="deny-only",
            profiles=["core"],
            components=["rust.deny"],
        )
        deny_sync = self.run_cli("sync", deny_only)
        self.assertEqual(deny_sync.returncode, 0, self.combined(deny_sync))
        self.assertTrue((deny_only / "deny.toml").is_file())
        self.assertFalse((deny_only / "rustfmt.toml").exists())
        self.assertFalse((deny_only / "clippy.toml").exists())
        deny_taskfile = (deny_only / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assert_task_command(
            deny_taskfile,
            "dev:check-rust-deny",
            "cargo deny --offline check bans sources",
        )
        for absent_task in (
            "dev:check-rust-rustfmt:",
            "dev:check-rust-clippy:",
            "dev:check-rust-nextest:",
        ):
            self.assertNotIn(absent_task, deny_taskfile)

        excluded = self.make_project(
            name="excluded-deny",
            profiles=["core", "rust"],
            exclude_components=["rust.deny"],
        )
        excluded_sync = self.run_cli("sync", excluded)
        self.assertEqual(excluded_sync.returncode, 0, self.combined(excluded_sync))
        self.assertFalse((excluded / "deny.toml").exists())
        self.assertTrue((excluded / "rustfmt.toml").is_file())
        self.assertTrue((excluded / "clippy.toml").is_file())
        excluded_taskfile = (excluded / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        for present_task in (
            "dev:check-rust-rustfmt:",
            "dev:check-rust-clippy:",
            "dev:check-rust-nextest:",
            "dev:check-core-license-policy:",
        ):
            self.assertIn(present_task, excluded_taskfile)
        self.assertNotIn("dev:check-rust-deny:", excluded_taskfile)
        excluded_manifest = json.loads(
            (excluded / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("rust.deny", excluded_manifest["components"])
        self.assertIn("rust.nextest", excluded_manifest["components"])
        self.assertIn("core.license-policy", excluded_manifest["components"])
        self.assertNotIn("deny.toml", excluded_manifest["files"])
        self.assertTrue((excluded / ".devbase/packs/licenses/license_policy.py").is_file())
        excluded_mapping = {
            key: task
            for key, task in {**CORE_PROFILE_CHECKS, **RUST_CHECK_KEYS}.items()
            if key != "rust.deny"
        }
        self.write_gates(excluded, mapping=excluded_mapping)
        excluded_gates = self.run_cli("gates", excluded)
        self.assertEqual(excluded_gates.returncode, 0, self.combined(excluded_gates))
        excluded_check = self.run_cli("check", excluded)
        self.assertEqual(excluded_check.returncode, 0, self.combined(excluded_check))

    def test_license_policy_is_not_overridden_by_cargo_deny(self) -> None:
        project = self.make_project(name="license-boundary")
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))

        checks = tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        deny_check = next(check for check in checks if check["id"] == "deny")
        command = deny_check["command"]
        self.assertEqual(command, "cargo deny --offline check bans sources")
        self.assertNotIn("licenses", command)
        self.assertNotIn("advisories", command)
        self.assertNotIn("--all-features", command)

        deny_text = (project / "deny.toml").read_text(encoding="utf-8")
        self.assertNotIn("[licenses]", deny_text)
        self.assertNotIn("[advisories]", deny_text)
        deny_config = tomllib.loads(deny_text)
        self.assertEqual(set(deny_config), {"bans", "sources"})
        self.assertNotIn("licenses", deny_config)
        self.assertNotIn("advisories", deny_config)

        core_checks = {
            check["id"]: check
            for check in tomllib.loads(CORE_CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        }
        self.assertEqual(core_checks["license-policy"]["component"], "core.license-policy")
        self.assertEqual(core_checks["license-policy"]["tiers"], ["pre-push", "full"])
        self.assertNotIn("fast", core_checks["license-policy"]["tiers"])

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        self.assertIn("core.license-policy", manifest["components"])
        self.assertIn(".devbase/packs/licenses/license_policy.py", manifest["files"])
        self.assertIn(".devbase/packs/licenses/license-policy.toml", manifest["files"])
        self.assertTrue((project / ".devbase/packs/licenses/license_policy.py").is_file())
        self.assertTrue((project / ".devbase/packs/licenses/license-policy.toml").is_file())
        taskfile = (project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assert_task_command(
            taskfile,
            "dev:check-core-license-policy",
            "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
        )
        hook_text = (project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertNotIn("license-policy", hook_text)

        all_mapping = {**CORE_PROFILE_CHECKS, **RUST_CHECK_KEYS}
        self.write_gates(project, mapping=all_mapping)
        gates = self.run_cli("gates", project)
        self.assertEqual(gates.returncode, 0, self.combined(gates))

        mapping_without_license = {
            key: task for key, task in all_mapping.items() if key != "core.license-policy"
        }
        self.write_gates(project, mapping=mapping_without_license)
        missing_mapping = self.run_cli("gates", project)
        self.assertNotEqual(missing_mapping.returncode, 0)
        self.assertIn("core.license-policy", self.combined(missing_mapping))

        self.write_gates(project, drop_from_full="dev:check-core-license-policy")
        not_in_full = self.run_cli("gates", project)
        self.assertNotEqual(not_in_full.returncode, 0)
        self.assertIn("core.license-policy", self.combined(not_in_full))
        self.assertIn("full", self.combined(not_in_full).lower())

    def test_rustfmt_and_clippy_regression(self) -> None:
        project = self.make_project(name="regression")
        sync = self.run_cli("sync", project)
        self.assertEqual(sync.returncode, 0, self.combined(sync))

        checks = {
            check["id"]: check
            for check in tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        }
        self.assertEqual(checks["rustfmt"]["component"], "rust.rustfmt")
        self.assertEqual(
            checks["rustfmt"]["command"],
            "cargo fmt --all -- --check",
        )
        self.assertEqual(checks["rustfmt"]["tiers"], ["fast", "full"])
        self.assertEqual(checks["clippy"]["component"], "rust.clippy")
        self.assertEqual(
            checks["clippy"]["command"],
            "cargo clippy --all-targets --all-features -- -D warnings",
        )
        self.assertEqual(checks["clippy"]["tiers"], ["pre-push", "full"])

        taskfile = (project / ".devbase/taskfile.yml").read_text(encoding="utf-8")
        self.assert_task_command(taskfile, "dev:check-rust-rustfmt", "cargo fmt --all -- --check")
        self.assert_task_command(
            taskfile,
            "dev:check-rust-clippy",
            "cargo clippy --all-targets --all-features -- -D warnings",
        )
        self.assertTrue((project / "rustfmt.toml").is_file())
        self.assertTrue((project / "clippy.toml").is_file())
        hook_text = (project / ".devbase/lefthook.yml").read_text(encoding="utf-8")
        self.assertIn("name: rustfmt", hook_text)
        self.assertIn('glob: "*.rs"', hook_text)
        self.assertIn("run: rustfmt --check {staged_files}", hook_text)

    def test_isolated_offline_sync_check(self) -> None:
        project = self.make_project(name="offline")
        first = self.run_cli("sync", project)
        self.assertEqual(first.returncode, 0, self.combined(first))
        self.assertIn("CREATE deny.toml", first.stdout)
        self.assertIn("CREATE .devbase/taskfile.yml", first.stdout)

        second = self.run_cli("sync", project)
        self.assertEqual(second.returncode, 0, self.combined(second))
        self.assertIn("No changes", second.stdout)

        self.write_gates(project)
        gates = self.run_cli("gates", project)
        self.assertEqual(gates.returncode, 0, self.combined(gates))
        self.assertEqual(gates.stdout.strip(), "ok")

        check = self.run_cli("check", project)
        self.assertEqual(check.returncode, 0, self.combined(check))
        self.assertIn("OK", check.stdout)


if __name__ == "__main__":
    unittest.main()
