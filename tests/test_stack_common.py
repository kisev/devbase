"""Cross-stack checks exercise the root Taskfile and a local, offline include."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from scripts import devbase

ROOT = Path(__file__).resolve().parents[1]
STACKS = ("python", "typescript", "rust", "go", "security")
SETTINGS = {
    "python": {"ruff.toml", "ty.toml"},
    "typescript": {".oxlintrc.json", ".oxfmtrc.json"},
    "rust": {"rustfmt.toml", "clippy.toml", "deny.toml"},
    "go": set(),
    "security": set(),
}


def write_project(project, *, profiles=(), components=(), exclude=(), overrides=None, tasks=None):
    excluded = [*exclude]
    if tasks is None:
        excluded.append("core.gates")
    root = {
        "version": "3",
        "vars": {
            "DEVBASE_PROFILES": profiles,
            "DEVBASE_COMPONENTS": components,
            "DEVBASE_EXCLUDE_COMPONENTS": excluded,
            "DEVBASE_LICENSE": {"map": {"copyright_holder": "Fixture", "copyright_year": "2026"}},
            "DEVBASE_OVERRIDES": {"map": overrides or {}},
        },
        "includes": {"devbase": {"taskfile": "{{.DEVBASE_TASKFILE}}", "flatten": True}},
        "tasks": tasks or {},
    }
    (project / "taskfile.yml").write_text(json.dumps(root))
    return root


def prepare(tmp_path, monkeypatch, **selection):
    for name in ("CI", "DEVBASE_ROOT_JSON", "DEVBASE_HOME"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DEVBASE_SOURCE", str(ROOT))
    monkeypatch.setenv("DEVBASE_TASKFILE", str(ROOT / "remote/taskfile.yml"))
    monkeypatch.setenv("PREK_HOME", str(tmp_path / "prek"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "none")
    monkeypatch.setenv("CARGO_NET_OFFLINE", "true")
    monkeypatch.setenv("UV_OFFLINE", "1")
    monkeypatch.setenv("GOPROXY", "off")
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    write_project(project, **selection)
    return project


def run(project, *args, fail=False):
    result = subprocess.run(args, cwd=project, text=True, capture_output=True, timeout=30)
    output = result.stdout + result.stderr
    assert (result.returncode != 0) == fail, output
    return output


def task(project, name, *, fail=False):
    return run(project, "task", "--offline", name, fail=fail)


def record_tools(tmp_path, monkeypatch, *names, body=""):
    tools = tmp_path / "bin"
    tools.mkdir()
    log = tmp_path / "calls"
    log.touch()
    monkeypatch.setenv("CALL_LOG", str(log))
    monkeypatch.setenv("PATH", str(tools) + os.pathsep + os.environ["PATH"])
    for name in names:
        executable = tools / name
        executable.write_text(
            '#!/bin/sh\necho "${0##*/} $*" >> "$CALL_LOG"\n' + body + '\nexit "${TOOL_EXIT:-0}"\n'
        )
        executable.chmod(0o755)
    return log


@pytest.mark.parametrize("profile", STACKS)
def test_tierless_project_delivers_only_selected_defaults(tmp_path, monkeypatch, profile):
    project = prepare(tmp_path, monkeypatch, profiles=[profile])
    config = devbase.load_config(project / "taskfile.yml")
    checks = devbase.load_profile_checks(ROOT, None, config)
    assert "core.gates" not in devbase.effective_components(config)
    assert {check.profile for check in checks} == {"core", profile}
    # A missing check or stale gate must never be disguised by running a tool here.
    log = record_tools(
        tmp_path,
        monkeypatch,
        "go",
        "gofmt",
        "staticcheck",
        "govulncheck",
        "uv",
        "ruff",
        "ty",
        "cargo",
        "tsc",
        "oxlint",
        "oxfmt",
        "vitest",
        "gitleaks",
        "trivy",
    )
    task(project, "dev:sync")
    expected = {
        ".git",
        "taskfile.yml",
        ".editorconfig",
        "LICENSE",
        ".pre-commit-config.yaml",
    } | SETTINGS[profile]
    assert {p.name for p in project.iterdir()} == expected
    original = {p.name: p.read_bytes() for p in project.iterdir() if p.is_file()}
    task(project, "dev:check")
    assert "No changes" in task(project, "dev:sync")
    assert {p.name: p.read_bytes() for p in project.iterdir() if p.is_file()} == original
    assert not log.read_text()
    assert "unselected" in task(project, f"dev:check-{profile}-unknown", fail=True)
    assert not log.read_text()
    for check in checks:
        if (
            check.profile != profile
            or check.key in {"go.govulncheck", "go.gofmt"}
            or profile == "security"
        ):
            continue
        log.write_text("")
        task(project, check.task_name)
        assert log.read_text().splitlines() == [check.command]


@pytest.mark.parametrize("profile", STACKS)
def test_each_check_is_required_only_while_selected(tmp_path, monkeypatch, profile):
    project = prepare(tmp_path, monkeypatch, profiles=[profile], tasks={})
    config = devbase.load_config(project / "taskfile.yml")
    checks = devbase.load_profile_checks(ROOT, None, config)
    tasks = {
        tier: {"cmds": [{"task": check.task_name} for check in checks if tier in check.tiers]}
        for tier in devbase.TIERS
    }
    root = write_project(project, profiles=[profile], tasks=tasks)
    tiers = devbase.native_tiers(root, config, checks)
    assert "dev:check-core-license-policy" not in tiers["fast"]
    assert all("dev:check-core-license-policy" in tiers[tier] for tier in ("pre-push", "full"))
    for check in checks:
        if check.profile != profile:
            continue
        assert [tier for tier in devbase.TIERS if check.task_name in tiers[tier]] == list(
            check.tiers
        )
        required = tasks["full"]["cmds"]
        index = required.index({"task": check.task_name})
        missing = required.pop(index)
        with pytest.raises(devbase.DevbaseError, match=check.key):
            devbase.native_tiers(root, config, checks)
        required.insert(index, missing)
        excluded = devbase.validate_config(
            {"devbase": {"profiles": [profile], "exclude_components": [check.component]}}
        )
        remaining = devbase.load_profile_checks(ROOT, None, excluded)
        assert remaining == [other for other in checks if other.component != check.component]
        only = devbase.validate_config({"devbase": {"components": [check.component]}})
        assert devbase.load_profile_checks(ROOT, None, only) == [
            other
            for other in checks
            if other.profile == "core" or other.component == check.component
        ]


@pytest.mark.parametrize(
    ("profile", "filenames", "commands"),
    [
        (
            "python",
            ["sample.py", "pyproject.toml"],
            [
                "ruff check --force-exclude sample.py",
                "ruff format --check --force-exclude sample.py",
                "uv lock --check --offline",
            ],
        ),
        ("go", ["sample.go"], ["gofmt -l -- sample.go"]),
        ("rust", ["sample.rs"], ["rustfmt --check sample.rs"]),
        ("typescript", ["sample.ts"], ["oxlint sample.ts"]),
    ],
)
def test_staged_jobs_use_only_selected_offline_tools(
    tmp_path, monkeypatch, profile, filenames, commands
):
    project = prepare(tmp_path, monkeypatch, profiles=[profile], exclude=["core.prek"])
    task(project, "dev:sync")
    for name in [*filenames, "unrelated.txt"]:
        (project / name).write_text("")
    run(project, "git", "add", *filenames, "unrelated.txt")
    log = record_tools(
        tmp_path,
        monkeypatch,
        "ruff",
        "uv",
        "ty",
        "gofmt",
        "go",
        "staticcheck",
        "govulncheck",
        "rustfmt",
        "cargo",
        "oxlint",
        "oxfmt",
        "tsc",
        "vitest",
    )
    run(project, "prek", "run")
    assert sorted(log.read_text().splitlines()) == sorted(commands)
    log.write_text("")
    monkeypatch.setenv("TOOL_EXIT", "7")
    run(project, "prek", "run", fail=True)
    assert commands[0] in log.read_text().splitlines()
