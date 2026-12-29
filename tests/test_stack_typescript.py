"""TypeScript tools, native templates and collisions with legacy Node."""

import json
import re
import tomllib

import pytest

from scripts import devbase
from tests.test_stack_common import ROOT as REPO
from tests.test_stack_common import prepare, run, task, write_project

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
    r"^@@(?:CONFIG:[^@\n]+|"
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


def test_pin_consistency_from_canonical_metadata(subtests) -> None:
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
    assert profile_tools["typescript"] == [
        "node",
        "npm:oxlint",
        "npm:oxfmt",
        "npm:typescript",
        "npm:vitest",
    ]
    for tool, version in expected.items():
        with subtests.test(tool=tool):
            assert canonical_tools[tool] == version
            assert mise_tools[tool] == version
            assert tool in profile_tools["typescript"]
    for source_name, tools in (("core/tools.toml", canonical_tools), ("mise.toml", mise_tools)):
        with subtests.test(source=source_name):
            assert "bun" not in tools
            assert not any(str(tool).startswith("bun") for tool in tools)
    for profile, tools in profile_tools.items():
        with subtests.test(profile=profile):
            assert "bun" not in tools
            assert not any(str(tool).startswith("bun") for tool in tools)


def test_typescript_profile_contract():
    assert checks_for_profile("typescript") == EXPECTED_CHECKS
    assert (
        tuple(c for c in devbase.COMPONENTS if c.startswith("typescript.")) == EXPECTED_COMPONENTS
    )
    hooks = REPO / "templates/hooks"
    assert [file.name for file in hooks.glob("typescript.*.yml")] == ["typescript.oxlint.yml"]
    assert r"\.[cm]?[jt]sx?$" in (hooks / "typescript.oxlint.yml").read_text()
    for template in (REPO / "stacks/typescript/files").glob("*.tmpl"):
        assert all(
            SUPPORTED_PLACEHOLDER_RE.fullmatch(word)
            for word in ANY_PLACEHOLDER_RE.findall(template.read_text())
        )


def test_native_oxc_settings_and_vitest_exclusion(tmp_path, monkeypatch):
    project = prepare(
        tmp_path,
        monkeypatch,
        profiles=["typescript"],
        exclude=["typescript.vitest"],
        overrides={"exclude": ["global/"], "paths": {"oxlint": ["dist/", "vendor/"]}},
    )
    task(project, "dev:sync")
    lint = json.loads((project / ".oxlintrc.json").read_text())
    assert lint["plugins"] == ["typescript", "unicorn", "oxc"]
    assert lint["categories"]["correctness"] == "error"
    assert lint["ignorePatterns"] == ["global/", "dist/", "vendor/"]
    fmt = json.loads((project / ".oxfmtrc.json").read_text())
    assert fmt["printWidth"] == 100 and fmt["tabWidth"] == 2
    assert fmt["endOfLine"] == "lf" and not fmt["singleQuote"]
    assert "unselected" in task(project, "dev:check-typescript-vitest", fail=True)
    assert "unselected" in task(project, "dev:check-node-oxlint", fail=True)


@pytest.mark.parametrize(
    ("name", "file"), [("oxlint", ".oxlintrc.json"), ("oxfmt", ".oxfmtrc.json")]
)
def test_conflicting_components_require_explicit_selection(tmp_path, monkeypatch, name, file):
    project = prepare(tmp_path, monkeypatch, components=["node." + name, "typescript." + name])
    output = task(project, "dev:sync", fail=True)
    for term in (file, "node." + name, "typescript." + name, "collision"):
        assert term in output
    assert not (project / file).exists() and not (project / "LICENSE").exists()
    write_project(
        project, profiles=["node", "typescript"], exclude=["typescript.oxlint", "node.oxfmt"]
    )
    task(project, "dev:sync")
    assert (project / ".oxlintrc.json").is_file() and (project / ".oxfmtrc.json").is_file()
    assert (project / ".pre-commit-config.yaml").read_text().count("name: oxlint") == 1
    assert "unselected" in task(project, "dev:check-typescript-oxlint", fail=True)


def test_typescript_runtime_guidance():
    text = (REPO / "stacks/typescript/README.md").read_text()
    for term in (
        "Node LTS",
        "26.15.1",
        "package-lock.json",
        "npm",
        "Bun",
        "NOASSERTION",
        "LGPL",
        "bun.lock",
        "collision",
        "Oxc",
    ):
        assert term in text


@pytest.mark.parametrize(
    ("filename", "check"), [(".oxlintrc.json", "oxlint"), (".oxfmtrc.json", "oxfmt")]
)
def test_native_oxc_config_can_use_comments(tmp_path, monkeypatch, filename, check):
    project = prepare(tmp_path, monkeypatch, profiles=["node"])
    task(project, "dev:sync")
    path = project / filename
    path.write_text(path.read_text().replace("{", "{\n  // Project settings", 1))
    (project / "sample.js").write_text("console.log(42);\n")
    run(project, "oxfmt", ".")
    before = path.read_bytes()
    assert b"Project settings" in before
    task(project, "dev:setup")
    task(project, "dev:check")
    task(project, "dev:check-node-" + check)
    assert path.read_bytes() == before
    path.write_text("{")
    task(project, "dev:check-node-" + check, fail=True)
