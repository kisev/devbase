"""Template and hook contract tests for the DevBase stack profiles."""

from __future__ import annotations

import configparser
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import ClassVar

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "devbase.py"


def _load_devbase_module():
    spec = importlib.util.spec_from_file_location("devbase_templates_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


DEVBASE = _load_devbase_module()
ALL_PROFILES = DEVBASE.PROFILES
PROFILE_ORDER = tuple(profile for profile in ALL_PROFILES if profile != "core")
TIERS = ("fast", "pre-push", "full")

PROFILE_COMPONENTS: dict[str, tuple[str, ...]] = {
    profile: tuple(
        component
        for component in DEVBASE.COMPONENTS
        if DEVBASE.COMPONENT_PROFILE[component] == profile
    )
    for profile in ALL_PROFILES
}
ALL_COMPONENTS = DEVBASE.COMPONENTS
ALL_COMPONENTS_SET = set(ALL_COMPONENTS)

TEMPLATES: dict[str, dict[str, str]] = {
    component: {
        artifact.destination: artifact.source
        for artifact in DEVBASE.CATALOG
        if artifact.component == component and not artifact.raw
    }
    for component in ALL_COMPONENTS
}

PROFILE_TEMPLATES: dict[str, dict[str, str]] = {
    profile: {
        destination: source
        for component in PROFILE_COMPONENTS[profile]
        for destination, source in TEMPLATES[component].items()
    }
    for profile in ALL_PROFILES
}


def load_profile_checks(
    profile: str,
) -> dict[str, tuple[str, str, str, tuple[str, ...]]]:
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


def hook_job_markers(profile: str) -> set[str]:
    markers: set[str] = set()
    for component in PROFILE_COMPONENTS[profile]:
        path = REPO / "templates" / "hooks" / f"{component}.yml"
        if not path.is_file():
            continue
        for match in re.finditer(
            r"(?m)^\s*-\s+name:\s*(\S+)\s*$", path.read_text(encoding="utf-8")
        ):
            markers.add(f"name: {match.group(1)}")
    return markers


EXPECTED_CHECKS: dict[str, dict[str, tuple[str, str, str, tuple[str, ...]]]] = {
    "core": {
        "sync-check": (
            "core.sync",
            "devbase-script",
            "python3 .devbase/devbase.py check --project .",
            ("fast", "pre-push", "full"),
        ),
        "lefthook-validate": (
            "core.lefthook",
            "lefthook",
            "lefthook validate",
            ("fast", "full"),
        ),
        "license-policy": (
            "core.license-policy",
            "trivy",
            "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
            ("pre-push", "full"),
        ),
    },
    "docs": {
        "ryl-check": ("docs.ryl", "ryl", "ryl check .", ("fast", "full")),
        "ryl-format": ("docs.ryl", "ryl", "ryl format --check .", ("fast", "full")),
        "tombi-lint": (
            "docs.tombi",
            "tombi",
            "tombi lint --offline .",
            ("fast", "full"),
        ),
        "tombi-format": (
            "docs.tombi",
            "tombi",
            "tombi format --check --offline .",
            ("fast", "full"),
        ),
        "markdownlint": (
            "docs.markdownlint",
            "markdownlint",
            'markdownlint-cli2 "**/*.md" "#.agents/**" "#.git/**" "#.devbase/**"',
            ("fast", "full"),
        ),
        "mdformat": (
            "docs.mdformat",
            "mdformat",
            r"find . -type d \( -name .git -o -name .agents -o -name .devbase -o -name node_modules \) "
            r"-prune -o -type f -name '*.md' -print0 | xargs -0 -r mdformat --check --exclude 'skills/**'",
            ("fast", "full"),
        ),
    },
    "shell": {
        "shellcheck": (
            "shell.shellcheck",
            "shellcheck",
            r"find . -type d \( -name .git -o -name .agents -o -name .devbase \) -prune "
            r"-o -type f -name '*.sh' -print0 | xargs -0 -r shellcheck",
            ("fast", "full"),
        ),
        "shfmt": (
            "shell.shfmt",
            "shfmt",
            r"find . -type d \( -name .git -o -name .agents -o -name .devbase \) -prune "
            r"-o -type f -name '*.sh' -print0 | xargs -0 -r shfmt -d",
            ("fast", "full"),
        ),
    },
    "python": {
        "ruff-check": ("python.ruff", "ruff", "ruff check .", ("fast", "full")),
        "ruff-format": ("python.ruff", "ruff", "ruff format --check .", ("fast", "full")),
        "ty": ("python.ty", "ty", "ty check .", ("fast", "full")),
        "uv-lock": ("python.uv", "uv", "uv lock --check", ("fast", "full")),
        "pytest": ("python.pytest", "pytest", "uv run pytest", ("pre-push", "full")),
    },
    "rust": {
        "rustfmt": ("rust.rustfmt", "rustfmt", "cargo fmt --all -- --check", ("fast", "full")),
        "clippy": (
            "rust.clippy",
            "clippy",
            "cargo clippy --all-targets --all-features -- -D warnings",
            ("pre-push", "full"),
        ),
        "nextest": (
            "rust.nextest",
            "cargo-nextest",
            "cargo nextest run",
            ("pre-push", "full"),
        ),
        "deny": (
            "rust.deny",
            "cargo-deny",
            "cargo deny --offline check bans sources",
            ("pre-push", "full"),
        ),
    },
    "node": {
        "oxlint": ("node.oxlint", "oxlint", "oxlint .", ("fast", "full")),
        "oxfmt": ("node.oxfmt", "oxfmt", "oxfmt --check .", ("fast", "full")),
    },
    "ci": {
        "actionlint": (
            "ci.actionlint",
            "actionlint",
            "actionlint -no-color -shellcheck= -pyflakes=",
            ("fast", "full"),
        ),
        "zizmor": (
            "ci.zizmor",
            "zizmor",
            "zizmor --offline --format plain --no-progress --color never .github/workflows",
            ("fast", "full"),
        ),
    },
    "typescript": {
        "oxlint": ("typescript.oxlint", "oxlint", "oxlint .", ("fast", "full")),
        "oxfmt-format": (
            "typescript.oxfmt",
            "oxfmt",
            "oxfmt --check .",
            ("fast", "full"),
        ),
        "tsc": ("typescript.tsc", "tsc", "tsc --noEmit", ("fast", "full")),
        "vitest": ("typescript.vitest", "vitest", "vitest run", ("pre-push", "full")),
    },
    "security": {
        "secrets": (
            "security.secrets",
            "gitleaks",
            "gitleaks dir . --redact --no-banner --exit-code 1",
            ("full",),
        ),
        "vulnerabilities": (
            "security.vulnerabilities",
            "trivy",
            "trivy fs --scanners vuln --offline-scan --skip-db-update --skip-check-update "
            "--skip-version-check --exit-code 1 .",
            ("full",),
        ),
    },
    "go": {
        "gofmt": ("go.fmt", "go", 'test -z "$(gofmt -l .)"', ("fast", "full")),
        "vet": ("go.vet", "go", "go vet ./...", ("fast", "full")),
        "staticcheck": (
            "go.staticcheck",
            "staticcheck",
            "staticcheck ./...",
            ("fast", "full"),
        ),
        "govulncheck": (
            "go.govulncheck",
            "govulncheck",
            "govulncheck ./...",
            ("full",),
        ),
    },
}

PLACEHOLDER_RE = re.compile(r"@@[^@\n]*@@")
JSON_PLACEHOLDER_RE = re.compile(r"^@@IGNORE_JSON:([A-Za-z0-9_-]+)@@$")
TOML_PLACEHOLDER_RE = re.compile(r"^@@IGNORE_TOML:([A-Za-z0-9_-]+)@@$")
TOML_SUFFIX_PLACEHOLDER_RE = re.compile(r"^@@IGNORE_TOML_SUFFIX:([A-Za-z0-9_-]+)@@$")
CONFIG_PLACEHOLDER_RE = re.compile(r"^@@CONFIG:([A-Za-z0-9_.-]+)@@$")
DEFAULT_COPYRIGHT_HOLDER = "Example Organization"
DEFAULT_COPYRIGHT_YEAR = "2026"


def selected_components(
    profiles: tuple[str, ...] = PROFILE_ORDER,
    components: tuple[str, ...] = (),
    exclude_components: tuple[str, ...] = (),
) -> list[str]:
    selected: list[str] = []
    for profile in ALL_PROFILES:
        if profile != "core" and profile not in profiles:
            continue
        for component in PROFILE_COMPONENTS[profile]:
            if component not in selected:
                selected.append(component)
    for component in components:
        if component not in selected:
            selected.append(component)
    for component in exclude_components:
        if component in selected:
            selected.remove(component)
    return selected


def render_profile_check_tasks(components: tuple[str, ...] | list[str] | None = None) -> str:
    selected = set(selected_components() if components is None else components)
    lines: list[str] = []
    for profile in ALL_PROFILES:
        data = tomllib.loads(
            (REPO / "stacks" / profile / "checks.toml").read_text(encoding="utf-8")
        )
        for check in data["checks"]:
            if check["component"] not in selected:
                continue
            lines.extend(
                [
                    f"  dev:check-{profile}-{check['id']}:",
                    f"    desc: {check['description']}",
                    '    dir: "{{.ROOT_DIR}}"',
                    "    cmds:",
                    f"      - {json.dumps(check['command'])}",
                ]
            )
    return "\n".join(lines)


def render_template(
    text: str,
    patterns: list[str] | None = None,
    profiles: tuple[str, ...] = PROFILE_ORDER,
    components: tuple[str, ...] = (),
    exclude_components: tuple[str, ...] = (),
    copyright_holder: str = DEFAULT_COPYRIGHT_HOLDER,
    copyright_year: str = DEFAULT_COPYRIGHT_YEAR,
) -> str:
    """Render a template with the contract's placeholder semantics."""
    patterns = patterns or []
    selected = selected_components(profiles, components, exclude_components)

    config = {
        "license": {
            "copyright_holder": copyright_holder,
            "copyright_year": copyright_year,
        }
    }

    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        if token == "@@CI_SETUP@@":
            return (
                "./.github/actions/devbase-setup  # zizmor: ignore[self-repository] "
                "actionlint 1.7.12 lacks $/ support"
            )
        if token == "@@HOOK_JOBS@@":
            lines: list[str] = []
            for component in selected:
                hook_path = REPO / "templates" / "hooks" / f"{component}.yml"
                if not hook_path.is_file():
                    continue
                snippet = hook_path.read_text(encoding="utf-8")
                for line in snippet.splitlines():
                    lines.append("    " + line)
            return "\n".join(lines)
        if token == "@@PROFILE_CHECK_TASKS@@":
            return render_profile_check_tasks(selected)
        config_match = CONFIG_PLACEHOLDER_RE.match(token)
        if config_match:
            current: object = config
            path = config_match.group(1)
            for part in path.split("."):
                if not isinstance(current, dict) or part not in current:
                    raise AssertionError(f"missing config path {path}")
                current = current[part]
            if not isinstance(current, (str, int, float, bool)):
                raise AssertionError(f"config path {path} is not scalar")
            if isinstance(current, bool):
                return "true" if current else "false"
            return str(current)
        if JSON_PLACEHOLDER_RE.match(token) or TOML_PLACEHOLDER_RE.match(token):
            return ", ".join(json.dumps(pattern) for pattern in patterns)
        if TOML_SUFFIX_PLACEHOLDER_RE.match(token):
            if not patterns:
                return ""
            return ", " + ", ".join(json.dumps(pattern) for pattern in patterns)
        raise AssertionError(f"unsupported placeholder {token}")

    return PLACEHOLDER_RE.sub(replace, text)


def compose_lefthook(
    profiles: tuple[str, ...] = PROFILE_ORDER,
    components: tuple[str, ...] = (),
    exclude_components: tuple[str, ...] = (),
) -> str:
    template = (REPO / TEMPLATES["core.lefthook"][".devbase/lefthook.yml"]).read_text(
        encoding="utf-8"
    )
    return render_template(
        template,
        profiles=profiles,
        components=components,
        exclude_components=exclude_components,
    )


def task_block(text: str, task_name: str) -> str:
    pattern = re.compile(rf"(?m)^  {re.escape(task_name)}:\s*$")
    match = pattern.search(text)
    if match is None:
        raise AssertionError(f"task {task_name} not found in taskfile")
    rest = text[match.end() :]
    next_task = re.search(r"(?m)^  \S[^\n]*:\s*$", rest)
    end = next_task.start() if next_task else len(rest)
    return match.group(0) + "\n" + rest[:end]


def command_variants(command: str) -> tuple[str, ...]:
    escaped = json.dumps(command)[1:-1]
    return (command, escaped, json.dumps(command), command.replace("'", "''"))


def run_command(
    command: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout: int = 60,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )


class TemplateFilesTests(unittest.TestCase):
    def test_declared_template_files_exist(self) -> None:
        self.assertEqual(set(TEMPLATES), set(ALL_COMPONENTS))
        for component, artifacts in TEMPLATES.items():
            for destination, source in artifacts.items():
                with self.subTest(component=component, destination=destination):
                    path = REPO / source
                    self.assertTrue(path.is_file(), f"missing template source {source}")
                    self.assertTrue(
                        path.read_text(encoding="utf-8").strip(), f"empty template source {source}"
                    )

        declared = {source for artifacts in TEMPLATES.values() for source in artifacts.values()}
        actual = {
            path.relative_to(REPO).as_posix()
            for root in (REPO / "stacks", REPO / "packs")
            for path in root.glob("**/*.tmpl")
            if path.is_file()
        }
        self.assertEqual(declared, actual)

    def test_templates_use_only_supported_placeholders(self) -> None:
        allowed_exact = {
            "@@CI_SETUP@@",
            "@@HOOK_JOBS@@",
            "@@PROFILE_CHECK_TASKS@@",
        }
        for component, artifacts in TEMPLATES.items():
            for destination, source in artifacts.items():
                text = (REPO / source).read_text(encoding="utf-8")
                for token in PLACEHOLDER_RE.findall(text):
                    with self.subTest(component=component, destination=destination, token=token):
                        self.assertTrue(
                            token in allowed_exact
                            or JSON_PLACEHOLDER_RE.match(token)
                            or TOML_PLACEHOLDER_RE.match(token)
                            or TOML_SUFFIX_PLACEHOLDER_RE.match(token)
                            or CONFIG_PLACEHOLDER_RE.match(token),
                            f"unsupported placeholder {token} in {source}",
                        )
                    if CONFIG_PLACEHOLDER_RE.match(token):
                        self.assertEqual(source, TEMPLATES["core.license"]["LICENSE"])
                    if token == "@@CI_SETUP@@":
                        self.assertEqual(component, "ci.github")
                        self.assertTrue(destination.startswith(".github/workflows/devbase-"))
                    if token == "@@HOOK_JOBS@@":
                        self.assertEqual(
                            source, TEMPLATES["core.lefthook"][".devbase/lefthook.yml"]
                        )
                    if token == "@@PROFILE_CHECK_TASKS@@":
                        self.assertEqual(
                            source, TEMPLATES["core.taskfile"][".devbase/taskfile.yml"]
                        )
                for patterns in ([], ["vendor/", "dist/"]):
                    rendered = render_template(text, patterns=patterns)
                    with self.subTest(
                        component=component, destination=destination, patterns=patterns
                    ):
                        self.assertNotIn(
                            "@@", rendered, f"leftover placeholder token in rendered {destination}"
                        )

    def test_rendered_json_and_toml_configs_parse(self) -> None:
        for patterns in ([], ["vendor/", "dist/"]):
            with self.subTest(patterns=patterns):
                markdownlint = render_template(
                    (REPO / TEMPLATES["docs.markdownlint"][".markdownlint-cli2.jsonc"]).read_text(
                        encoding="utf-8"
                    ),
                    patterns=patterns,
                )
                markdownlint_data = json.loads(markdownlint)
                self.assertEqual(markdownlint_data["ignores"], patterns)
                markdownlint_config = markdownlint_data["config"]
                self.assertIs(markdownlint_config["default"], True)
                self.assertEqual(markdownlint_config["MD013"]["line_length"], 120)
                self.assertIs(markdownlint_config["MD024"]["siblings_only"], True)
                self.assertIs(markdownlint_config["MD033"], False)
                self.assertIs(markdownlint_config["MD041"], True)

                oxlint = render_template(
                    (REPO / TEMPLATES["node.oxlint"][".oxlintrc.json"]).read_text(encoding="utf-8"),
                    patterns=patterns,
                )
                oxlint_data = json.loads(oxlint)
                self.assertEqual(oxlint_data["ignorePatterns"], patterns)

                for component, destination in (
                    ("node.oxfmt", ".oxfmtrc.json"),
                    ("typescript.oxfmt", ".oxfmtrc.json"),
                ):
                    rendered = render_template(
                        (REPO / TEMPLATES[component][destination]).read_text(encoding="utf-8"),
                        patterns=patterns,
                    )
                    data = json.loads(rendered)
                    self.assertEqual(data["printWidth"], 100)

                typescript_oxlint = render_template(
                    (REPO / TEMPLATES["typescript.oxlint"][".oxlintrc.json"]).read_text(
                        encoding="utf-8"
                    ),
                    patterns=patterns,
                )
                typescript_oxlint_data = json.loads(typescript_oxlint)
                self.assertEqual(typescript_oxlint_data["ignorePatterns"], patterns)
                self.assertEqual(
                    typescript_oxlint_data["plugins"], ["typescript", "unicorn", "oxc"]
                )

                deny_toml = render_template(
                    (REPO / TEMPLATES["rust.deny"]["deny.toml"]).read_text(encoding="utf-8"),
                    patterns=patterns,
                )
                deny_data = tomllib.loads(deny_toml)
                self.assertEqual(set(deny_data), {"bans", "sources"})
                self.assertEqual(deny_data["bans"]["multiple-versions"], "warn")
                self.assertEqual(deny_data["bans"]["wildcards"], "allow")
                self.assertEqual(deny_data["sources"]["unknown-registry"], "deny")
                self.assertEqual(deny_data["sources"]["unknown-git"], "deny")
                self.assertNotIn("[licenses]", deny_toml)
                self.assertNotIn("[advisories]", deny_toml)
                self.assertNotIn("advisory", deny_toml.lower())
                self.assertIn("allow-registry", deny_data["sources"])
                self.assertEqual(
                    deny_data["sources"]["allow-registry"],
                    ["https://github.com/rust-lang/crates.io-index"],
                )
                self.assertEqual(deny_data["sources"]["allow-git"], [])

                ruff = render_template(
                    (REPO / TEMPLATES["python.ruff"]["ruff.toml"]).read_text(encoding="utf-8"),
                    patterns=patterns,
                )
                ruff_data = tomllib.loads(ruff)
                self.assertEqual(ruff_data["extend-exclude"], patterns)
                self.assertEqual(ruff_data["target-version"], "py312")

                tombi = render_template(
                    (REPO / TEMPLATES["docs.tombi"]["tombi.toml"]).read_text(encoding="utf-8"),
                    patterns=patterns,
                )
                tombi_data = tomllib.loads(tombi)
                self.assertEqual(tombi_data["files"]["exclude"], patterns)
                self.assertEqual(tombi_data["format"]["rules"]["line-width"], 100)

                ty = render_template(
                    (REPO / TEMPLATES["python.ty"]["ty.toml"]).read_text(encoding="utf-8"),
                    patterns=patterns,
                )
                ty_data = tomllib.loads(ty)
                self.assertEqual(ty_data["environment"]["python-version"], "3.12")
                self.assertEqual(
                    ty_data["src"]["exclude"],
                    ["build", "dist", ".venv", "vendor", ".devbase", *patterns],
                )

                for component, destination in (
                    ("docs.mdformat", ".mdformat.toml"),
                    ("rust.rustfmt", "rustfmt.toml"),
                    ("rust.clippy", "clippy.toml"),
                ):
                    rendered = render_template(
                        (REPO / TEMPLATES[component][destination]).read_text(encoding="utf-8"),
                        patterns=patterns,
                    )
                    parsed = tomllib.loads(rendered)
                    self.assertIsInstance(parsed, dict)

    def test_rendered_ty_config_passes_tombi_format_and_ty_check(self) -> None:
        tombi = shutil.which("tombi")
        self.assertIsNotNone(tombi, "tombi must be installed for ty.toml validation")
        assert tombi is not None
        mise = shutil.which("mise")
        self.assertIsNotNone(mise, "mise must be installed to resolve the pinned ty tool")
        assert mise is not None
        resolved_ty = run_command([mise, "which", "ty"], cwd=REPO)
        self.assertEqual(
            resolved_ty.returncode,
            0,
            f"mise which ty failed:\n{resolved_ty.stdout}\n{resolved_ty.stderr}",
        )
        ty = resolved_ty.stdout.strip().splitlines()[-1]
        self.assertTrue(Path(ty).is_file(), f"ty binary not found: {ty}")

        template = (REPO / TEMPLATES["python.ty"]["ty.toml"]).read_text(encoding="utf-8")
        for patterns in ([], ["vendor/", "dist/"]):
            with self.subTest(patterns=patterns), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp)
                rendered = render_template(template, patterns=patterns)
                self.assertNotIn("@@", rendered)
                (project / "ty.toml").write_text(rendered, encoding="utf-8")
                parsed = tomllib.loads(rendered)
                self.assertEqual(
                    parsed["src"]["exclude"],
                    ["build", "dist", ".venv", "vendor", ".devbase", *patterns],
                )

                format_result = run_command(
                    [tombi, "format", "--check", "--offline", "ty.toml"], cwd=project
                )
                self.assertEqual(
                    format_result.returncode,
                    0,
                    f"tombi format --check failed:\n{format_result.stdout}\n{format_result.stderr}",
                )

                (project / "sample.py").write_text("value: int = 1\n", encoding="utf-8")
                check_result = run_command([ty, "check", "."], cwd=project)
                self.assertEqual(
                    check_result.returncode,
                    0,
                    f"ty check failed:\n{check_result.stdout}\n{check_result.stderr}",
                )

    def test_rendered_ryl_config_parses_and_passes_tombi_and_ryl(self) -> None:
        template = (REPO / TEMPLATES["docs.ryl"][".ryl.toml"]).read_text(encoding="utf-8")
        rendered = render_template(template)
        self.assertNotIn("@@", rendered)
        data = tomllib.loads(rendered)
        self.assertEqual(data["files"]["yaml"], ["**/*.yaml", "**/*.yml"])
        rules = data["lint"]["rules"]
        for name in (
            "anchors",
            "braces",
            "brackets",
            "colons",
            "commas",
            "empty-lines",
            "hyphens",
            "indentation",
            "key-duplicates",
            "new-line-at-end-of-file",
            "new-lines",
            "trailing-spaces",
        ):
            self.assertEqual(rules[name], "enable", name)
        for name in (
            "comments-indentation",
            "document-end",
            "document-start",
            "empty-values",
            "float-values",
            "key-ordering",
            "octal-values",
            "quoted-strings",
        ):
            self.assertEqual(rules[name], "disable", name)
        self.assertEqual(rules["comments"], {"level": "warning", "min-spaces-from-content": 1})
        self.assertEqual(rules["line-length"], {"level": "warning", "max": 120})
        self.assertEqual(
            rules["truthy"],
            {
                "allowed-values": ["true", "false"],
                "check-keys": False,
                "level": "warning",
            },
        )
        self.assertEqual(data["format"]["quote-style"], "preserve")

        tombi = shutil.which("tombi")
        self.assertIsNotNone(tombi, "tombi must be installed for .ryl.toml validation")
        assert tombi is not None
        ryl_on_path = shutil.which("ryl")
        self.assertIsNotNone(ryl_on_path, "ryl must be installed via mise for docs.ryl checks")
        assert ryl_on_path is not None
        ryl = ryl_on_path
        mise = shutil.which("mise")
        if mise is not None:
            resolved_ryl = run_command([mise, "which", "ryl"], cwd=REPO)
            if resolved_ryl.returncode == 0 and resolved_ryl.stdout.strip():
                ryl = resolved_ryl.stdout.strip().splitlines()[-1]

        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / ".ryl.toml").write_text(rendered, encoding="utf-8")
            (project / "sample.yaml").write_text("name: demo\nitems:\n  - one\n", encoding="utf-8")
            format_result = run_command(
                [tombi, "format", "--check", "--offline", ".ryl.toml"], cwd=project
            )
            self.assertEqual(
                format_result.returncode,
                0,
                f"tombi format --check failed:\n{format_result.stdout}\n{format_result.stderr}",
            )
            check_result = run_command([ryl, "check", "."], cwd=project)
            self.assertEqual(
                check_result.returncode,
                0,
                f"ryl check failed:\n{check_result.stdout}\n{check_result.stderr}",
            )
            fmt_result = run_command([ryl, "format", "--check", "."], cwd=project)
            self.assertEqual(
                fmt_result.returncode,
                0,
                f"ryl format --check failed:\n{fmt_result.stdout}\n{fmt_result.stderr}",
            )

    def test_rendered_license_is_deterministic_mit(self) -> None:
        template = (REPO / TEMPLATES["core.license"]["LICENSE"]).read_text(encoding="utf-8")
        rendered = render_template(template, copyright_holder="Acme Inc", copyright_year="2025")
        self.assertNotIn("@@", rendered)
        self.assertTrue(rendered.startswith("MIT License\n\n"))
        self.assertIn("Copyright (c) 2025 Acme Inc\n", rendered)
        self.assertIn("Permission is hereby granted, free of charge", rendered)
        self.assertEqual(
            rendered,
            render_template(template, copyright_holder="Acme Inc", copyright_year="2025"),
        )
        self.assertIn(
            "Copyright (c) 2024 Other Org\n",
            render_template(template, copyright_holder="Other Org", copyright_year="2024"),
        )

    def test_rendered_ini_configs_parse(self) -> None:
        editorconfig_text = (REPO / TEMPLATES["core.editorconfig"][".editorconfig"]).read_text(
            encoding="utf-8"
        )
        self.assertIn("root = true", editorconfig_text.splitlines()[:5])
        editorconfig = configparser.ConfigParser(interpolation=None)
        editorconfig.read_string(editorconfig_text.replace("root = true\n", "", 1))
        self.assertEqual(editorconfig["*"]["charset"], "utf-8")
        sh_settings = editorconfig["*.sh"]
        self.assertEqual(sh_settings["indent_style"], "space")
        self.assertEqual(sh_settings["indent_size"], "2")
        for key in ("binary_next_line", "switch_case_indent", "space_redirects", "keep_padding"):
            self.assertIn(key, sh_settings)

        shellcheckrc = (REPO / TEMPLATES["shell.shellcheck"][".shellcheckrc"]).read_text(
            encoding="utf-8"
        )
        self.assertIn("shell=bash", shellcheckrc)
        self.assertIn("external-sources=false", shellcheckrc)
        self.assertNotIn("severity=", shellcheckrc)


class ProfileCheckContractTests(unittest.TestCase):
    def test_every_profile_declares_valid_check_schema(self) -> None:
        for profile in ALL_PROFILES:
            path = REPO / "stacks" / profile / "checks.toml"
            with self.subTest(profile=profile):
                self.assertTrue(path.is_file(), f"missing profile check contract {path}")
                data = tomllib.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(set(data), {"checks"})
                checks = data["checks"]
                self.assertIsInstance(checks, list)
                self.assertTrue(checks, f"{path} has no checks")
                seen_ids: set[str] = set()
                for check in checks:
                    self.assertIsInstance(check, dict)
                    self.assertEqual(
                        set(check),
                        {"id", "component", "tool", "description", "command", "tiers"},
                        f"unexpected schema in {path}: {check}",
                    )
                    for key in ("id", "component", "tool", "description", "command"):
                        self.assertIsInstance(check[key], str)
                        self.assertTrue(check[key].strip(), f"empty {key} in {path}")
                    self.assertIn(
                        check["component"],
                        PROFILE_COMPONENTS[profile],
                        f"unknown component {check['component']} in {path}",
                    )
                    self.assertNotIn(
                        check["id"], seen_ids, f"duplicate check id {check['id']} in {path}"
                    )
                    seen_ids.add(check["id"])
                    tiers = check["tiers"]
                    self.assertIsInstance(tiers, list)
                    self.assertTrue(tiers, f"check {check['id']} in {path} has no tiers")
                    self.assertTrue(
                        all(tier in TIERS for tier in tiers), f"unknown tier in {check}"
                    )
                    self.assertEqual(len(tiers), len(set(tiers)), f"duplicate tiers in {check}")
                    self.assertIn(
                        "full", tiers, f"check {check['id']} in {path} is missing from full"
                    )

    def test_required_check_ids_commands_and_tiers(self) -> None:
        for profile in ALL_PROFILES:
            with self.subTest(profile=profile):
                actual = load_profile_checks(profile)
                for check_id, expected in EXPECTED_CHECKS.get(profile, {}).items():
                    self.assertIn(check_id, actual, f"missing required check {profile}.{check_id}")
                    self.assertEqual(actual[check_id], expected)

        self.assertIn("license-policy", EXPECTED_CHECKS["core"])
        self.assertEqual(EXPECTED_CHECKS["core"]["license-policy"][0], "core.license-policy")
        self.assertEqual(
            EXPECTED_CHECKS["core"]["license-policy"][2],
            "python3 .devbase/packs/licenses/license_policy.py licenses --project .",
        )
        self.assertEqual(EXPECTED_CHECKS["core"]["license-policy"][3], ("pre-push", "full"))
        self.assertEqual(
            set(EXPECTED_CHECKS["python"]),
            {"ruff-check", "ruff-format", "ty", "uv-lock", "pytest"},
        )
        self.assertEqual(
            {check[0] for check in EXPECTED_CHECKS["python"].values()},
            {"python.ruff", "python.ty", "python.uv", "python.pytest"},
        )
        self.assertEqual(EXPECTED_CHECKS["python"]["pytest"][3], ("pre-push", "full"))
        self.assertEqual(
            set(EXPECTED_CHECKS["rust"]),
            {"rustfmt", "clippy", "nextest", "deny"},
        )
        self.assertEqual(
            {check[0] for check in EXPECTED_CHECKS["rust"].values()},
            {"rust.rustfmt", "rust.clippy", "rust.nextest", "rust.deny"},
        )
        self.assertIn("full", EXPECTED_CHECKS["rust"]["clippy"][3])
        self.assertEqual(
            set(EXPECTED_CHECKS["typescript"]),
            {"oxlint", "oxfmt-format", "tsc", "vitest"},
        )
        self.assertEqual(
            {check[0] for check in EXPECTED_CHECKS["typescript"].values()},
            {"typescript.oxlint", "typescript.oxfmt", "typescript.tsc", "typescript.vitest"},
        )
        self.assertEqual(EXPECTED_CHECKS["typescript"]["vitest"][3], ("pre-push", "full"))
        self.assertEqual(
            set(EXPECTED_CHECKS["go"]),
            {"gofmt", "vet", "staticcheck", "govulncheck"},
        )
        self.assertEqual(EXPECTED_CHECKS["go"]["govulncheck"][3], ("full",))
        self.assertEqual(
            set(EXPECTED_CHECKS["security"]),
            {"secrets", "vulnerabilities"},
        )
        self.assertEqual(
            set(EXPECTED_CHECKS["security"]) | set(EXPECTED_CHECKS["core"]),
            {
                "secrets",
                "vulnerabilities",
                "sync-check",
                "lefthook-validate",
                "license-policy",
            },
        )
        self.assertEqual(EXPECTED_CHECKS["security"]["secrets"][3], ("full",))
        self.assertEqual(EXPECTED_CHECKS["security"]["vulnerabilities"][3], ("full",))


class HookSnippetTests(unittest.TestCase):
    FORBIDDEN_WORDS: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(llm|ocr|openai|anthropic|claude|gpt|genai|generative|tesseract|curl|wget|http|https|ssh|scp)\b",
        re.IGNORECASE,
    )

    EXPECTED_COMMANDS: ClassVar[dict[str, tuple[str, ...]]] = {
        "docs.ryl": (
            "ryl check {staged_files}",
            "ryl format --check {staged_files}",
        ),
        "docs.tombi": (
            "tombi lint --offline {staged_files}",
            "tombi format --check --offline {staged_files}",
        ),
        "docs.markdownlint": ("markdownlint-cli2 {staged_files}",),
        "docs.mdformat": ("mdformat --check --exclude 'skills/**' {staged_files}",),
        "shell.shellcheck": ("shellcheck {staged_files}",),
        "shell.shfmt": ("shfmt -d {staged_files}",),
        "python.ruff": (
            "ruff check --force-exclude {staged_files}",
            "ruff format --check --force-exclude {staged_files}",
        ),
        "rust.rustfmt": ("rustfmt --check {staged_files}",),
        "node.oxlint": ("oxlint {staged_files}",),
        "typescript.oxlint": ("oxlint {staged_files}",),
        "python.uv": ("uv lock --check",),
        "go.fmt": ('test -z "$(gofmt -l {staged_files})"',),
        "ci.actionlint": ("actionlint -no-color -shellcheck= -pyflakes= {staged_files}",),
        "ci.zizmor": (
            "zizmor --offline --format plain --no-progress --color never {staged_files}",
        ),
    }

    def test_component_hook_snippets_exist(self) -> None:
        actual = {
            path.name.removesuffix(".yml") for path in (REPO / "templates" / "hooks").glob("*.yml")
        }
        self.assertEqual(actual, set(self.EXPECTED_COMMANDS))
        self.assertLessEqual(actual, ALL_COMPONENTS_SET)
        self.assertNotIn("core.license-policy", actual)
        self.assertNotIn("security.secrets", actual)
        self.assertNotIn("security.vulnerabilities", actual)
        for component in ("security.secrets", "security.vulnerabilities"):
            self.assertFalse(
                (REPO / "templates" / "hooks" / f"{component}.yml").exists(),
                f"security component {component} must not have a hook snippet",
            )

    def test_hook_snippet_names_match_known_components_and_no_profile_snippets(self) -> None:
        hook_dir = REPO / "templates" / "hooks"
        for path in hook_dir.glob("*.yml"):
            component = path.name.removesuffix(".yml")
            self.assertIn(
                component,
                ALL_COMPONENTS_SET,
                f"hook snippet {path.name} is not a known component",
            )
        for profile in PROFILE_ORDER:
            self.assertFalse(
                (hook_dir / f"{profile}.yml").exists(),
                f"obsolete profile-named hook snippet {profile}.yml remains",
            )

    def test_hook_snippets_are_deterministic_file_scoped_and_local(self) -> None:
        hook_paths = sorted((REPO / "templates" / "hooks").glob("*.yml"))
        self.assertGreaterEqual(len(hook_paths), len(self.EXPECTED_COMMANDS))
        for path in hook_paths:
            component = path.name.removesuffix(".yml")
            expected_commands = self.EXPECTED_COMMANDS.get(component, ())
            text = path.read_text(encoding="utf-8")
            with self.subTest(component=component):
                self.assertIsNone(
                    self.FORBIDDEN_WORDS.search(text), f"forbidden command or wording in {path}"
                )
                self.assertNotIn("@@", text)
                self.assertNotRegex(text, r"(?m)^\s*(extends|remotes?|includes?):")
                for command in expected_commands:
                    self.assertIn(command, text)

                job_blocks = re.split(r"(?m)^- ", text)
                job_blocks = [
                    block
                    for block in job_blocks
                    if block.strip() and not block.lstrip().startswith("#")
                ]
                self.assertGreaterEqual(len(job_blocks), len(expected_commands))
                for block in job_blocks:
                    with self.subTest(component=component, job=block.splitlines()[0]):
                        self.assertIn("name:", block)
                        self.assertIn("glob:", block)
                        self.assertIn("run:", block)
                        if component in self.EXPECTED_COMMANDS and any(
                            "{staged_files}" in command for command in expected_commands
                        ):
                            self.assertIn("{staged_files}", block)
                for line in text.splitlines():
                    if line.strip() and not line.lstrip().startswith("#"):
                        self.assertRegex(line, r"^- |^  \S")

    def test_docs_mdformat_check_and_hook_exclude_skills(self) -> None:
        docs_checks = tomllib.loads(
            (REPO / "stacks" / "docs" / "checks.toml").read_text(encoding="utf-8")
        )["checks"]
        mdformat = next(check for check in docs_checks if check["id"] == "mdformat")
        self.assertIn("--exclude 'skills/**'", mdformat["command"])
        self.assertEqual(mdformat["tiers"], ["fast", "full"])
        hook = (REPO / "templates" / "hooks" / "docs.mdformat.yml").read_text(encoding="utf-8")
        self.assertIn("mdformat --check --exclude 'skills/**' {staged_files}", hook)
        readme = (REPO / "stacks" / "docs" / "README.md").read_text(encoding="utf-8")
        self.assertIn("--exclude 'skills/**'", readme)
        self.assertIn("markdownlint", readme)

    def test_docs_hook_uses_markdownlint_cli2_config(self) -> None:
        docs_hook = (REPO / "templates" / "hooks" / "docs.markdownlint.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("markdownlint-cli2 {staged_files}", docs_hook)
        config_template = TEMPLATES["docs.markdownlint"][".markdownlint-cli2.jsonc"]
        self.assertEqual(config_template, "stacks/docs/files/.markdownlint-cli2.jsonc.tmpl")
        self.assertFalse((REPO / "stacks" / "docs" / "files" / ".markdownlint.json.tmpl").exists())

    def test_composed_lefthook_config_validates(self) -> None:
        lefthook = shutil.which("lefthook")
        self.assertIsNotNone(lefthook, "lefthook must be installed for hook validation")
        assert lefthook is not None

        composed = compose_lefthook(PROFILE_ORDER)
        self.assertNotIn("@@", composed)
        ordered_markers = (
            "name: secret-scan",
            "name: whitespace",
            "name: ryl-check",
            "name: markdownlint",
            "name: shellcheck",
            "name: ruff-check",
            "name: uv-lock",
            "name: rustfmt",
            "name: oxlint",
            "name: actionlint",
            "name: zizmor-workflows",
            "name: gofmt",
        )
        positions = [composed.index(marker) for marker in ordered_markers]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("license-policy", composed)
        self.assertIsNone(self.FORBIDDEN_WORDS.search(composed.replace("Generative LLM/OCR", "")))

        cases = (
            (PROFILE_ORDER, (), ()),
            ((), (), ()),
            (("docs", "python"), (), ()),
            ((), ("docs.ryl",), ()),
            (("docs",), (), ("docs.tombi",)),
        )
        for profiles, components, excluded in cases:
            with (
                self.subTest(profiles=profiles, components=components, excluded=excluded),
                tempfile.TemporaryDirectory() as tmp,
            ):
                project = Path(tmp)
                (project / ".devbase").mkdir()
                (project / ".devbase" / "lefthook.yml").write_text(
                    compose_lefthook(profiles, components, excluded), encoding="utf-8"
                )
                (project / "lefthook.yml").write_text(
                    "# Project-owned entrypoint\nextends:\n  - .devbase/lefthook.yml\n",
                    encoding="utf-8",
                )
                init = run_command(["git", "init", "-q"], project)
                self.assertEqual(init.returncode, 0, init.stderr)
                result = run_command([lefthook, "validate"], project)
                self.assertEqual(
                    result.returncode,
                    0,
                    f"lefthook validate failed for profiles={profiles} components={components} "
                    f"excluded={excluded}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}",
                )

    def test_core_lefthook_template_has_required_base_jobs(self) -> None:
        template = (REPO / TEMPLATES["core.lefthook"][".devbase/lefthook.yml"]).read_text(
            encoding="utf-8"
        )
        self.assertIn("gitleaks protect --staged --redact --no-banner", template)
        self.assertIn("git diff --cached --check", template)
        self.assertEqual(template.count("gitleaks"), 1)
        self.assertEqual(template.count("@@HOOK_JOBS@@"), 1)
        self.assertIn("pre-commit:", template)
        self.assertIn("NOT a commit or push hook", template)
        self.assertNotRegex(template, r"(?m)^\s*(extends|remotes?|includes?):")


class TaskfileFragmentTests(unittest.TestCase):
    def test_taskfile_fragment_contract(self) -> None:
        text = (REPO / TEMPLATES["core.taskfile"][".devbase/taskfile.yml"]).read_text(
            encoding="utf-8"
        )
        self.assertIn("version: '3'", text)
        for subcommand, task_name in (
            ("sync", "dev:sync"),
            ("check", "dev:check"),
            ("measure", "dev:measure"),
        ):
            with self.subTest(task=task_name):
                self.assertIn(f"{task_name}:", text)
                self.assertIn(
                    f'python3 .devbase/devbase.py {subcommand} --project "{{{{.ROOT_DIR}}}}" {{{{.CLI_ARGS}}}}',
                    text,
                )
        self.assertEqual(text.count('dir: "{{.ROOT_DIR}}"'), 3)
        self.assertGreaterEqual(text.count("desc:"), 3)
        self.assertIn("{{.ROOT_DIR}}", text)
        self.assertIn("{{.CLI_ARGS}}", text)
        self.assertEqual(text.count("@@PROFILE_CHECK_TASKS@@"), 1)
        self.assertRegex(text, r"(?m)^@@PROFILE_CHECK_TASKS@@$")
        self.assertIn("\n\n@@PROFILE_CHECK_TASKS@@\n", text)
        self.assertNotRegex(text, r"(?m)^\s*(includes|remote|remotes):")
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)

        rendered = render_template(text)
        self.assertNotIn("@@", rendered)
        for profile in ALL_PROFILES:
            for check_id in load_profile_checks(profile):
                with self.subTest(profile=profile, check=check_id):
                    self.assertIn(f"dev:check-{profile}-{check_id}:", rendered)


class RenderingIntegrationTests(unittest.TestCase):
    def _assert_script_available(self) -> Path:
        script = REPO / "scripts" / "devbase.py"
        self.assertTrue(
            script.is_file(),
            "scripts/devbase.py is not present yet; rendering integration against the CLI contract is pending",
        )
        return script

    def _sync(self, project: Path) -> subprocess.CompletedProcess[str]:
        script = self._assert_script_available()
        return run_command(
            [
                sys.executable,
                str(script),
                "sync",
                "--project",
                str(project),
            ],
            cwd=project,
            timeout=60,
        )

    def _write_project(self, project: Path, profiles: list[str]) -> None:
        self._assert_script_available()
        (project / ".devbase").mkdir(parents=True, exist_ok=True)
        source = json.dumps(str(REPO))
        profiles_literal = ", ".join(json.dumps(profile) for profile in profiles)
        config = "\n".join(
            [
                "[devbase]",
                f"profiles = [{profiles_literal}]",
                f"source = {source}",
                "extensions = []",
                "",
                "[license]",
                'copyright_holder = "DevBase Test"',
                'copyright_year = "2026"',
                "",
                "[overrides]",
                "exclude = []",
                "",
                "[overrides.paths]",
                'tombi = ["vendor/"]',
                'markdownlint = ["ignored/"]',
                'ruff = ["generated/"]',
                'oxlint = ["dist/"]',
                "",
            ]
        )
        (project / ".devbase" / "config.toml").write_text(config, encoding="utf-8")

    def _assert_generated_checks(self, taskfile: str, profiles: tuple[str, ...]) -> None:
        for profile in profiles:
            for check_id, (_component, _tool, command, _tiers) in load_profile_checks(
                profile
            ).items():
                task_name = f"dev:check-{profile}-{check_id}"
                with self.subTest(profile=profile, check=check_id):
                    block = task_block(taskfile, task_name)
                    variants = command_variants(command)
                    self.assertTrue(
                        any(variant in block for variant in variants),
                        f"{task_name} does not include command {command!r}:\n{block}",
                    )

    def test_all_profiles_render_deterministically(self) -> None:
        # node and typescript intentionally share destination paths and require
        # an explicit exclusion when selected together.
        all_profiles = tuple(profile for profile in ALL_PROFILES if profile != "typescript")
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self._write_project(project, list(all_profiles))
            first = self._sync(project)
            self.assertEqual(
                first.returncode, 0, f"stdout:\n{first.stdout}\nstderr:\n{first.stderr}"
            )
            for profile in all_profiles:
                for destination in PROFILE_TEMPLATES[profile]:
                    with self.subTest(profile=profile, destination=destination):
                        self.assertTrue(
                            (project / destination).is_file(), f"missing rendered {destination}"
                        )
            self.assertFalse((project / ".markdownlint.json").exists())

            lefthook = (project / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
            markers = ("markdownlint", "shellcheck", "ruff-check", "rustfmt", "oxlint")
            self.assertEqual(
                [lefthook.index(marker) for marker in markers],
                sorted(lefthook.index(marker) for marker in markers),
            )

            managed_taskfile = (project / ".devbase" / "taskfile.yml").read_text(encoding="utf-8")
            self._assert_generated_checks(managed_taskfile, all_profiles)

            rendered_destinations = {
                destination
                for profile in all_profiles
                for destination in PROFILE_TEMPLATES[profile]
            }
            for destination in rendered_destinations:
                path = project / destination
                self.assertNotIn(
                    "@@",
                    path.read_text(encoding="utf-8", errors="replace"),
                    f"leftover token in rendered {destination}",
                )

            snapshot = {
                path.relative_to(project).as_posix(): path.read_bytes()
                for path in project.rglob("*")
                if path.is_file()
            }
            second = self._sync(project)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertIn("No changes", second.stdout)
            after = {
                path.relative_to(project).as_posix(): path.read_bytes()
                for path in project.rglob("*")
                if path.is_file()
            }
            self.assertEqual(snapshot, after)

            license_text = (project / "LICENSE").read_text(encoding="utf-8")
            self.assertTrue(license_text.startswith("MIT License\n\n"))
            self.assertIn("Copyright (c) 2026 DevBase Test\n", license_text)
            self.assertEqual(
                tomllib.loads((project / ".ryl.toml").read_text(encoding="utf-8"))["files"]["yaml"],
                ["**/*.yaml", "**/*.yml"],
            )
            self.assertIn("vendor/", (project / "tombi.toml").read_text(encoding="utf-8"))
            markdownlint_data = json.loads(
                (project / ".markdownlint-cli2.jsonc").read_text(encoding="utf-8")
            )
            self.assertEqual(markdownlint_data["ignores"], ["ignored/"])
            self.assertIs(markdownlint_data["config"]["default"], True)
            self.assertEqual(
                tomllib.loads((project / "ruff.toml").read_text(encoding="utf-8"))[
                    "extend-exclude"
                ],
                ["generated/"],
            )
            self.assertEqual(
                json.loads((project / ".oxlintrc.json").read_text(encoding="utf-8"))[
                    "ignorePatterns"
                ],
                ["dist/"],
            )

    def test_profile_isolation(self) -> None:
        artifact_owners: dict[str, set[str]] = {}
        for profile in PROFILE_ORDER:
            for destination in PROFILE_TEMPLATES[profile]:
                artifact_owners.setdefault(destination, set()).add(profile)

        for selected in PROFILE_ORDER:
            with self.subTest(selected=selected), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp)
                self._write_project(project, ["core", selected])
                result = self._sync(project)
                self.assertEqual(
                    result.returncode, 0, f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
                )

                for destination in PROFILE_TEMPLATES["core"]:
                    self.assertTrue((project / destination).is_file())
                for destination in PROFILE_TEMPLATES[selected]:
                    self.assertTrue(
                        (project / destination).is_file(),
                        f"{selected} artifact {destination} missing",
                    )
                for destination, owners in artifact_owners.items():
                    if selected not in owners:
                        self.assertFalse(
                            (project / destination).exists(),
                            f"unselected profiles {sorted(owners)} materialized {destination} "
                            f"for selection {selected}",
                        )

                managed_taskfile = (project / ".devbase" / "taskfile.yml").read_text(
                    encoding="utf-8"
                )
                self._assert_generated_checks(managed_taskfile, ("core", selected))
                for profile in PROFILE_ORDER:
                    if profile != selected:
                        self.assertNotIn(
                            f"dev:check-{profile}-",
                            managed_taskfile,
                            f"unselected profile {profile} generated check task for selection {selected}",
                        )

                lefthook = (project / ".devbase" / "lefthook.yml").read_text(encoding="utf-8")
                selected_markers = hook_job_markers(selected)
                for profile in PROFILE_ORDER:
                    markers = hook_job_markers(profile)
                    if profile == selected:
                        for marker in markers:
                            self.assertIn(marker, lefthook)
                    else:
                        for marker in markers - selected_markers:
                            self.assertNotIn(marker, lefthook)
                for destination in (*PROFILE_TEMPLATES["core"], *PROFILE_TEMPLATES[selected]):
                    self.assertNotIn(
                        "@@",
                        (project / destination).read_text(encoding="utf-8", errors="replace"),
                        f"leftover token in rendered {destination}",
                    )


if __name__ == "__main__":
    unittest.main()
