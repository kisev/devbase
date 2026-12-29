#!/usr/bin/env python3
"""DevBase materialization, drift detection and gate measurement tool.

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
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import tomllib
from contextlib import contextmanager
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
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
MANIFEST_REL = ".devbase/manifest.json"
CONFIG_REL = ".devbase/config.toml"
GATES_REL = ".devbase/gates.toml"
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
    "core.lefthook",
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
    "core.lefthook": ("lefthook",),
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
HOOK_TEMPLATE = "stacks/core/files/.devbase/lefthook.yml.tmpl"
LICENSE_INPUTS = ("packs/licenses/license_policy.py", "packs/licenses/matrixseqexpl.json.gz")
RETIRED = {
    ".devbase/devbase.py": "scripts/devbase.py",
    ".devbase/taskfile.yml": "stacks/core/files/.devbase/taskfile.yml.tmpl",
    ".devbase/lefthook.yml": HOOK_TEMPLATE,
    ".devbase/packs/licenses/license_policy.py": "packs/licenses/license_policy.py",
    ".devbase/packs/licenses/license-policy.toml": "packs/licenses/license-policy.toml",
}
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
        raise DevbaseError("config root must be a TOML table")
    devbase = raw.get("devbase")
    if not isinstance(devbase, dict):
        raise DevbaseError("[devbase] table is required")

    profiles = _str_list(devbase.get("profiles", ["core"]), "devbase.profiles")
    components = _str_list(devbase.get("components", []), "devbase.components")
    exclude_components = _str_list(
        devbase.get("exclude_components", []), "devbase.exclude_components"
    )
    source = devbase.get("source", "")
    if not isinstance(source, str):
        raise DevbaseError("devbase.source must be a string")
    extensions = _str_list(devbase.get("extensions", []), "devbase.extensions")

    overrides_raw = raw.get("overrides", {})
    if not isinstance(overrides_raw, dict):
        raise DevbaseError("[overrides] must be a TOML table")
    exclude = _str_list(overrides_raw.get("exclude", []), "overrides.exclude")
    excluded_tools = _str_list(overrides_raw.get("excluded_tools", []), "overrides.excluded_tools")

    paths_raw = overrides_raw.get("paths", {})
    if not isinstance(paths_raw, dict):
        raise DevbaseError("[overrides.paths] must be a TOML table")
    paths: dict[str, list[str]] = {}
    for key, value in paths_raw.items():
        if not isinstance(key, str):
            raise DevbaseError("overrides.paths keys must be strings")
        paths[key] = _str_list(value, f"overrides.paths.{key}")

    cfg: dict[str, Any] = {
        "devbase": {
            "profiles": profiles,
            "components": components,
            "exclude_components": exclude_components,
            "source": source,
            "extensions": extensions,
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


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    if not config_path.is_file():
        raise DevbaseError(f"config not found: {config_path}")
    try:
        raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise DevbaseError(f"invalid config {config_path}: {exc}") from exc
    return _normalize_config(raw)


def _toml_key(key: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9_-]+", key):
        return key
    return json.dumps(key, ensure_ascii=False)


def _toml_inline_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_inline_value(item) for item in value) + "]"
    if isinstance(value, dict):
        items = ", ".join(
            f"{_toml_key(str(key))} = {_toml_inline_value(item)}" for key, item in value.items()
        )
        return "{ " + items + " }"
    return json.dumps(str(value), ensure_ascii=False)


def _is_array_of_tables(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(item, dict) for item in value)


def _append_toml_table(
    lines: list[str],
    path: list[str],
    table: dict[str, Any],
    *,
    array: bool = False,
) -> None:
    joined = ".".join(_toml_key(part) for part in path)
    lines.append(f"[[{joined}]]" if array else f"[{joined}]")
    scalar_items: list[tuple[str, Any]] = []
    nested_tables: list[tuple[str, dict[str, Any]]] = []
    array_tables: list[tuple[str, list[dict[str, Any]]]] = []
    for key, value in table.items():
        if isinstance(value, dict):
            nested_tables.append((str(key), value))
        elif _is_array_of_tables(value):
            array_tables.append((str(key), value))
        else:
            scalar_items.append((str(key), value))
    for key, value in sorted(scalar_items):
        lines.append(f"{_toml_key(key)} = {_toml_inline_value(value)}")
    for key, value in sorted(nested_tables):
        lines.append("")
        _append_toml_table(lines, [*path, key], value)
    for key, values in sorted(array_tables):
        for item in values:
            lines.append("")
            _append_toml_table(lines, [*path, key], item, array=True)


def dump_config(config: dict[str, Any], path: str | Path | None = None) -> str:
    cfg = _normalize_config(config)

    def quote(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    def array(values: list[str]) -> str:
        return "[" + ", ".join(quote(value) for value in values) + "]"

    extras = {key: value for key, value in cfg.items() if key not in ("devbase", "overrides")}
    lines: list[str] = []
    for key in sorted(extras):
        value = extras[key]
        if isinstance(value, dict) or _is_array_of_tables(value):
            continue
        lines.append(f"{_toml_key(key)} = {_toml_inline_value(value)}")
    if lines:
        lines.append("")
    lines.extend(
        [
            "[devbase]",
            f"profiles = {array(cfg['devbase']['profiles'])}",
            f"components = {array(cfg['devbase']['components'])}",
            f"exclude_components = {array(cfg['devbase']['exclude_components'])}",
            f"source = {quote(cfg['devbase']['source'])}",
            f"extensions = {array(cfg['devbase']['extensions'])}",
        ]
    )
    for key in sorted(extras):
        value = extras[key]
        if isinstance(value, dict):
            lines.append("")
            _append_toml_table(lines, [key], value)
        elif _is_array_of_tables(value):
            for item in value:
                lines.append("")
                _append_toml_table(lines, [key], item, array=True)
    lines.extend(
        [
            "",
            "[overrides]",
            f"exclude = {array(cfg['overrides']['exclude'])}",
            f"excluded_tools = {array(cfg['overrides']['excluded_tools'])}",
        ]
    )
    if owned := cfg["overrides"].get("project_owned_configs"):
        lines.append(f"project_owned_configs = {array(owned)}")
    if targets := cfg["overrides"].get("tombi_uv"):
        lines.append(f"tombi_uv = {array(targets)}")
    lines.extend(["", "[overrides.paths]"])
    paths = cfg["overrides"]["paths"]
    for key in sorted(paths):
        lines.append(f"{_toml_key(key)} = {array(paths[key])}")
    text = "\n".join(lines) + "\n"
    if path is not None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return text


def validate_config(
    config: dict[str, Any], source_root: str | Path | None = None
) -> dict[str, Any]:
    del source_root
    cfg = _normalize_config(config)
    unknown_profiles = [p for p in cfg["devbase"]["profiles"] if p not in PROFILES]
    if unknown_profiles:
        names = ", ".join(unknown_profiles)
        raise DevbaseError(
            f"unknown profile: {names}"
            if len(unknown_profiles) == 1
            else f"unknown profiles: {names}"
        )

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


def canonical_profiles(config: dict[str, Any], source_root: str | Path | None = None) -> list[str]:
    del source_root
    cfg = _normalize_config(config)
    selected = set(cfg["devbase"]["profiles"])
    return [profile for profile in PROFILES if profile == CORE_PROFILE or profile in selected]


def _compute_effective_components(cfg: dict[str, Any]) -> list[str]:
    profiles = {CORE_PROFILE, *cfg["devbase"]["profiles"]}
    excluded_components = set(cfg["devbase"]["exclude_components"])
    excluded_tools = set(cfg["overrides"]["excluded_tools"])
    selected: set[str] = set()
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


def resolve_source(project: Path, config: dict[str, Any], devbase_override: str | None) -> Path:
    env_source = os.environ.get("DEVBASE_HOME")
    if devbase_override:
        source = Path(devbase_override).expanduser()
    elif env_source:
        source = Path(env_source).expanduser()
    else:
        configured = config["devbase"]["source"]
        if not configured:
            raise DevbaseError(
                "DevBase source is not configured; run the remote dev:setup/dev:sync task "
                "or pass --devbase DIR / set DEVBASE_HOME"
            )
        source = Path(configured).expanduser()
        if not source.is_absolute():
            source = project / source
    source = source.resolve()
    if not source.is_dir():
        raise DevbaseError(
            f"DevBase source not found: {source}; base drift and fingerprint verification "
            "require a supplied local base checkout (offline manifest-only check is not supported)"
        )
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


def render_profile_check_tasks(profile_checks: list[ProfileCheck], template_text: str) -> str:
    blocks: list[str] = []
    seen_tasks: set[str] = set()
    for check in profile_checks:
        task_name = check.task_name
        if task_name in seen_tasks:
            raise DevbaseError(f"duplicate generated profile check task: {task_name}")
        seen_tasks.add(task_name)
        collision_pattern = rf"^\s{{2,}}{re.escape(task_name)}:\s*$"
        if re.search(collision_pattern, template_text, flags=re.MULTILINE):
            raise DevbaseError(
                f"generated profile check task collides with template task: {task_name}"
            )
        blocks.append(
            f"  {task_name}:\n"
            f"    desc: {json.dumps(check.description, ensure_ascii=False)}\n"
            '    dir: "{{.ROOT_DIR}}"\n'
            "    cmds:\n"
            f"      - {json.dumps(check.command, ensure_ascii=False)}"
        )
    return "\n\n".join(blocks)


def render_hooks(source: Path, components: list[str]) -> str:
    template = (source / HOOK_TEMPLATE).read_text(encoding="utf-8")
    if "core.lefthook" not in components:
        template = "pre-commit:\n  parallel: true\n  jobs:\n@@HOOK_JOBS@@\n"
    return render_template(template, HOOK_TEMPLATE, {}, components, source)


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
    effective_components: list[str],
    source_root: Path,
    profile_checks: list[ProfileCheck] | None = None,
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
        if token == "@@HOOK_JOBS@@":
            lines: list[str] = []
            for component in effective_components:
                hook_path = source_root / "templates" / "hooks" / f"{component}.yml"
                if hook_path.is_file():
                    try:
                        hook_text = hook_path.read_bytes().decode("utf-8")
                    except UnicodeDecodeError as exc:
                        raise DevbaseError(f"hook snippet is not valid UTF-8: {hook_path}") from exc
                    for line in hook_text.splitlines():
                        lines.append("    " + line)
            return "\n".join(lines)
        if token == "@@PROFILE_CHECK_TASKS@@":
            checks = profile_checks
            if checks is None:
                checks = load_profile_checks(source_root, None, config)
            return render_profile_check_tasks(checks, text.replace(token, ""))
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
    profile_checks: list[ProfileCheck] | None = None,
) -> dict[str, dict[str, Any]]:
    del profiles
    components = effective_components(config)
    _check_project_configs(project, config)
    selected_components = set(components)
    excluded = set(config["overrides"]["excluded_tools"])
    checks = load_profile_checks(source, None, config) if profile_checks is None else profile_checks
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
                components,
                source,
                profile_checks=checks,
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


def runtime_inputs(
    source: Path,
    desired: dict[str, dict[str, Any]],
    components: list[str],
    config: dict[str, Any] | None = None,
) -> list[str]:
    inputs = {
        "scripts/devbase.py",
        "scripts/devbase_hooks.py",
        "remote/taskfile.yml",
        "remote/lefthook.yml",
        "core/tools.toml",
        HOOK_TEMPLATE,
    }
    inputs.update(info["artifact"].source for info in desired.values())
    inputs.update(f"stacks/{p}/checks.toml" for p in _represented_profiles(components))
    if "core.license-policy" in components:
        inputs.update(LICENSE_INPUTS)
    if config and config["overrides"].get("tombi_uv"):
        tools = tomllib.loads((source / "core/tools.toml").read_text(encoding="utf-8"))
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
        inputs.update((UV_CHECK, UV_SCHEMA, UV_LICENSE, "stacks/docs/uv/README.md"))
    for component in components:
        hook = f"templates/hooks/{component}.yml"
        if (source / hook).is_file():
            inputs.add(hook)
    return sorted(inputs)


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


def base_fingerprint(
    source: Path,
    desired: dict[str, dict[str, Any]],
    components: list[str],
    config: dict[str, Any] | None = None,
) -> str:
    return _fingerprint(source, runtime_inputs(source, desired, components, config))


def _runtime_digest(commit: str, fingerprint: str) -> str:
    return hashlib.sha256(f"{commit}\0{fingerprint}".encode()).hexdigest()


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
    project: Path, source: Path, inputs: list[str], manifest: dict[str, Any], *, restore: bool
) -> None:
    # Match the remote entrypoint even when Task uses private temporary caches.
    home = os.environ.get("DEVBASE_ORIGINAL_CACHE_HOME") or os.environ.get("XDG_CACHE_HOME")
    cache = Path(home or Path.home() / ".cache") / "devbase"
    parent = cache / manifest["base_source"]["commit"]
    target = parent / manifest["runtime_sha256"]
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
    fingerprint = manifest["base_fingerprint"]
    with _runtime_key_lock(parent, manifest["runtime_sha256"]):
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
        with tempfile.TemporaryDirectory(
            dir=parent, prefix=f".{manifest['runtime_sha256']}."
        ) as tmp:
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


def _manifest_entry(artifact: Artifact, sha256: str) -> dict[str, str]:
    return {
        "source": artifact.source,
        "profile": artifact.profile,
        "tool": artifact.tool,
        "sha256": sha256,
    }


def validate_base_source(
    base_source: Any, manifest_path: Path | str = "manifest"
) -> dict[str, str]:
    where = f"manifest {manifest_path}" if isinstance(manifest_path, Path) else str(manifest_path)
    if not isinstance(base_source, dict):
        raise DevbaseError(f"invalid {where}: base_source must be an object with url and commit")
    url = base_source.get("url")
    commit = base_source.get("commit")
    if not isinstance(url, str) or url != BASE_SOURCE_URL:
        raise DevbaseError(
            f"invalid {where}: base_source.url must be {BASE_SOURCE_URL!r} "
            f"(public HTTPS without token); got {url!r}"
        )
    if not isinstance(commit, str) or not FULL_COMMIT_RE.fullmatch(commit):
        raise DevbaseError(
            f"invalid {where}: base_source.commit must be a full 40-character lowercase "
            f"commit SHA (or 64-character for SHA-256); got {commit!r}"
        )
    return {"url": url, "commit": commit}


def build_manifest(
    profiles: list[str],
    revision: str,
    desired: dict[str, dict[str, Any]],
    base_fingerprint: str = "",
    components: list[str] | None = None,
    base_source: dict[str, Any] | None = None,
) -> dict[str, Any]:
    files = {
        destination: _manifest_entry(info["artifact"], info["sha256"])
        for destination, info in desired.items()
    }
    if base_source is None:
        if not FULL_COMMIT_RE.fullmatch(revision or ""):
            raise DevbaseError(
                "base_source.commit must be a full 40-character lowercase commit SHA "
                "(or 64-character for SHA-256)"
            )
        base_source = {"url": BASE_SOURCE_URL, "commit": revision}
    normalized_base_source = validate_base_source(base_source, "manifest")
    return {
        "schema_version": 3,
        "base_source": normalized_base_source,
        "runtime_sha256": _runtime_digest(normalized_base_source["commit"], base_fingerprint),
        "base_fingerprint": base_fingerprint,
        "base_revision": revision,
        "profiles": list(profiles),
        "components": list(components or []),
        "files": files,
    }


def serialize_manifest(manifest: dict[str, Any]) -> str:
    if not manifest:
        return "{}\n"
    fields = []
    for key, value in sorted(manifest.items()):
        prefix = f"  {json.dumps(key, ensure_ascii=False)}: "
        comma = "," if len(fields) + 1 < len(manifest) else ""
        if key in ("profiles", "components", "check_keys"):
            # Catalog identifiers are ASCII. Count the whole line as Oxfmt does.
            line = prefix + json.dumps(value, ensure_ascii=False) + comma
            if len(line) <= 100:
                fields.append(line)
                continue
        text = json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False)
        fields.append(prefix + text.replace("\n", "\n  ") + comma)
    return "{\n" + "\n".join(fields) + "\n}\n"


def load_manifest(project: Path) -> dict[str, Any] | None:
    manifest_path = project / MANIFEST_REL
    if not manifest_path.is_file():
        return None
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DevbaseError(f"invalid manifest {manifest_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise DevbaseError(f"invalid manifest {manifest_path}: root must be an object")
    schema_version = data.get("schema_version")
    if (
        not isinstance(schema_version, int)
        or isinstance(schema_version, bool)
        or schema_version not in (1, 2, 3)
    ):
        raise DevbaseError(
            f"invalid manifest {manifest_path}: unsupported schema_version {schema_version!r}"
        )
    if schema_version == 3:
        validate_base_source(data.get("base_source"), manifest_path)
        if not isinstance(data.get("base_fingerprint"), str):
            raise DevbaseError(
                f"invalid manifest {manifest_path}: base_fingerprint must be a string"
            )
        if "components" in data:
            components = data.get("components")
            if not isinstance(components, list) or not all(
                isinstance(component, str) for component in components
            ):
                raise DevbaseError(
                    f"invalid manifest {manifest_path}: components must be an array of strings"
                )
    elif schema_version == 2:
        if not isinstance(data.get("base_fingerprint"), str):
            raise DevbaseError(
                f"invalid manifest {manifest_path}: base_fingerprint must be a string"
            )
        if "components" in data:
            components = data.get("components")
            if not isinstance(components, list) or not all(
                isinstance(component, str) for component in components
            ):
                raise DevbaseError(
                    f"invalid manifest {manifest_path}: components must be an array of strings"
                )
    else:
        fingerprint = data.get("base_fingerprint")
        if fingerprint is not None and not isinstance(fingerprint, str):
            raise DevbaseError(
                f"invalid manifest {manifest_path}: base_fingerprint must be a string"
            )
    if not isinstance(data.get("base_revision"), str):
        raise DevbaseError(f"invalid manifest {manifest_path}: base_revision must be a string")
    if not isinstance(data.get("profiles"), list) or not all(
        isinstance(p, str) for p in data["profiles"]
    ):
        raise DevbaseError(
            f"invalid manifest {manifest_path}: profiles must be an array of strings"
        )
    if not isinstance(data.get("files"), dict):
        raise DevbaseError(f"invalid manifest {manifest_path}: files must be an object")
    for destination, entry in data["files"].items():
        if not isinstance(destination, str) or not isinstance(entry, dict):
            raise DevbaseError(f"invalid manifest {manifest_path}: invalid files entry")
        if destination not in RETIRED and not any(a.destination == destination for a in CATALOG):
            raise DevbaseError(f"unrecognized managed destination: {destination}")
        for key in ("source", "profile", "tool", "sha256"):
            if not isinstance(entry.get(key), str):
                raise DevbaseError(
                    f"invalid manifest {manifest_path}: invalid files entry for {destination}"
                )
    return data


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
                "review the include checksum and pass --target-commit or use a verified local input"
            )
        return
    if not expected_commit or not FULL_COMMIT_RE.fullmatch(expected_commit):
        raise DevbaseError("Invalid verified target commit")
    if not expected_include_sha256 or not re.fullmatch(r"[0-9a-f]{64}", expected_include_sha256):
        raise DevbaseError("Invalid verified include digest")
    include = source / "remote/taskfile.yml"
    if include.is_symlink() or not include.is_file():
        raise DevbaseError("Missing or unsafe DevBase include in target checkout")
    actual_digest = hashlib.sha256(include.read_bytes()).hexdigest()
    if actual_digest != expected_include_sha256:
        raise DevbaseError("DevBase target include digest mismatch; review the include checksum")
    if resolve_source_commit(source) != expected_commit:
        raise DevbaseError("DevBase source commit does not match the verified target")


def git_revision(source: Path) -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(source), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    if proc.returncode == 0:
        revision = proc.stdout.strip()
        if revision:
            return revision
    return "unknown"


# ---------------------------------------------------------------------------
# Sync


def _config_fingerprint(config: dict[str, Any]) -> str:
    return hashlib.sha256(dump_config(config).encode("utf-8")).hexdigest()


def _project_path(project: Path, destination: str) -> Path:
    path = project / destination
    if path.resolve() != path or (
        path.exists() and (not path.is_file() or path.stat().st_nlink != 1)
    ):
        raise DevbaseError(f"unsafe project destination: {destination}")
    return path


def cmd_sync(
    project: Path,
    devbase_override: str | None,
    dry_run: bool,
    resolve: str | None,
    *,
    remote: bool = False,
    expected_commit: str | None = None,
    expected_include_sha256: str | None = None,
) -> int:
    config = load_config(project / CONFIG_REL)
    source = resolve_source(project, config, devbase_override)
    if remote and source != project:
        verify_expected_source(source, expected_commit, expected_include_sha256, required=True)
    elif expected_commit is not None or expected_include_sha256 is not None:
        verify_expected_source(source, expected_commit, expected_include_sha256, required=False)
    config = validate_config(config, source)
    profiles = canonical_profiles(config, source)
    components = effective_components(config, source)
    profile_checks = load_profile_checks(source, profiles, config)
    desired = build_desired(project, source, config, profiles, profile_checks)
    fingerprint = base_fingerprint(source, desired, components, config)
    pinned_checkout = devbase_override is not None and not remote
    commit = resolve_source_commit(source)
    revision = git_revision(source)
    new_manifest = build_manifest(
        profiles,
        revision,
        desired,
        fingerprint,
        components=components,
        base_source={"url": BASE_SOURCE_URL, "commit": commit},
    )

    old_manifest = load_manifest(project)
    new_manifest["config_fingerprint"] = _config_fingerprint(config)
    new_manifest["check_keys"] = [check.key for check in profile_checks]
    if old_manifest is not None:
        old_schema = old_manifest.get("schema_version")
        if old_schema != 3:
            if pinned_checkout:
                raise DevbaseError(
                    f"manifest schema_version {old_schema!r} is outdated and has no base_source; "
                    "run an explicit local sync to upgrade to schema_version 3 before CI sync"
                )
        else:
            old_base_source = old_manifest["base_source"]
            old_fingerprint = old_manifest["base_fingerprint"]
            if old_fingerprint != fingerprint and pinned_checkout:
                raise DevbaseError(
                    f"base fingerprint mismatch: recorded {old_fingerprint} current {fingerprint}; "
                    "CI sync requires a matching base source and an explicit reviewed update flow"
                )
            if pinned_checkout and old_base_source["commit"] != commit:
                raise DevbaseError(
                    f"base_source.commit mismatch: recorded {old_base_source['commit']} "
                    f"current {commit}; CI sync requires the exact pinned commit checkout"
                )
    elif pinned_checkout:
        raise DevbaseError(
            "manifest not found; CI sync requires an existing manifest with a matching base "
            "fingerprint; run an explicit local sync first"
        )

    if (
        old_manifest is not None
        and not remote
        and old_manifest.get("schema_version") == 3
        and old_manifest.get("base_fingerprint") == new_manifest["base_fingerprint"]
        and old_manifest.get("profiles") == new_manifest["profiles"]
        and old_manifest.get("components") == new_manifest["components"]
        and old_manifest.get("files") == new_manifest["files"]
        and isinstance(old_manifest.get("base_revision"), str)
        and isinstance(old_manifest.get("base_source"), dict)
    ):
        new_manifest["base_revision"] = old_manifest["base_revision"]
        new_manifest["base_source"] = old_manifest["base_source"]
        new_manifest["runtime_sha256"] = _runtime_digest(
            old_manifest["base_source"]["commit"], fingerprint
        )
    new_manifest_bytes = serialize_manifest(new_manifest).encode("utf-8")

    old_manifest_path = project / MANIFEST_REL
    old_manifest_bytes = old_manifest_path.read_bytes() if old_manifest_path.is_file() else None
    old_files = old_manifest["files"] if old_manifest else {}
    force = resolve == "overwrite"

    actions: list[tuple[str, str]] = []
    conflicts: list[str] = []
    writes: list[tuple[str, bytes]] = []
    removals: list[str] = []

    for destination in sorted(desired):
        info = desired[destination]
        destination_path = _project_path(project, destination)
        status: str | None = None
        if destination_path.exists() and destination_path.is_dir():
            raise DevbaseError(f"destination is a directory: {destination}")
        if not destination_path.exists():
            status = "CREATE"
            writes.append((destination, info["content"]))
        else:
            current = destination_path.read_bytes()
            if current != info["content"]:
                entry = old_files.get(destination)
                recorded_hash = entry.get("sha256") if isinstance(entry, dict) else None
                current_hash = hashlib.sha256(current).hexdigest()
                is_conflict = entry is None or current_hash != recorded_hash
                if is_conflict and not force:
                    status = "CONFLICT"
                    conflicts.append(destination)
                else:
                    status = "UPDATE"
                    writes.append((destination, info["content"]))
        if status:
            actions.append((status, destination))

    for destination in sorted(set(old_files) - set(desired)):
        if destination in config["overrides"].get("project_owned_configs", []):
            actions.append(("RELEASE", destination))
            continue
        destination_path = _project_path(project, destination)
        if not destination_path.exists():
            continue
        if destination_path.is_dir():
            raise DevbaseError(f"managed destination is a directory: {destination}")
        current = destination_path.read_bytes()
        entry = old_files[destination]
        recorded_hash = entry.get("sha256") if isinstance(entry, dict) else None
        current_hash = hashlib.sha256(current).hexdigest()
        if destination in RETIRED and (
            entry["source"] != RETIRED[destination]
            or entry["profile"] != "core"
            or entry["tool"]
            != {".devbase/lefthook.yml": "lefthook", ".devbase/taskfile.yml": "taskfile"}.get(
                destination, "devbase-script"
            )
            or current_hash != recorded_hash
        ):
            raise DevbaseError(f"CONFLICT {destination}: preserve local changes before migration")
        if current_hash == recorded_hash or force:
            actions.append(("REMOVE", destination))
            removals.append(destination)
        else:
            actions.append(("CONFLICT", destination))
            conflicts.append(destination)

    manifest_changed = old_manifest_bytes != new_manifest_bytes
    if pinned_checkout and (actions or conflicts or writes or removals or manifest_changed):
        raise DevbaseError(
            "pinned CI sync requires a clean no-op state; working tree drifted from manifest; "
            "run dev:check and fix drift; use explicit local sync/update flow for changes"
        )

    if conflicts and not force and not dry_run:
        for destination in sorted(conflicts):
            print(f"CONFLICT {destination}")
        print(
            "error: local modifications conflict with DevBase output; use --resolve overwrite to overwrite",
            file=sys.stderr,
        )
        return 1

    manifest_status: str | None = None
    if manifest_changed:
        manifest_status = "CREATE" if old_manifest_bytes is None else "UPDATE"

    output_actions = sorted(actions, key=lambda item: (item[1], item[0]))
    if manifest_status and not conflicts:
        output_actions.append((manifest_status, MANIFEST_REL))
        output_actions.sort(key=lambda item: (item[1], item[0]))

    if dry_run:
        if output_actions:
            for status, destination in output_actions:
                print(f"{status} {destination}")
        else:
            print("No changes")
        return 1 if conflicts else 0

    if remote and source != project:
        _publish_runtime(
            project,
            source,
            runtime_inputs(source, desired, components, config),
            new_manifest,
            restore=False,
        )
    for destination, content in writes:
        destination_path = project / destination
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        destination_path.write_bytes(content)
    for destination in removals:
        destination_path = project / destination
        if destination_path.exists() and not destination_path.is_dir():
            destination_path.unlink()
    if any(name.startswith(".devbase/packs/") for name in removals):
        for directory in (project / ".devbase/packs/licenses", project / ".devbase/packs"):
            if directory.is_dir() and not any(directory.iterdir()):
                directory.rmdir()
    if manifest_changed:
        old_manifest_path.parent.mkdir(parents=True, exist_ok=True)
        old_manifest_path.write_bytes(new_manifest_bytes)

    if output_actions:
        for status, destination in output_actions:
            print(f"{status} {destination}")
    else:
        print("No changes")
    return 0


# ---------------------------------------------------------------------------
# Gates and measurement


def _expand_gate_prefixes(
    data: dict[str, Any],
    checks: list[ProfileCheck],
    *,
    gates_path: Path | str | None = None,
) -> dict[str, Any]:
    source = str(gates_path) if gates_path is not None else GATES_REL
    extra = data.keys() - {"required", "tier_end", "profile_checks"}
    if extra:
        raise DevbaseError(f"gates: unexpected keys with [tier_end]: {', '.join(sorted(extra))}")
    tasks = data.get("required")
    if not isinstance(tasks, list) or not tasks:
        raise DevbaseError("gates: compact 'required' must be a non-empty array")
    ends: dict[str, int] = {}
    for index, name in enumerate(tasks, 1):
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[\w.][\w.:-]*", name)
            or name.removeprefix("dev:") in TIERS
            or name == "dev:measure"
        ):
            raise DevbaseError(f"gates: invalid compact task at position {index}")
        if name in ends:
            raise DevbaseError(f"gates: duplicate compact task '{name}'")
        ends[name] = index

    boundaries = data["tier_end"]
    if not isinstance(boundaries, dict) or boundaries.keys() != {"fast", "pre-push"}:
        raise DevbaseError("gates: [tier_end] requires exactly 'fast' and 'pre-push'")
    for tier, name in boundaries.items():
        if not isinstance(name, str) or name not in ends:
            raise DevbaseError(f"gates: tier_end.{tier} must name a required task")
    fast = ends[boundaries["fast"]]
    push = ends[boundaries["pre-push"]]
    if fast > push:
        raise DevbaseError("gates: tier_end.fast must not follow tier_end.pre-push")

    mapping = data.get("profile_checks", {})
    if not isinstance(mapping, dict):
        raise DevbaseError("gates: [profile_checks] must be a table")
    for key, value in mapping.items():
        if not key.strip() or not isinstance(value, str) or value not in ends:
            raise DevbaseError(
                f"gates: {source}: profile check '{key}' must map to a required task"
            )
    for check in checks:
        if check.task_name in ends:
            mapping.setdefault(check.key, check.task_name)
        mapped = mapping.get(check.key)
        if mapped and mapped.startswith("dev:check-") and mapped != check.task_name:
            raise DevbaseError(f"gates: {source}: '{check.key}' cannot use another generated check")
        if "fast" in check.tiers:
            continue
        # Check both the wrapper and the generated task if both are scheduled.
        lower, upper = (fast, push) if "pre-push" in check.tiers else (push, len(tasks))
        placement_errors: list[str] = []
        targets: list[tuple[str, str]] = []
        if mapped is not None:
            targets.append(("mapped task", mapped))
        if check.task_name != mapped and check.task_name in ends:
            targets.append(("generated task", check.task_name))
        for kind, task in targets:
            if task in ends and not lower < ends[task] <= upper:
                placement_errors.append(
                    f"gates: {source}: '{check.key}' {kind} '{task}' must run in "
                    f"{', '.join(check.tiers)} only"
                )
        if placement_errors:
            raise DevbaseError("\n".join(placement_errors))
    return {
        "required": tasks,
        "fast": tasks[:fast],
        "pre-push": tasks[:push],
        "full": tasks,
        "profile_checks": mapping,
    }


class _CompactGates(dict[str, Any]):
    """Keep validated declaration provenance outside the user-controlled mapping."""


def load_gates_file(project: Path, checks: list[ProfileCheck]) -> dict[str, Any]:
    gates_path = project / GATES_REL
    if not gates_path.is_file():
        raise DevbaseError(f"gates config not found: {gates_path}")
    try:
        data = tomllib.loads(gates_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise DevbaseError(f"invalid gates config {gates_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise DevbaseError(f"invalid gates config {gates_path}: root must be a TOML table")
    return (
        _CompactGates(_expand_gate_prefixes(data, checks, gates_path=gates_path))
        if "tier_end" in data
        else data
    )


def _invalid_gate_task_reason(name: Any) -> str | None:
    if not isinstance(name, str):
        return "task name must be a string"
    if not name.strip():
        return "task name must not be empty"
    if "\x00" in name:
        return "task name must not contain a NUL byte"
    if name.startswith("-"):
        return "task name must not be a flag"
    if "=" in name:
        return "task name must not be an assignment"
    if name.removeprefix("dev:") in TIERS or name == "dev:measure":
        return "task name must not recurse into a gate entry point"
    return None


def validate_gates_data(
    data: dict[str, Any],
    profile_checks: list[ProfileCheck] | None = None,
    *,
    check_keys: list[str] | None = None,
    gates_path: Path | str | None = None,
) -> list[str]:
    source = str(gates_path) if gates_path is not None else GATES_REL
    errors: list[str] = []
    for key in ("required", *TIERS):
        if key not in data:
            errors.append(f"gates: missing key '{key}'")
        elif not isinstance(data[key], list):
            errors.append(f"gates: '{key}' must be an array of task names")
    if errors:
        return errors

    if profile_checks is not None:
        check_keys = [check.key for check in profile_checks]
        checks_by_key = {check.key: check for check in profile_checks}
    else:
        checks_by_key = {}
    mapping_raw = data.get("profile_checks", {})
    mapping_is_table = isinstance(mapping_raw, dict)

    name_errors: list[str] = []
    for key in ("required", *TIERS):
        for position, item in enumerate(data[key], 1):
            reason = _invalid_gate_task_reason(item)
            if reason:
                name_errors.append(f"gates: {source}: key '{key}' position {position}: {reason}")
    if check_keys is not None and mapping_is_table:
        for key in check_keys:
            if key not in mapping_raw:
                continue
            mapped = mapping_raw[key]
            if not isinstance(mapped, str) or not mapped.strip():
                name_errors.append(
                    f"gates: {source}: [profile_checks] key '{key}': "
                    "mapping must be a non-empty task name"
                )
                continue
            reason = _invalid_gate_task_reason(mapped)
            if reason:
                name_errors.append(f"gates: {source}: [profile_checks] key '{key}': {reason}")
    if name_errors:
        return name_errors

    required = data["required"]
    fast = set(data["fast"])
    prepush = set(data["pre-push"])
    full = set(data["full"])
    in_any_tier = fast | prepush | full
    seen: set[str] = set()
    for check in required:
        if check in seen:
            continue
        seen.add(check)
        if check not in in_any_tier:
            errors.append(f"required check '{check}' is missing from every tier")
        if check not in full:
            errors.append(f"required check '{check}' missing from full tier")

    if check_keys is not None:
        if not mapping_is_table:
            errors.append(
                "gates: 'profile_checks' must be a table mapping profile check keys to task names"
            )
            mapping_raw = {}
        for key in check_keys:
            if key not in mapping_raw:
                errors.append(f"profile check '{key}' is not mapped in [profile_checks]")
                continue
            mapped = mapping_raw[key]
            if not isinstance(mapped, str) or not mapped.strip():
                errors.append(f"profile check '{key}' mapping must be a non-empty task name")
                continue
            check = checks_by_key.get(key)
            expected_task = (
                check.task_name if check is not None else f"dev:check-{key.replace('.', '-')}"
            )
            if mapped.startswith("dev:check-") and mapped != expected_task:
                errors.append(f"gates: {source}: '{key}' cannot use another generated check")
                continue
            if mapped not in in_any_tier:
                errors.append(
                    f"profile check '{key}' mapped task '{mapped}' is missing from every tier"
                )
            if mapped not in full:
                errors.append(
                    f"profile check '{key}' mapped task '{mapped}' is missing from full tier"
                )
            if check is not None and check.strict_tiers:
                tiers_by_name = {"fast": fast, "pre-push": prepush, "full": full}
                declared = set(check.tiers)
                undeclared = set(TIERS) - declared
                placements = [("mapped task", mapped)]
                own_task = check.task_name
                if own_task != mapped and (own_task in in_any_tier or own_task in set(required)):
                    placements.append(("generated task", own_task))
                for kind, task in placements:
                    if any(task not in tiers_by_name[tier] for tier in declared) or any(
                        task in tiers_by_name[tier] for tier in undeclared
                    ):
                        errors.append(
                            f"gates: {source}: '{key}' {kind} '{task}' must run in "
                            f"{', '.join(check.tiers)} only"
                        )
    return errors


def _load_gate_context(
    project: Path,
    devbase_override: str | None,
) -> tuple[dict[str, Any], list[ProfileCheck]]:
    config = load_config(project / CONFIG_REL)
    source = resolve_source(project, config, devbase_override)
    config = validate_config(config, source)
    profiles = canonical_profiles(config, source)
    profile_checks = load_profile_checks(source, profiles, config)
    data = load_gates_file(project, profile_checks)
    return data, profile_checks


def cmd_gates(project: Path, devbase_override: str | None = None, *, remote: bool = False) -> int:
    del remote
    try:
        data, profile_checks = _load_gate_context(project, devbase_override)
    except DevbaseError as exc:
        print(str(exc))
        return 1
    errors = validate_gates_data(data, profile_checks, gates_path=project / GATES_REL)
    if errors:
        for error in errors:
            print(error)
        return 1
    print("ok")
    return 0


def cmd_measure(project: Path, devbase_override: str | None = None, *, remote: bool = False) -> int:
    del remote
    try:
        data, profile_checks = _load_gate_context(project, devbase_override)
    except DevbaseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    errors = validate_gates_data(data, profile_checks, gates_path=project / GATES_REL)
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1

    tiers_output: list[dict[str, Any]] = []
    any_failed = False
    compact = isinstance(data, _CompactGates)
    tasks_output: list[dict[str, Any]] = []
    first_failure = None
    tier_start = finished = time.monotonic()
    for tier in TIERS:
        if not compact:
            tasks_output = []
            first_failure = None
            tier_start = finished = time.monotonic()
        for task_name in data[tier][len(tasks_output) :]:
            task_start = time.monotonic()
            try:
                proc = subprocess.run(
                    ["task", "--offline", str(task_name)],
                    cwd=str(project),
                    capture_output=True,
                    check=False,
                )
                exit_code = proc.returncode
            except (OSError, subprocess.SubprocessError):
                exit_code = 127
            finished = time.monotonic()
            elapsed = finished - task_start
            duration_ms = round(elapsed * 1000)
            tasks_output.append(
                {
                    "task": str(task_name),
                    "duration_ms": duration_ms,
                    "exit_code": exit_code,
                }
            )
            if exit_code != 0:
                any_failed = True
                if first_failure is None:
                    first_failure = {
                        "position": len(tasks_output),
                        "task": task_name,
                        "exit_code": exit_code,
                        "elapsed_ms": round((finished - tier_start) * 1000),
                    }
        tiers_output.append(
            {
                "tier": tier,
                "duration_ms": round((finished - tier_start) * 1000),
                "tasks": tasks_output.copy(),
                "first_failure": first_failure,
            }
        )

    result = {
        "schema_version": 1,
        "timing_mode": "single-pass-prefix" if compact else "independent",
        "project": str(project.resolve()),
        "tiers": tiers_output,
    }
    print(json.dumps(result, ensure_ascii=False))
    return 1 if any_failed else 0


# ---------------------------------------------------------------------------
# Check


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


def cmd_check(project: Path, devbase_override: str | None, *, remote: bool = False) -> int:
    config = load_config(project / CONFIG_REL)
    source = resolve_source(project, config, devbase_override)
    config = validate_config(config, source)
    profiles = canonical_profiles(config, source)
    components = effective_components(config, source)
    profile_checks = load_profile_checks(source, profiles, config)
    desired = build_desired(project, source, config, profiles, profile_checks)
    fingerprint = base_fingerprint(source, desired, components, config)
    pinned_checkout = devbase_override is not None and not remote

    issues: list[str] = []
    gates_path = project / GATES_REL
    if gates_path.exists():
        try:
            gates_data = load_gates_file(project, profile_checks)
            for error in validate_gates_data(gates_data, profile_checks, gates_path=gates_path):
                issues.append(f"GATES: {error}")
        except DevbaseError as exc:
            issues.append(f"GATES: {exc}")

    manifest: dict[str, Any] | None = None
    manifest_error: str | None = None
    try:
        manifest = load_manifest(project)
    except DevbaseError as exc:
        manifest_error = str(exc)
        issues.append(f"MANIFEST: {manifest_error}")

    recorded_files: dict[str, Any] = {}
    if manifest is None:
        if manifest_error is None:
            issues.append(f"MISSING {MANIFEST_REL}")
    else:
        recorded_files = manifest["files"]
        if manifest.get("config_fingerprint") != _config_fingerprint(config):
            issues.append(f"OUTDATED {CONFIG_REL}: run task dev:sync")
        if manifest.get("check_keys") != [check.key for check in profile_checks]:
            issues.append(f"OUTDATED {MANIFEST_REL} check_keys")
        if (remote or pinned_checkout) and not gates_path.exists():
            issues.append(f"MISSING {GATES_REL}")
        recorded_fingerprint = manifest.get("base_fingerprint")
        if recorded_fingerprint != fingerprint:
            issues.append(f"STALE_BASE recorded {recorded_fingerprint} current {fingerprint}")
        schema_version = manifest.get("schema_version")
        if schema_version != 3:
            issues.append(
                f"OUTDATED {MANIFEST_REL} schema_version recorded {schema_version} current 3"
            )
        if "base_source" not in manifest:
            issues.append(f"OUTDATED {MANIFEST_REL} base_source missing")
        elif schema_version == 3:
            recorded_commit = manifest["base_source"]["commit"]
            if manifest.get("runtime_sha256") != _runtime_digest(recorded_commit, fingerprint):
                issues.append(f"OUTDATED {MANIFEST_REL} runtime_sha256: run task dev:sync")
            if pinned_checkout and recorded_commit != (
                current_commit := resolve_source_commit(source)
            ):
                issues.append(
                    f"BASE_SOURCE_COMMIT recorded {recorded_commit} current {current_commit}"
                )
        if manifest.get("profiles") != profiles:
            issues.append(
                f"OUTDATED {MANIFEST_REL} profiles recorded {manifest.get('profiles')} current {profiles}"
            )
        if manifest.get("components") != components:
            issues.append(
                f"OUTDATED {MANIFEST_REL} components recorded "
                f"{manifest.get('components')} current {components}"
            )

    for destination in sorted(desired):
        info = desired[destination]
        destination_path = _project_path(project, destination)
        entry = recorded_files.get(destination)
        exists = destination_path.is_file()
        if not exists:
            issues.append(f"MISSING {destination}")
        if entry is None:
            issues.append(f"OUTDATED {destination}")
            continue
        recorded_hash = entry.get("sha256") if isinstance(entry, dict) else None
        if exists and hashlib.sha256(destination_path.read_bytes()).hexdigest() != recorded_hash:
            issues.append(f"MODIFIED {destination}")
        expected = _manifest_entry(info["artifact"], info["sha256"])
        if not isinstance(entry, dict) or any(
            entry.get(key) != value for key, value in expected.items()
        ):
            issues.append(f"OUTDATED {destination}")

    for destination in sorted(set(recorded_files) - set(desired)):
        issues.append(f"UNDESIRED {destination}")
        destination_path = project / destination
        if destination_path.is_file():
            entry = recorded_files[destination]
            recorded_hash = entry.get("sha256") if isinstance(entry, dict) else None
            if hashlib.sha256(destination_path.read_bytes()).hexdigest() != recorded_hash:
                issues.append(f"MODIFIED {destination}")

    warnings = _tool_drift_warnings(project, source)
    for issue in issues:
        print(issue)
    for warning in warnings:
        print(warning)
    if issues:
        return 1
    print("OK")
    return 0


def _dispatch(
    project: Path, override: str | None, command: str, ref: str, task: str | None, remote: bool
) -> int:
    config = validate_config(load_config(project / CONFIG_REL))
    source = resolve_source(project, config, override)
    components = effective_components(config)
    checks = load_profile_checks(source, None, config)
    manifest = load_manifest(project)
    if (
        not manifest
        or manifest.get("components") != components
        or manifest.get("config_fingerprint") != _config_fingerprint(config)
        or manifest.get("check_keys") != [check.key for check in checks]
        or manifest["schema_version"] != 3
        or manifest.get("runtime_sha256")
        != _runtime_digest(manifest["base_source"]["commit"], manifest["base_fingerprint"])
    ):
        raise DevbaseError(f"OUTDATED {MANIFEST_REL}: run task dev:sync")
    _check_project_configs(project, config)
    os.environ["DEVBASE_RUNTIME"] = str(source)
    targets = config["overrides"].get("tombi_uv", [])
    if targets and (command == "staged" or task == "dev:check-docs-tombi-lint"):
        desired = build_desired(project, source, config, None)
        if base_fingerprint(source, desired, components, config) != manifest["base_fingerprint"]:
            raise DevbaseError("tombi_uv: stale runtime, run task dev:sync")
    if command != "run-check":
        yaml = render_hooks(source, components) if command == "staged" else ""
        if targets and command == "staged":
            lint = "run: tombi lint --offline {staged_files}"
            if yaml.count(lint) != 1:
                raise DevbaseError("tombi_uv: expected one staged Tombi lint command")
            os.environ["DEVBASE_TOMBI_UV"] = json.dumps(targets)
            yaml = yaml.replace(
                lint,
                lint
                + ' && python3 -I -B "$DEVBASE_RUNTIME/scripts/tombi_uv.py" --staged {staged_files}',
            )
        hooks = runpy.run_path(str(source / "scripts/devbase_hooks.py"))
        return hooks["run"](command, project, source, ref, yaml)
    for check in checks:
        if check.task_name == task:
            if check.key == "core.sync-check":
                return cmd_check(project, override, remote=remote)
            body = render_profile_check_tasks([check], "")
            status = subprocess.run(
                ["task", "--offline", "--taskfile", "-", check.task_name],
                input=f"version: '3'\ntasks:\n{body}\n",
                text=True,
                cwd=project,
                check=False,
            ).returncode
            if status or not targets or check.key != "docs.tombi-lint":
                return status
            return subprocess.run(
                [sys.executable, "-I", "-B", str(source / UV_CHECK)],
                cwd=project,
                env=dict(os.environ, DEVBASE_TOMBI_UV=json.dumps(targets)),
                check=False,
            ).returncode
    raise DevbaseError(f"unknown or unselected check: {task}")


def _default_config_text(project: Path) -> str:
    holder = "Project Owner"
    try:
        proc = subprocess.run(
            ["git", "-C", str(project), "config", "--get", "user.name"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            holder = proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    year = time.strftime("%Y")
    return (
        "# DevBase project configuration. Project-owned; no local DevBase checkout is required.\n"
        "[devbase]\n"
        'profiles = ["core"]\n'
        "components = []\n"
        "exclude_components = []\n"
        "extensions = []\n"
        "\n"
        "[license]\n"
        f"copyright_holder = {json.dumps(holder, ensure_ascii=False)}\n"
        f"copyright_year = {json.dumps(year)}\n"
        "\n"
        "[overrides]\n"
        "exclude = []\n"
        "excluded_tools = []\n"
        "\n"
        "[overrides.paths]\n"
    )


def _default_gates(checks: list[ProfileCheck]) -> str:
    lines = [
        "# Project-owned. Add project checks to the tiers and keep all required tasks in full."
    ]
    for tier in ("required", *TIERS):
        names = [
            check.task_name
            for check in checks
            if tier in ("required", "full")
            or tier in check.tiers
            or (tier == "pre-push" and "fast" in check.tiers and not check.strict_tiers)
        ]
        # A trailing comma keeps even short arrays multiline under Tombi.
        if names:
            lines.append(f"{tier} = [")
            lines.extend(f"  {json.dumps(name)}," for name in names)
            lines.append("]")
        else:
            lines.append(f"{tier} = []")
    lines.extend(["", "[profile_checks]"])
    lines.extend(f'"{check.key}" = "{check.task_name}"' for check in checks)
    return "\n".join(lines) + "\n"


def cmd_setup(
    project: Path,
    devbase_override: str | None,
    *,
    remote: bool = False,
    expected_commit: str | None = None,
    expected_include_sha256: str | None = None,
) -> int:
    manifest = load_manifest(project)
    if devbase_override is not None and remote:
        source = Path(devbase_override).expanduser().resolve()
        if not source.is_dir():
            raise DevbaseError(f"DevBase source not found: {source}")
        if expected_commit is not None or expected_include_sha256 is not None:
            verify_expected_source(source, expected_commit, expected_include_sha256, required=True)
        elif manifest is not None:
            include = source / "remote/taskfile.yml"
            if include.is_symlink() or not include.is_file():
                raise DevbaseError("Missing or unsafe DevBase include in restore checkout")
            if resolve_source_commit(source) != manifest["base_source"]["commit"]:
                raise DevbaseError("DevBase setup restore must use the exact manifest commit")
        else:
            verify_expected_source(source, None, None, required=True)
    elif expected_commit is not None or expected_include_sha256 is not None:
        config_for_source = load_config(project / CONFIG_REL)
        verify_expected_source(
            resolve_source(project, config_for_source, devbase_override),
            expected_commit,
            expected_include_sha256,
            required=False,
        )
    if manifest:
        if cmd_check(project, devbase_override):
            return 1
        config = load_config(project / CONFIG_REL)
        source = resolve_source(project, config, devbase_override)
        if source != project:
            desired = build_desired(project, source, config, None)
            inputs = runtime_inputs(source, desired, effective_components(config), config)
            _publish_runtime(project, source, inputs, manifest, restore=True)
        return 0
    config_path = project / CONFIG_REL
    if not config_path.is_file():
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(_default_config_text(project), encoding="utf-8")
        print(f"CREATE {CONFIG_REL}")
    gates_path = project / GATES_REL
    if gates_path.exists():
        if cmd_gates(project, devbase_override):
            return 1
    else:
        config = load_config(config_path)
        _check_project_configs(project, config)
        source = resolve_source(project, config, devbase_override)
        checks = load_profile_checks(source, canonical_profiles(config, source), config)
        gates_path.write_text(_default_gates(checks), encoding="utf-8")
        print(f"CREATE {GATES_REL}")
    return cmd_sync(
        project,
        devbase_override,
        dry_run=False,
        resolve=None,
        remote=remote,
        expected_commit=expected_commit,
        expected_include_sha256=expected_include_sha256,
    )


def cmd_tier(project: Path, devbase_override: str | None, tier: str) -> int:
    data, checks = _load_gate_context(project, devbase_override)
    errors = validate_gates_data(data, checks, gates_path=project / GATES_REL)
    if errors:
        raise DevbaseError("\n".join(errors))
    for name in data[tier]:
        result = subprocess.run(["task", "--offline", name], cwd=project, check=False)
        if result.returncode:
            return result.returncode
    return 0


def _shfmt_path(value: str) -> str:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise DevbaseError(f"expected a project-relative shfmt path: {value!r}")
    return path.as_posix()


def _matches_shfmt_path(parts: tuple[str, ...], pattern: str) -> bool:
    """Track matched path prefixes. Only a whole ** segment can cross slashes."""
    offsets = {0}
    for segment in pattern.split("/"):
        if not offsets:
            return False
        if segment == "**":
            offsets = set(range(min(offsets), len(parts) + 1))
        else:
            offsets = {i + 1 for i in offsets if i < len(parts) and fnmatchcase(parts[i], segment)}
    return len(parts) in offsets


def cmd_check_shfmt(project: Path, staged: bool, files: list[str]) -> int:
    config = load_config(project / CONFIG_REL)
    if "shell.shfmt" not in effective_components(config):
        return 0
    requested = {_shfmt_path(name) for name in files}
    excludes = [_shfmt_path(pattern) for pattern in _patterns_for(config, "shfmt")]

    def git(*args: str) -> bytes:
        # Preserve alternate indexes and never fetch missing blobs in a partial clone.
        return subprocess.check_output(
            ["git", *args], cwd=project, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"}
        )

    try:
        if staged:
            changed = git(
                "diff",
                "--cached",
                "--relative",
                "--no-renames",
                "--name-only",
                "--diff-filter=ACMRTU",
                "-z",
                "--",
            )
            candidates = {os.fsdecode(name) for name in changed.split(b"\0") if name}
            requested = requested & candidates if requested else candidates
            if not requested:
                return 0
        failed = False
        for entry in git("ls-files", "--stage", "-z", "--").split(b"\0"):
            if not entry:
                continue
            metadata, raw_name = entry.split(b"\t", 1)
            name = os.fsdecode(raw_name)
            if not name.endswith(".sh") or (requested and name not in requested):
                continue
            parts = Path(name).parts
            if {".agents", ".devbase", ".git"}.intersection(parts[:-1]) or any(
                _matches_shfmt_path(parts, pattern) for pattern in excludes
            ):
                continue
            mode, oid, stage = metadata.split()
            if stage != b"0":
                raise DevbaseError(f"unmerged script: {name}")
            if mode not in (b"100644", b"100755"):
                continue
            if staged:
                data = git("cat-file", "blob", oid.decode("ascii"))
            else:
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
    config_path = project / CONFIG_REL
    if not config_path.is_file():
        return 1
    try:
        config = load_config(config_path)
        config = validate_config(config)
        effective = set(_compute_effective_components(config))
    except DevbaseError:
        return 1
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
        help="Explicitly resolve local-edit conflicts",
    )

    check_parser = subparsers.add_parser("check", help="Detect drift")
    _add_common_options(check_parser, suppress=True)

    measure_parser = subparsers.add_parser("measure", help="Measure gate tiers")
    _add_common_options(measure_parser, suppress=True)

    gates_parser = subparsers.add_parser("gates", help="Validate gate tiers")
    _add_common_options(gates_parser, suppress=True)

    setup_parser = subparsers.add_parser(
        "setup", help="Create default project config when missing, then sync managed files"
    )
    _add_common_options(setup_parser, suppress=True)
    setup_parser.add_argument("--ref")
    for command in ("hook", "hook-check", "staged"):
        hook = subparsers.add_parser(command)
        _add_common_options(hook, suppress=True)
        hook.add_argument("--ref", default="")
    run_check = subparsers.add_parser("run-check")
    _add_common_options(run_check, suppress=True)
    run_check.add_argument("task")
    for tier in TIERS:
        _add_common_options(subparsers.add_parser(tier, help=f"Run the {tier} tier"), suppress=True)

    shfmt_parser = subparsers.add_parser("check-shfmt", help="Check tracked shell formatting")
    _add_common_options(shfmt_parser, suppress=True)
    shfmt_parser.add_argument("--staged", action="store_true", help="Read changed index blobs")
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
        for path in (CONFIG_REL, MANIFEST_REL, GATES_REL):
            _project_path(project, path)
        if args.command == "sync":
            return cmd_sync(
                project,
                devbase,
                bool(args.dry_run),
                args.resolve,
                remote=remote,
                expected_commit=getattr(args, "expected_commit", None),
                expected_include_sha256=getattr(args, "expected_include_sha256", None),
            )
        if args.command == "check":
            return cmd_check(project, devbase, remote=remote)
        if args.command == "gates":
            return cmd_gates(project, devbase, remote=remote)
        if args.command == "measure":
            return cmd_measure(project, devbase, remote=remote)
        if args.command == "setup":
            result = cmd_setup(
                project,
                devbase,
                remote=remote,
                expected_commit=getattr(args, "expected_commit", None),
                expected_include_sha256=getattr(args, "expected_include_sha256", None),
            )
            if result or args.ref is None:
                return result
            return _dispatch(project, devbase, "install", args.ref, None, remote)
        if args.command in ("hook", "hook-check", "staged", "run-check"):
            return _dispatch(
                project,
                devbase,
                args.command,
                getattr(args, "ref", ""),
                getattr(args, "task", None),
                remote,
            )
        if args.command in TIERS:
            return cmd_tier(project, devbase, args.command)
        if args.command == "check-shfmt":
            return cmd_check_shfmt(project, args.staged, args.files)
        if args.command == "component-enabled":
            return cmd_component_enabled(project, list(args.components))
    except (DevbaseError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
