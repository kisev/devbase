"""Go checks: preserve native formatting failures without fetching a database."""

import shutil
import tomllib

import pytest

from scripts import devbase as DEVBASE
from tests.test_stack_common import ROOT as REPO
from tests.test_stack_common import prepare, task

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


def test_go_pins_match_canonical_metadata_and_mise_mirror(subtests) -> None:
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


def test_go_tools_and_scope():
    config = DEVBASE.validate_config({"devbase": {"profiles": ["go"]}})
    checks = DEVBASE.load_profile_checks(REPO, None, config)
    assert {
        c.key: (c.component, c.tool, c.command, c.tiers, c.task_name)
        for c in checks
        if c.profile == "go"
    } == GO_CHECKS
    assert tuple(c for c in DEVBASE.COMPONENTS if c.startswith("go.")) == GO_COMPONENTS
    hooks = REPO / "templates/hooks"
    assert [file.name for file in hooks.glob("go.*.yml")] == ["go.fmt.yml"]
    assert r"\.go$" in (hooks / "go.fmt.yml").read_text()
    text = " ".join((REPO / "stacks/go/README.md").read_text().lower().split())
    for term in (
        "ship with",
        "standard library",
        "flag",
        "vulnerability database",
        "network access",
        "offline",
        "mirror",
        "unreachable",
        "failure",
    ):
        assert term in text


@pytest.mark.parametrize(
    ("case", "body", "expected"),
    [
        ("formatted", "exit 0", ""),
        ("unformatted", "echo main.go", "exit status 1"),
        ("syntax", "echo 'main.go:1:1: syntax error' >&2; exit 2", "main.go:1:1: syntax error"),
        ("missing", None, "executable file not found"),
    ],
)
def test_gofmt_failures_in_direct_and_tier_tasks(tmp_path, monkeypatch, case, body, expected):
    tasks = {
        "fast": {"cmds": [{"task": "dev:check"}, {"task": "dev:check-go-gofmt"}]},
        "pre-push": {"cmds": [{"task": "fast"}]},
        "full": {"cmds": [{"task": "fast"}]},
    }
    project = prepare(
        tmp_path,
        monkeypatch,
        components=["go.fmt"],
        exclude=["core.license-policy", "core.prek"],
        tasks=tasks,
    )
    task(project, "dev:sync")
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("task", "python3", "git", "cat"):
        (tools / name).symlink_to(shutil.which(name) or pytest.fail(name))
    monkeypatch.setenv("PATH", str(tools))
    if body:
        binary = tools / "gofmt"
        binary.write_text('#!/bin/sh\necho "$*" >> calls\n' + body + "\n")
        binary.chmod(0o755)
    for route in ("dev:check-go-gofmt", "fast", "full"):
        output = task(project, route, fail=case != "formatted")
        assert expected in output
    if body:
        assert (project / "calls").read_text().splitlines() == ["-l ."] * 3
    else:
        assert not (project / "calls").exists()
