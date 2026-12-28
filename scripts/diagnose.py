#!/usr/bin/env python3
"""Read-only pre-Task diagnostics for known DevBase 0.2.0 project files."""

from __future__ import annotations

import errno
import json
import os
import re
import stat
import sys
import tomllib
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
OPERATION = "diagnose"
PRODUCER = "devbase-diagnose"
FORMAT = "0.2.0"
CAPABILITIES = ("diagnose.known-files", "diagnose.neighbor-compatibility")
MAX_FILE_BYTES = 1024 * 1024
KNOWN_FILES = tuple(
    sorted(
        (
            "taskfile.yml",
            "lefthook.yml",
            ".devbase/config.toml",
            ".devbase/manifest.json",
            ".devbase/gates.toml",
        )
    )
)
CHECK_ORDER = ("taskfile", "config", "manifest", "gates", "tools", "neighbor")
PHASE_ORDER = (
    "request",
    "project",
    "files",
    "config",
    "manifest",
    "gates",
    "tools",
    "neighbor",
    "internal",
)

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
COMPONENT_TOOLS = {
    "core.sync": (),
    "core.taskfile": ("task",),
    "core.lefthook": ("lefthook", "gitleaks"),
    "core.editorconfig": (),
    "core.license": (),
    "core.license-policy": ("trivy",),
    "docs.ryl": ("ryl",),
    "docs.tombi": ("tombi",),
    "docs.markdownlint": ("markdownlint-cli2",),
    "docs.mdformat": ("mdformat",),
    "shell.shellcheck": ("shellcheck",),
    "shell.shfmt": ("shfmt",),
    "python.ruff": ("ruff",),
    "python.ty": ("ty",),
    "python.uv": ("uv",),
    "python.pytest": ("uv",),
    "rust.rustfmt": ("cargo",),
    "rust.clippy": ("cargo",),
    "rust.nextest": ("cargo-nextest",),
    "rust.deny": ("cargo-deny",),
    "node.oxlint": ("oxlint",),
    "node.oxfmt": ("oxfmt",),
    "ci.actionlint": ("actionlint",),
    "ci.zizmor": ("zizmor",),
    "ci.github": (),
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
COMPONENT_BINARIES = {
    **COMPONENT_TOOLS,
    "rust.nextest": ("cargo", "cargo-nextest"),
    "rust.deny": ("cargo", "cargo-deny"),
    "go.fmt": ("gofmt",),
}
COMPONENT_CHECKS = {
    "core.sync": ("core.sync-check",),
    "core.taskfile": (),
    "core.lefthook": ("core.lefthook-validate",),
    "core.editorconfig": (),
    "core.license": (),
    "core.license-policy": ("core.license-policy",),
    "docs.ryl": ("docs.ryl-check", "docs.ryl-format"),
    "docs.tombi": ("docs.tombi-lint", "docs.tombi-format"),
    "docs.markdownlint": ("docs.markdownlint",),
    "docs.mdformat": ("docs.mdformat",),
    "shell.shellcheck": ("shell.shellcheck",),
    "shell.shfmt": ("shell.shfmt",),
    "python.ruff": ("python.ruff-check", "python.ruff-format"),
    "python.ty": ("python.ty",),
    "python.uv": ("python.uv-lock",),
    "python.pytest": ("python.pytest",),
    "rust.rustfmt": ("rust.rustfmt",),
    "rust.clippy": ("rust.clippy",),
    "rust.nextest": ("rust.nextest",),
    "rust.deny": ("rust.deny",),
    "node.oxlint": ("node.oxlint",),
    "node.oxfmt": ("node.oxfmt",),
    "ci.actionlint": ("ci.actionlint",),
    "ci.zizmor": ("ci.zizmor",),
    "ci.github": (),
    "security.secrets": ("security.secrets",),
    "security.vulnerabilities": ("security.vulnerabilities",),
    "typescript.oxlint": ("typescript.oxlint",),
    "typescript.oxfmt": ("typescript.oxfmt-format",),
    "typescript.tsc": ("typescript.tsc",),
    "typescript.vitest": ("typescript.vitest",),
    "go.fmt": ("go.gofmt",),
    "go.vet": ("go.vet",),
    "go.staticcheck": ("go.staticcheck",),
    "go.govulncheck": ("go.govulncheck",),
}
ROLE_NAMES = {
    "project_gitfile": ".git",
    "commondir": "commondir",
    "config": "config",
    "config.worktree": "config.worktree",
    "worktree_gitdir": "gitdir",
    "worktree_gitfile": ".git",
}
MANDATORY_COMPONENTS = ("core.sync", "core.taskfile")
FILE_CHECK = {
    "taskfile.yml": ("taskfile", "files", "TASKFILE_MISSING"),
    "lefthook.yml": ("taskfile", "files", "LEFTHOOK_MISSING"),
    ".devbase/config.toml": ("config", "config", "CONFIG_MISSING"),
    ".devbase/manifest.json": ("manifest", "manifest", "MANIFEST_MISSING"),
    ".devbase/gates.toml": ("gates", "gates", "GATES_MISSING"),
}
FULL_SHA_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


class _OpaqueNeighbor(Exception):
    """Evidence exists but static inference is not provable."""


def _inside(root: Path, path: Path) -> Path | None:
    normalized = Path(os.path.normpath(str(path)))
    if normalized != root and root not in normalized.parents:
        return None
    return normalized


def _has_surrogate(value: str) -> bool:
    return any(0xD800 <= ord(char) <= 0xDFFF for char in value)


def _safe_text(value: str | None) -> str | None:
    if value is None or _has_surrogate(value):
        return None
    return value


def _walk_no_symlinks(
    root: Path, target: Path, expected: str
) -> tuple[str, os.stat_result | None, str]:
    normalized = _inside(root, target)
    if normalized is None:
        return "unsafe", None, "escape"
    relative = normalized.relative_to(root)
    current = root
    if not relative.parts:
        try:
            info = os.lstat(root)
        except OSError:
            return "unreadable", None, "permission"
        if expected == "dir" and not stat.S_ISDIR(info.st_mode):
            return "unsafe", None, "not_directory"
        if expected == "file" and not stat.S_ISREG(info.st_mode):
            return "unsafe", None, "special"
        return "ok", info, ""
    for index, part in enumerate(relative.parts):
        if part in ("", ".", ".."):
            return "unsafe", None, "escape"
        current = current / part
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            return "missing", None, "missing"
        except PermissionError:
            return "unreadable", None, "permission"
        except OSError as exc:
            if exc.errno in (errno.ENOENT, errno.ENOTDIR):
                return "missing", None, "missing"
            return "unreadable", None, "io"
        if stat.S_ISLNK(info.st_mode):
            return "unsafe", None, "symlink"
        last = index == len(relative.parts) - 1
        if not last:
            if not stat.S_ISDIR(info.st_mode):
                return "unsafe", None, "not_directory"
            continue
        if expected == "file" and not stat.S_ISREG(info.st_mode):
            return "unsafe", None, "special"
        if expected == "dir" and not stat.S_ISDIR(info.st_mode):
            return "unsafe", None, "not_directory"
        if expected == "any" and not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            return "unsafe", None, "special"
    return "ok", info, ""


def _index_identities(root: Path, directories: list[Path]) -> set[tuple[int, int]]:
    identities: set[tuple[int, int]] = set()
    for directory in directories:
        state, _info, _kind = _walk_no_symlinks(root, directory, "dir")
        if state != "ok":
            continue
        try:
            entries = list(directory.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.name != "index" and not entry.name.startswith("sharedindex."):
                continue
            state, info, _kind = _walk_no_symlinks(root, entry, "file")
            if state == "ok" and info is not None:
                identities.add((info.st_dev, info.st_ino))
    return identities


def _initial_index_identities(root: Path) -> set[tuple[int, int]]:
    directories: list[Path] = []
    dotgit = root / ".git"
    state, _info, _kind = _walk_no_symlinks(root, dotgit, "dir")
    if state == "ok":
        directories.append(dotgit)
        worktrees = dotgit / "worktrees"
        state, _info, _kind = _walk_no_symlinks(root, worktrees, "dir")
        if state == "ok":
            try:
                entries = sorted(worktrees.iterdir(), key=lambda item: item.name)
            except OSError:
                entries = []
            for entry in entries:
                state, _info, _kind = _walk_no_symlinks(root, entry, "dir")
                if state == "ok":
                    directories.append(entry)
    return _index_identities(root, directories)


def _is_index_name(name: str) -> bool:
    return name == "index" or name.startswith("sharedindex.")


def _read_bytes(
    root: Path,
    target: Path,
    *,
    forbidden_inodes: set[tuple[int, int]] | None = None,
) -> tuple[str, str, bytes | None]:
    state, info, kind = _walk_no_symlinks(root, target, "file")
    if state != "ok" or info is None:
        return state, kind, None
    if _is_index_name(target.name):
        return "unsafe", "index", None
    if info.st_nlink != 1:
        return "unsafe", "hardlink", None
    forbidden = forbidden_inodes or set()
    if (info.st_dev, info.st_ino) in forbidden:
        return "unsafe", "index", None
    if info.st_size > MAX_FILE_BYTES:
        return "too_large", "too_large", None
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_CLOEXEC", 0)
    try:
        descriptor = os.open(target, flags)
    except FileNotFoundError:
        return "missing", "missing", None
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.ENOTDIR):
            return "unsafe", "symlink", None
        if exc.errno in (errno.EACCES, errno.EPERM):
            return "unreadable", "permission", None
        return "unreadable", "io", None
    try:
        current = os.fstat(descriptor)
        if (
            not stat.S_ISREG(current.st_mode)
            or current.st_nlink != 1
            or (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino)
            or (current.st_dev, current.st_ino) in forbidden
            or _is_index_name(target.name)
        ):
            return "unsafe", "special", None
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(65536, MAX_FILE_BYTES + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > MAX_FILE_BYTES:
                return "too_large", "too_large", None
        return "regular", "", b"".join(chunks)
    except OSError:
        return "unreadable", "io", None
    finally:
        os.close(descriptor)


def _parse_config(data: bytes) -> dict[str, Any] | None:
    try:
        raw = tomllib.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    if not isinstance(raw, dict) or not isinstance(raw.get("devbase"), dict):
        return None
    devbase = raw["devbase"]

    def strings(value: Any, *, default: list[str]) -> list[str] | None:
        if value is None:
            return list(default)
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            return None
        return list(value)

    profiles = strings(devbase.get("profiles"), default=["core"])
    components = strings(devbase.get("components"), default=[])
    excluded = strings(devbase.get("exclude_components"), default=[])
    if profiles is None or components is None or excluded is None:
        return None
    if not isinstance(devbase.get("source", ""), str):
        return None
    extensions = strings(devbase.get("extensions"), default=[])
    if extensions is None:
        return None
    if any(profile not in PROFILES for profile in profiles):
        return None
    if any(component not in COMPONENTS for component in components + excluded):
        return None
    if any(component in MANDATORY_COMPONENTS for component in excluded):
        return None
    overrides = raw.get("overrides", {})
    if not isinstance(overrides, dict):
        return None
    global_exclude = strings(overrides.get("exclude"), default=[])
    excluded_tools = strings(overrides.get("excluded_tools"), default=[])
    if global_exclude is None or excluded_tools is None:
        return None
    paths = overrides.get("paths", {})
    if not isinstance(paths, dict):
        return None
    for value in paths.values():
        if strings(value, default=[]) is None:
            return None
    return {
        "profiles": profiles,
        "components": components,
        "exclude_components": excluded,
        "excluded_tools": excluded_tools,
    }


def _components_from_config(config: dict[str, Any]) -> list[str]:
    profiles = {"core", *config["profiles"]}
    selected = {component for component in COMPONENTS if COMPONENT_PROFILE[component] in profiles}
    selected.update(config["components"])
    selected -= set(config["exclude_components"])
    excluded_tools = set(config["excluded_tools"])
    for component in list(selected):
        tools = COMPONENT_TOOLS.get(component, ())
        if tools and all(tool in excluded_tools for tool in tools):
            selected.remove(component)
    return sorted(selected)


def _parse_manifest(data: bytes) -> tuple[str, dict[str, Any] | None]:
    try:
        raw = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "invalid", None
    if not isinstance(raw, dict):
        return "invalid", None
    version = raw.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version != 3:
        return "unsupported", None
    base = raw.get("base_source")
    if (
        not isinstance(base, dict)
        or base.get("url") != "https://github.com/kisev/devbase.git"
        or not isinstance(base.get("commit"), str)
        or not FULL_SHA_RE.fullmatch(base["commit"])
    ):
        return "invalid", None
    if not isinstance(raw.get("base_fingerprint"), str):
        return "invalid", None
    if not isinstance(raw.get("base_revision"), str):
        return "invalid", None
    profiles = raw.get("profiles")
    if not isinstance(profiles, list) or not all(isinstance(item, str) for item in profiles):
        return "invalid", None
    components = raw.get("components", [])
    if not isinstance(components, list) or not all(isinstance(item, str) for item in components):
        return "invalid", None
    files = raw.get("files")
    if not isinstance(files, dict):
        return "invalid", None
    for destination, entry in files.items():
        if not isinstance(destination, str) or not isinstance(entry, dict):
            return "invalid", None
        for field in ("source", "profile", "tool", "sha256"):
            if not isinstance(entry.get(field), str):
                return "invalid", None
    return "valid", {"components": components}


def _parse_gates(data: bytes) -> bool:
    try:
        raw = tomllib.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError):
        return False
    if not isinstance(raw, dict):
        return False
    required = raw.get("required")
    if (
        not isinstance(required, list)
        or not required
        or not all(isinstance(item, str) for item in required)
    ):
        return False
    mapping = raw.get("profile_checks", {})
    if not isinstance(mapping, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in mapping.items()
    ):
        return False
    if "tier_end" in raw:
        if set(raw) - {"required", "tier_end", "profile_checks"}:
            return False
        end = raw.get("tier_end")
        if not isinstance(end, dict) or set(end) != {"fast", "pre-push"}:
            return False
        if any(not isinstance(value, str) or value not in required for value in end.values()):
            return False
        if required.index(end["fast"]) > required.index(end["pre-push"]):
            return False
    else:
        for key in ("fast", "pre-push", "full"):
            value = raw.get(key)
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                return False
    return True


def _find_tool(name: str, path_value: str | None) -> str:
    if not path_value:
        return "missing"
    for entry in path_value.split(os.pathsep):
        if not entry:
            continue
        candidate = Path(entry) / name
        try:
            info = os.stat(candidate)
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and os.access(candidate, os.X_OK):
            return "found"
    return "missing"


def _read_metadata_text(
    root: Path,
    path: Path,
    role: str,
    forbidden_inodes: set[tuple[int, int]],
    *,
    parent: Path,
) -> str | None:
    if path.parent != parent or path.name != ROLE_NAMES[role]:
        raise _OpaqueNeighbor
    state, _kind, data = _read_bytes(root, path, forbidden_inodes=forbidden_inodes)
    if state == "missing":
        return None
    if state != "regular" or data is None:
        raise _OpaqueNeighbor
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise _OpaqueNeighbor from exc


def _parse_git_config(text: str) -> dict[tuple[str, str | None, str], str]:
    entries: dict[tuple[str, str | None, str], str] = {}
    section: str | None = None
    subsection: str | None = None
    header = re.compile(r'\[([A-Za-z0-9.-]+)(?:\s+"([^"\\]*)"\s*)?\]')
    key_re = re.compile(r"[A-Za-z][A-Za-z0-9-]*")
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("["):
            match = header.fullmatch(line)
            if not match:
                raise _OpaqueNeighbor
            section = match.group(1).lower()
            subsection = match.group(2)
            if section in ("include", "includeif"):
                raise _OpaqueNeighbor
            if section == "core" and subsection is not None:
                raise _OpaqueNeighbor
            continue
        if section is None:
            raise _OpaqueNeighbor
        if any(char in line for char in ('"', "\\", "#", ";")):
            raise _OpaqueNeighbor
        if "=" in line:
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
        else:
            parts = line.split(None, 1)
            key = parts[0]
            value = parts[1].strip() if len(parts) == 2 else "true"
        if not key_re.fullmatch(key) or value == "":
            raise _OpaqueNeighbor
        entries[(section, subsection, key.lower())] = value
    return entries


def _git_config(
    root: Path,
    path: Path,
    *,
    forbidden_inodes: set[tuple[int, int]],
    parent: Path,
    role: str,
) -> dict[tuple[str, str | None, str], str]:
    text = _read_metadata_text(root, path, role, forbidden_inodes, parent=parent)
    return {} if text is None else _parse_git_config(text)


def _parse_gitdir_pointer(text: str, base: Path) -> Path:
    lines = text.splitlines()
    if len(lines) != 1:
        raise _OpaqueNeighbor
    match = re.fullmatch(r"gitdir:\s*(.+)", lines[0].strip())
    if not match:
        raise _OpaqueNeighbor
    candidate = Path(match.group(1).strip())
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate


def _parse_worktree_gitdir(text: str, base: Path) -> Path:
    lines = text.splitlines()
    if len(lines) != 1 or not lines[0].strip():
        raise _OpaqueNeighbor
    candidate = Path(lines[0].strip())
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate


def _inspect_neighbor(root: Path) -> tuple[str, str]:
    initial_ids = _initial_index_identities(root)
    dotgit = root / ".git"
    state, info, _kind = _walk_no_symlinks(root, dotgit, "any")
    if state != "ok" or info is None:
        return "unknown", "neighbor:git:opaque"
    try:
        if stat.S_ISDIR(info.st_mode):
            gitdir = dotgit
        else:
            text = _read_metadata_text(root, dotgit, "project_gitfile", initial_ids, parent=root)
            if text is None:
                raise _OpaqueNeighbor
            gitdir = _inside(root, _parse_gitdir_pointer(text, root))
            if gitdir is None or gitdir.name != ".git":
                raise _OpaqueNeighbor
        state, info, _kind = _walk_no_symlinks(root, gitdir, "dir")
        if state != "ok" or info is None:
            raise _OpaqueNeighbor
        gitdir_ids = initial_ids | _index_identities(root, [gitdir])
        common = gitdir
        commondir_text = _read_metadata_text(
            root, gitdir / "commondir", "commondir", gitdir_ids, parent=gitdir
        )
        if commondir_text is not None:
            common_text = commondir_text.strip()
            if not common_text:
                raise _OpaqueNeighbor
            candidate = Path(common_text)
            if not candidate.is_absolute():
                candidate = gitdir / candidate
            normalized = _inside(root, candidate)
            if normalized is None or normalized.name != ".git":
                raise _OpaqueNeighbor
            state, info, _kind = _walk_no_symlinks(root, normalized, "dir")
            if state != "ok" or info is None:
                raise _OpaqueNeighbor
            common = normalized
            gitdir_ids |= _index_identities(root, [common])
        root_normalized = _inside(root, root)
        if root_normalized is None:
            raise _OpaqueNeighbor
        common_entries = _git_config(
            root,
            common / "config",
            forbidden_inodes=gitdir_ids,
            parent=common,
            role="config",
        )
        worktree_config_enabled = common_entries.get(
            ("extensions", None, "worktreeconfig"), "false"
        )
        worktree_config_enabled = worktree_config_enabled.lower() in {"true", "yes", "on", "1"}
        trees = [{"root": root_normalized, "gitdir": gitdir}]
        worktrees_dir = common / "worktrees"
        state, info, _kind = _walk_no_symlinks(root, worktrees_dir, "dir")
        if state == "missing":
            entries_list: list[Path] = []
        elif state == "ok" and info is not None:
            try:
                entries_list = sorted(worktrees_dir.iterdir(), key=lambda item: item.name)
            except OSError as exc:
                raise _OpaqueNeighbor from exc
        else:
            raise _OpaqueNeighbor
        valid_entries: list[Path] = []
        for entry in entries_list:
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", entry.name):
                raise _OpaqueNeighbor
            state, info, _kind = _walk_no_symlinks(root, entry, "dir")
            if state != "ok" or info is None:
                raise _OpaqueNeighbor
            valid_entries.append(entry)
        metadata_ids = gitdir_ids | _index_identities(root, [common, *valid_entries])
        for entry in valid_entries:
            gitdir_text = _read_metadata_text(
                root,
                entry / "gitdir",
                "worktree_gitdir",
                metadata_ids,
                parent=entry,
            )
            if gitdir_text is None:
                raise _OpaqueNeighbor
            peer_git_file = _inside(root, _parse_worktree_gitdir(gitdir_text, entry))
            if (
                peer_git_file is None
                or peer_git_file.name != ".git"
                or peer_git_file == root / ".git"
            ):
                raise _OpaqueNeighbor
            peer_root = peer_git_file.parent
            if peer_root == common or common in peer_root.parents:
                raise _OpaqueNeighbor
            state, info, _kind = _walk_no_symlinks(root, peer_git_file, "file")
            if state != "ok" or info is None:
                raise _OpaqueNeighbor
            peer_text = _read_metadata_text(
                root,
                peer_git_file,
                "worktree_gitfile",
                metadata_ids,
                parent=peer_root,
            )
            if peer_text is None:
                raise _OpaqueNeighbor
            reciprocal = _inside(root, _parse_gitdir_pointer(peer_text, peer_root))
            if reciprocal is None or _inside(root, reciprocal) != _inside(root, entry):
                raise _OpaqueNeighbor
            state, info, _kind = _walk_no_symlinks(root, peer_root, "dir")
            if state != "ok" or info is None:
                raise _OpaqueNeighbor
            trees.append({"root": peer_root, "gitdir": entry})
        expected_hooks = _inside(root, common / "hooks")
        if expected_hooks is None:
            raise _OpaqueNeighbor
        for tree in trees:
            entries = dict(common_entries)
            if worktree_config_enabled:
                entries.update(
                    _git_config(
                        root,
                        tree["gitdir"] / "config.worktree",
                        forbidden_inodes=metadata_ids,
                        parent=tree["gitdir"],
                        role="config.worktree",
                    )
                )
            value = entries.get(("core", None, "hookspath"))
            if value is None:
                continue
            if value.startswith("~"):
                raise _OpaqueNeighbor
            candidate = Path(value)
            if not candidate.is_absolute():
                candidate = tree["root"] / candidate
            candidate = _inside(root, candidate)
            if candidate is None:
                raise _OpaqueNeighbor
            if candidate != expected_hooks:
                return "incompatible", "git:core.hooksPath"
        if len(trees) > 1:
            return "unknown", "neighbor:compatibility:unverified"
        return "passed", ""
    except (_OpaqueNeighbor, OSError, ValueError):
        return "unknown", "neighbor:git:opaque"


class Diagnosis:
    def __init__(
        self, raw_project: str | None, project: Path | None, request_id: str | None, verbose: bool
    ) -> None:
        self.raw_project = raw_project
        self.project = project
        self.request_id = request_id
        self.verbose = verbose
        self.diagnostics: list[dict[str, Any]] = []
        self.available_files: dict[str, dict[str, str]] = {
            path: {"path": path, "state": "unknown"} for path in KNOWN_FILES
        }
        self.available_tools: list[dict[str, str]] = []
        self.check_states: dict[str, list[str]] = {name: [] for name in CHECK_ORDER}
        self.required_components: list[str] = []
        self.required_tools: list[str] = []
        self.required_checks: list[str] = []
        self.toml_objects: dict[str, Any] = {}

    def add(
        self,
        code: str,
        phase: str,
        diagnostic_class: str,
        fact: str,
        action: str,
        *,
        retryable: bool = False,
        allowed: bool = True,
        scope: str = "diagnose",
        requires_user: bool = False,
    ) -> None:
        diagnostic: dict[str, Any] = {
            "code": code,
            "phase": phase,
            "class": diagnostic_class,
            "fact": fact,
            "action": action,
            "retryable": retryable,
            "safe_to_continue": {"allowed": allowed, "scope": scope},
            "requires_user": requires_user,
        }
        if self.verbose:
            diagnostic["detail"] = f"sanitized fact {fact}; no execution or write attempted"
        self.diagnostics.append(diagnostic)

    def checked(self) -> list[dict[str, str]]:
        result = []
        for name in CHECK_ORDER:
            states = self.check_states[name]
            if not states:
                state = "skipped"
            elif "unknown" in states:
                state = "unknown"
            elif "failed" in states:
                state = "failed"
            else:
                state = "passed"
            result.append({"name": name, "state": state})
        return result

    def document(self, status: str, complete: bool) -> dict[str, Any]:
        phases = {phase: index for index, phase in enumerate(PHASE_ORDER)}
        diagnostics = sorted(
            self.diagnostics,
            key=lambda item: (
                phases.get(item["phase"], len(phases)),
                item["code"],
                item["fact"],
            ),
        )
        safe_request_id = _safe_text(self.request_id)
        safe_raw_project = _safe_text(self.raw_project)
        scope_project = (
            _safe_text(str(self.project)) if self.project is not None else safe_raw_project
        )
        return {
            "schema_version": SCHEMA_VERSION,
            "operation": OPERATION,
            "producer": PRODUCER,
            "capabilities": list(CAPABILITIES),
            "request_id": safe_request_id,
            "scope": {
                "project": scope_project,
                "format": FORMAT,
                "verbose": self.verbose,
            },
            "status": status,
            "complete": complete,
            "data": {
                "required": {
                    "files": list(KNOWN_FILES),
                    "components": sorted(self.required_components),
                    "tools": sorted(self.required_tools),
                    "checks": sorted(self.required_checks),
                },
                "requested": {
                    "project": safe_raw_project,
                    "verbose": self.verbose,
                },
                "available": {
                    "files": [self.available_files[path] for path in KNOWN_FILES],
                    "tools": sorted(self.available_tools, key=lambda item: item["name"]),
                },
                "checked": self.checked(),
            },
            "diagnostics": diagnostics,
        }


def _invalid_document(
    raw_project: str | None, request_id: str | None, verbose: bool, fact: str
) -> dict[str, Any]:
    diagnosis = Diagnosis(raw_project, None, request_id, verbose)
    diagnosis.add(
        "INVALID_REQUEST",
        "request",
        "environment",
        fact,
        "use --project PATH --request-id ID with optional --verbose",
        allowed=False,
        scope="none",
        requires_user=True,
    )
    return diagnosis.document("invalid_request", False)


def _valid_request_id(request_id: str | None) -> str | None:
    if request_id is None or not 1 <= len(request_id) <= 128:
        return None
    if _has_surrogate(request_id) or any(ord(char) < 32 or ord(char) == 127 for char in request_id):
        return None
    return request_id


def _parse_request(argv: list[str]) -> tuple[str | None, str | None, bool, str | None]:
    raw_project: str | None = None
    request_id: str | None = None
    verbose = False
    seen_project = seen_request = seen_verbose = False
    error: str | None = None
    utf8_error = False
    index = 0
    while index < len(argv):
        arg = argv[index]
        if _has_surrogate(arg):
            utf8_error = True
            index += 1
            continue
        if arg == "--verbose":
            if seen_verbose:
                error = "arg:--verbose"
                break
            seen_verbose = True
            verbose = True
            index += 1
        elif arg == "--project" or arg.startswith("--project="):
            if seen_project:
                error = "arg:--project"
                break
            seen_project = True
            if arg == "--project":
                if index + 1 >= len(argv):
                    error = "arg:--project"
                    break
                value = argv[index + 1]
                index += 2
            else:
                value = arg.split("=", 1)[1]
                index += 1
            if _has_surrogate(value):
                raw_project = None
                utf8_error = True
            else:
                raw_project = value
        elif arg == "--request-id" or arg.startswith("--request-id="):
            if seen_request:
                request_id = None
                error = "arg:--request-id"
                break
            seen_request = True
            if arg == "--request-id":
                if index + 1 >= len(argv):
                    error = "arg:--request-id"
                    break
                value = argv[index + 1]
                index += 2
            else:
                value = arg.split("=", 1)[1]
                index += 1
            if _has_surrogate(value):
                request_id = None
                utf8_error = True
            else:
                request_id = value
        else:
            error = "arg:unknown"
            break
    if utf8_error:
        return _safe_text(raw_project), _valid_request_id(request_id), verbose, "arg:invalid_utf8"
    if error is not None:
        return _safe_text(raw_project), _valid_request_id(request_id), verbose, error
    if raw_project is None or raw_project == "":
        return raw_project, _valid_request_id(request_id), verbose, "arg:--project"
    if _valid_request_id(request_id) is None:
        return raw_project, None, verbose, "arg:--request-id"
    return raw_project, request_id, verbose, None


def _run_diagnosis(
    raw_project: str, project: Path, request_id: str, verbose: bool
) -> dict[str, Any]:
    diagnosis = Diagnosis(raw_project, project, request_id, verbose)
    file_results: dict[str, tuple[str, str, bytes | None]] = {}
    index_ids = _initial_index_identities(project)
    for rel in KNOWN_FILES:
        state, kind, data = _read_bytes(project, project / rel, forbidden_inodes=index_ids)
        file_results[rel] = (state, kind, data)
        check_name, phase, missing_code = FILE_CHECK[rel]
        if state == "missing":
            diagnosis.available_files[rel]["state"] = "missing"
            diagnosis.add(
                missing_code,
                phase,
                "project",
                f"file:{rel}:missing",
                f"create the required {rel} file or run the reviewed sync flow",
            )
            diagnosis.check_states[check_name].append("failed")
        elif state == "unsafe":
            diagnosis.available_files[rel]["state"] = "unsafe"
            diagnosis.add(
                "UNSAFE_PATH",
                "files",
                "evidence",
                f"file:{rel}:{kind}",
                "replace the unsafe path with a plain regular file inside the project",
                requires_user=True,
            )
            diagnosis.check_states[check_name].append("unknown")
        elif state == "too_large":
            diagnosis.available_files[rel]["state"] = "unsafe"
            diagnosis.add(
                "FILE_TOO_LARGE",
                "files",
                "evidence",
                f"file:{rel}:too_large",
                "reduce the file to the bounded diagnostic size or inspect it separately",
                requires_user=True,
            )
            diagnosis.check_states[check_name].append("unknown")
        elif state == "unreadable":
            diagnosis.available_files[rel]["state"] = "unreadable"
            diagnosis.add(
                "FILE_UNREADABLE",
                "files",
                "evidence",
                f"file:{rel}:unreadable",
                "make the plain project file readable by the current user",
                retryable=True,
                requires_user=True,
            )
            diagnosis.check_states[check_name].append("unknown")
        elif state == "regular":
            diagnosis.available_files[rel]["state"] = "regular"
        else:
            diagnosis.available_files[rel]["state"] = "unknown"
            diagnosis.add(
                "UNKNOWN_FACT",
                "files",
                "unknown",
                f"file:{rel}:unknown",
                "inspect the project file state without executing project tools",
            )
            diagnosis.check_states[check_name].append("unknown")

    config_components: list[str] | None = None
    config_data = file_results[".devbase/config.toml"]
    if config_data[0] == "regular" and config_data[2] is not None:
        parsed_config = _parse_config(config_data[2])
        if parsed_config is None:
            diagnosis.available_files[".devbase/config.toml"]["state"] = "invalid"
            diagnosis.add(
                "CONFIG_INVALID",
                "config",
                "project",
                "file:.devbase/config.toml:invalid",
                "fix the config syntax or supported 0.2.0 keys without executing tools",
                requires_user=True,
            )
            diagnosis.check_states["config"].append("failed")
        else:
            diagnosis.toml_objects["config"] = parsed_config
            config_components = _components_from_config(parsed_config)
            diagnosis.check_states["config"].append("passed")

    manifest_components: list[str] | None = None
    manifest_data = file_results[".devbase/manifest.json"]
    if manifest_data[0] == "regular" and manifest_data[2] is not None:
        manifest_state, parsed_manifest = _parse_manifest(manifest_data[2])
        if manifest_state == "invalid":
            diagnosis.available_files[".devbase/manifest.json"]["state"] = "invalid"
            diagnosis.add(
                "MANIFEST_INVALID",
                "manifest",
                "project",
                "file:.devbase/manifest.json:invalid",
                "repair or regenerate the manifest through reviewed setup/sync",
                requires_user=True,
            )
            diagnosis.check_states["manifest"].append("failed")
        elif manifest_state == "unsupported":
            diagnosis.available_files[".devbase/manifest.json"]["state"] = "invalid"
            diagnosis.add(
                "MANIFEST_UNSUPPORTED",
                "manifest",
                "project",
                "file:.devbase/manifest.json:schema_version",
                "use a supported manifest schema or run the explicit reviewed migration",
                requires_user=True,
            )
            diagnosis.check_states["manifest"].append("failed")
        else:
            assert parsed_manifest is not None
            manifest_components = parsed_manifest["components"]
            diagnosis.check_states["manifest"].append("passed")

    gates_data = file_results[".devbase/gates.toml"]
    if gates_data[0] == "regular" and gates_data[2] is not None:
        if not _parse_gates(gates_data[2]):
            diagnosis.available_files[".devbase/gates.toml"]["state"] = "invalid"
            diagnosis.add(
                "GATES_INVALID",
                "gates",
                "project",
                "file:.devbase/gates.toml:invalid",
                "fix the gates TOML structure without executing tasks",
                requires_user=True,
            )
            diagnosis.check_states["gates"].append("failed")
        else:
            diagnosis.check_states["gates"].append("passed")

    if file_results["taskfile.yml"][0] == "regular":
        diagnosis.check_states["taskfile"].append("passed")
    if file_results["lefthook.yml"][0] == "regular":
        diagnosis.check_states["taskfile"].append("passed")

    components = config_components if config_components is not None else manifest_components
    if components is None:
        diagnosis.check_states["tools"].append("unknown")
        diagnosis.add(
            "UNKNOWN_FACT",
            "tools",
            "unknown",
            "tools:requirements:unknown",
            "provide a valid config or manifest before deriving required tools",
        )
    else:
        diagnosis.required_components = sorted(components)
        diagnosis.required_checks = sorted(
            {check for component in components for check in COMPONENT_CHECKS[component]}
        )
        tools = sorted({tool for component in components for tool in COMPONENT_BINARIES[component]})
        diagnosis.required_tools = tools
        path_value = os.environ.get("PATH")
        missing = False
        for tool in tools:
            state = _find_tool(tool, path_value)
            diagnosis.available_tools.append({"name": tool, "state": state})
            if state == "missing":
                missing = True
                diagnosis.add(
                    "TOOL_MISSING",
                    "tools",
                    "tool",
                    f"tool:{tool}:missing",
                    f"make {tool} available on PATH without executing it during diagnosis",
                    requires_user=True,
                )
        diagnosis.check_states["tools"].append("failed" if missing else "passed")

    neighbor_state, neighbor_fact = _inspect_neighbor(project)
    if neighbor_state == "incompatible":
        diagnosis.add(
            "NEIGHBOR_INCOMPATIBLE",
            "neighbor",
            "environment",
            neighbor_fact,
            "align direct core.hooksPath with the shared hooks directory or use an independent clone",
            allowed=True,
            scope="diagnose",
            requires_user=True,
        )
        diagnosis.check_states["neighbor"].append("failed")
    elif neighbor_state == "unknown":
        diagnosis.add(
            "NEIGHBOR_UNKNOWN",
            "neighbor",
            "unknown",
            neighbor_fact,
            "verify sibling hook compatibility with the full reviewed hook inventory",
            allowed=True,
            scope="diagnose",
            requires_user=True,
        )
        diagnosis.check_states["neighbor"].append("unknown")
    else:
        diagnosis.check_states["neighbor"].append("passed")

    diagnostics = diagnosis.diagnostics
    proven = any(item["class"] != "unknown" for item in diagnostics)
    has_unknown = any(item["class"] == "unknown" for item in diagnostics) or any(
        state == "unknown" for states in diagnosis.check_states.values() for state in states
    )
    complete = not has_unknown
    if proven:
        status = "issues"
    elif has_unknown:
        status = "unknown"
    else:
        status = "ok"
    return diagnosis.document(status, complete)


def _emit(document: dict[str, Any]) -> None:
    text = json.dumps(document, ensure_ascii=False, sort_keys=False) + "\n"
    data = text.encode("utf-8")
    binary = getattr(sys.stdout, "buffer", None)
    if binary is not None:
        binary.write(data)
        binary.flush()
    else:
        sys.stdout.write(text)
        sys.stdout.flush()


def main(argv: list[str]) -> int:
    raw_project: str | None = None
    request_id: str | None = None
    verbose = False
    try:
        raw_project, request_id, verbose, error = _parse_request(argv)
        if error is not None:
            _emit(_invalid_document(raw_project, request_id, verbose, error))
            return 2
        assert raw_project is not None and request_id is not None
        try:
            project = Path(raw_project).resolve(strict=True)
        except (OSError, RuntimeError, ValueError):
            _emit(_invalid_document(raw_project, request_id, verbose, "arg:--project"))
            return 2
        if not project.is_dir():
            _emit(_invalid_document(raw_project, request_id, verbose, "arg:--project"))
            return 2
        document = _run_diagnosis(raw_project, project, request_id, verbose)
        _emit(document)
        return (
            0
            if document["status"] == "ok" and document["complete"] is True
            else (1 if document["status"] in ("issues", "unknown") else 2)
        )
    except Exception:
        diagnosis = Diagnosis(raw_project, None, request_id, verbose)
        diagnosis.add(
            "INTERNAL_ERROR",
            "internal",
            "unknown",
            "internal:diagnose",
            "inspect the implementation without exposing raw input or exception details",
            allowed=False,
            scope="none",
            requires_user=True,
        )
        _emit(diagnosis.document("internal_error", False))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
