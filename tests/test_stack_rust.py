"""Offline contract tests for the expanded Rust stack components."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from tests.remote_target import fixture_env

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
    "core.prek-validate": "dev:check-core-prek-validate",
    "core.license-policy": "dev:check-core-license-policy",
}

CORE_COMPONENTS = (
    "core.sync",
    "core.taskfile",
    "core.prek",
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


class TestRustStackContract:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.base = tmp_path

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
            [
                sys.executable,
                str(SCRIPT),
                command,
                "--project",
                str(project),
                *extra,
            ],
            cwd=str(project),
            env=run_env,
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
                checks.get("core.prek-validate"),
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
            env=run_env,
            capture_output=True,
            text=True,
            check=False,
            timeout=90,
        )

    # -- static contract -------------------------------------------------

    def test_checks_extension_preserves_rustfmt_and_clippy(self) -> None:
        checks = tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        by_id = {check["id"]: check for check in checks}

        assert set(by_id) == {"rustfmt", "clippy", "nextest", "deny"}
        assert by_id["rustfmt"]["component"] == "rust.rustfmt"
        assert by_id["rustfmt"]["tool"] == "rustfmt"
        assert by_id["rustfmt"]["command"] == "cargo fmt --all -- --check"
        assert by_id["rustfmt"]["tiers"] == ["fast", "full"]
        assert by_id["clippy"]["component"] == "rust.clippy"
        assert by_id["clippy"]["tool"] == "clippy"
        assert (
            by_id["clippy"]["command"] == "cargo clippy --all-targets --all-features -- -D warnings"
        )
        assert by_id["clippy"]["tiers"] == ["pre-push", "full"]

        assert by_id["nextest"]["component"] == "rust.nextest"
        assert by_id["nextest"]["tool"] == "cargo-nextest"
        assert by_id["nextest"]["command"] == "cargo nextest run"
        assert by_id["nextest"]["tiers"] == ["pre-push", "full"]

        assert by_id["deny"]["component"] == "rust.deny"
        assert by_id["deny"]["tool"] == "cargo-deny"
        assert by_id["deny"]["command"] == "cargo deny --offline check bans sources"
        assert by_id["deny"]["tiers"] == ["pre-push", "full"]

        for check_id in ("clippy", "nextest", "deny"):
            assert "fast" not in by_id[check_id]["tiers"], check_id

    def test_deny_template_is_valid_minimal_bans_and_sources_config(self) -> None:
        text = DENY_TEMPLATE.read_text(encoding="utf-8")
        assert "@@" not in text
        assert "[licenses]" not in text
        assert "[advisories]" not in text
        lowered = text.lower()
        assert "advisory" not in lowered
        urls = re.findall(r"https?://[^\s\"'\]]+", text)
        assert urls == [CRATES_IO_INDEX]

        parsed = tomllib.loads(text)
        assert set(parsed) == {"bans", "sources"}
        assert "licenses" not in parsed
        assert "advisories" not in parsed
        assert set(parsed["bans"]) == {"multiple-versions", "wildcards"}
        assert parsed["bans"]["multiple-versions"] == "warn"
        assert parsed["bans"]["wildcards"] == "allow"
        assert set(parsed["sources"]) == {
            "unknown-registry",
            "unknown-git",
            "allow-registry",
            "allow-git",
        }
        assert parsed["sources"]["unknown-registry"] == "deny"
        assert parsed["sources"]["unknown-git"] == "deny"
        assert parsed["sources"]["allow-registry"] == [CRATES_IO_INDEX]
        assert parsed["sources"]["allow-git"] == []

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
            "advisory report",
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
            assert needle in text, f"README missing {needle!r}"
        lowered = text.lower()
        assert "must not duplicate" in lowered
        assert "weaken" in lowered
        assert "bypass" in lowered
        for stale in (
            "stacks/rust/components/",
            "core/license-policy.toml",
            "core.secrets",
            "core.vulnerabilities",
        ):
            assert stale not in text, f"README contains stale reference {stale!r}"

    def test_pin_backend_metadata_is_consistent(self, subtests) -> None:
        canonical_data = tomllib.loads(CANONICAL_TOOLS.read_text(encoding="utf-8"))
        mise_data = tomllib.loads(MISE_TOOLS.read_text(encoding="utf-8"))
        canonical_tools = canonical_data["tools"]
        mise_tools = mise_data["tools"]
        profile_tools = canonical_data["profile_tools"]

        nextest_pin = canonical_tools["cargo-nextest"]
        deny_pin = canonical_tools["cargo-deny"]
        assert nextest_pin == "0.9.154"
        assert deny_pin == "0.22.3"
        for key, version in (
            ("cargo-nextest", nextest_pin),
            ("cargo-deny", deny_pin),
        ):
            with subtests.test(tool=key):
                assert mise_tools[key] == version
                assert ":" not in key, "cargo-nextest/cargo-deny use mise registry backend"
        assert profile_tools["rust"] == ["rust", "cargo-nextest", "cargo-deny"]
        assert "cargo-nextest" in profile_tools["rust"]
        assert "cargo-deny" in profile_tools["rust"]

        assert DEVBASE.COMPONENT_TOOLS["rust.nextest"] == (("cargo-nextest",))
        assert DEVBASE.COMPONENT_TOOLS["rust.deny"] == (("cargo-deny",))
        deny_artifacts = [
            artifact for artifact in DEVBASE.CATALOG if artifact.component == "rust.deny"
        ]
        assert len(deny_artifacts) == 1
        assert deny_artifacts[0].source == "stacks/rust/files/deny.toml.tmpl"
        assert deny_artifacts[0].destination == "deny.toml"
        assert deny_artifacts[0].tool == "cargo-deny"
        nextest_artifacts = [
            artifact for artifact in DEVBASE.CATALOG if artifact.component == "rust.nextest"
        ]
        assert nextest_artifacts == []

        checks = {
            check["id"]: check
            for check in tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        }
        assert checks["nextest"]["tool"] == "cargo-nextest"
        assert checks["deny"]["tool"] == "cargo-deny"

    # -- engine integration ---------------------------------------------

    def test_preset_equals_explicit_components_and_existing_checks_remain(self, subtests) -> None:
        preset = self.make_project(name="preset")
        explicit = self.make_project(
            name="explicit",
            profiles=["core"],
            components=list(RUST_COMPONENTS),
        )

        for project in (preset, explicit):
            proc = self.run_cli("sync", project)
            assert proc.returncode == 0, self.combined(proc)

        ignored = {".devbase/config.toml", ".devbase/manifest.json"}
        assert self.snapshot(preset, ignored) == self.snapshot(explicit, ignored), (
            "rust preset files must match explicit component selection"
        )

        preset_manifest = self.manifest(preset)
        explicit_manifest = self.manifest(explicit)
        assert preset_manifest["components"] == explicit_manifest["components"]
        assert preset_manifest["files"] == explicit_manifest["files"]
        assert preset_manifest["base_fingerprint"] == explicit_manifest["base_fingerprint"]
        assert preset_manifest["runtime_sha256"] == explicit_manifest["runtime_sha256"]
        assert preset_manifest["check_keys"] == explicit_manifest["check_keys"]
        for component in RUST_COMPONENTS:
            assert component in preset_manifest["components"]
        for core_component in CORE_COMPONENTS:
            assert core_component in preset_manifest["components"]
        assert "deny.toml" in preset_manifest["files"]
        assert preset_manifest["files"]["deny.toml"]["tool"] == "cargo-deny"
        assert preset_manifest["files"]["deny.toml"]["source"] == "stacks/rust/files/deny.toml.tmpl"
        assert "rustfmt.toml" in preset_manifest["files"]
        assert "clippy.toml" in preset_manifest["files"]
        for absent in (
            ".devbase/devbase.py",
            ".devbase/taskfile.yml",
            ".devbase/lefthook.yml",
            ".devbase/packs/licenses/license_policy.py",
            ".devbase/packs/licenses/license-policy.toml",
        ):
            assert absent not in preset_manifest["files"]
        for project in (preset, explicit):
            self.assert_thin_devbase(project)
            runtime = self.runtime_dir(project)
            for runtime_input in (
                "scripts/devbase.py",
                "remote/taskfile.yml",
                "stacks/rust/checks.toml",
                "templates/hooks/rust.rustfmt.yml",
                "packs/licenses/license_policy.py",
            ):
                assert (runtime / runtime_input).is_file(), runtime_input
            assert not (runtime / "packs/licenses/license-policy.toml").exists()

        fake_bin = self.base / "bin-rust-preset"
        log = self.base / "rust-preset-invocations.log"
        self.make_fake_tools(fake_bin, ("cargo",), log)
        check_env = {"PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}
        for task_name, task_key, command in (
            ("dev:check-rust-rustfmt", "rust.rustfmt", "cargo fmt --all -- --check"),
            (
                "dev:check-rust-clippy",
                "rust.clippy",
                "cargo clippy --all-targets --all-features -- -D warnings",
            ),
            ("dev:check-rust-nextest", "rust.nextest", "cargo nextest run"),
            ("dev:check-rust-deny", "rust.deny", "cargo deny --offline check bans sources"),
        ):
            with subtests.test(task=task_name):
                assert task_key in preset_manifest["check_keys"]
                log.unlink(missing_ok=True)
                result = self.run_check(task_name, preset, env=check_env)
                assert result.returncode == 0, self.combined(result)
                lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
                assert command in lines
        license_proc = self.run_check("dev:check-core-license-policy", preset)
        assert license_proc.returncode == 0, self.combined(license_proc)

        hook_text = self.render_hooks(preset)
        assert "name: rustfmt" in hook_text
        assert "rustfmt --check" in hook_text
        for tier_only in (
            "name: nextest",
            "name: deny",
            "cargo nextest",
            "cargo deny",
            "dev:check-rust-nextest",
            "dev:check-rust-deny",
        ):
            assert tier_only not in hook_text

        for component in ("rust.nextest", "rust.deny"):
            assert not (REPO / "templates" / "hooks" / f"{component}.yml").exists(), (
                f"tier-only component {component} must not have a hook snippet"
            )

        rendered_deny = tomllib.loads((preset / "deny.toml").read_text(encoding="utf-8"))
        assert set(rendered_deny) == {"bans", "sources"}
        assert rendered_deny["bans"]["multiple-versions"] == "warn"
        assert rendered_deny["bans"]["wildcards"] == "allow"
        assert rendered_deny["sources"]["unknown-registry"] == "deny"
        assert rendered_deny["sources"]["unknown-git"] == "deny"
        assert rendered_deny["sources"]["allow-registry"] == [CRATES_IO_INDEX]
        assert rendered_deny["sources"]["allow-git"] == []
        assert "licenses" not in rendered_deny
        assert "advisories" not in rendered_deny
        assert (preset / "deny.toml").read_bytes() == (explicit / "deny.toml").read_bytes()

        for project in (preset, explicit):
            self.write_gates(project)
            gates = self.run_cli("gates", project)
            assert gates.returncode == 0, self.combined(gates)
            check = self.run_cli("check", project)
            assert check.returncode == 0, self.combined(check)

    def test_generated_tasks_and_gates_require_nextest_and_deny_in_full(self, subtests) -> None:
        project = self.make_project(name="gates")
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, self.combined(sync)
        self.write_gates(project)
        gates = self.run_cli("gates", project)
        assert gates.returncode == 0, self.combined(gates)
        check = self.run_cli("check", project)
        assert check.returncode == 0, self.combined(check)

        for missing_component in ("rust.nextest", "rust.deny"):
            with subtests.test(missing_mapping=missing_component):
                mapping = {**CORE_PROFILE_CHECKS, **RUST_CHECK_KEYS}
                del mapping[missing_component]
                self.write_gates(project, mapping=mapping)
                missing = self.run_cli("gates", project)
                assert missing.returncode != 0
                assert missing_component in self.combined(missing)
                assert "not mapped" in self.combined(missing)

        for component, task in (
            ("rust.nextest", "dev:check-rust-nextest"),
            ("rust.deny", "dev:check-rust-deny"),
            ("core.license-policy", "dev:check-core-license-policy"),
        ):
            with subtests.test(not_in_full=component):
                self.write_gates(project, drop_from_full=task)
                not_full = self.run_cli("gates", project)
                assert not_full.returncode != 0
                assert component in self.combined(not_full)
                assert "full" in self.combined(not_full).lower()
                check_failed = self.run_cli("check", project)
                assert check_failed.returncode != 0
                assert "GATES:" in self.combined(check_failed)

        self.write_gates(project)
        restored = self.run_cli("gates", project)
        assert restored.returncode == 0, self.combined(restored)

    def test_component_selection_and_exclusion(self) -> None:
        individual = self.make_project(
            name="nextest-only",
            profiles=["core"],
            components=["rust.nextest"],
        )
        sync = self.run_cli("sync", individual)
        assert sync.returncode == 0, self.combined(sync)
        for absent in ("rustfmt.toml", "clippy.toml", "deny.toml"):
            assert not (individual / absent).exists(), absent
        self.assert_thin_devbase(individual)
        individual_manifest = self.manifest(individual)
        individual_keys = set(individual_manifest["check_keys"])
        assert "rust.nextest" in individual_keys
        for absent_key in ("rust.rustfmt", "rust.clippy", "rust.deny"):
            assert absent_key not in individual_keys
        for component in CORE_COMPONENTS:
            assert component in individual_manifest["components"]
        assert "rust.nextest" in individual_manifest["components"]
        for absent_component in ("rust.rustfmt", "rust.clippy", "rust.deny"):
            assert absent_component not in individual_manifest["components"]
        individual_hooks = self.render_hooks(individual)
        assert "name: rustfmt" not in individual_hooks
        self.write_gates(
            individual,
            mapping={**CORE_PROFILE_CHECKS, "rust.nextest": "dev:check-rust-nextest"},
        )
        individual_gates = self.run_cli("gates", individual)
        assert individual_gates.returncode == 0, self.combined(individual_gates)
        individual_check = self.run_cli("check", individual)
        assert individual_check.returncode == 0, self.combined(individual_check)

        deny_only = self.make_project(
            name="deny-only",
            profiles=["core"],
            components=["rust.deny"],
        )
        deny_sync = self.run_cli("sync", deny_only)
        assert deny_sync.returncode == 0, self.combined(deny_sync)
        assert (deny_only / "deny.toml").is_file()
        assert not (deny_only / "rustfmt.toml").exists()
        assert not (deny_only / "clippy.toml").exists()
        self.assert_thin_devbase(deny_only)
        deny_keys = self.check_keys(deny_only)
        assert "rust.deny" in deny_keys
        for absent_key in ("rust.rustfmt", "rust.clippy", "rust.nextest"):
            assert absent_key not in deny_keys

        excluded = self.make_project(
            name="excluded-deny",
            profiles=["core", "rust"],
            exclude_components=["rust.deny"],
        )
        excluded_sync = self.run_cli("sync", excluded)
        assert excluded_sync.returncode == 0, self.combined(excluded_sync)
        assert not (excluded / "deny.toml").exists()
        assert (excluded / "rustfmt.toml").is_file()
        assert (excluded / "clippy.toml").is_file()
        self.assert_thin_devbase(excluded)
        excluded_manifest = self.manifest(excluded)
        excluded_keys = set(excluded_manifest["check_keys"])
        for present_key in (
            "rust.rustfmt",
            "rust.clippy",
            "rust.nextest",
            "core.license-policy",
        ):
            assert present_key in excluded_keys
        assert "rust.deny" not in excluded_keys
        assert "rust.deny" not in excluded_manifest["components"]
        assert "rust.nextest" in excluded_manifest["components"]
        assert "core.license-policy" in excluded_manifest["components"]
        assert "deny.toml" not in excluded_manifest["files"]
        excluded_runtime = self.runtime_dir(excluded)
        assert (excluded_runtime / "packs/licenses/license_policy.py").is_file()
        assert not (excluded_runtime / "packs/licenses/license-policy.toml").exists()
        excluded_mapping = {
            key: task
            for key, task in {**CORE_PROFILE_CHECKS, **RUST_CHECK_KEYS}.items()
            if key != "rust.deny"
        }
        self.write_gates(excluded, mapping=excluded_mapping)
        excluded_gates = self.run_cli("gates", excluded)
        assert excluded_gates.returncode == 0, self.combined(excluded_gates)
        excluded_check = self.run_cli("check", excluded)
        assert excluded_check.returncode == 0, self.combined(excluded_check)

    def test_license_policy_is_not_overridden_by_cargo_deny(self) -> None:
        project = self.make_project(name="license-boundary")
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, self.combined(sync)

        checks = tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        deny_check = next(check for check in checks if check["id"] == "deny")
        command = deny_check["command"]
        assert command == "cargo deny --offline check bans sources"
        assert "licenses" not in command
        assert "advisories" not in command
        assert "--all-features" not in command

        deny_text = (project / "deny.toml").read_text(encoding="utf-8")
        assert "[licenses]" not in deny_text
        assert "[advisories]" not in deny_text
        deny_config = tomllib.loads(deny_text)
        assert set(deny_config) == {"bans", "sources"}
        assert "licenses" not in deny_config
        assert "advisories" not in deny_config

        core_checks = {
            check["id"]: check
            for check in tomllib.loads(CORE_CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        }
        assert core_checks["license-policy"]["component"] == "core.license-policy"
        assert core_checks["license-policy"]["tiers"] == ["pre-push", "full"]
        assert (
            core_checks["license-policy"]["command"]
            == 'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .'
        )
        assert "fast" not in core_checks["license-policy"]["tiers"]

        self.assert_thin_devbase(project)
        manifest = self.manifest(project)
        assert "core.license-policy" in manifest["components"]
        for absent in (
            ".devbase/packs/licenses/license_policy.py",
            ".devbase/packs/licenses/license-policy.toml",
        ):
            assert absent not in manifest["files"]
        runtime = self.runtime_dir(project)
        assert (runtime / "packs/licenses/license_policy.py").is_file()
        assert not (runtime / "packs/licenses/license-policy.toml").exists()
        hook_text = self.render_hooks(project)
        assert "license-policy" not in hook_text

        all_mapping = {**CORE_PROFILE_CHECKS, **RUST_CHECK_KEYS}
        self.write_gates(project, mapping=all_mapping)
        gates = self.run_cli("gates", project)
        assert gates.returncode == 0, self.combined(gates)

        mapping_without_license = {
            key: task for key, task in all_mapping.items() if key != "core.license-policy"
        }
        self.write_gates(project, mapping=mapping_without_license)
        missing_mapping = self.run_cli("gates", project)
        assert missing_mapping.returncode != 0
        assert "core.license-policy" in self.combined(missing_mapping)

        self.write_gates(project, drop_from_full="dev:check-core-license-policy")
        not_in_full = self.run_cli("gates", project)
        assert not_in_full.returncode != 0
        assert "core.license-policy" in self.combined(not_in_full)
        assert "full" in self.combined(not_in_full).lower()

    def test_rustfmt_and_clippy_regression(self, subtests) -> None:
        project = self.make_project(name="regression")
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, self.combined(sync)

        checks = {
            check["id"]: check
            for check in tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
        }
        assert checks["rustfmt"]["component"] == "rust.rustfmt"
        assert checks["rustfmt"]["command"] == "cargo fmt --all -- --check"
        assert checks["rustfmt"]["tiers"] == ["fast", "full"]
        assert checks["clippy"]["component"] == "rust.clippy"
        assert (
            checks["clippy"]["command"]
            == "cargo clippy --all-targets --all-features -- -D warnings"
        )
        assert checks["clippy"]["tiers"] == ["pre-push", "full"]

        self.assert_thin_devbase(project)
        fake_bin = self.base / "bin-rust-regression"
        log = self.base / "rust-regression-invocations.log"
        self.make_fake_tools(fake_bin, ("cargo",), log)
        check_env = {"PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}
        for task_name, command in (
            ("dev:check-rust-rustfmt", "cargo fmt --all -- --check"),
            (
                "dev:check-rust-clippy",
                "cargo clippy --all-targets --all-features -- -D warnings",
            ),
        ):
            with subtests.test(task=task_name):
                log.unlink(missing_ok=True)
                result = self.run_check(task_name, project, env=check_env)
                assert result.returncode == 0, self.combined(result)
                lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
                assert command in lines
        assert (project / "rustfmt.toml").is_file()
        assert (project / "clippy.toml").is_file()
        hook_text = self.render_hooks(project)
        assert "name: rustfmt" in hook_text
        assert r"\.rs$" in hook_text
        assert "entry: rustfmt --check" in hook_text

    def test_isolated_offline_sync_check(self) -> None:
        project = self.make_project(name="offline")
        first = self.run_cli("sync", project)
        assert first.returncode == 0, self.combined(first)
        assert "CREATE deny.toml" in first.stdout
        assert "CREATE .devbase/manifest.json" in first.stdout
        self.assert_thin_devbase(project)
        self.runtime_dir(project)

        second = self.run_cli("sync", project)
        assert second.returncode == 0, self.combined(second)
        assert "No changes" in second.stdout

        self.write_gates(project)
        gates = self.run_cli("gates", project)
        assert gates.returncode == 0, self.combined(gates)
        assert gates.stdout.strip() == "ok"

        check = self.run_cli("check", project)
        assert check.returncode == 0, self.combined(check)
        assert "OK" in check.stdout

    def test_staged_runtime_hooks_run_selected_jobs_offline(self) -> None:
        assert shutil.which("prek") is not None, "prek must be installed"
        project = self.make_project(name="staged-hooks")
        sync = self.run_cli("sync", project)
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
        (project / "sample.rs").write_text("pub fn fixture() {}\n", encoding="utf-8")
        add = subprocess.run(
            ["git", "add", "sample.rs"],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert add.returncode == 0, add.stderr

        fake_bin = self.base / "bin-rust-staged"
        log = self.base / "rust-staged-invocations.log"
        self.make_fake_tools(fake_bin, ("gitleaks", "rustfmt"), log)
        hook_env = env.copy()
        hook_env["PATH"] = f"{fake_bin}{os.pathsep}{env.get('PATH', '')}"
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
        assert "rustfmt --check sample.rs" in lines
        assert not any("cargo " in line or "nextest" in line for line in lines)

        self.make_fake_tools(fake_bin, ("rustfmt",), log, exit_code=5)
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
        assert "rustfmt --check sample.rs" in (
            log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        )
