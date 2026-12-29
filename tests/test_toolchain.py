"""Toolchain pin consistency and selected-binary startup tests."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"

# Tool key in mise/tools.toml -> executable name to invoke.
TOOL_BINARIES = {
    "task": "task",
    "aqua:j178/prek": "prek",
    "python": "python",
    "node": "node",
    "gitleaks": "gitleaks",
    "trivy": "trivy",
    "aqua:jqlang/jq": "jq",
    "aqua:owenlamont/ryl": "ryl",
    "tombi": "tombi",
    "npm:markdownlint-cli2": "markdownlint-cli2",
    "pipx:mdformat": "mdformat",
    "shellcheck": "shellcheck",
    "shfmt": "shfmt",
    "ruff": "ruff",
    "ty": "ty",
    "uv": "uv",
    "pipx:pytest": "pytest",
    "rust": "rustc",
    "cargo-nextest": "cargo-nextest",
    "cargo-deny": "cargo-deny",
    "npm:oxlint": "oxlint",
    "npm:oxfmt": "oxfmt",
    "npm:typescript": "tsc",
    "npm:vitest": "vitest",
    "npm:@tauri-apps/cli": "tauri",
    "go": "go",
    "staticcheck": "staticcheck",
    "go:golang.org/x/vuln/cmd/govulncheck": "govulncheck",
    "aqua:rhysd/actionlint": "actionlint",
    "aqua:zizmorcore/zizmor": "zizmor",
}

BACKEND_PREFIXES = ("npm:", "pypi:", "pipx:", "aqua:", "go:")

# Logical check tool name -> (canonical pin key, executable binary).
LOGICAL_CHECK_TOOL_PINS = {
    "prek": ("aqua:j178/prek", "prek"),
    "uv": ("uv", "uv"),
    "pytest": ("pipx:pytest", "pytest"),
    "oxlint": ("npm:oxlint", "oxlint"),
    "oxfmt": ("npm:oxfmt", "oxfmt"),
    "tsc": ("npm:typescript", "tsc"),
    "vitest": ("npm:vitest", "vitest"),
    "cargo-nextest": ("cargo-nextest", "cargo-nextest"),
    "cargo-deny": ("cargo-deny", "cargo-deny"),
    "go": ("go", "go"),
    "staticcheck": ("staticcheck", "staticcheck"),
    "govulncheck": ("go:golang.org/x/vuln/cmd/govulncheck", "govulncheck"),
    "actionlint": ("aqua:rhysd/actionlint", "actionlint"),
    "zizmor": ("aqua:zizmorcore/zizmor", "zizmor"),
}


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_toolchain_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()

EXPECTED_PINS = {
    "aqua:j178/prek": "0.6.2",
    "aqua:jqlang/jq": "1.8.2",
    "npm:markdownlint-cli2": "0.25.0",
    "pipx:mdformat": "1.0.0",
    "ty": "1.5.0",
    "aqua:owenlamont/ryl": "0.30.1",
    "uv": "0.14.0",
    "pipx:pytest": "9.2.0",
    "cargo-nextest": "0.9.154",
    "cargo-deny": "0.22.3",
    "npm:oxlint": "1.99.0",
    "npm:oxfmt": "0.84.0",
    "npm:typescript": "7.1.2",
    "npm:vitest": "5.1.2",
    "npm:@tauri-apps/cli": "2.13.1",
    "go": "1.27.5",
    "staticcheck": "2026.2.2",
    "go:golang.org/x/vuln/cmd/govulncheck": "1.11.0",
    "aqua:rhysd/actionlint": "1.7.12",
    "aqua:zizmorcore/zizmor": "1.33.1",
}


class ToolchainTests(unittest.TestCase):
    def test_selected_pins_match_canonical_table_with_explicit_backends(self) -> None:
        mise_data = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        canonical_data = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        config_data = tomllib.loads((REPO / ".devbase" / "config.toml").read_text(encoding="utf-8"))

        mise_tools = mise_data["tools"]
        canonical_tools = canonical_data["tools"]
        profile_tools = canonical_data["profile_tools"]
        profiles = set(config_data["devbase"]["profiles"])
        profiles.add("core")
        for component in config_data["devbase"].get("components", []):
            profiles.add(component.split(".", 1)[0])

        selected: list[str] = []
        for profile in profiles:
            for tool in profile_tools.get(profile, []):
                if tool not in selected:
                    selected.append(tool)

        for tool in selected:
            with self.subTest(tool=tool):
                self.assertIn(tool, mise_tools, f"selected tool {tool} is not pinned in mise.toml")
                self.assertIn(tool, canonical_tools, f"selected tool {tool} has no canonical pin")
                self.assertEqual(mise_tools[tool], canonical_tools[tool])
                self.assertIn(tool, TOOL_BINARIES)

        for tool, version in canonical_tools.items():
            if tool == "mise":
                continue
            with self.subTest(canonical_tool=tool):
                self.assertIn(tool, mise_tools, f"canonical tool {tool} missing from mise.toml")
                self.assertEqual(mise_tools[tool], version)
                self.assertIn(tool, TOOL_BINARIES)

        for backend_tool in sorted(tool for tool in canonical_tools if ":" in tool):
            with self.subTest(backend_tool=backend_tool):
                self.assertIn(backend_tool, mise_tools)
                self.assertTrue(backend_tool.startswith(BACKEND_PREFIXES))

        profile_tool_names = {tool for tools in profile_tools.values() for tool in tools}
        for tool in profile_tool_names:
            with self.subTest(profile_tool=tool):
                self.assertIn(tool, canonical_tools, f"profile tool {tool} has no canonical pin")
                self.assertIn(tool, mise_tools, f"profile tool {tool} is not pinned in mise.toml")
                self.assertEqual(mise_tools[tool], canonical_tools[tool])
        self.assertTrue({"task", "aqua:j178/prek", "python"}.issubset(profile_tool_names))
        self.assertEqual(
            profile_tools,
            {
                "core": ["task", "aqua:j178/prek", "python", "gitleaks", "trivy", "aqua:jqlang/jq"],
                "docs": [
                    "node",
                    "aqua:owenlamont/ryl",
                    "tombi",
                    "npm:markdownlint-cli2",
                    "pipx:mdformat",
                ],
                "shell": ["shellcheck", "shfmt"],
                "python": ["ruff", "ty", "uv", "pipx:pytest"],
                "rust": ["rust", "cargo-nextest", "cargo-deny"],
                "node": ["node", "npm:oxlint", "npm:oxfmt"],
                "typescript": [
                    "node",
                    "npm:oxlint",
                    "npm:oxfmt",
                    "npm:typescript",
                    "npm:vitest",
                ],
                "go": ["go", "staticcheck", "go:golang.org/x/vuln/cmd/govulncheck"],
                "ci": ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"],
                "security": ["gitleaks", "trivy"],
            },
        )
        self.assertEqual(profile_tools["ci"], ["aqua:rhysd/actionlint", "aqua:zizmorcore/zizmor"])
        self.assertEqual(profile_tools["security"], ["gitleaks", "trivy"])
        for security_tool in ("gitleaks", "trivy"):
            with self.subTest(security_tool=security_tool):
                self.assertIn(security_tool, canonical_tools)
                self.assertIn(security_tool, mise_tools)
                self.assertEqual(canonical_tools[security_tool], mise_tools[security_tool])
        for scanner in ("grant", "syft", "grype", "osv-scanner"):
            with self.subTest(absent_scanner=scanner):
                self.assertNotIn(scanner, canonical_tools)
                self.assertNotIn(scanner, mise_tools)
                self.assertNotIn(scanner, profile_tool_names)
                self.assertFalse(any(scanner in key.lower() for key in canonical_tools))
        removed_tools = (
            "lefthook",
            "bun",
            "ghalint",
            "npm:vitepress",
        )
        for tool in removed_tools:
            with self.subTest(removed_tool=tool):
                self.assertNotIn(tool, canonical_tools)
                self.assertNotIn(tool, mise_tools)
                self.assertNotIn(tool, profile_tool_names)
        for plain_key in ("actionlint", "zizmor", "prek"):
            with self.subTest(plain_tool_key=plain_key):
                self.assertNotIn(plain_key, canonical_tools)
                self.assertNotIn(plain_key, mise_tools)
        self.assertEqual(canonical_tools["gitleaks"], "8.30.1")
        self.assertEqual(canonical_tools["trivy"], "0.77.0")
        self.assertEqual(canonical_tools["npm:markdownlint-cli2"], "0.25.0")
        self.assertEqual(canonical_tools["pipx:mdformat"], "1.0.0")
        self.assertEqual(canonical_tools["ty"], "1.5.0")
        self.assertEqual(canonical_tools["aqua:owenlamont/ryl"], "0.30.1")
        for tool, expected_version in EXPECTED_PINS.items():
            with self.subTest(pin=tool):
                self.assertEqual(canonical_tools[tool], expected_version)
                self.assertEqual(mise_tools[tool], expected_version)

    def test_logical_check_tools_map_to_canonical_pins_and_binaries(self) -> None:
        canonical_data = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        mise_data = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        canonical_tools = canonical_data["tools"]
        mise_tools = mise_data["tools"]
        profile_tools = canonical_data["profile_tools"]
        profile_tool_names = {tool for tools in profile_tools.values() for tool in tools}
        component_tools = {tool for tools in DEVBASE.COMPONENT_TOOLS.values() for tool in tools}
        for logical_tool, (pin_key, binary) in LOGICAL_CHECK_TOOL_PINS.items():
            with self.subTest(logical_tool=logical_tool):
                self.assertIn(logical_tool, component_tools)
                self.assertIn(pin_key, canonical_tools)
                self.assertIn(pin_key, mise_tools)
                self.assertIn(pin_key, EXPECTED_PINS)
                self.assertEqual(canonical_tools[pin_key], EXPECTED_PINS[pin_key])
                self.assertEqual(mise_tools[pin_key], EXPECTED_PINS[pin_key])
                self.assertIn(pin_key, profile_tool_names)
                self.assertEqual(TOOL_BINARIES[pin_key], binary)
        self.assertEqual(
            set(LOGICAL_CHECK_TOOL_PINS),
            {
                "prek",
                "uv",
                "pytest",
                "oxlint",
                "oxfmt",
                "tsc",
                "vitest",
                "cargo-nextest",
                "cargo-deny",
                "go",
                "staticcheck",
                "govulncheck",
                "actionlint",
                "zizmor",
            },
        )

    def test_tauri_cli_pin_is_canonical_and_template_matches(self) -> None:
        canonical_data = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        mise_data = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
        template_mise = tomllib.loads(
            (REPO / "templates" / "bootstrap" / "tauri-rust-gui" / "mise.toml.tmpl").read_text(
                encoding="utf-8"
            )
        )

        canonical_tools = canonical_data["tools"]
        profile_tools = canonical_data["profile_tools"]
        profile_tool_names = {tool for tools in profile_tools.values() for tool in tools}
        self.assertEqual(canonical_tools["npm:@tauri-apps/cli"], "2.13.1")
        self.assertEqual(mise_data["tools"]["npm:@tauri-apps/cli"], "2.13.1")
        self.assertEqual(template_mise["tools"]["npm:@tauri-apps/cli"], "2.13.1")
        self.assertEqual(TOOL_BINARIES["npm:@tauri-apps/cli"], "tauri")
        self.assertTrue("npm:@tauri-apps/cli".startswith(BACKEND_PREFIXES))
        self.assertNotIn("npm:@tauri-apps/cli", profile_tool_names)
        for tool in ("bun", "electron", "npm:electron", "npm:vitepress", "vitepress"):
            with self.subTest(absent_tool=tool):
                self.assertNotIn(tool, canonical_tools)
                self.assertNotIn(tool, mise_data["tools"])
                self.assertNotIn(tool, template_mise["tools"])
        for tools in (canonical_tools, mise_data["tools"], template_mise["tools"]):
            self.assertFalse(any("bun" in key.lower() for key in tools))
            self.assertFalse(any("electron" in key.lower() for key in tools))
            self.assertFalse(any("vitepress" in key.lower() for key in tools))

    def test_external_runtime_inputs_and_selected_checks_are_bound(self) -> None:
        for relative in (
            "scripts/devbase.py",
            "remote/taskfile.yml",
            "templates/hooks/core.prek.yml",
            "packs/licenses/license_policy.py",
        ):
            with self.subTest(runtime_input=relative):
                self.assertTrue((REPO / relative).is_file(), relative)

        self.assertFalse((REPO / "packs/licenses/license-policy.toml").exists())
        self.assertEqual(DEVBASE.COMPONENT_TOOLS["core.license-policy"], ("devbase-script",))
        self.assertIn("trivy", DEVBASE.COMPONENT_TOOLS["security.vulnerabilities"])
        known_tools = {tool for tools in DEVBASE.COMPONENT_TOOLS.values() for tool in tools}
        for checks_file in sorted((REPO / "stacks").glob("*/checks.toml")):
            data = tomllib.loads(checks_file.read_text(encoding="utf-8"))
            for check in data.get("checks", []):
                with self.subTest(profile=checks_file.parent.name, check=check["id"]):
                    self.assertIn(check["tool"], known_tools)
                    command = check["command"]
                    self.assertNotIn(".devbase/devbase.py", command)
                    self.assertNotIn(".devbase/packs/", command)
                    self.assertNotIn(".devbase/taskfile.yml", command)

        core_checks = {
            check["id"]: check
            for check in tomllib.loads(
                (REPO / "stacks" / "core" / "checks.toml").read_text(encoding="utf-8")
            )["checks"]
        }
        self.assertEqual(
            core_checks["prek-validate"]["command"],
            "prek validate-config .pre-commit-config.yaml",
        )
        self.assertEqual(
            core_checks["license-policy"]["command"],
            'python3 -I -B "$DEVBASE_RUNTIME/packs/licenses/license_policy.py" licenses --project .',
        )

    def test_selected_toolchain_binaries_start(self) -> None:
        canonical_data = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
        config_data = tomllib.loads((REPO / ".devbase" / "config.toml").read_text(encoding="utf-8"))
        profiles = set(config_data["devbase"]["profiles"])
        profiles.add("core")
        for component in config_data["devbase"].get("components", []):
            profiles.add(component.split(".", 1)[0])
        selected: list[str] = []
        for profile in profiles:
            for tool in canonical_data["profile_tools"].get(profile, []):
                if tool not in selected:
                    selected.append(tool)

        env = os.environ.copy()
        env["MISE_QUIET"] = "1"
        failures: list[str] = []
        for tool in selected:
            binary = TOOL_BINARIES[tool]
            result = subprocess.run(
                ["mise", "exec", "--", binary, "--version"],
                cwd=str(REPO),
                env=env,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            if result.returncode != 0 or not (result.stdout or result.stderr).strip():
                failures.append(
                    f"{tool} ({binary}) exit={result.returncode}: "
                    f"stdout={result.stdout.strip()!r} stderr={result.stderr.strip()!r}"
                )
        self.assertEqual(failures, [], "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
