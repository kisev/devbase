"""Offline contract tests for the optional CI profile and its managed contract."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from scripts import devbase as DEVBASE
from tests.test_ci_workflows import DESTINATIONS as CI_DESTINATIONS
from tests.test_ci_workflows import MANAGED_HEADER, read_template
from tests.test_remote_includes import GitConsumerFixture

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"

CI_COMPONENTS = ("ci.actionlint", "ci.zizmor", "ci.github")
CI_CHECKS = {
    "actionlint": {
        "component": "ci.actionlint",
        "tool": "actionlint",
        "command": "actionlint -no-color -shellcheck= -pyflakes=",
        "tiers": ["fast", "full"],
    },
    "zizmor": {
        "component": "ci.zizmor",
        "tool": "zizmor",
        "command": "zizmor --offline --format plain --no-progress --color never .github/workflows",
        "tiers": ["fast", "full"],
    },
}
FORBIDDEN_HOOK_WORDS = re.compile(
    r"\b(llm|ocr|openai|anthropic|claude|gpt|genai|generative|tesseract|curl|wget|http|https|"
    r"network|ssh|scp)\b",
    re.IGNORECASE,
)


TIERS = """tasks:
  fast:
    cmds:
      - task: dev:check
      - task: dev:check-core-prek-validate
      - task: dev:check-ci-actionlint
      - task: dev:check-ci-zizmor
  pre-push:
    cmds:
      - task: fast
      - task: dev:check-core-license-policy
  full:
    cmds:
      - task: pre-push
"""


class TestCiContracts:
    @staticmethod
    def make_config(**selection):
        return DEVBASE.validate_config({"devbase": selection})

    @pytest.mark.parametrize(
        "exclude", [(), ("ci.github",), ("ci.actionlint",), ("ci.zizmor",), CI_COMPONENTS]
    )
    def test_preset_matches_explicit_components(self, tmp_path, exclude):
        preset = self.make_config(profiles=["ci"], exclude_components=list(exclude))
        explicit = self.make_config(components=[c for c in CI_COMPONENTS if c not in exclude])
        components = DEVBASE.effective_components(preset)
        assert components == DEVBASE.effective_components(explicit)
        assert set(components).intersection(CI_COMPONENTS) == set(CI_COMPONENTS).difference(exclude)
        hooks = DEVBASE.render_hooks(REPO, components)
        checks = DEVBASE.load_profile_checks(REPO, None, preset)
        assert checks == DEVBASE.load_profile_checks(REPO, None, explicit)
        for key in ("ci.actionlint", "ci.zizmor"):
            assert (key in {check.key for check in checks}) == (key not in exclude)
            assert (key.removeprefix("ci.") in hooks) == (key not in exclude)
        for config in (preset, explicit):
            config["license"] = {"copyright_holder": "Example", "copyright_year": "2026"}
            desired = DEVBASE.build_desired(tmp_path, REPO, config, None)
            files = {path for path in desired if path.startswith(".github/")}
            assert files == (set() if "ci.github" in exclude else set(CI_DESTINATIONS))

    def test_ci_catalog_is_centralized_and_artifact_destinations_are_exact(self, subtests) -> None:
        assert "ci" in DEVBASE.PROFILES
        assert "ci" in DEVBASE.OPTIONAL_PROFILES
        for component in CI_COMPONENTS:
            assert component in DEVBASE.COMPONENTS
            assert component in DEVBASE.COMPONENT_TOOLS
            assert DEVBASE.COMPONENT_PROFILE[component] == "ci"
        assert DEVBASE.COMPONENT_TOOLS["ci.actionlint"] == (("actionlint",))
        assert DEVBASE.COMPONENT_TOOLS["ci.zizmor"] == (("zizmor",))
        assert DEVBASE.COMPONENT_TOOLS["ci.github"] == (("github-actions",))

        artifacts = [artifact for artifact in DEVBASE.CATALOG if artifact.component == "ci.github"]
        assert (
            {
                (
                    artifact.profile,
                    artifact.source,
                    artifact.destination,
                    artifact.tool,
                    artifact.raw,
                )
                for artifact in artifacts
            }
        ) == (
            {
                ("ci", source, destination, "github-actions", False)
                for destination, source in CI_DESTINATIONS.items()
            }
        )
        assert len(artifacts) == len(CI_DESTINATIONS)
        assert ".github/workflows/ci.yml" not in CI_DESTINATIONS
        assert not any(artifact.destination.endswith("/ci.yml") for artifact in DEVBASE.CATALOG)
        for destination, source in CI_DESTINATIONS.items():
            with subtests.test(destination=destination):
                assert (REPO / source).is_file(), source
                assert (REPO / source).read_text(encoding="utf-8").startswith(MANAGED_HEADER), (
                    source
                )
        assert not list((REPO / "stacks" / "ci" / "files").rglob("ci.yml*"))
        assert not (REPO / "stacks" / "ci" / "profile.toml").exists()
        assert not (REPO / "stacks" / "ci" / "components").exists()
        assert "load_catalog" not in dir(DEVBASE)

        for forbidden in ("core.secrets", "core.vulnerabilities"):
            assert forbidden not in DEVBASE.COMPONENTS
        assert "ghalint" not in DEVBASE.COMPONENTS
        for relative in ("scripts/devbase.py", "core/tools.toml", "mise.toml"):
            lowered = (REPO / relative).read_text(encoding="utf-8").lower()
            assert "ghalint" not in lowered, relative
            assert "core.secrets" not in lowered, relative
            assert "core.vulnerabilities" not in lowered, relative

    def test_ci_checks_render_exact_tasks_commands_and_tiers(self, subtests) -> None:
        data = tomllib.loads((REPO / "stacks/ci/checks.toml").read_text(encoding="utf-8"))
        assert set(data) == {"checks"}
        actual = {check["id"]: check for check in data["checks"]}
        assert set(actual) == set(CI_CHECKS)
        for check_id, expected in CI_CHECKS.items():
            with subtests.test(check=check_id):
                check = actual[check_id]
                assert set(check) == {"id", "component", "tool", "description", "command", "tiers"}
                for key in ("component", "tool", "command", "tiers"):
                    expected_value = expected[key]
                    assert check[key] == expected_value
                assert check["description"].strip()

        config = self.make_config(profiles=["core", "ci"])
        checks = {check.key: check for check in DEVBASE.load_profile_checks(REPO, None, config)}
        for check_id, expected in CI_CHECKS.items():
            with subtests.test(check=check_id):
                key = f"ci.{check_id}"
                check = checks[key]
                assert check.tiers == tuple(expected["tiers"])
                assert check.task_name == f"dev:check-ci-{check_id}"
                assert check.command == expected["command"]
        assert "ci.ghalint" not in checks

    def test_ci_hook_snippets_are_file_scoped_deterministic_and_offline(self, subtests) -> None:
        actionlint_text = (REPO / "templates/hooks/ci.actionlint.yml").read_text(encoding="utf-8")
        zizmor_text = (REPO / "templates/hooks/ci.zizmor.yml").read_text(encoding="utf-8")
        for name, text in (
            ("ci.actionlint.yml", actionlint_text),
            ("ci.zizmor.yml", zizmor_text),
        ):
            with subtests.test(hook=name):
                assert FORBIDDEN_HOOK_WORDS.search(text) is None
                assert "@@" not in text
                assert re.search(r"(?m)^\s*(extends|remotes?|includes?):", text) is None
        assert "- id: actionlint" in actionlint_text
        assert r"^\.github/workflows/[^/]+\.ya?ml$" in actionlint_text
        assert "entry: actionlint -no-color -shellcheck= -pyflakes=" in actionlint_text
        assert "- id: zizmor-workflows" in zizmor_text
        assert "- id: zizmor-actions" in zizmor_text
        assert r"^\.github/workflows/[^/]+\.ya?ml$" in zizmor_text
        assert r"^\.github/actions/[^/]+/action\.yml$" in zizmor_text
        assert (
            zizmor_text.count("entry: zizmor --offline --format plain --no-progress --color never")
            == 2
        )

        selected = DEVBASE.effective_components(self.make_config(profiles=["core", "ci"]))
        hooks = DEVBASE.render_hooks(REPO, selected)
        positions = [
            hooks.index(f"name: {job}")
            for job in ("actionlint", "zizmor-workflows", "zizmor-actions")
        ]
        assert positions == sorted(positions)
        for name in ("actionlint", "zizmor-workflows", "zizmor-actions"):
            with subtests.test(job=name):
                block = hooks.split(f"- id: {name}\n")[1].split("- id: ")[0]
                assert "files:" in block
                assert "types: [file]" in block
        assert "name: ruff" not in hooks

    def test_ci_pins_backends_profile_tools_and_required_tools(self, subtests) -> None:
        canonical = tomllib.loads((REPO / "core/tools.toml").read_text(encoding="utf-8"))
        mise = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        canonical_tools = canonical["tools"]
        mise_tools = mise["tools"]
        profile_tools = canonical["profile_tools"]
        expected_pins = {
            "aqua:rhysd/actionlint": "1.7.12",
            "aqua:zizmorcore/zizmor": "1.33.1",
        }
        for tool, version in expected_pins.items():
            with subtests.test(tool=tool):
                assert canonical_tools[tool] == version
                assert mise_tools[tool] == version
                assert tool.startswith("aqua:")
        assert profile_tools["ci"] == ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"]
        assert profile_tools["core"] == [
            "task",
            "aqua:j178/prek",
            "python",
            "gitleaks",
            "trivy",
            "aqua:jqlang/jq",
        ]
        for plain_key in ("actionlint", "zizmor"):
            assert plain_key not in canonical_tools
            assert plain_key not in mise_tools
        profile_tool_names = {tool for tools in profile_tools.values() for tool in tools}
        for forbidden in ("ghalint", "bun", "npm:vitepress"):
            with subtests.test(forbidden=forbidden):
                assert forbidden not in canonical_tools
                assert forbidden not in mise_tools
                assert forbidden not in profile_tool_names
        for tool in canonical_tools:
            lowered = tool.lower()
            assert "ghalint" not in lowered
            assert "vitepress" not in lowered
            assert "bun" not in lowered

        for tool in ("actionlint", "zizmor", "github-actions"):
            with subtests.test(required_tool=tool):
                assert tool in DEVBASE.REQUIRED_TOOLS
                assert tool not in DEVBASE.OPTIONAL_TOOLS
                config = self.make_config(profiles=["core", "ci"])
                config["overrides"]["excluded_tools"] = [tool]
                with pytest.raises(DEVBASE.DevbaseError) as raised:
                    DEVBASE.validate_config(config)
                assert tool in str(raised.value)

        assert DEVBASE.COMPONENT_TOOLS["core.license-policy"] == (("devbase-script",))
        core_checks = tomllib.loads((REPO / "stacks/core/checks.toml").read_text(encoding="utf-8"))[
            "checks"
        ]
        license_check = next(check for check in core_checks if check["id"] == "license-policy")
        assert license_check["tiers"] == ["pre-push", "full"]

    def test_dogfood_preserves_published_copies_and_selected_checks(self):
        path = REPO / "taskfile.yml"
        config = DEVBASE.load_config(path)
        assert config["publish_ci"] is True
        checks = DEVBASE.load_profile_checks(REPO, None, config)
        tiers = DEVBASE.native_tiers(DEVBASE.taskfile_data(path), config, checks)
        for tier in ("fast", "full"):
            for name in CI_CHECKS:
                assert f"dev:check-ci-{name}" in tiers[tier]
        for name in CI_DESTINATIONS:
            assert (REPO / name).read_text() == read_template(name, publish=True)


class TestProjectCI(GitConsumerFixture):
    def test_sync_preserves_caller_and_deselection_does_not_prune_customizations(self):
        caller = self.project / ".github/workflows/ci.yml"
        caller.parent.mkdir(parents=True)
        caller.write_text("# Project caller\n")
        self.write_root(profiles=["ci"], exclude=[], extra=TIERS)
        self.run_tool("task", "--offline", "dev:sync", env=self.pair)
        assert caller.read_text() == "# Project caller\n"
        for path in CI_DESTINATIONS:
            assert (self.project / path).read_text() == read_template(path)
        self.run_tool("task", "--offline", "dev:check", env=self.pair)
        self.run_tool("task", "--offline", "dev:gates", env=self.pair)
        assert not (self.project / ".devbase").exists()
        workflow = self.project / ".github/workflows/devbase-fast.yml"
        workflow.write_text("# Project timeout\n" + workflow.read_text())
        self.write_root(profiles=["ci"], exclude=["ci.github"], extra=TIERS)
        before = self.snapshot()
        assert self.run_tool("task", "--offline", "dev:sync", env=self.pair) == "No changes"
        self.run_tool("task", "--offline", "dev:check", env=self.pair)
        assert self.snapshot() == before

    @pytest.mark.parametrize("name", CI_CHECKS)
    def test_ci_requires_selected_checks_in_full(self, name):
        self.write_root(
            profiles=["ci"],
            exclude=[],
            extra=TIERS.replace(f"      - task: dev:check-ci-{name}\n", ""),
        )
        before = self.snapshot()
        self.run_tool(
            "task", "--offline", "dev:gates", env=self.pair, fail=True, error=f"ci.{name}"
        )
        assert self.snapshot() == before

    def test_selected_workflows_require_real_tier_tasks_even_when_core_gates_excluded(self):
        self.write_root(profiles=["ci"], extra=TIERS.split("  full:")[0])
        before = self.snapshot()
        self.run_tool("task", "--offline", "dev:gates", env=self.pair, fail=True, error="full")
        assert self.snapshot() == before
        self.write_root(profiles=["ci"], extra=TIERS)
        self.run_tool("task", "--offline", "dev:gates", env=self.pair)

    def test_invalid_selection_fails_before_writes(self):
        for options, error in (
            ({"profiles": ["unknown"]}, "unknown profile"),
            ({"profiles": ["ci"], "overrides": {"excluded_tools": ["actionlint"]}}, "actionlint"),
        ):
            self.write_root(**options)
            before = self.snapshot()
            self.run_tool("task", "--offline", "dev:sync", env=self.pair, fail=True, error=error)
            assert self.snapshot() == before
