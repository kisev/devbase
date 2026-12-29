"""Rust checks and the bans/sources boundary."""

import re
import tomllib

from scripts import devbase as DEVBASE
from tests.test_stack_common import ROOT as REPO
from tests.test_stack_common import prepare, task

RUST_DIR = REPO / "stacks" / "rust"
DENY_TEMPLATE = RUST_DIR / "files" / "deny.toml.tmpl"
CHECKS_FILE = RUST_DIR / "checks.toml"
README = RUST_DIR / "README.md"
CANONICAL_TOOLS = REPO / "core" / "tools.toml"
MISE_TOOLS = REPO / "mise.toml"
CRATES_IO_INDEX = "https://github.com/rust-lang/crates.io-index"


def test_checks_extension_preserves_rustfmt_and_clippy() -> None:
    checks = tomllib.loads(CHECKS_FILE.read_text(encoding="utf-8"))["checks"]
    by_id = {check["id"]: check for check in checks}

    assert set(by_id) == {"rustfmt", "clippy", "nextest", "deny"}
    assert by_id["rustfmt"]["component"] == "rust.rustfmt"
    assert by_id["rustfmt"]["tool"] == "rustfmt"
    assert by_id["rustfmt"]["command"] == "cargo fmt --all -- --check"
    assert by_id["rustfmt"]["tiers"] == ["fast", "full"]
    assert by_id["clippy"]["component"] == "rust.clippy"
    assert by_id["clippy"]["tool"] == "clippy"
    assert by_id["clippy"]["command"] == "cargo clippy --all-targets --all-features -- -D warnings"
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


def test_deny_template_is_valid_minimal_bans_and_sources_config() -> None:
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


def test_pin_backend_metadata_is_consistent(subtests) -> None:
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
    deny_artifacts = [artifact for artifact in DEVBASE.CATALOG if artifact.component == "rust.deny"]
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


def test_deny_can_be_excluded_without_losing_license_report(tmp_path, monkeypatch):
    project = prepare(tmp_path, monkeypatch, profiles=["rust"], exclude=["rust.deny"])
    task(project, "dev:sync")
    assert not (project / "deny.toml").exists()
    assert "unselected" in task(project, "dev:check-rust-deny", fail=True)
    config = DEVBASE.load_config(project / "taskfile.yml")
    checks = DEVBASE.load_profile_checks(REPO, None, config)
    report = next(check for check in checks if check.key == "core.license-policy")
    assert report.tiers == ("pre-push", "full")
    assert "license_policy.py" in report.command
    assert {check.key for check in checks if check.profile == "rust"} == {
        "rust.clippy",
        "rust.nextest",
        "rust.rustfmt",
    }
    assert "cargo deny" not in (project / ".pre-commit-config.yaml").read_text()


def test_rust_guidance():
    text = README.read_text()
    for term in (
        "cargo nextest run",
        "cargo deny --offline check bans sources",
        "clap",
        "core.license-policy",
        "[bans]",
        "[sources]",
    ):
        assert term in text
