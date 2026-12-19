"""Toolchain pin consistency and selected-binary startup tests."""

from __future__ import annotations

import os
import subprocess
import tomllib
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Tool key in mise/tools.toml -> executable name to invoke.
TOOL_BINARIES = {
    "task": "task",
    "lefthook": "lefthook",
    "python": "python",
    "node": "node",
    "gitleaks": "gitleaks",
    "trivy": "trivy",
    "aqua:owenlamont/ryl": "ryl",
    "tombi": "tombi",
    "npm:markdownlint-cli2": "markdownlint-cli2",
    "pipx:mdformat": "mdformat",
    "shellcheck": "shellcheck",
    "shfmt": "shfmt",
    "ruff": "ruff",
    "ty": "ty",
    "rust": "rustc",
    "npm:oxlint": "oxlint",
    "npm:oxfmt": "oxfmt",
}

BACKEND_PREFIXES = ("npm:", "pypi:", "pipx:", "aqua:")

EXPECTED_PINS = {
    "npm:markdownlint-cli2": "0.24.2",
    "pipx:mdformat": "1.0.0",
    "ty": "1.5.0",
    "aqua:owenlamont/ryl": "0.30.1",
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

        for backend_tool in (
            "aqua:owenlamont/ryl",
            "npm:markdownlint-cli2",
            "pipx:mdformat",
        ):
            with self.subTest(backend_tool=backend_tool):
                self.assertIn(backend_tool, mise_tools)
                self.assertTrue(backend_tool.startswith(BACKEND_PREFIXES))

        profile_tool_names = {tool for tools in profile_tools.values() for tool in tools}
        for tool in profile_tool_names:
            with self.subTest(profile_tool=tool):
                self.assertIn(tool, canonical_tools, f"profile tool {tool} has no canonical pin")
                self.assertIn(tool, mise_tools, f"profile tool {tool} is not pinned in mise.toml")
                self.assertEqual(mise_tools[tool], canonical_tools[tool])
        self.assertTrue({"task", "lefthook", "python"}.issubset(profile_tool_names))
        self.assertEqual(
            profile_tools,
            {
                "core": ["task", "lefthook", "python", "gitleaks", "trivy"],
                "docs": [
                    "node",
                    "aqua:owenlamont/ryl",
                    "tombi",
                    "npm:markdownlint-cli2",
                    "pipx:mdformat",
                ],
                "shell": ["shellcheck", "shfmt"],
                "python": ["ruff", "ty"],
                "rust": ["rust"],
                "node": ["node", "npm:oxlint", "npm:oxfmt"],
            },
        )
        removed_tools = (
            "uv",
            "pipx:pytest",
            "cargo-nextest",
            "cargo-deny",
            "bun",
            "npm:typescript",
            "npm:vitest",
            "npm:vitepress",
            "go",
            "staticcheck",
            "go:golang.org/x/vuln/cmd/govulncheck",
            "actionlint",
            "zizmor",
            "npm:@tauri-apps/cli",
        )
        for tool in removed_tools:
            with self.subTest(removed_tool=tool):
                self.assertNotIn(tool, canonical_tools)
                self.assertNotIn(tool, mise_tools)
        for profile in ("typescript", "go", "ci"):
            with self.subTest(removed_profile=profile):
                self.assertNotIn(profile, profile_tools)
        self.assertEqual(canonical_tools["npm:markdownlint-cli2"], "0.24.2")
        self.assertEqual(canonical_tools["pipx:mdformat"], "1.0.0")
        self.assertEqual(canonical_tools["ty"], "1.5.0")
        self.assertEqual(canonical_tools["aqua:owenlamont/ryl"], "0.30.1")
        for tool, expected_version in EXPECTED_PINS.items():
            with self.subTest(pin=tool):
                self.assertEqual(canonical_tools[tool], expected_version)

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
