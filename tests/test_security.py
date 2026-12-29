"""Selected security checks remain blocking and independent of the advisory report."""

import re
import tomllib

import pytest

from scripts import devbase as DEVBASE
from tests.test_stack_common import ROOT as REPO
from tests.test_stack_common import prepare, record_tools, task, write_project

GITLEAKS_ARGV = ["dir", ".", "--redact", "--no-banner", "--exit-code", "1"]
TRIVY_ARGV = [
    "fs",
    "--scanners",
    "vuln",
    "--offline-scan",
    "--skip-db-update",
    "--skip-check-update",
    "--skip-version-check",
    "--exit-code",
    "1",
    ".",
]


def test_security_checks_and_catalog():
    expected = {"secrets": ("gitleaks", GITLEAKS_ARGV), "vulnerabilities": ("trivy", TRIVY_ARGV)}
    checks = tomllib.loads((REPO / "stacks/security/checks.toml").read_text())["checks"]
    assert {c["id"] for c in checks} == set(expected)
    for check in checks:
        tool, argv = expected[check["id"]]
        assert check["component"] == "security." + check["id"]
        assert check["tool"] == tool
        assert check["command"] == " ".join([tool, *argv])
        assert check["tiers"] == ["full"]
        assert DEVBASE.COMPONENT_TOOLS[check["component"]] == (tool,)
    assert "security" in DEVBASE.OPTIONAL_PROFILES
    assert not any(
        c.startswith("core.") and c.split(".")[1] in expected for c in DEVBASE.COMPONENTS
    )
    assert not any(item.profile == "security" for item in DEVBASE.CATALOG)
    assert not list((REPO / "templates/hooks").glob("security.*.yml"))
    assert not (REPO / "stacks/security/profile.toml").exists()
    canonical = tomllib.loads((REPO / "core/tools.toml").read_text())
    mise = tomllib.loads((REPO / "mise.toml").read_text())["tools"]
    assert canonical["profile_tools"]["security"] == ["gitleaks", "trivy"]
    for tool, version in (("gitleaks", "8.30.1"), ("trivy", "0.77.0")):
        assert canonical["tools"][tool] == mise[tool] == version
    for other in ("grant", "syft", "grype", "osv-scanner"):
        assert other not in canonical["tools"] and other not in mise
    text = " ".join((REPO / "stacks/security/README.md").read_text().split())
    for term in (
        "--redact",
        "TRIVY_CACHE_DIR",
        "--download-db-only",
        "core.license-policy",
        "--scanners license",
    ):
        assert term in text


def test_security_is_opt_in_and_does_not_change_hooks_or_licenses(tmp_path, monkeypatch):
    project = prepare(tmp_path, monkeypatch)
    task(project, "dev:sync")
    config = DEVBASE.load_config(project / "taskfile.yml")
    core = DEVBASE.load_profile_checks(REPO, None, config)
    assert all(c.profile == "core" for c in core)
    hooks = (project / ".pre-commit-config.yaml").read_bytes()
    assert hooks.count(b"gitleaks") == 1
    assert "unselected" in task(project, "dev:check-security-secrets", fail=True)
    write_project(project, profiles=["security"], exclude=["security.vulnerabilities"])
    assert "No changes" in task(project, "dev:sync")
    assert (project / ".pre-commit-config.yaml").read_bytes() == hooks
    selected = DEVBASE.load_profile_checks(
        REPO, None, DEVBASE.load_config(project / "taskfile.yml")
    )
    assert selected[:-1] == core and selected[-1].key == "security.secrets"
    assert "unselected" in task(project, "dev:check-security-vulnerabilities", fail=True)


def test_redacted_findings_block_direct_check(tmp_path, monkeypatch):
    project = prepare(tmp_path, monkeypatch, profiles=["security"])
    task(project, "dev:sync")
    log = record_tools(
        tmp_path,
        monkeypatch,
        "gitleaks",
        body="""
case " $* " in
    *" --redact "*) echo "[REDACTED]" ;;
    *) echo "synthetic unredacted marker" ;;
esac
""",
    )
    name = "dev:check-security-secrets"
    task(project, name)
    monkeypatch.setenv("TOOL_EXIT", "1")
    findings = task(project, name, fail=True)
    assert "[REDACTED]" in findings and "synthetic unredacted marker" not in findings
    assert log.read_text().splitlines() == ["gitleaks " + " ".join(GITLEAKS_ARGV)] * 2


@pytest.mark.parametrize("cache", ["absent", "empty", "populated", "finding"])
def test_direct_vulnerability_scan_requires_offline_database(tmp_path, monkeypatch, cache):
    project = prepare(tmp_path, monkeypatch, profiles=["security"])
    task(project, "dev:sync")
    log = record_tools(
        tmp_path,
        monkeypatch,
        "trivy",
        body="""
if ! test -s "$TRIVY_CACHE_DIR/db"; then
    echo "Missing vulnerability database cache" >&2
    exit 1
fi
echo "Scanning cached database"
""",
    )
    directory = tmp_path / "trivy-cache"
    monkeypatch.setenv("TRIVY_CACHE_DIR", str(directory))
    if cache != "absent":
        directory.mkdir()
    if cache in ("populated", "finding"):
        (directory / "db").write_text("sample")
    if cache == "finding":
        monkeypatch.setenv("TOOL_EXIT", "1")
    output = task(project, "dev:check-security-vulnerabilities", fail=cache != "populated")
    if cache in ("empty", "absent"):
        assert "database cache" in output
    else:
        assert "Scanning cached database" in output
    assert log.read_text().splitlines() == ["trivy " + " ".join(TRIVY_ARGV)]


def test_advisory_failure_cannot_mask_blocking_scanner(tmp_path, monkeypatch):
    report = {"task": "dev:check-core-license-policy"}
    tasks = {
        "fast": {"cmds": [{"task": "dev:check"}]},
        "pre-push": {"cmds": [{"task": "fast"}, report]},
        "full": {"cmds": [{"task": "pre-push"}, {"task": "dev:check-security-secrets"}]},
    }
    project = prepare(
        tmp_path, monkeypatch, components=["security.secrets"], exclude=["core.prek"], tasks=tasks
    )
    task(project, "dev:sync")
    log = record_tools(tmp_path, monkeypatch, "trivy", "gitleaks")
    # The audit deliberately strips caller environment variables from its scanner.
    (tmp_path / "bin/trivy").write_text("#!/bin/sh\nexit 9\n")
    monkeypatch.setenv("TOOL_EXIT", "1")
    output = task(project, "full", fail=True)
    assert "dev:check-security-secrets" in output
    calls = log.read_text().splitlines()
    assert "Trivy exited 9" in output
    assert calls[-1] == "gitleaks " + " ".join(GITLEAKS_ARGV)


def test_security_files_contain_no_secret_material(subtests) -> None:
    patterns = (
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
        re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    )
    paths = [
        REPO / "stacks" / "security" / "README.md",
        REPO / "stacks" / "security" / "checks.toml",
        REPO / "tests" / "test_security.py",
    ]
    for path in paths:
        text = path.read_text(encoding="utf-8")
        with subtests.test(path=path.relative_to(REPO).as_posix()):
            for pattern in patterns:
                assert pattern.search(text) is None, f"secret-like material in {path}"
