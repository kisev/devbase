"""Offline contract tests for the optional CI profile and its managed contract."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from scripts import devbase as DEVBASE

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"

CI_COMPONENTS = ("ci.actionlint", "ci.zizmor", "ci.github")
CI_DESTINATIONS = {
    ".github/workflows/devbase-fast.yml": (
        "stacks/ci/files/.github/workflows/devbase-fast.yml.tmpl"
    ),
    ".github/workflows/devbase-pre-push.yml": (
        "stacks/ci/files/.github/workflows/devbase-pre-push.yml.tmpl"
    ),
    ".github/workflows/devbase-full.yml": (
        "stacks/ci/files/.github/workflows/devbase-full.yml.tmpl"
    ),
    ".github/workflows/devbase-security.yml": (
        "stacks/ci/files/.github/workflows/devbase-security.yml.tmpl"
    ),
    ".github/workflows/devbase-docs-site.yml": (
        "stacks/ci/files/.github/workflows/devbase-docs-site.yml.tmpl"
    ),
    ".github/actions/devbase-setup/action.yml": (
        "stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl"
    ),
}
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
MANAGED_HEADER = (
    "# Managed by DevBase (profile: ci). Do not edit by hand; change the\n"
    "# template in DevBase and run `task dev:sync`.\n"
)
FORBIDDEN_HOOK_WORDS = re.compile(
    r"\b(llm|ocr|openai|anthropic|claude|gpt|genai|generative|tesseract|curl|wget|http|https|"
    r"network|ssh|scp)\b",
    re.IGNORECASE,
)


def offline_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    unreachable = "http://127.0.0.1:9"
    for key in (
        "http_proxy",
        "https_proxy",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "all_proxy",
        "ALL_PROXY",
    ):
        env[key] = unreachable
    env["NO_PROXY"] = ""
    env.pop("DEVBASE_HOME", None)
    env.pop("CI", None)
    env.pop("DEVBASE_SOURCE", None)
    env.pop("DEVBASE_TASKFILE", None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    if extra:
        env.update(extra)
    return env


def task_block(text: str, task_name: str) -> str:
    pattern = re.compile(rf"(?m)^  {re.escape(task_name)}:\s*$")
    match = pattern.search(text)
    if match is None:
        raise AssertionError(f"task {task_name} not found in taskfile")
    rest = text[match.end() :]
    next_task = re.search(r"(?m)^  \S[^\n]*:\s*$", rest)
    end = next_task.start() if next_task else len(rest)
    return match.group(0) + "\n" + rest[:end]


def combined(proc: subprocess.CompletedProcess[str]) -> str:
    return (proc.stdout or "") + (proc.stderr or "")


class TestCiContracts:
    @pytest.fixture(autouse=True)
    def prepare(self, tmp_path) -> None:
        self.base = tmp_path
        self.source = self.make_source()

    def make_source(self) -> Path:
        source = self.base / "fixture-source"
        source.mkdir()
        for directory in (
            "scripts",
            "remote",
            "core",
            "stacks",
            "templates/hooks",
            "packs/licenses",
        ):
            shutil.copytree(
                REPO / directory, source / directory, ignore=shutil.ignore_patterns("__pycache__")
            )
        self._git(source, "init")
        self._git(source, "add", "-A")
        self._git(source, "commit", "-m", "ci fixture source")
        return source

    def _git(self, repo: Path, *args: str) -> str:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=DevBase Test",
                "-c",
                "user.email=devbase-test@example.invalid",
                *args,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    def make_config(
        self,
        profiles: list[str] | None = None,
        components: list[str] | None = None,
        exclude_components: list[str] | None = None,
        excluded_tools: list[str] | None = None,
    ) -> dict:
        return {
            "devbase": {
                "profiles": list(profiles if profiles is not None else ["core"]),
                "components": list(components or []),
                "exclude_components": list(exclude_components or []),
                "source": str(self.source),
                "extensions": [],
            },
            "license": {
                "copyright_holder": "DevBase Test",
                "copyright_year": "2026",
                "policy": {"allow": [], "deny": [], "exceptions": []},
            },
            "overrides": {
                "exclude": [],
                "excluded_tools": list(excluded_tools or []),
                "paths": {},
            },
        }

    def make_project(self, name: str, **config_args) -> Path:
        project = self.base / name
        project.mkdir(parents=True, exist_ok=True)
        DEVBASE.dump_config(self.make_config(**config_args), project / ".devbase" / "config.toml")
        return project

    def run_cli(self, command: str, project: Path, *extra: str) -> subprocess.CompletedProcess[str]:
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
            env=offline_env(),
            capture_output=True,
            text=True,
            check=False,
        )

    def snapshot(self, project: Path) -> dict[str, bytes]:
        ignored = {".devbase/config.toml", ".devbase/manifest.json"}
        return {
            path.relative_to(project).as_posix(): path.read_bytes()
            for path in project.rglob("*")
            if path.is_file() and path.relative_to(project).as_posix() not in ignored
        }

    def write_gates(
        self,
        project: Path,
        required: list[str],
        fast: list[str],
        prepush: list[str],
        full: list[str],
        profile_checks: dict[str, str],
    ) -> None:
        lines: list[str] = []
        for name, values in (
            ("required", required),
            ("fast", fast),
            ("pre-push", prepush),
            ("full", full),
        ):
            lines.append(f"{name} = [")
            lines.extend(f"  {json.dumps(value)}," for value in values)
            lines.append("]")
            lines.append("")
        lines.append("[profile_checks]")
        for key in sorted(profile_checks):
            lines.append(f"{json.dumps(key)} = {json.dumps(profile_checks[key])}")
        (project / ".devbase" / "gates.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def mapping_for(self, config: dict) -> dict[str, str]:
        canonical = DEVBASE.canonical_profiles(config)
        checks = DEVBASE.load_profile_checks(self.source, canonical, config)
        return {check.key: check.task_name for check in checks}

    # -- profile and component selection --------------------------------

    def test_ci_profile_preset_equals_explicit_components(self) -> None:
        preset = self.make_project("ci-preset", profiles=["core", "ci"])
        explicit = self.make_project(
            "ci-explicit",
            profiles=["core"],
            components=list(reversed(CI_COMPONENTS)),
        )
        for project in (preset, explicit):
            proc = self.run_cli("sync", project)
            assert proc.returncode == 0, combined(proc)

        assert self.snapshot(preset) == self.snapshot(explicit)
        preset_manifest = json.loads(
            (preset / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        explicit_manifest = json.loads(
            (explicit / ".devbase/manifest.json").read_text(encoding="utf-8")
        )
        assert preset_manifest["components"] == explicit_manifest["components"]
        assert preset_manifest["files"] == explicit_manifest["files"]
        assert preset_manifest["base_fingerprint"] == explicit_manifest["base_fingerprint"]
        ci_components = [
            component for component in preset_manifest["components"] if component.startswith("ci.")
        ]
        assert ci_components == list(CI_COMPONENTS)
        assert self.mapping_for(self.make_config(profiles=["core", "ci"])) == self.mapping_for(
            self.make_config(profiles=["core"], components=list(CI_COMPONENTS))
        )

    def test_ci_components_are_selectable_and_excludable(self) -> None:
        exclude_github = self.make_project(
            "exclude-ci-github",
            profiles=["core", "ci"],
            exclude_components=["ci.github"],
        )
        sync = self.run_cli("sync", exclude_github)
        assert sync.returncode == 0, combined(sync)
        for destination in CI_DESTINATIONS:
            assert not (exclude_github / destination).exists(), destination
        manifest = json.loads((exclude_github / ".devbase/manifest.json").read_text())
        assert "ci.actionlint" in manifest["check_keys"]
        assert "ci.zizmor" in manifest["check_keys"]
        hooks = DEVBASE.render_hooks(self.source, manifest["components"])
        for hook_name in ("actionlint", "zizmor-workflows", "zizmor-actions"):
            assert f"name: {hook_name}" in hooks
        assert "ci.github" not in manifest["components"]
        assert "ci.actionlint" in manifest["components"]
        assert "ci.zizmor" in manifest["components"]
        assert not any(path.startswith(".github/") for path in manifest["files"])
        assert self.run_cli("check", exclude_github).returncode == 0

        exclude_checks = self.make_project(
            "exclude-ci-checks",
            profiles=["core", "ci"],
            exclude_components=["ci.actionlint", "ci.zizmor"],
        )
        sync = self.run_cli("sync", exclude_checks)
        assert sync.returncode == 0, combined(sync)
        for destination in CI_DESTINATIONS:
            assert (exclude_checks / destination).is_file(), destination
        manifest = json.loads((exclude_checks / ".devbase/manifest.json").read_text())
        assert "ci.actionlint" not in manifest["check_keys"]
        assert "ci.zizmor" not in manifest["check_keys"]
        hooks = DEVBASE.render_hooks(self.source, manifest["components"])
        for hook_name in ("actionlint", "zizmor-workflows", "zizmor-actions"):
            assert hook_name not in hooks
        assert [
            component for component in manifest["components"] if component.startswith("ci.")
        ] == ["ci.github"]
        assert self.run_cli("check", exclude_checks).returncode == 0

        only_actionlint = self.make_project(
            "ci-actionlint-only",
            profiles=["core"],
            components=["ci.actionlint"],
        )
        sync = self.run_cli("sync", only_actionlint)
        assert sync.returncode == 0, combined(sync)
        for destination in CI_DESTINATIONS:
            assert not (only_actionlint / destination).exists(), destination
        manifest = json.loads((only_actionlint / ".devbase/manifest.json").read_text())
        assert "ci.actionlint" in manifest["check_keys"]
        assert "ci.zizmor" not in manifest["check_keys"]
        hooks = DEVBASE.render_hooks(self.source, manifest["components"])
        assert "name: actionlint" in hooks
        assert "zizmor" not in hooks
        assert [
            component for component in manifest["components"] if component.startswith("ci.")
        ] == ["ci.actionlint"]

        only_github = self.make_project(
            "ci-github-only",
            profiles=["core"],
            components=["ci.github"],
        )
        sync = self.run_cli("sync", only_github)
        assert sync.returncode == 0, combined(sync)
        manifest = json.loads((only_github / ".devbase/manifest.json").read_text(encoding="utf-8"))
        assert [
            component for component in manifest["components"] if component.startswith("ci.")
        ] == ["ci.github"]
        assert {path for path in manifest["files"] if path.startswith(".github/")} == set(
            CI_DESTINATIONS
        )
        assert not any(key.startswith("ci.") for key in manifest["check_keys"])
        hooks = DEVBASE.render_hooks(self.source, manifest["components"])
        assert "actionlint" not in hooks
        assert "zizmor" not in hooks
        assert self.run_cli("check", only_github).returncode == 0

    def test_ci_profile_is_optional_and_unknown_profile_fails_before_writes(self) -> None:
        project = self.make_project("no-ci", profiles=["core"])
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, combined(sync)
        for destination in CI_DESTINATIONS:
            assert not (project / destination).exists(), destination
        manifest = json.loads((project / ".devbase/manifest.json").read_text())
        assert not any(key.startswith("ci.") for key in manifest["check_keys"])
        hooks = DEVBASE.render_hooks(self.source, manifest["components"])
        assert "actionlint" not in hooks
        assert "zizmor" not in hooks
        assert not any(component.startswith("ci.") for component in manifest["components"])

        unknown = self.make_project("unknown-ci", profiles=["core", "bogus"])
        rejected = self.run_cli("sync", unknown)
        assert rejected.returncode != 0
        assert "bogus" in combined(rejected)
        assert not (unknown / ".editorconfig").exists()
        assert not (unknown / ".devbase/devbase.py").exists()
        assert not (unknown / ".devbase/manifest.json").exists()

    # -- centralized catalog, checks, hooks and pins --------------------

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

        project = self.make_project("ci-tasks", profiles=["core", "ci"])
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, combined(sync)
        manifest = json.loads((project / ".devbase/manifest.json").read_text())
        config = self.make_config(profiles=["core", "ci"])
        checks = {
            check.key: check for check in DEVBASE.load_profile_checks(self.source, None, config)
        }
        for check_id, expected in CI_CHECKS.items():
            with subtests.test(check=check_id):
                key = f"ci.{check_id}"
                check = checks[key]
                assert check.tiers == tuple(expected["tiers"])
                assert check.task_name == f"dev:check-ci-{check_id}"
                assert key in manifest["check_keys"]
                assert check.command == expected["command"]
        assert "ci.ghalint" not in manifest["check_keys"]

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

        project = self.make_project("ci-hooks", profiles=["core", "ci"])
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, combined(sync)
        manifest = json.loads((project / ".devbase/manifest.json").read_text())
        hooks = DEVBASE.render_hooks(self.source, manifest["components"])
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

    def test_ci_gate_mapping_fast_full_and_rejections_name_ci_keys(self, subtests) -> None:
        project = self.make_project("ci-gates", profiles=["core", "ci"])
        assert self.run_cli("sync", project).returncode == 0
        config = self.make_config(profiles=["core", "ci"])
        mapping = self.mapping_for(config)
        expected = {
            "ci.actionlint": "dev:check-ci-actionlint",
            "ci.zizmor": "dev:check-ci-zizmor",
        }
        for key, task in expected.items():
            assert mapping[key] == task
        ci_tasks = sorted(expected.values())
        required = ["unit-test", *ci_tasks]
        fast = ["unit-test", *ci_tasks]
        prepush = ["unit-test", mapping["core.license-policy"]]
        full = ["unit-test", *mapping.values()]
        self.write_gates(project, required, fast, prepush, full, mapping)
        ok = self.run_cli("gates", project)
        assert ok.returncode == 0, combined(ok)
        assert ok.stdout.strip() == "ok"

        for key, task in expected.items():
            with subtests.test(missing_mapping=key):
                missing_mapping = {k: v for k, v in mapping.items() if k != key}
                self.write_gates(
                    project,
                    required,
                    fast,
                    prepush,
                    full,
                    missing_mapping,
                )
                missing = self.run_cli("gates", project)
                assert missing.returncode != 0
                assert key in combined(missing)
                assert "not mapped" in combined(missing)

            with subtests.test(missing_full=key):
                bad_full = [item for item in full if item != task]
                self.write_gates(project, required, fast, prepush, bad_full, mapping)
                not_full = self.run_cli("gates", project)
                assert not_full.returncode != 0
                assert key in combined(not_full)
                assert "missing from full tier" in combined(not_full)

        for check_id, expected_check in CI_CHECKS.items():
            assert expected_check["tiers"] == ["fast", "full"], check_id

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
                config = self.make_config(profiles=["core", "ci"], excluded_tools=[tool])
                with pytest.raises(DEVBASE.DevbaseError) as raised:
                    DEVBASE.validate_config(config)
                assert tool in str(raised.value)

        rejected = self.make_project(
            "required-actionlint",
            profiles=["core", "ci"],
            excluded_tools=["actionlint"],
        )
        proc = self.run_cli("sync", rejected)
        assert proc.returncode != 0
        assert "actionlint" in combined(proc)
        assert not (rejected / ".editorconfig").exists()
        assert not (rejected / ".devbase/manifest.json").exists()
        assert not (rejected / ".github/workflows/devbase-fast.yml").exists()

        assert DEVBASE.COMPONENT_TOOLS["core.license-policy"] == (("devbase-script",))
        core_checks = tomllib.loads((REPO / "stacks/core/checks.toml").read_text(encoding="utf-8"))[
            "checks"
        ]
        license_check = next(check for check in core_checks if check["id"] == "license-policy")
        assert license_check["tiers"] == ["pre-push", "full"]

    # -- offline sync/check fixture and template consistency ------------

    def test_publication_requires_explicit_boolean_and_survives_normalization(
        self, subtests
    ) -> None:
        assert DEVBASE.load_config(REPO / ".devbase/config.toml")["publish_ci"] is True
        project = self.make_project("publication", profiles=["core", "ci"])
        config_path = project / ".devbase/config.toml"
        for value in (True, False, "true", 1, "other/action@main"):
            with subtests.test(value=value):
                config = self.make_config(profiles=["core", "ci"])
                config["publish_ci"] = value
                DEVBASE.dump_config(config, config_path)
                normalized = DEVBASE.load_config(config_path)
                assert normalized["publish_ci"] == value
                sync = self.run_cli("sync", project)
                assert sync.returncode == 0, combined(sync)
                prefix = "$/" if value is True else "./"
                for path in (project / ".github/workflows").glob("devbase-*.yml"):
                    assert f"uses: {prefix}.github/actions/devbase-setup" in path.read_text()
                assert self.run_cli("check", project).returncode == 0

    def test_isolated_fixture_sync_check_is_offline_and_matches_task_1_1_sources(
        self, subtests
    ) -> None:
        project = self.make_project("ci-sync", profiles=["core", "ci"])
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, combined(sync)
        for destination, source in CI_DESTINATIONS.items():
            with subtests.test(destination=destination):
                path = project / destination
                assert path.is_file(), destination
                content = path.read_text(encoding="utf-8")
                expected = (
                    (REPO / source)
                    .read_text(encoding="utf-8")
                    .replace(
                        "@@CI_SETUP@@",
                        "./.github/actions/devbase-setup  # zizmor: ignore[self-repository] "
                        "actionlint 1.7.12 lacks $/ support",
                    )
                )
                assert content == expected
                assert content.startswith(MANAGED_HEADER)
        assert not (project / ".github/workflows/ci.yml").exists()

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        assert manifest["schema_version"] == 3
        assert manifest["base_source"] == (
            {
                "url": DEVBASE.BASE_SOURCE_URL,
                "commit": self._git(self.source, "rev-parse", "HEAD"),
            }
        )
        assert {path for path in manifest["files"] if path.startswith(".github/")} == set(
            CI_DESTINATIONS
        )
        for destination, source in CI_DESTINATIONS.items():
            entry = manifest["files"][destination]
            assert entry["source"] == source
            assert entry["profile"] == "ci"
            assert entry["tool"] == "github-actions"

        check = self.run_cli("check", project)
        assert check.returncode == 0, combined(check)
        assert check.stdout.strip() == "OK"
        second = self.run_cli("sync", project)
        assert second.returncode == 0, combined(second)
        assert "No changes" in second.stdout

        assert re.search(r"^[0-9a-f]{64}$", manifest["runtime_sha256"]) is not None
        assert not any(path.startswith(".devbase/") for path in manifest["files"])
        managed_outputs = [project / destination for destination in CI_DESTINATIONS]
        for path in managed_outputs:
            text = path.read_text(encoding="utf-8")
            for forbidden in (
                "secrets.",
                "github.token",
                "GITHUB_TOKEN",
                "ghp_",
                "AKIA",
                "BEGIN PRIVATE KEY",
            ):
                assert forbidden not in text, f"{path.name}: {forbidden}"

    def test_excluding_ci_github_after_sync_removes_managed_outputs_and_preserves_callers(
        self,
    ) -> None:
        project = self.make_project("exclude-ci-github-after-sync", profiles=["core", "ci"])
        sync = self.run_cli("sync", project)
        assert sync.returncode == 0, combined(sync)
        for destination in CI_DESTINATIONS:
            assert (project / destination).is_file(), destination

        caller = project / ".github/workflows/ci.yml"
        docs_caller = project / ".github/workflows/docs.yml"
        caller_text = (
            "name: CI\non:\n  pull_request:\n\npermissions:\n  contents: read\n\n"
            "jobs:\n  fast:\n    uses: kisev/devbase/.github/workflows/devbase-fast.yml@"
            + self._git(self.source, "rev-parse", "HEAD")
            + "\n"
        )
        docs_text = (
            "name: Docs\non:\n  push:\n\npermissions:\n  contents: read\n\n"
            "jobs:\n  docs:\n    uses: kisev/devbase/.github/workflows/devbase-docs-site.yml@"
            + self._git(self.source, "rev-parse", "HEAD")
            + "\n"
        )
        caller.write_text(caller_text, encoding="utf-8")
        docs_caller.write_text(docs_text, encoding="utf-8")

        updated = self.make_config(profiles=["core", "ci"], exclude_components=["ci.github"])
        DEVBASE.dump_config(updated, project / ".devbase" / "config.toml")
        resync = self.run_cli("sync", project)
        assert resync.returncode == 0, combined(resync)

        for destination in CI_DESTINATIONS:
            assert not (project / destination).exists(), destination
        assert caller.read_text(encoding="utf-8") == caller_text
        assert docs_caller.read_text(encoding="utf-8") == docs_text

        manifest = json.loads((project / ".devbase/manifest.json").read_text(encoding="utf-8"))
        assert "ci.github" not in manifest["components"]
        assert not any(path.startswith(".github/") for path in manifest["files"])
        assert "ci.actionlint" in manifest["check_keys"]
        assert "ci.zizmor" in manifest["check_keys"]
        assert self.run_cli("check", project).returncode == 0

    def test_dogfooded_and_bootstrap_gates_map_ci_tasks_in_fast_and_full(self, subtests) -> None:
        root_tasks = (REPO / "taskfile.yml").read_text()
        for tier in DEVBASE.TIERS:
            assert f"- task --offline dev:{tier}" in task_block(root_tasks, tier)
        expected_mapping = {
            "ci.actionlint": "dev:check-ci-actionlint",
            "ci.zizmor": "dev:check-ci-zizmor",
        }
        expected_tasks = set(expected_mapping.values())

        def assert_ci_gates(gates: dict, where: str) -> None:
            for tier in ("required", "fast", "full"):
                with subtests.test(where=where, tier=tier):
                    assert expected_tasks.issubset(set(gates[tier])), (
                        f"{where} {tier} missing CI tasks"
                    )
            with subtests.test(where=where, mapping=True):
                profile_checks = gates["profile_checks"]
                for key, task in expected_mapping.items():
                    assert profile_checks.get(key) == task, f"{where}: {key}"

        dogfood, checks = DEVBASE._load_gate_context(REPO, None)
        assert DEVBASE.validate_gates_data(dogfood, checks) == []
        assert_ci_gates(dogfood, ".devbase/gates.toml")

        bootstrap_templates = sorted(
            (REPO / "templates/bootstrap").glob("*/.devbase/gates.toml.tmpl")
        )
        assert REPO / "templates/bootstrap/_common/.devbase/gates.toml.tmpl" in bootstrap_templates
        checked: list[str] = []
        for path in bootstrap_templates:
            gates = tomllib.loads(path.read_text(encoding="utf-8"))
            if "ci.actionlint" not in gates.get("profile_checks", {}):
                continue
            checked.append(path.relative_to(REPO).as_posix())
            assert_ci_gates(gates, path.relative_to(REPO).as_posix())
        assert "templates/bootstrap/_common/.devbase/gates.toml.tmpl" in checked
        assert len(checked) >= 6
