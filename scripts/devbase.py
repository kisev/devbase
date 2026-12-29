#!/usr/bin/env python3
"""DevBase template delivery, project verification and gate measurement tool.

Standalone Python 3.12+ script using only the standard library.
"""

from __future__ import annotations

import argparse
import copy
import ctypes
import errno
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import tomllib
from contextlib import contextmanager
from dataclasses import dataclass
from fnmatch import translate
from pathlib import Path
from textwrap import indent
from typing import Any

try:
    import fcntl
except ImportError:  # pragma: no cover - used on Windows
    fcntl = None

try:
    import msvcrt
except ImportError:  # pragma: no cover - used on POSIX
    msvcrt = None

CORE_PROFILE = "core"
TIERS = ("fast", "pre-push", "full")
CONFIG_REL = "taskfile.yml"
BASE_SOURCE_URL = "https://github.com/kisev/devbase.git"
# Full commit SHAs are 40 hex chars for SHA-1 repositories and 64 for SHA-256 repositories.
FULL_COMMIT_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
MANDATORY_COMPONENTS = ("core.sync", "core.taskfile")
UV_SCHEMA = "stacks/docs/uv/uv.schema.json"
UV_LICENSE = "stacks/docs/uv/LICENSE-MIT"
UV_CHECK = "scripts/tombi_uv.py"
UV_SHA256 = "a37fe9fb7987cc0ade5abbaa77e1cf619b66fbb93a6c8754280c869e117e58c5"
UV_LICENSE_SHA256 = "1cc45f0d9906624c92d834f7890c75f1f6fc6e5216743a8a26cb089dd0ca72b3"
RUNTIME_LOCK_TIMEOUT_SECONDS = 10.0


class DevbaseError(Exception):
    """Domain error reported to the CLI user."""


@dataclass(frozen=True)
class Artifact:
    profile: str
    component: str
    source: str
    destination: str
    tool: str
    optional: bool = False
    raw: bool = False


@dataclass(frozen=True)
class ProfileCheck:
    profile: str
    check_id: str
    tool: str
    description: str
    command: str
    tiers: tuple[str, ...]
    component: str = ""
    strict_tiers: bool = False

    @property
    def key(self) -> str:
        return f"{self.profile}.{self.check_id}"

    @property
    def task_name(self) -> str:
        return f"dev:check-{self.profile}-{self.check_id}"


PROFILES = (
    "core",
    "docs",
    "shell",
    "python",
    "rust",
    "node",
    "ci",
    "security",
    "typescript",
    "go",
)
OPTIONAL_PROFILES = tuple(profile for profile in PROFILES if profile != CORE_PROFILE)
COMPONENTS = (
    "core.sync",
    "core.taskfile",
    "core.gates",
    "core.prek",
    "core.editorconfig",
    "core.license",
    "core.license-policy",
    "docs.ryl",
    "docs.tombi",
    "docs.markdownlint",
    "docs.mdformat",
    "shell.shellcheck",
    "shell.shfmt",
    "python.ruff",
    "python.ty",
    "python.uv",
    "python.pytest",
    "rust.rustfmt",
    "rust.clippy",
    "rust.nextest",
    "rust.deny",
    "node.oxlint",
    "node.oxfmt",
    "ci.actionlint",
    "ci.zizmor",
    "ci.github",
    "security.secrets",
    "security.vulnerabilities",
    "typescript.oxlint",
    "typescript.oxfmt",
    "typescript.tsc",
    "typescript.vitest",
    "go.fmt",
    "go.vet",
    "go.staticcheck",
    "go.govulncheck",
)
COMPONENT_PROFILE = {component: component.split(".", 1)[0] for component in COMPONENTS}
COMPONENT_TOOLS: dict[str, tuple[str, ...]] = {
    "core.sync": ("devbase-script",),
    "core.taskfile": ("taskfile",),
    "core.gates": ("taskfile",),
    "core.prek": ("prek",),
    "core.editorconfig": ("editorconfig",),
    "core.license": ("devbase-script",),
    "core.license-policy": ("devbase-script",),
    "docs.ryl": ("ryl",),
    "docs.tombi": ("tombi",),
    "docs.markdownlint": ("markdownlint",),
    "docs.mdformat": ("mdformat",),
    "shell.shellcheck": ("shellcheck",),
    "shell.shfmt": ("shfmt",),
    "python.ruff": ("ruff",),
    "python.ty": ("ty",),
    "python.uv": ("uv",),
    "python.pytest": ("pytest",),
    "rust.rustfmt": ("rustfmt",),
    "rust.clippy": ("clippy",),
    "rust.nextest": ("cargo-nextest",),
    "rust.deny": ("cargo-deny",),
    "node.oxlint": ("oxlint",),
    "node.oxfmt": ("oxfmt",),
    "ci.actionlint": ("actionlint",),
    "ci.zizmor": ("zizmor",),
    "ci.github": ("github-actions",),
    "security.secrets": ("gitleaks",),
    "security.vulnerabilities": ("trivy",),
    "typescript.oxlint": ("oxlint",),
    "typescript.oxfmt": ("oxfmt",),
    "typescript.tsc": ("tsc",),
    "typescript.vitest": ("vitest",),
    "go.fmt": ("go",),
    "go.vet": ("go",),
    "go.staticcheck": ("staticcheck",),
    "go.govulncheck": ("govulncheck",),
}
HOOK_CONFIG = ".pre-commit-config.yaml"
LICENSE_INPUTS = ("packs/licenses/license_policy.py", "packs/licenses/matrixseqexpl.json.gz")
CATALOG = (
    Artifact(
        "core",
        "core.editorconfig",
        "stacks/core/files/.editorconfig.tmpl",
        ".editorconfig",
        "editorconfig",
    ),
    Artifact(
        "core",
        "core.license",
        "packs/licenses/LICENSE.tmpl",
        "LICENSE",
        "devbase-script",
    ),
    Artifact(
        "docs",
        "docs.ryl",
        "stacks/docs/files/.ryl.toml.tmpl",
        ".ryl.toml",
        "ryl",
    ),
    Artifact(
        "docs",
        "docs.tombi",
        "stacks/docs/files/tombi.toml.tmpl",
        "tombi.toml",
        "tombi",
    ),
    Artifact(
        "docs",
        "docs.markdownlint",
        "stacks/docs/files/.markdownlint-cli2.jsonc.tmpl",
        ".markdownlint-cli2.jsonc",
        "markdownlint",
    ),
    Artifact(
        "docs",
        "docs.mdformat",
        "stacks/docs/files/.mdformat.toml.tmpl",
        ".mdformat.toml",
        "mdformat",
    ),
    Artifact(
        "shell",
        "shell.shellcheck",
        "stacks/shell/files/.shellcheckrc.tmpl",
        ".shellcheckrc",
        "shellcheck",
    ),
    Artifact(
        "python",
        "python.ruff",
        "stacks/python/files/ruff.toml.tmpl",
        "ruff.toml",
        "ruff",
    ),
    Artifact(
        "python",
        "python.ty",
        "stacks/python/files/ty.toml.tmpl",
        "ty.toml",
        "ty",
    ),
    Artifact(
        "rust",
        "rust.rustfmt",
        "stacks/rust/files/rustfmt.toml.tmpl",
        "rustfmt.toml",
        "rustfmt",
    ),
    Artifact(
        "rust",
        "rust.clippy",
        "stacks/rust/files/clippy.toml.tmpl",
        "clippy.toml",
        "clippy",
    ),
    Artifact(
        "rust",
        "rust.deny",
        "stacks/rust/files/deny.toml.tmpl",
        "deny.toml",
        "cargo-deny",
    ),
    Artifact(
        "node",
        "node.oxlint",
        "stacks/node/files/.oxlintrc.json.tmpl",
        ".oxlintrc.json",
        "oxlint",
    ),
    Artifact(
        "node",
        "node.oxfmt",
        "stacks/node/files/.oxfmtrc.json.tmpl",
        ".oxfmtrc.json",
        "oxfmt",
    ),
    Artifact(
        "ci",
        "ci.github",
        "stacks/ci/files/.github/workflows/devbase-fast.yml.tmpl",
        ".github/workflows/devbase-fast.yml",
        "github-actions",
    ),
    Artifact(
        "ci",
        "ci.github",
        "stacks/ci/files/.github/workflows/devbase-pre-push.yml.tmpl",
        ".github/workflows/devbase-pre-push.yml",
        "github-actions",
    ),
    Artifact(
        "ci",
        "ci.github",
        "stacks/ci/files/.github/workflows/devbase-full.yml.tmpl",
        ".github/workflows/devbase-full.yml",
        "github-actions",
    ),
    Artifact(
        "ci",
        "ci.github",
        "stacks/ci/files/.github/workflows/devbase-security.yml.tmpl",
        ".github/workflows/devbase-security.yml",
        "github-actions",
    ),
    Artifact(
        "ci",
        "ci.github",
        "stacks/ci/files/.github/workflows/devbase-docs-site.yml.tmpl",
        ".github/workflows/devbase-docs-site.yml",
        "github-actions",
    ),
    Artifact(
        "ci",
        "ci.github",
        "stacks/ci/files/.github/actions/devbase-setup/action.yml.tmpl",
        ".github/actions/devbase-setup/action.yml",
        "github-actions",
    ),
    Artifact(
        "typescript",
        "typescript.oxlint",
        "stacks/typescript/files/.oxlintrc.json.tmpl",
        ".oxlintrc.json",
        "oxlint",
    ),
    Artifact(
        "typescript",
        "typescript.oxfmt",
        "stacks/typescript/files/.oxfmtrc.json.tmpl",
        ".oxfmtrc.json",
        "oxfmt",
    ),
)
ALL_TOOLS = frozenset(tool for tools in COMPONENT_TOOLS.values() for tool in tools)
OPTIONAL_TOOLS = frozenset(artifact.tool for artifact in CATALOG if artifact.optional)
REQUIRED_TOOLS = ALL_TOOLS - OPTIONAL_TOOLS


# ---------------------------------------------------------------------------
# Configuration


def _str_list(value: Any, name: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise DevbaseError(f"{name} must be an array of strings")
    return list(value)


def _normalize_config(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise DevbaseError("config root must be a mapping")
    devbase = raw.get("devbase")
    if not isinstance(devbase, dict):
        raise DevbaseError("[devbase] table is required")

    if "profiles" in devbase and "presets" in devbase:
        raise DevbaseError("choose either DEVBASE_PROFILES or DEVBASE_PRESETS")
    selector = "presets" if "presets" in devbase else "profiles"
    profiles = _str_list(devbase.get(selector, [CORE_PROFILE]), f"devbase.{selector}")
    components = _str_list(devbase.get("components", []), "devbase.components")
    exclude_components = _str_list(
        devbase.get("exclude_components", []), "devbase.exclude_components"
    )
    overrides_raw = raw.get("overrides", {})
    if not isinstance(overrides_raw, dict):
        raise DevbaseError("[overrides] must be a mapping")
    exclude = _str_list(overrides_raw.get("exclude", []), "overrides.exclude")
    excluded_tools = _str_list(overrides_raw.get("excluded_tools", []), "overrides.excluded_tools")

    paths_raw = overrides_raw.get("paths", {})
    if not isinstance(paths_raw, dict):
        raise DevbaseError("[overrides.paths] must be a mapping")
    paths: dict[str, list[str]] = {}
    for key, value in paths_raw.items():
        if not isinstance(key, str):
            raise DevbaseError("overrides.paths keys must be strings")
        paths[key] = _str_list(value, f"overrides.paths.{key}")

    cfg: dict[str, Any] = {
        "devbase": {
            selector: profiles,
            "components": components,
            "exclude_components": exclude_components,
        },
        "overrides": {
            "exclude": exclude,
            "excluded_tools": excluded_tools,
            "paths": paths,
        },
    }
    owned = _str_list(
        overrides_raw.get("project_owned_configs", []), "overrides.project_owned_configs"
    )
    if owned:
        if owned != ["tombi.toml"]:
            raise DevbaseError('overrides.project_owned_configs only supports ["tombi.toml"]')
        cfg["overrides"]["project_owned_configs"] = owned
    targets = _str_list(overrides_raw.get("tombi_uv", []), "overrides.tombi_uv")
    if targets:
        for name in targets:
            path = Path(name)
            if (
                path.name != "pyproject.toml"
                or path.is_absolute()
                or path.as_posix() != name
                or ".." in path.parts
                or re.search(r"[\x00-\x1f\x7f\\:*?{}\[\]]", name)
            ):
                raise DevbaseError(f"overrides.tombi_uv: expected an exact relative path: {name!r}")
        if len(set(targets)) != len(targets):
            raise DevbaseError("overrides.tombi_uv: duplicate path")
        cfg["overrides"]["tombi_uv"] = targets
    for key, value in raw.items():
        if key not in ("devbase", "overrides"):
            cfg[key] = copy.deepcopy(value)
    return cfg


def taskfile_data(path: Path) -> dict[str, Any]:
    """Use Task's own YAML support, without evaluating project tasks or loading includes."""
    if data := os.environ.get("DEVBASE_ROOT_JSON"):
        return json.loads(data)
    if path.name == CONFIG_REL:
        candidates = [
            p
            for p in path.parent.iterdir()
            if p.name in ("taskfile.yml", "Taskfile.yml", "taskfile.yaml", "Taskfile.yaml")
        ]
        if len(candidates) != 1:
            raise DevbaseError("expected one root Taskfile")
        path = candidates[0]
    if not path.is_file() or path.is_symlink():
        raise DevbaseError(f"missing or unsafe Taskfile: {path}")
    reader = {
        "version": "3",
        "vars": {"INPUT": {"sh": 'cat "$INPUT_FILE"'}},
        "tasks": {"read": {"cmds": ["echo {{.INPUT | fromYaml | toJson | shellQuote}}"]}},
    }
    result = subprocess.run(
        ["task", "--offline", "-s", "-t", "-", "read"],
        input=json.dumps(reader),
        cwd=path.parent,
        text=True,
        capture_output=True,
        env={**os.environ, "INPUT_FILE": str(path.resolve())},
    )
    if result.returncode:
        raise DevbaseError(f"cannot read {path}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def load_config(path: str | Path) -> dict[str, Any]:
    return taskfile_config(taskfile_data(Path(path)))


def taskfile_config(root: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(root, dict) or not isinstance(root.get("vars", {}), dict):
        raise DevbaseError("invalid root Taskfile or vars")
    variables = root.get("vars", {})

    def mapping(name: str) -> dict[str, Any]:
        value = variables.get(name, {})
        if isinstance(value, dict) and set(value) == {"map"}:
            value = value["map"]
        if not isinstance(value, dict):
            raise DevbaseError(f"{name} must be a Task map")
        return value

    return validate_config(
        {
            "devbase": {
                name: variables["DEVBASE_" + name.upper()]
                for name in ("profiles", "presets", "components", "exclude_components")
                if "DEVBASE_" + name.upper() in variables
            },
            "license": mapping("DEVBASE_LICENSE"),
            "overrides": mapping("DEVBASE_OVERRIDES"),
            "publish_ci": variables.get("DEVBASE_PUBLISH_CI") in (True, "true"),
        }
    )


def validate_config(
    config: dict[str, Any], source_root: str | Path | None = None
) -> dict[str, Any]:
    del source_root
    cfg = _normalize_config(config)
    unknown_profiles = [p for p in _selected_profiles(cfg) if p not in PROFILES]
    if unknown_profiles:
        names = ", ".join(unknown_profiles)
        kind = "preset" if "presets" in cfg["devbase"] else "profile"
        raise DevbaseError(f"unknown {kind}{'s' if len(unknown_profiles) > 1 else ''}: {names}")

    declared_components = cfg["devbase"]["components"] + cfg["devbase"]["exclude_components"]
    unknown_components = list(
        dict.fromkeys(
            component for component in declared_components if component not in COMPONENT_PROFILE
        )
    )
    if unknown_components:
        names = ", ".join(unknown_components)
        raise DevbaseError(
            f"unknown component: {names}"
            if len(unknown_components) == 1
            else f"unknown components: {names}"
        )

    mandatory_excluded = list(
        dict.fromkeys(
            component
            for component in cfg["devbase"]["exclude_components"]
            if component in MANDATORY_COMPONENTS
        )
    )
    if mandatory_excluded:
        names = ", ".join(mandatory_excluded)
        raise DevbaseError(
            f"cannot exclude mandatory component: {names}"
            if len(mandatory_excluded) == 1
            else f"cannot exclude mandatory components: {names}"
        )

    for tool in cfg["overrides"]["excluded_tools"]:
        if tool not in ALL_TOOLS:
            raise DevbaseError(f"unknown tool in excluded_tools: {tool}")
        if tool in REQUIRED_TOOLS:
            raise DevbaseError(f"cannot exclude required tool: {tool}")
    _validate_destination_collisions(cfg)
    owned = cfg["overrides"].get("project_owned_configs")
    if owned and "docs.tombi" not in _compute_effective_components(cfg):
        raise DevbaseError("project_owned_configs: tombi.toml requires docs.tombi")
    if cfg["overrides"].get("tombi_uv") and "docs.tombi" not in _compute_effective_components(cfg):
        raise DevbaseError("overrides.tombi_uv requires docs.tombi")
    return cfg


def _check_project_configs(project: Path, config: dict[str, Any]) -> None:
    for name in config["overrides"].get("project_owned_configs", []):
        path = project / name
        if path.is_symlink() or not path.is_file():
            raise DevbaseError(f"project_owned_configs: expected a regular file: {name}")
        _validate_settings(_project_path(project, name))


def _selected_profiles(cfg: dict[str, Any]) -> list[str]:
    selection = cfg["devbase"]
    if "presets" in selection:
        return selection["presets"]
    return [CORE_PROFILE, *selection["profiles"]]


def canonical_profiles(config: dict[str, Any], source_root: str | Path | None = None) -> list[str]:
    del source_root
    cfg = _normalize_config(config)
    selected = _selected_profiles(cfg)
    return [profile for profile in PROFILES if profile in selected]


def _compute_effective_components(cfg: dict[str, Any]) -> list[str]:
    profiles = _selected_profiles(cfg)
    excluded_components = set(cfg["devbase"]["exclude_components"])
    excluded_tools = set(cfg["overrides"]["excluded_tools"])
    selected = set(MANDATORY_COMPONENTS)
    for component in COMPONENTS:
        if COMPONENT_PROFILE[component] in profiles:
            selected.add(component)
    selected.update(cfg["devbase"]["components"])
    selected -= excluded_components
    for component in list(selected):
        tools = COMPONENT_TOOLS[component]
        if tools and all(tool in excluded_tools for tool in tools):
            selected.discard(component)
    return [component for component in COMPONENTS if component in selected]


def _validate_destination_collisions(cfg: dict[str, Any]) -> None:
    selected = set(_compute_effective_components(cfg))
    excluded_tools = set(cfg["overrides"]["excluded_tools"])
    owners: dict[str, list[str]] = {}
    for artifact in CATALOG:
        if artifact.component not in selected:
            continue
        if artifact.tool in excluded_tools:
            continue
        components = owners.setdefault(artifact.destination, [])
        if artifact.component not in components:
            components.append(artifact.component)
    collisions = [
        (destination, components)
        for destination, components in sorted(owners.items())
        if len(components) > 1
    ]
    if collisions:
        details = "; ".join(
            f"duplicate destination {destination} owned by {', '.join(components)}"
            for destination, components in collisions
        )
        raise DevbaseError(
            f"destination collision: {details}; exclude one conflicting component with "
            "devbase.exclude_components"
        )


def effective_components(
    config: dict[str, Any], source_root: str | Path | None = None
) -> list[str]:
    del source_root
    cfg = validate_config(config)
    return _compute_effective_components(cfg)


def _represented_profiles(components: list[str]) -> list[str]:
    represented = {COMPONENT_PROFILE[component] for component in components}
    return [profile for profile in PROFILES if profile in represented]


def load_profile_checks(
    source: Path,
    profiles: list[str] | None,
    config: dict[str, Any],
) -> list[ProfileCheck]:
    del profiles  # Effective component selection is derived from config.
    cfg = validate_config(config)
    effective = _compute_effective_components(cfg)
    selected_components = set(effective)
    excluded = set(cfg["overrides"]["excluded_tools"])
    checks: list[ProfileCheck] = []
    seen_ids: set[tuple[str, str]] = set()
    for profile in _represented_profiles(effective):
        relative = f"stacks/{profile}/checks.toml"
        checks_path = source / relative
        if not checks_path.is_file():
            raise DevbaseError(f"missing profile checks file for profile {profile}: {relative}")
        try:
            data = tomllib.loads(checks_path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
            raise DevbaseError(f"invalid profile checks {relative}: {exc}") from exc
        raw_checks = data.get("checks")
        if not isinstance(raw_checks, list) or not raw_checks:
            raise DevbaseError(
                f"invalid profile checks {relative}: [[checks]] must be a non-empty array of tables"
            )
        for index, raw in enumerate(raw_checks):
            where = f"{relative} checks[{index}]"
            if not isinstance(raw, dict):
                raise DevbaseError(f"invalid profile checks {where}: entry must be a table")
            for field_name in ("id", "component", "tool", "description", "command"):
                value = raw.get(field_name)
                if not isinstance(value, str) or not value.strip():
                    raise DevbaseError(
                        f"invalid profile checks {where}: '{field_name}' must be a non-empty string"
                    )
            component = raw["component"]
            if component not in COMPONENT_PROFILE:
                raise DevbaseError(
                    f"invalid profile checks {where}: unknown component '{component}'"
                )
            if COMPONENT_PROFILE[component] != profile:
                raise DevbaseError(
                    f"invalid profile checks {where}: component '{component}' does not belong "
                    f"to profile {profile}"
                )
            raw_tiers = raw.get("tiers")
            if (
                not isinstance(raw_tiers, list)
                or not raw_tiers
                or not all(isinstance(tier, str) for tier in raw_tiers)
            ):
                raise DevbaseError(
                    f"invalid profile checks {where}: 'tiers' must be a non-empty array of strings"
                )
            invalid_tiers = [tier for tier in raw_tiers if tier not in TIERS]
            if invalid_tiers:
                raise DevbaseError(
                    f"invalid profile checks {where}: unknown tier(s) {', '.join(invalid_tiers)}; "
                    f"valid tiers are {', '.join(TIERS)}"
                )
            if len(set(raw_tiers)) != len(raw_tiers):
                raise DevbaseError(f"invalid profile checks {where}: duplicate tier in 'tiers'")
            strict_tiers = raw.get("strict_tiers", False)
            if not isinstance(strict_tiers, bool):
                raise DevbaseError(
                    f"invalid profile checks {where}: 'strict_tiers' must be a boolean"
                )
            check_id = raw["id"]
            tool = raw["tool"]
            if component not in selected_components:
                continue
            if tool in excluded:
                # Required tools are rejected by validate_config; only optional ones reach here.
                continue
            if (profile, check_id) in seen_ids:
                raise DevbaseError(
                    f"invalid profile checks {where}: duplicate check id '{check_id}' for profile {profile}"
                )
            seen_ids.add((profile, check_id))
            checks.append(
                ProfileCheck(
                    profile=profile,
                    check_id=check_id,
                    tool=tool,
                    description=raw["description"],
                    command=raw["command"],
                    tiers=tuple(raw_tiers),
                    component=component,
                    strict_tiers=strict_tiers,
                )
            )
    return checks


def resolve_source(project: Path, override: str | None) -> Path:
    source = Path(override).resolve() if override else project
    if not (source / "scripts/devbase.py").is_file():
        raise DevbaseError("missing DevBase source, use task dev:setup")
    return source


def validate_ci_execution(devbase_override: str | None, command: str, remote: bool) -> None:
    if not os.environ.get("CI") or command in ("check-shfmt", "component-enabled"):
        return
    source_env = os.environ.get("DEVBASE_SOURCE") or ""
    taskfile_env = os.environ.get("DEVBASE_TASKFILE") or ""
    if not source_env or not taskfile_env:
        raise DevbaseError("CI requires a verified DEVBASE_SOURCE and DEVBASE_TASKFILE pair")
    if "://" in source_env or "://" in taskfile_env:
        raise DevbaseError("CI requires local DEVBASE_SOURCE and DEVBASE_TASKFILE paths")
    try:
        source = Path(source_env).expanduser().resolve()
        expected = source / "remote/taskfile.yml"
        pair_matches = (
            Path(taskfile_env).expanduser().resolve() == expected
            and source.is_dir()
            and not expected.is_symlink()
            and expected.is_file()
        )
    except (OSError, RuntimeError):
        pair_matches = False
    if not pair_matches:
        raise DevbaseError("DEVBASE_TASKFILE must match DEVBASE_SOURCE/remote/taskfile.yml")
    if command == "setup":
        raise DevbaseError("CI setup is disabled; run dev:setup locally")
    if remote:
        raise DevbaseError("CI does not allow --remote; use --devbase with the verified CI pair")
    if not devbase_override:
        raise DevbaseError("CI requires --devbase matching DEVBASE_SOURCE")
    try:
        supplied = Path(devbase_override).expanduser().resolve()
    except (OSError, RuntimeError):
        supplied = None
    if supplied != source:
        raise DevbaseError("--devbase must match DEVBASE_SOURCE in CI")


# ---------------------------------------------------------------------------
# Rendering and catalog


PLACEHOLDER_RE = re.compile(r"@@[^@\n]*@@")


def _patterns_for(config: dict[str, Any], tool: str) -> list[str]:
    global_exclude = config["overrides"]["exclude"]
    tool_paths = config["overrides"]["paths"].get(tool, [])
    return list(global_exclude) + list(tool_paths)


def render_hooks(source: Path, components: list[str], config: dict[str, Any] | None = None) -> str:
    """Compose the initial project-owned configuration from the selected local jobs."""
    jobs = []
    for component in components:
        snippet = source / "templates/hooks" / f"{component}.yml"
        if not snippet.is_file():
            continue
        text = snippet.read_text(encoding="utf-8")
        if component == "shell.shfmt":
            exclusions = [r"(^|/)\.(git|agents)/"]
            for pattern in _patterns_for(config, "shfmt") if config else []:
                exclusions.append(_shfmt_regex(pattern))
            text = text.replace('"@@SHFMT_EXCLUDE@@"', json.dumps("|".join(exclusions)))
        jobs.append(indent(text, "      "))
    if not jobs:
        return ""
    return (
        "default_install_hook_types: [pre-commit]\n"
        "default_stages: [pre-commit]\n"
        "repos:\n  - repo: local\n    hooks:\n" + "".join(jobs)
    )


def _resolve_config_value(config: dict[str, Any], path: str, token: str, source_name: str) -> str:
    current: Any = config
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise DevbaseError(
                f"missing config path '{path}' for placeholder {token} in {source_name}"
            )
        current = current[part]
    if isinstance(current, str):
        return current
    if isinstance(current, bool):
        return "true" if current else "false"
    if isinstance(current, (int, float)):
        return str(current)
    raise DevbaseError(
        f"config path '{path}' for placeholder {token} in {source_name} must be a scalar value"
    )


def render_template(
    text: str,
    source_name: str,
    config: dict[str, Any],
) -> str:
    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        if token == "@@CI_SETUP@@":
            if config.get("publish_ci") is True:
                return "$/.github/actions/devbase-setup"
            return (
                "./.github/actions/devbase-setup  # zizmor: ignore[self-repository] "
                "actionlint 1.7.12 lacks $/ support"
            )
        config_match = re.fullmatch(r"@@CONFIG:([^@\n]+)@@", token)
        if config_match:
            return _resolve_config_value(config, config_match.group(1), token, source_name)
        json_match = re.fullmatch(r"@@IGNORE_JSON:([A-Za-z0-9_-]+)@@", token)
        if json_match:
            patterns = _patterns_for(config, json_match.group(1))
            return ", ".join(json.dumps(pattern) for pattern in patterns)
        toml_suffix_match = re.fullmatch(r"@@IGNORE_TOML_SUFFIX:([A-Za-z0-9_-]+)@@", token)
        if toml_suffix_match:
            patterns = _patterns_for(config, toml_suffix_match.group(1))
            if not patterns:
                return ""
            return ", " + ", ".join(json.dumps(pattern) for pattern in patterns)
        toml_match = re.fullmatch(r"@@IGNORE_TOML:([A-Za-z0-9_-]+)@@", token)
        if toml_match:
            patterns = _patterns_for(config, toml_match.group(1))
            return ", ".join(json.dumps(pattern) for pattern in patterns)
        raise DevbaseError(f"unknown placeholder {token} in {source_name}")

    return PLACEHOLDER_RE.sub(replace, text)


def build_desired(
    project: Path,
    source: Path,
    config: dict[str, Any],
    profiles: list[str] | None,
) -> dict[str, dict[str, Any]]:
    del profiles
    components = effective_components(config)
    _check_project_configs(project, config)
    if config["overrides"].get("tombi_uv"):
        tools = tomllib.loads((source / "core/tools.toml").read_text())
        if tools["tools"].get("uv") != "0.14.0":
            raise DevbaseError("tombi_uv: review schema and MIT notice for the new uv pin")
        for name, digest in ((UV_SCHEMA, UV_SHA256), (UV_LICENSE, UV_LICENSE_SHA256)):
            path = source / name
            if (
                path.resolve() != path
                or not path.is_file()
                or hashlib.sha256(path.read_bytes()).hexdigest() != digest
            ):
                raise DevbaseError(f"tombi_uv: missing or invalid {name}")
    selected_components = set(components)
    excluded = set(config["overrides"]["excluded_tools"])
    desired: dict[str, dict[str, Any]] = {}
    for artifact in CATALOG:
        if artifact.component not in selected_components:
            continue
        if artifact.destination in config["overrides"].get("project_owned_configs", []):
            continue
        if artifact.tool in excluded:
            # Required tools are rejected by validate_config; only optional ones reach here.
            continue
        source_path = source / artifact.source
        if not source_path.is_file():
            raise DevbaseError(f"missing source artifact: {artifact.source}")
        if artifact.raw:
            content = source_path.read_bytes()
        else:
            try:
                template_text = source_path.read_bytes().decode("utf-8")
            except UnicodeDecodeError as exc:
                raise DevbaseError(f"template is not valid UTF-8: {artifact.source}") from exc
            rendered = render_template(
                template_text,
                artifact.source,
                config,
            )
            content = rendered.encode("utf-8")
        if artifact.destination in desired:
            existing = desired[artifact.destination]["artifact"]
            if existing.component != artifact.component:
                raise DevbaseError(
                    f"destination collision: duplicate destination {artifact.destination} "
                    f"owned by {existing.component}, {artifact.component}; exclude one "
                    "conflicting component with devbase.exclude_components"
                )
            raise DevbaseError(
                f"duplicate destination in catalog: {artifact.destination} "
                f"(component {artifact.component})"
            )
        desired[artifact.destination] = {
            "artifact": artifact,
            "content": content,
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    return desired


def runtime_inputs(source: Path) -> list[str]:
    """One shared runtime per reviewed include, independent of consumer settings."""
    inputs = {
        "scripts/devbase.py",
        "core/tools.toml",
        *LICENSE_INPUTS,
        UV_CHECK,
        UV_SCHEMA,
        UV_LICENSE,
        "stacks/docs/uv/README.md",
    }
    inputs.update(item.source for item in CATALOG)
    inputs.update(f"stacks/{profile}/checks.toml" for profile in PROFILES)
    inputs.update(
        path.relative_to(source).as_posix() for path in (source / "templates/hooks").glob("*.yml")
    )
    return sorted(inputs)


def runtime_fingerprint(source: Path) -> str:
    return _fingerprint(source, runtime_inputs(source))


def verify_runtime(source: Path) -> None:
    digest = runtime_fingerprint(source)
    if f'fingerprint = "{digest}"' not in (source / "remote/taskfile.yml").read_text():
        raise DevbaseError(f"DevBase runtime mismatch: reviewed include must pin {digest}")


def _fingerprint(source: Path, inputs: list[str]) -> str:
    digest = hashlib.sha256()
    for name in inputs:
        path = source / name
        try:
            if path.resolve() != path or not path.is_file():
                raise DevbaseError(f"missing or unsafe source artifact: {name}")
            content = path.read_bytes()
        except DevbaseError:
            raise
        except (OSError, RuntimeError) as exc:
            raise DevbaseError(f"cannot read fingerprint input {path}: {exc}") from exc
        digest.update(f"{name}\0{hashlib.sha256(content).hexdigest()}\n".encode())
    return digest.hexdigest()


def _runtime_inventory(
    root: Path,
) -> tuple[os.stat_result, dict[str, os.stat_result], set[str], set[str]] | None:
    """Enumerate a runtime without suppressing path, stat, or directory-read errors."""
    try:
        root_info = root.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise DevbaseError(f"cannot inspect runtime cache entry {root}: {exc}") from exc

    files: dict[str, os.stat_result] = {}
    directories: set[str] = set()
    unsupported: set[str] = set()
    if not stat.S_ISDIR(root_info.st_mode):
        unsupported.add(".")
        return root_info, files, directories, unsupported

    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            with os.scandir(directory) as entries:
                children = list(entries)
        except OSError as exc:
            raise DevbaseError(
                f"cannot enumerate runtime cache directory {directory}: {exc}"
            ) from exc
        for entry in children:
            path = Path(entry.path)
            relative = path.relative_to(root).as_posix()
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError as exc:
                raise DevbaseError(f"cannot inspect runtime cache entry {path}: {exc}") from exc
            if stat.S_ISDIR(info.st_mode):
                directories.add(relative)
                pending.append(path)
            elif stat.S_ISREG(info.st_mode):
                files[relative] = info
            else:
                unsupported.add(relative)
    return root_info, files, directories, unsupported


def _runtime_expected_dirs(inputs: list[str]) -> set[str]:
    directories: set[str] = set()
    for name in inputs:
        parts = name.split("/")[:-1]
        directories.update("/".join(parts[:index]) for index in range(1, len(parts) + 1))
    return directories


def _cache_matches(root: Path, inputs: list[str], fingerprint: str) -> bool:
    inventory = _runtime_inventory(root)
    if inventory is None:
        return False
    info, files, directories, unsupported = inventory
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_mode & 0o077
        or info.st_uid != os.getuid()
        or unsupported
        or any(entry.st_nlink != 1 for entry in files.values())
        or set(files) != set(inputs)
        or directories != _runtime_expected_dirs(inputs)
    ):
        return False
    try:
        actual = _fingerprint(root, inputs)
    except DevbaseError as exc:
        raise DevbaseError(f"cannot fingerprint runtime cache entry {root}: {exc}") from exc
    except OSError as exc:
        raise DevbaseError(f"cannot fingerprint runtime cache entry {root}: {exc}") from exc
    return actual == fingerprint


def _runtime_record_known(root: Path, inputs: list[str]) -> bool:
    """Return whether an invalid entry contains only the expected ordinary files."""
    inventory = _runtime_inventory(root)
    if inventory is None:
        return False
    info, files, directories, unsupported = inventory
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or info.st_mode & 0o077
        or unsupported
        or any(entry.st_nlink != 1 for entry in files.values())
    ):
        return False
    # A missing known file is repairable. Unexpected files/directories and
    # links are not: their ownership cannot be inferred by the cache.
    return set(files) <= set(inputs) and directories <= _runtime_expected_dirs(inputs)


@contextmanager
def _runtime_key_lock(parent: Path, digest: str):
    """Serialize cooperating publishers without age-based stale-lock removal."""
    lock_path = parent / f".{digest}.lock"
    flags = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(lock_path, flags, 0o600)
    except OSError as exc:
        raise DevbaseError(f"cannot lock DevBase runtime cache key: {exc}") from exc
    locked = False
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
        ):
            raise DevbaseError(f"unsafe runtime lock: {lock_path}")
        deadline = time.monotonic() + RUNTIME_LOCK_TIMEOUT_SECONDS
        if fcntl is not None:
            while True:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked = True
                    break
                except BlockingIOError as exc:
                    if time.monotonic() >= deadline:
                        raise DevbaseError(
                            f"timed out waiting for DevBase runtime lock: {lock_path}"
                        ) from exc
                    time.sleep(0.05)
        elif msvcrt is not None:  # pragma: no cover - Windows
            msvcrt_api: Any = msvcrt
            if info.st_size == 0:
                os.write(descriptor, b"\0")
            while True:
                try:
                    os.lseek(descriptor, 0, os.SEEK_SET)
                    msvcrt_api.locking(descriptor, msvcrt_api.LK_NBLCK, 1)
                    locked = True
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EACCES, errno.EDEADLK):
                        raise
                    if time.monotonic() >= deadline:
                        raise DevbaseError(
                            f"timed out waiting for DevBase runtime lock: {lock_path}"
                        ) from exc
                    time.sleep(0.05)
        else:  # pragma: no cover - unsupported platform
            raise DevbaseError("runtime cache locking is unsupported on this platform")
        yield
    finally:
        try:
            if locked:
                if fcntl is not None:
                    fcntl.flock(descriptor, fcntl.LOCK_UN)
                elif msvcrt is not None:  # pragma: no cover - Windows
                    os.lseek(descriptor, 0, os.SEEK_SET)
                    msvcrt_api: Any = msvcrt
                    msvcrt_api.locking(descriptor, msvcrt_api.LK_UNLCK, 1)
        finally:
            os.close(descriptor)


def _exchange_runtime_paths(left: Path, right: Path) -> None:
    """Atomically exchange two sibling directories, failing before mutation if unsupported."""
    if sys.platform != "linux":
        raise DevbaseError("atomic runtime recovery is unsupported on this platform")
    try:
        renameat2 = ctypes.CDLL(None, use_errno=True).renameat2
    except (AttributeError, OSError) as exc:
        raise DevbaseError("atomic runtime recovery is unavailable on this filesystem") from exc
    renameat2.argtypes = (
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    )
    renameat2.restype = ctypes.c_int
    result = renameat2(
        -100,
        os.fsencode(left),
        -100,
        os.fsencode(right),
        2,  # RENAME_EXCHANGE
    )
    if result:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(right))


def _publish_runtime(
    project: Path, source: Path, inputs: list[str], commit: str, fingerprint: str, *, restore: bool
) -> None:
    # Match the remote entrypoint even when Task uses private temporary caches.
    home = os.environ.get("DEVBASE_ORIGINAL_CACHE_HOME") or os.environ.get("XDG_CACHE_HOME")
    cache = Path(home or Path.home() / ".cache") / "devbase"
    parent = cache / commit
    target = parent / fingerprint
    if target.resolve() != target or target.is_relative_to(project):
        raise DevbaseError("unsafe DevBase cache path: use an external absolute XDG_CACHE_HOME")
    for directory in (cache, parent):
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if (
            directory.is_symlink()
            or directory.resolve() != directory
            or directory.stat().st_mode & 0o077
            or directory.stat().st_uid != os.getuid()
        ):
            raise DevbaseError(f"expected a private DevBase cache: {directory}")
    with _runtime_key_lock(parent, fingerprint):
        if _cache_matches(target, inputs, fingerprint):
            return
        try:
            target.lstat()
            target_exists = True
        except FileNotFoundError:
            target_exists = False
        except OSError as exc:
            raise DevbaseError(f"cannot inspect runtime cache entry {target}: {exc}") from exc
        if target_exists and not restore:
            raise DevbaseError("invalid DevBase runtime: run task dev:setup")
        if target_exists:
            try:
                known_record = _runtime_record_known(target, inputs)
            except DevbaseError as exc:
                raise DevbaseError(
                    f"cannot safely inventory damaged runtime {target}: {exc}"
                ) from exc
            if not known_record:
                raise DevbaseError(
                    f"refusing to replace DevBase runtime with unknown or unsafe content: {target}"
                )
        with tempfile.TemporaryDirectory(dir=parent, prefix=f".{fingerprint}.") as tmp:
            staging = Path(tmp) / "runtime"
            staging.mkdir(mode=0o700)
            for name in inputs:
                path = staging / name
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                shutil.copyfile(source / name, path)
            if not _cache_matches(staging, inputs, fingerprint):
                raise DevbaseError("runtime changed during setup")
            if target_exists:
                try:
                    _exchange_runtime_paths(staging, target)
                except OSError:
                    # A test hook or interrupted caller may report an error after the
                    # exchange. Success is safe only when the target is fully verified.
                    if _cache_matches(target, inputs, fingerprint):
                        return
                    raise
                except DevbaseError:
                    if _cache_matches(target, inputs, fingerprint):
                        return
                    raise
                if not _cache_matches(target, inputs, fingerprint):
                    raise DevbaseError(
                        f"published DevBase runtime failed verification and was left in place: {target}"
                    )
            else:
                try:
                    staging.rename(target)
                except OSError:
                    if _cache_matches(target, inputs, fingerprint):
                        return
                    raise
            if not _cache_matches(target, inputs, fingerprint):
                raise DevbaseError("runtime changed during setup")


def resolve_source_commit(source: Path, ref: str | None = None) -> str:
    target = f"{ref}^{{commit}}" if ref else "HEAD^{commit}"
    try:
        proc = subprocess.run(
            ["git", "-C", str(source), "rev-parse", "--verify", "--quiet", target],
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise DevbaseError(f"cannot run git in DevBase source {source}: {exc}") from exc
    commit = proc.stdout.strip()
    if proc.returncode != 0 or not commit:
        detail = proc.stderr.strip() or "not a git checkout with a resolvable commit"
        if ref:
            raise DevbaseError(
                f"cannot resolve commit for ref {ref!r} in DevBase source {source}: {detail}"
            )
        raise DevbaseError(f"cannot resolve full commit SHA for DevBase source {source}: {detail}")
    if not FULL_COMMIT_RE.fullmatch(commit):
        raise DevbaseError(
            f"resolved commit is not a full 40-character lowercase commit SHA "
            f"(or 64-character for SHA-256): {commit!r}"
        )
    return commit


def verify_expected_source(
    source: Path,
    expected_commit: str | None,
    expected_include_sha256: str | None,
    *,
    required: bool,
) -> None:
    if expected_commit is None and expected_include_sha256 is None:
        if required:
            raise DevbaseError(
                "Remote apply requires a verified target commit and include digest; "
                "review the include checksum and set DEVBASE_COMMIT or use a verified local input"
            )
        return
    if not isinstance(expected_commit, str) or not FULL_COMMIT_RE.fullmatch(expected_commit):
        raise DevbaseError("Invalid verified target commit")
    if not isinstance(expected_include_sha256, str) or not re.fullmatch(
        r"[0-9a-f]{64}", expected_include_sha256
    ):
        raise DevbaseError("Invalid verified include digest")
    include = source / "remote/taskfile.yml"
    if include.is_symlink() or not include.is_file():
        raise DevbaseError("Missing or unsafe DevBase include in target checkout")
    actual_digest = hashlib.sha256(include.read_bytes()).hexdigest()
    if actual_digest != expected_include_sha256:
        raise DevbaseError("DevBase target include digest mismatch; review the include checksum")
    if resolve_source_commit(source) != expected_commit:
        raise DevbaseError("DevBase source commit does not match the verified target")


def _project_path(project: Path, destination: str) -> Path:
    path = project / destination
    for parent in path.parents:
        if parent == project:
            break
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise DevbaseError(f"unsafe project destination: {destination}")
    if (
        path.is_symlink()
        or path.resolve() != path
        or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1))
    ):
        raise DevbaseError(f"unsafe project destination: {destination}")
    return path


def _recoverable(project: Path, name: str, path: Path) -> bool:
    """Compare actual bytes, including edits hidden by filters or index flags."""

    def git(*args: str, allowed=(0,)) -> str:
        result = subprocess.run(
            ["git", "--no-optional-locks", *args],
            cwd=project,
            text=True,
            capture_output=True,
            env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
        )
        if result.returncode not in allowed:
            raise DevbaseError(f"{name}: Git cannot verify destination: {result.stderr.strip()}")
        return result.stdout.strip()

    if git("rev-parse", "--show-prefix"):
        raise DevbaseError(f"{name}: expected the Git worktree root")
    index = git("ls-files", "--stage", "--", name)
    head = git("rev-parse", "--verify", "--quiet", "HEAD", allowed=(0, 1))
    tree = git("ls-tree", head, "--", name) if head else ""
    if not path.exists():
        return not (index or tree or git("check-ignore", "--", name, allowed=(0, 1)))
    if not tree or not index or "\n" in index:
        return False
    mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
    blob = git("hash-object", "--no-filters", "--", name)
    return index == f"{mode} {blob} 0\t{name}" and tree == f"{mode} blob {blob}\t{name}"


def _validate_settings(path: Path) -> None:
    try:
        if path.suffix == ".toml":
            tomllib.loads(path.read_text(encoding="utf-8"))
        # Oxc accepts comments even in .json files. Its own checks validate those settings.
    except ValueError as exc:
        raise DevbaseError(f"invalid {path.name}: {exc}") from exc


def _required_tools(components: list[str], hooks: str) -> list[str]:
    """Translate catalog categories to executables. License providers remain advisory."""
    tools = {"git", "task", "python3"}
    if hooks:
        tools.add("prek")
    binaries = {
        "devbase-script": (),
        "taskfile": (),
        "editorconfig": (),
        "github-actions": (),
        "prek": ("prek", "gitleaks"),
        "markdownlint": ("node", "markdownlint-cli2"),
        "oxlint": ("node", "oxlint"),
        "oxfmt": ("node", "oxfmt"),
        "tsc": ("node", "tsc"),
        "vitest": ("node", "vitest"),
        "staticcheck": ("go", "staticcheck"),
        "govulncheck": ("go", "govulncheck"),
        "pytest": ("uv",),
        "rustfmt": ("cargo", "cargo-fmt", "rustfmt"),
        "clippy": ("cargo", "cargo-clippy"),
        "cargo-nextest": ("cargo", "cargo-nextest"),
        "cargo-deny": ("cargo", "cargo-deny"),
    }
    for component in components:
        for tool in COMPONENT_TOOLS[component]:
            tools.update(binaries.get(tool, (tool,)))
    if "go.fmt" in components:
        tools.add("gofmt")
    return sorted(tools)


def delivery_plan(
    project: Path, source: Path, config: dict[str, Any], *, setup=False, check=False, preview=False
) -> dict[str, bytes]:
    desired = build_desired(project, source, config, None)
    components = effective_components(config)
    hooks = render_hooks(source, components, config)
    if hooks:
        desired[HOOK_CONFIG] = {"content": hooks.encode()}
    if "presets" in config["devbase"]:
        tools = _required_tools(components, hooks)
        if preview:
            print("Components:", *components)
            print("Tools:", *tools)
            print("Destinations:", *desired)
        if check:
            missing = [tool for tool in tools if not shutil.which(tool)]
            if missing:
                raise DevbaseError("missing required tools: " + ", ".join(missing))
    plan = {}
    conflicts = []
    for name, info in desired.items():
        path = _project_path(project, name)
        content = info["content"]
        if path.exists():
            current = path.read_bytes()
            if current == content:
                continue
            if name == "LICENSE":
                conflicts.append("LICENSE (exclude core.license to keep the project license)")
                continue
            if check or setup or name == HOOK_CONFIG:
                _validate_settings(path)
                continue
        elif check:
            raise DevbaseError(f"missing required file: {name}")
        if not _recoverable(project, name, path):
            conflicts.append(name)
        else:
            plan[name] = content
    if conflicts:
        raise DevbaseError("CONFLICT: " + ", ".join(conflicts))
    return plan


# Temporary until j178/prek#3226 is fixed. A job in the YAML would run after
# prek had already checked out unstaged files. Embed the check in its native
# installation so offline commits need neither this checkout nor a cache.
_PREK_MODE_CHECK = r"""
import os, stat, subprocess, sys

args = sys.argv[2:]
options = args[:args.index("--")]
if "--hook-type=pre-commit" in options or "--hook-type=commit-msg" in options:
    mask = os.umask(0o777)
    os.umask(mask)
    failure = "DevBase: cannot inspect unstaged changes before prek. Check git diff."
    try:
        # Git can warn about inaccessible paths with a successful exit status.
        diff = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "diff",
             "--raw", "-z", "--no-renames", "--no-ext-diff", "--no-textconv",
             "--ignore-submodules", "--no-relative", "--no-color", "--"],
            env={k: v for k, v in os.environ.items() if not k.startswith("GIT_TRACE")},
            stdin=subprocess.DEVNULL, capture_output=True,
        )
    except OSError:
        sys.exit(failure)
    if diff.returncode or diff.stderr:
        sys.exit(failure)
    records = diff.stdout.split(b"\0")
    if records.pop() or len(records) % 2:
        sys.exit(failure)
    for header, path in zip(records[::2], records[1::2]):
        fields = header.split()
        if len(fields) != 5 or not path:
            sys.exit(failure)
        index, _, _, _, status = fields
        if status == b"D":
            continue
        name = ascii(os.fsdecode(path))
        try:
            mode = os.lstat(path).st_mode
        except OSError:
            sys.exit(f"DevBase: cannot inspect {name} before prek.")
        if stat.S_ISLNK(mode) and index == b":120000":
            continue
        create = {b":100644": 0o666, b":100755": 0o777}.get(index)
        if create is None or not stat.S_ISREG(mode):
            sys.exit(f"DevBase: cannot predict permissions for {name} before prek.")
        actual, expected = stat.S_IMODE(mode), create & ~mask
        if actual != expected:
            sys.exit(f"DevBase: prek could change {name} from {actual:04o} to {expected:04o}. "
                     "Finish its edit separately or use an isolated checkout.")

try:
    os.execv(sys.argv[1], ["prek", *args])
except OSError as error:
    sys.exit(f"DevBase: cannot run prek ({error.strerror}). Repeat task dev:setup.")
"""


def _private_hook_git_dir(project: Path) -> Path | None:
    """Use native shims only in an explicitly prepared linked worktree."""
    paths = subprocess.run(
        [
            "git",
            "rev-parse",
            "--path-format=absolute",
            "--git-dir",
            "--git-common-dir",
            "--git-path",
            "hooks",
        ],
        cwd=project,
        capture_output=True,
    )
    lines = paths.stdout.splitlines()
    if paths.returncode or len(lines) != 3:
        raise DevbaseError("cannot determine Git hook destination")
    git_dir, common, effective = (Path(os.fsdecode(line)) for line in lines)
    if git_dir == common:
        return None

    # Without extensions.worktreeConfig, --worktree alone reads shared settings.
    config = subprocess.run(
        ["git", "config", "--path", "--null", "--show-scope", "--get-all", "core.hooksPath"],
        cwd=project,
        capture_output=True,
    )
    if config.returncode == 1 and not config.stdout:
        return None
    fields = config.stdout.split(b"\0")
    if config.returncode or fields.pop() or len(fields) % 2:
        raise DevbaseError("cannot inspect core.hooksPath")
    selected, shared = [], [common / "hooks"]
    for scope, value in zip(fields[::2], fields[1::2], strict=True):
        targets = selected if scope == b"worktree" else shared
        targets.append(Path(os.fsdecode(value)))
    if not selected:
        return None
    hooks = git_dir / "hooks"
    if (
        selected != [hooks]
        or effective != hooks
        or hooks.resolve() != hooks
        # A relative shared setting is evaluated from the main checkout for its commits.
        or any((common.parent / path).resolve() == hooks for path in shared)
    ):
        raise DevbaseError(f"expected a private worktree core.hooksPath at {hooks}")
    # prek rewrites existing native scripts in place. Never follow a link to a sibling.
    if hooks.exists():
        for entry in hooks.iterdir():
            if entry.is_symlink() or (entry.is_file() and entry.stat().st_nlink != 1):
                raise DevbaseError(f"unsafe link in private hooks directory: {entry}")
    return git_dir


def cmd_sync(project: Path, source: Path, config: dict[str, Any], args: argparse.Namespace) -> int:
    if os.environ.get("CI"):
        cmd_check(project, source, config, quiet=True)
        print("No changes")
        return 0
    setup = args.command == "setup"
    dry_run = getattr(args, "dry_run", False)
    plan = delivery_plan(project, source, config, setup=setup, preview=dry_run)
    if not plan:
        print("No changes")
    for name in plan:
        print("UPDATE" if (project / name).exists() else "CREATE", name)
    if dry_run:
        return 0
    install_hooks = setup and bool(render_hooks(source, effective_components(config), config))
    private_git_dir = _private_hook_git_dir(project) if install_hooks else None
    if args.remote:
        _publish_runtime(
            project,
            source,
            runtime_inputs(source),
            args.expected_commit,
            runtime_fingerprint(source),
            restore=setup,
        )
    for name, content in plan.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    if install_hooks:
        install = ["prek", "install", "--config", HOOK_CONFIG]
        if private_git_dir is not None:
            install.extend(["--git-dir", str(private_git_dir)])
        if os.name == "posix":
            prek = shutil.which("prek")
            if not prek:
                raise DevbaseError("missing required tool: prek")
            command = shlex.join(
                [sys.executable, "-I", "-c", _PREK_MODE_CHECK, os.path.abspath(prek)]
            )
            install.extend(["--hook-command", command])
        return subprocess.run(install, cwd=project).returncode
    return 0


def _exact_mise_version(value: object) -> str | None:
    if isinstance(value, dict):
        value = value.get("version")
    if isinstance(value, str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value):
        return value
    return None


def _tool_drift_warnings(project: Path, source: Path) -> list[str]:
    project_mise = project / "mise.toml"
    canonical_tools = source / "core" / "tools.toml"
    if not project_mise.is_file() or not canonical_tools.is_file():
        return []
    try:
        project_data = tomllib.loads(project_mise.read_text(encoding="utf-8"))
        canonical_data = tomllib.loads(canonical_tools.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return []
    project_tools = project_data.get("tools", {})
    canonical = canonical_data.get("tools", {})
    if not isinstance(project_tools, dict) or not isinstance(canonical, dict):
        return []
    warnings: list[str] = []
    for tool in sorted(canonical):
        if tool not in project_tools:
            continue
        canonical_version = canonical[tool]
        if not isinstance(canonical_version, str):
            continue
        project_version = _exact_mise_version(project_tools[tool])
        if project_version is None:
            warnings.append(f"TOOL_AMBIGUOUS {tool}: project pin has no single exact version")
        elif project_version != canonical_version:
            warnings.append(
                f"TOOL_DRIFT {tool}: project {project_version} canonical {canonical_version}"
            )
    return warnings


def native_tiers(
    root: dict[str, Any], config: dict[str, Any], checks: list[ProfileCheck]
) -> dict[str, list[str]]:
    """Inspect explicit Task calls. Task itself executes every command."""
    tasks = root.get("tasks", {})
    components = effective_components(config)
    if not isinstance(tasks, dict):
        raise DevbaseError("invalid Taskfile tasks")
    selected = {check.task_name: check for check in checks}
    if any(name in tasks for name in (*selected, "dev:check", "dev:check-*", "dev:gates")):
        raise DevbaseError("project tasks must not shadow selected DevBase checks")

    def commands(name: str):
        item = tasks.get(name)
        if isinstance(item, dict):
            if (
                any(
                    item.get(key)
                    for key in ("ignore_error", "status", "sources", "platforms", "internal")
                )
                or "if" in item
                or item.get("run") in ("once", "when_changed")
            ):
                raise DevbaseError(
                    f"conditional, internal or ignored check {name}: use a public, unconditional task"
                )
            if name in TIERS and "core.gates" in components:
                extra = set(item) - {"desc", "summary", "aliases", "cmds", "silent", "label"}
                if extra:
                    raise DevbaseError(
                        f"{name}: put {', '.join(sorted(extra))} in a named task for accurate measurement"
                    )
            item = item.get("cmds")
        if isinstance(item, str):
            item = [item] if item.strip() else []
        return item if isinstance(item, list) else []

    def task_call(command: Any, *, strict: bool = False) -> str | None:
        if isinstance(command, dict):
            if strict and set(command) != {"task"}:
                return None
            if "task" in command:
                return command["task"]
            command = command.get("cmd")
        if isinstance(command, str) and (match := re.fullmatch(r"task --offline (\S+)", command)):
            return match[1]
        return None

    if "core.gates" not in components:
        if "ci.github" in components:
            for tier in TIERS:
                if not commands(tier):
                    raise DevbaseError(f"devbase-{tier}.yml requires the {tier} task")
        # Project-owned tiers can run arbitrary commands. Only follow explicit Task
        # bindings to detect references left behind when deselecting a check.
        pending = list(TIERS)
        seen = set()
        while pending:
            name = pending.pop()
            if name in seen:
                continue
            seen.add(name)
            if name.startswith("dev:check-") and name not in selected and name not in tasks:
                raise DevbaseError(f"unselected check in project verification: {name}")
            item = tasks.get(name)
            if isinstance(item, dict):
                for dep in item.get("deps") or []:
                    child = dep if isinstance(dep, str) else task_call(dep)
                    if isinstance(child, str):
                        pending.append(child)
                item = item.get("cmds")
            for command in item if isinstance(item, list) else [item]:
                child = task_call(command)
                if isinstance(child, str):
                    pending.append(child)
        return {}

    sequences: dict[str, list[str]] = {}
    membership: dict[str, set[str]] = {}

    def visit(name: str, parents: tuple[str, ...], group: bool):
        tier = parents[0] if parents else name
        if name in parents:
            raise DevbaseError(f"{tier}: recursive task {name}")
        if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.:-]*", name):
            raise DevbaseError(f"{tier}: invalid task binding {name}")
        if name not in TIERS and group:
            sequences[tier].append(name)
        if name == "dev:check":
            membership[tier].add("dev:check-core-sync-check")
            return
        if name in selected:
            membership[tier].add(name)
            return
        if name == "dev:gates":
            return
        task = commands(name)
        if not task:
            raise DevbaseError(f"{tier}: missing or unselected task {name}")
        for command in task:
            if isinstance(command, dict) and any(
                k in command for k in ("platforms", "if", "ignore_error")
            ):
                raise DevbaseError(f"{tier}: conditional or ignored command in {name}")
            child = task_call(command, strict=True)
            if command == "prek validate-config .pre-commit-config.yaml":
                membership[tier].add("dev:check-core-prek-validate")
            if isinstance(child, str):
                visit(child, (*parents, name), name in TIERS)
            elif name in TIERS:
                raise DevbaseError(f"{tier}: use a named Task call for {command!r}")

    for tier in TIERS:
        sequences[tier] = []
        membership[tier] = set()
        visit(tier, (), True)
    for check in checks:
        for tier in TIERS:
            scheduled = check.task_name in membership[tier]
            required = tier == "full" or (check.strict_tiers and tier in check.tiers)
            if required and not scheduled:
                raise DevbaseError(f"{tier}: missing {check.key} ({check.task_name})")
            if (
                scheduled
                and tier not in check.tiers
                and (
                    check.strict_tiers
                    or check.profile == "security"
                    or check.key == "go.govulncheck"
                    or tier == "fast"
                )
            ):
                raise DevbaseError(f"{tier}: invalid placement for {check.key}")
    for name in _str_list(
        root.get("vars", {}).get("DEVBASE_REQUIRED_TASKS", []), "DEVBASE_REQUIRED_TASKS"
    ):
        if name not in sequences["full"]:
            raise DevbaseError(f"full: missing project task {name}")
    return sequences


def measure(project: Path, sequences: dict[str, list[str]]) -> int:
    if not sequences:
        raise DevbaseError("dev:measure requires core.gates")
    # Nested project tasks receive their own Taskfile data at dispatch.
    env = {k: v for k, v in os.environ.items() if k != "DEVBASE_ROOT_JSON"}
    reports = []
    failed = False
    for tier, names in sequences.items():
        reused = next((r for r in reports if names == sequences[r["tier"]]), None)
        if reused:
            reports.append({**reused, "tier": tier, "reused_from": reused["tier"]})
            continue
        tasks = []
        start = time.monotonic()
        failure = None
        for name in names:
            before = time.monotonic()
            status = subprocess.run(
                ["task", "--offline", name], cwd=project, capture_output=True, env=env
            ).returncode
            elapsed = time.monotonic()
            tasks.append(
                {"task": name, "exit_code": status, "duration_ms": round((elapsed - before) * 1000)}
            )
            if status:
                failed = True
                failure = {
                    "task": name,
                    "position": len(tasks),
                    "exit_code": status,
                    "elapsed_ms": round((elapsed - start) * 1000),
                }
                break
        reports.append(
            {
                "tier": tier,
                "duration_ms": round((time.monotonic() - start) * 1000),
                "tasks": tasks,
                "first_failure": failure,
            }
        )
    print(
        json.dumps(
            {
                "schema_version": 1,
                "timing_mode": "native",
                "project": str(project),
                "tiers": reports,
            }
        )
    )
    return int(failed)


def cmd_check(project: Path, source: Path, config: dict[str, Any], *, quiet=False) -> int:
    delivery_plan(project, source, config, check=True)
    for warning in _tool_drift_warnings(project, source):
        print(warning, file=sys.stderr)
    if not quiet:
        print("OK")
    return 0


def _run_profile_check(project: Path, check: ProfileCheck) -> int:
    # Only plain catalog words are safe to split. Leave all shell syntax to Task.
    if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]*(?: [a-zA-Z0-9_./:+-]+)*", check.command):
        return subprocess.run(check.command.split(" "), cwd=project, check=False).returncode
    taskfile = {"version": "3", "tasks": {check.task_name: {"cmds": [check.command]}}}
    return subprocess.run(
        ["task", "--offline", "--taskfile", "-", check.task_name],
        input=json.dumps(taskfile),
        text=True,
        cwd=project,
        check=False,
    ).returncode


def _dispatch(
    project: Path, source: Path, config: dict[str, Any], checks: list[ProfileCheck], task: str
) -> int:
    _check_project_configs(project, config)
    os.environ["DEVBASE_RUNTIME"] = str(source)
    os.environ["DEVBASE_LICENSE_JSON"] = json.dumps(config["license"])
    targets = config["overrides"].get("tombi_uv", [])
    for check in checks:
        if check.task_name == task:
            if check.key == "core.sync-check":
                return cmd_check(project, source, config)
            status = _run_profile_check(project, check)
            if status or not targets or check.key != "docs.tombi-lint":
                return status
            return subprocess.run(
                [sys.executable, "-I", "-B", str(source / UV_CHECK)],
                cwd=project,
                env=dict(os.environ, DEVBASE_TOMBI_UV=json.dumps(targets)),
                check=False,
            ).returncode
    raise DevbaseError(f"unknown or unselected check: {task}")


def _shfmt_path(value: str) -> str:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise DevbaseError(f"expected a project-relative shfmt path: {value!r}")
    return path.as_posix()


def _shfmt_regex(pattern: str) -> str:
    """Share project-relative shell exclusions between tree checks and native hooks."""
    parts = _shfmt_path(pattern).split("/")
    while len(parts) > 1 and parts[-2:] == ["**", "**"]:
        parts.pop()
    result = "^"
    for i, segment in enumerate(parts):
        if segment == "**":
            if i == len(parts) - 1:
                return result.removesuffix("/") + (r"(?s:/.*)?$" if i else "(?s:.*)$")
            result += "(?:[^/]+/)*"
            continue
        # Keep escapes and classes intact. A wildcard or class cannot consume a separator.
        token = translate(segment)[:-2]  # remove the final fnmatch anchor
        result += (
            re.sub(
                r"\\.|\[\^?\]?(?:\\.|[^\]\\])*\]|\.",
                lambda m: (
                    m[0] if m[0].startswith("\\") else "[^/]" if m[0] == "." else "(?!/)" + m[0]
                ),
                token,
            )
            + "/"
        )
    return result.removesuffix("/") + "$"


def cmd_check_shfmt(project: Path, files: list[str]) -> int:
    config = load_config(project / CONFIG_REL)
    if "shell.shfmt" not in effective_components(config):
        return 0
    requested = {_shfmt_path(name) for name in files}
    excludes = [_shfmt_regex(pattern) for pattern in _patterns_for(config, "shfmt")]

    def git(*args: str) -> bytes:
        # Preserve alternate indexes and never fetch missing blobs in a partial clone.
        return subprocess.check_output(
            ["git", *args], cwd=project, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"}
        )

    try:
        failed = False
        for entry in git("ls-files", "--stage", "-z", "--").split(b"\0"):
            if not entry:
                continue
            metadata, raw_name = entry.split(b"\t", 1)
            name = os.fsdecode(raw_name)
            if not name.endswith(".sh") or (requested and name not in requested):
                continue
            parts = Path(name).parts
            if {".agents", ".git"}.intersection(parts[:-1]) or any(
                re.match(pattern, name) for pattern in excludes
            ):
                continue
            mode, _, stage = metadata.split()
            if stage != b"0":
                raise DevbaseError(f"unmerged script: {name}")
            if mode not in (b"100644", b"100755"):
                continue
            path = project / name
            if path.resolve() != path or not path.is_file():
                continue
            data = path.read_bytes()
            result = subprocess.run(["shfmt", "-d", "--filename", name], cwd=project, input=data)
            if result.returncode:
                failed = True
        return int(failed)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise DevbaseError(f"shfmt check: {exc}") from exc


def cmd_component_enabled(project: Path, names: list[str]) -> int:
    try:
        if set(names) - set(COMPONENTS):
            raise DevbaseError("unknown component in selection query")
        effective = set(effective_components(load_config(project / CONFIG_REL)))
    except (DevbaseError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0 if any(name in effective for name in names) else 1


# ---------------------------------------------------------------------------
# CLI


def _add_common_options(parser: argparse.ArgumentParser, suppress: bool = False) -> None:
    default: Any = argparse.SUPPRESS if suppress else None
    parser.add_argument(
        "--project", metavar="DIR", default=default, help="Project directory (default: cwd)"
    )
    parser.add_argument("--devbase", metavar="DIR", default=default, help="DevBase source checkout")
    parser.add_argument(
        "--remote",
        action="store_true",
        default=False if not suppress else argparse.SUPPRESS,
        help="Use temporary/remote base semantics (not pinned CI and floating-ref checks)",
    )
    for name in ("--expected-commit", "--expected-include-sha256"):
        parser.add_argument(
            name,
            default=argparse.SUPPRESS if suppress else None,
            help=argparse.SUPPRESS,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="devbase.py", description="DevBase sync/check/gates/measure tool"
    )
    _add_common_options(parser)
    subparsers = parser.add_subparsers(dest="command", required=True)

    sync_parser = subparsers.add_parser("sync", help="Materialize managed files")
    _add_common_options(sync_parser, suppress=True)
    sync_parser.add_argument(
        "--dry-run", action="store_true", help="Print planned changes without writing"
    )
    sync_parser.add_argument(
        "--resolve",
        choices=["overwrite"],
        default=None,
        help="Compatibility option, never bypass Git protections",
    )

    check_parser = subparsers.add_parser("check", help="Detect drift")
    _add_common_options(check_parser, suppress=True)

    measure_parser = subparsers.add_parser("measure", help="Measure gate tiers")
    _add_common_options(measure_parser, suppress=True)

    gates_parser = subparsers.add_parser("gates", help="Validate gate tiers")
    _add_common_options(gates_parser, suppress=True)

    setup_parser = subparsers.add_parser(
        "setup", help="Fill missing settings and install selected hooks"
    )
    _add_common_options(setup_parser, suppress=True)
    run_check = subparsers.add_parser("run-check")
    _add_common_options(run_check, suppress=True)
    run_check.add_argument("task")
    shfmt_parser = subparsers.add_parser("check-shfmt", help="Check tracked shell formatting")
    _add_common_options(shfmt_parser, suppress=True)
    shfmt_parser.add_argument("files", nargs="*", metavar="FILE")

    enabled_parser = subparsers.add_parser(
        "component-enabled", help="Exit 0 when any named component is selected"
    )
    _add_common_options(enabled_parser, suppress=True)
    enabled_parser.add_argument("components", nargs="+", metavar="COMPONENT")

    args = parser.parse_args(argv)
    project = Path(args.project if args.project is not None else os.getcwd()).expanduser().resolve()
    devbase = args.devbase

    try:
        remote = bool(getattr(args, "remote", False))
        validate_ci_execution(devbase, args.command, remote)
        if (project / ".devbase").exists() or (project / ".devbase").is_symlink():
            raise DevbaseError(
                "legacy .devbase detected: migrate the Taskfile and review project settings first"
            )
        if args.command == "check-shfmt":
            return cmd_check_shfmt(project, args.files)
        if args.command == "component-enabled":
            return cmd_component_enabled(project, list(args.components))
        source = resolve_source(project, devbase)
        applying = args.command in ("sync", "setup")
        if remote and not os.environ.get("DEVBASE_ROOT_JSON"):
            raise DevbaseError("upgrade to the reviewed Taskfile include before remote execution")
        root = taskfile_data(project / CONFIG_REL)
        config = taskfile_config(root)
        variables = root.get("vars", {})
        if (
            applying
            and remote
            and (
                not args.expected_commit
                or args.expected_commit != variables.get("DEVBASE_COMMIT")
                or args.expected_include_sha256 != variables.get("DEVBASE_TASKFILE_SHA256")
            )
        ):
            raise DevbaseError(
                "remote apply requires the reviewed Taskfile commit and include checksum"
            )
        if applying or not remote:
            pinned = variables.get("DEVBASE_COMMIT")
            if (
                any(
                    k in variables
                    for k in ("DEVBASE_COMMIT", "DEVBASE_REPO", "DEVBASE_TASKFILE_SHA256")
                )
                or args.expected_commit
                or args.expected_include_sha256
            ):
                verify_expected_source(
                    source, pinned, variables.get("DEVBASE_TASKFILE_SHA256"), required=True
                )
                if variables.get("DEVBASE_REPO") != BASE_SOURCE_URL:
                    raise DevbaseError("invalid DEVBASE_REPO")
                verify_expected_source(
                    source, args.expected_commit, args.expected_include_sha256, required=False
                )
                verify_runtime(source)
            elif os.environ.get("CI") and source != project:
                raise DevbaseError("CI requires a pinned source or the self-hosted checkout")
            elif os.environ.get("CI"):
                verify_runtime(source)
        checks = load_profile_checks(source, None, config)
        if args.command != "run-check" or args.task == "dev:check-core-sync-check":
            sequences = native_tiers(root, config, checks)
            if args.command == "measure":
                return measure(project, sequences)
        if applying:
            return cmd_sync(project, source, config, args)
        if args.command == "run-check":
            return _dispatch(project, source, config, checks, args.task)
        if args.command == "gates":
            return 0
        if args.command == "check":
            return cmd_check(project, source, config)
    except (DevbaseError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
