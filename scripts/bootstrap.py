#!/usr/bin/env python3
"""Deterministic offline project bootstrap renderer for DevBase templates.

Standard-library only Python 3.12+. Renders the shared common skeleton plus an
optional stack template tree and composed agent instructions into a project
directory. Existing project files are never overwritten unless --force is used.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PLACEHOLDER_RE = re.compile(r"@@[^@\r\n]*@@")
PROJECT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
AGENT_STEM_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
YEAR_RE = re.compile(r"[0-9]{4}")
METADATA_FILENAME = ".bootstrap.toml"
METADATA_KEYS = frozenset({"schema_version", "agent"})
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
H1_RE = re.compile(r"^( {0,3})#(?=[ \t]|$)")
SETEXT_H1_RE = re.compile(r"^ {0,3}=+[ \t]*$")


class BootstrapError(Exception):
    """Domain error reported to the CLI user."""


def available_templates(repo_root: Path = REPO_ROOT) -> list[str]:
    """Return sorted template directory names discovered under templates/bootstrap."""
    templates_root = repo_root / "templates" / "bootstrap"
    if not templates_root.is_dir():
        return []
    names: list[str] = []
    for path in templates_root.iterdir():
        if path.name == "_common" or path.name.startswith("."):
            continue
        if path.is_dir() and not path.is_symlink():
            names.append(path.name)
    return sorted(names)


def _validate_values(
    project: str,
    holder: str,
    year: str,
    devbase_source: str | None,
    repo_root: Path = REPO_ROOT,
) -> dict[str, str]:
    raw_values = [
        ("project", project),
        ("holder", holder),
        ("year", year),
    ]
    if devbase_source is not None:
        raw_values.append(("devbase source", devbase_source))
    for label, value in raw_values:
        if not isinstance(value, str) or not value.strip():
            raise BootstrapError(f"{label} is required and must be non-empty")
        if "\n" in value or "\r" in value:
            raise BootstrapError(f"{label} must be a single line")
        if any(unicodedata.category(char) == "Cc" for char in value):
            raise BootstrapError(f"{label} must not contain control characters")
        if label in ("holder", "devbase source") and ('"' in value or "\\" in value):
            raise BootstrapError(f"{label} must not contain double quotes or backslashes")

    if not PROJECT_RE.fullmatch(project):
        raise BootstrapError("project name may contain only letters, digits, '.', '_' and '-'")
    if not YEAR_RE.fullmatch(year):
        raise BootstrapError("year must be a four-digit year string")
    values = {
        "@@PROJECT_NAME@@": project,
        "@@COPYRIGHT_HOLDER@@": holder,
        "@@COPYRIGHT_YEAR@@": year,
    }
    if devbase_source is not None:
        values["@@DEVBASE_SOURCE@@"] = devbase_source
    include = repo_root / "remote" / "taskfile.yml"
    if include.is_symlink() or not include.is_file():
        raise BootstrapError("missing or unsafe remote/taskfile.yml for bootstrap include digest")
    values["@@DEVBASE_TASKFILE_SHA256@@"] = hashlib.sha256(include.read_bytes()).hexdigest()
    return values


def _reviewed_commit(repo_root: Path, checksum: str) -> str:
    """Never pair the working loader with an unrelated HEAD."""
    git = ["git", "--no-replace-objects", "-C", str(repo_root)]
    try:
        commit = subprocess.check_output(
            [*git, "rev-parse", "--verify", "HEAD^{commit}"], text=True
        ).strip()
        loader = subprocess.check_output(
            [*git, "cat-file", "blob", f"{commit}:remote/taskfile.yml"]
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise BootstrapError("render from a reviewed DevBase Git checkout") from exc
    if hashlib.sha256(loader).hexdigest() != checksum:
        raise BootstrapError("remote/taskfile.yml differs from the reviewed DevBase commit")
    return commit


def _starter_hooks(repo_root: Path, taskfile: str) -> bytes:
    """Read only the three JSON array literals in the shipped Taskfile templates."""
    from scripts import devbase

    selection = {}
    try:
        for key in ("profiles", "components", "exclude_components"):
            variable = "DEVBASE_" + key.upper()
            matches = re.findall(rf"^  {variable}: (.+)$", taskfile, re.MULTILINE)
            if len(matches) != 1:
                raise BootstrapError(f"expected a single {variable} in the starter Taskfile")
            selection[key] = json.loads(matches[0])
        components = devbase.effective_components({"devbase": selection})
        hooks = devbase.render_hooks(repo_root, components)
    except (ValueError, OSError, devbase.DevbaseError) as exc:
        raise BootstrapError(f"cannot render starter hooks: {exc}") from exc
    if not hooks:
        raise BootstrapError("missing starter hooks in templates/hooks")
    return hooks.encode("utf-8")


def substitute_text(text: str, values: dict[str, str]) -> str:
    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        if token not in values:
            raise BootstrapError(f"unknown placeholder {token}")
        return values[token]

    rendered = PLACEHOLDER_RE.sub(replace, text)
    leftover = PLACEHOLDER_RE.search(rendered)
    if leftover is not None:
        raise BootstrapError(f"unresolved placeholder {leftover.group(0)}")
    return rendered


def _render_text_file(path: Path, values: dict[str, str]) -> str:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise BootstrapError(f"cannot read template file {path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise BootstrapError(f"template file is not valid UTF-8: {path}") from exc
    return substitute_text(text, values)


def _validate_destination(relative: str, source_path: Path | None = None) -> None:
    source_name = f" ({source_path})" if source_path is not None else ""
    if not relative or relative.startswith("/") or Path(relative).is_absolute():
        raise BootstrapError(f"invalid template destination {relative!r}{source_name}")
    if "\\" in relative:
        raise BootstrapError(
            f"invalid template destination {relative!r}{source_name}: backslashes are not allowed"
        )
    parts = relative.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise BootstrapError(
            f"invalid template destination {relative!r}{source_name}: path traversal is not allowed"
        )


def _collect_tree(directory: Path, *, skip_metadata: bool = False) -> dict[str, Path]:
    files: dict[str, Path] = {}
    if directory.is_symlink():
        raise BootstrapError(f"template directory must not be a symlink: {directory}")
    if not directory.is_dir():
        return files
    for current_root, dir_names, file_names in os.walk(directory, topdown=True, followlinks=False):
        root_path = Path(current_root)
        dir_names.sort()
        for name in dir_names:
            candidate = root_path / name
            if candidate.is_symlink():
                relative = candidate.relative_to(directory).as_posix()
                raise BootstrapError(f"template path must not be a symlink: {relative}")
        for name in sorted(file_names):
            path = root_path / name
            relative = path.relative_to(directory).as_posix()
            if path.is_symlink() or not path.is_file():
                raise BootstrapError(
                    f"template path must be a regular file without symlinks: {relative}"
                )
            if skip_metadata and relative == METADATA_FILENAME:
                continue
            destination = relative[:-5] if relative.endswith(".tmpl") else relative
            _validate_destination(destination, path)
            if destination.rsplit("/", 1)[-1] == "AGENTS.md":
                raise BootstrapError(f"template file must not define AGENTS.md: {path}")
            if destination in files:
                raise BootstrapError(
                    f"duplicate template destination {destination}: {files[destination]} and {path}"
                )
            files[destination] = path
    return files


def _validate_agent_stem(agent_stem: str) -> str:
    if not isinstance(agent_stem, str) or not AGENT_STEM_RE.fullmatch(agent_stem):
        raise BootstrapError(f"invalid agent identifier: {agent_stem!r}")
    return agent_stem


def _load_template_metadata(template_dir: Path) -> str | None:
    metadata_path = template_dir / METADATA_FILENAME
    if metadata_path.is_symlink():
        raise BootstrapError(f"bootstrap metadata must not be a symlink: {metadata_path}")
    if not metadata_path.exists():
        return None
    if not metadata_path.is_file():
        raise BootstrapError(f"bootstrap metadata is not a regular file: {metadata_path}")
    try:
        raw = metadata_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise BootstrapError(f"invalid bootstrap metadata {metadata_path}: {exc}") from exc
    try:
        data = tomllib.loads(raw)
    except tomllib.TOMLDecodeError as exc:
        raise BootstrapError(f"invalid bootstrap metadata {metadata_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise BootstrapError(f"invalid bootstrap metadata {metadata_path}: root must be a table")
    unknown_keys = sorted(set(data) - METADATA_KEYS)
    if unknown_keys:
        raise BootstrapError(
            f"invalid bootstrap metadata {metadata_path}: unknown key(s): {', '.join(unknown_keys)}"
        )
    if "schema_version" not in data:
        raise BootstrapError(
            f"invalid bootstrap metadata {metadata_path}: schema_version is required"
        )
    schema_version = data["schema_version"]
    if isinstance(schema_version, bool) or not isinstance(schema_version, int):
        raise BootstrapError(
            f"invalid bootstrap metadata {metadata_path}: schema_version must be 1"
        )
    if schema_version != 1:
        raise BootstrapError(
            f"invalid bootstrap metadata {metadata_path}: "
            f"unsupported schema_version {schema_version}"
        )
    if "agent" not in data:
        raise BootstrapError(f"invalid bootstrap metadata {metadata_path}: agent is required")
    agent = data["agent"]
    if not isinstance(agent, str) or not AGENT_STEM_RE.fullmatch(agent):
        raise BootstrapError(
            f"invalid bootstrap metadata {metadata_path}: agent must be a valid agent identifier"
        )
    return agent


def _demote_h1_headings(text: str) -> str:
    """Demote ATX and Setext H1 headings to H2 while preserving fenced code blocks."""
    lines: list[str] = []
    fence_char = ""
    fence_length = 0
    previous: str | None = None
    for line in text.splitlines(keepends=True):
        content = line.rstrip("\r\n")
        ending = line[len(content) :]
        if fence_char:
            stripped = content.lstrip(" ")
            indent = len(content) - len(stripped)
            if (
                indent <= 3
                and stripped.startswith(fence_char * fence_length)
                and set(stripped.rstrip()) == {fence_char}
            ):
                fence_char = ""
                fence_length = 0
            lines.append(line)
            previous = None
            continue
        fence_match = FENCE_OPEN_RE.match(content)
        if fence_match is not None:
            marker = fence_match.group(1)
            fence_char = marker[0]
            fence_length = len(marker)
            lines.append(line)
            previous = None
            continue
        if (
            SETEXT_H1_RE.match(content) is not None
            and previous is not None
            and previous.strip()
            and H1_RE.match(previous) is None
            and FENCE_OPEN_RE.match(previous) is None
        ):
            # A Setext H1 underline becomes a Setext H2 underline.
            lines.append(content.replace("=", "-") + ending)
            previous = None
            continue
        h1_match = H1_RE.match(content)
        if h1_match is not None:
            lines.append(f"{h1_match.group(1)}##{content[len(h1_match.group(1)) + 1 :]}{ending}")
            previous = None
        else:
            lines.append(line)
            previous = content
    return "".join(lines)


def compose_agents(
    template: str,
    values: dict[str, str],
    repo_root: Path = REPO_ROOT,
    *,
    agent_stem: str | None = None,
) -> str:
    agents_root = repo_root / "templates" / "agents"
    core_path = agents_root / "core.md"
    if core_path.is_symlink() or not core_path.is_file():
        raise BootstrapError("missing core agent template: templates/agents/core.md")
    sections = [_render_text_file(core_path, values).strip()]
    if not sections[0]:
        raise BootstrapError("core agent template is empty: templates/agents/core.md")
    declared_agent = agent_stem is not None
    resolved_agent = _validate_agent_stem(template if agent_stem is None else agent_stem)
    stack_path = agents_root / f"{resolved_agent}.md"
    if stack_path.is_symlink():
        raise BootstrapError(f"stack agent template must not be a symlink: {stack_path}")
    if stack_path.exists():
        if not stack_path.is_file():
            raise BootstrapError(f"stack agent template is not a file: {stack_path}")
        stack_text = _render_text_file(stack_path, values).strip()
        if stack_text:
            sections.append(_demote_h1_headings(stack_text))
    elif declared_agent:
        raise BootstrapError(
            f"bootstrap metadata declares missing agent template: "
            f"templates/agents/{resolved_agent}.md"
        )
    return "\n\n".join(sections) + "\n"


def _preflight_output(output_path: Path, planned: dict[str, bytes], force: bool) -> list[str]:
    if (output_path.exists() or output_path.is_symlink()) and not output_path.is_dir():
        raise BootstrapError(f"output path is not a directory: {output_path}")
    conflicts: list[str] = []
    for destination in sorted(planned):
        target = output_path / destination
        current = output_path
        for part in Path(destination).parts[:-1]:
            current = current / part
            if current.is_symlink() or (current.exists() and not current.is_dir()):
                raise BootstrapError(
                    f"invalid output destination {destination}: "
                    f"parent path is not a directory: {current}"
                )
        if target.exists() or target.is_symlink():
            if target.is_dir() and not target.is_symlink():
                raise BootstrapError(
                    f"cannot overwrite existing directory at destination: {destination}"
                )
            conflicts.append(destination)
    if conflicts and not force:
        raise BootstrapError(
            "refusing to overwrite existing files without --force: " + ", ".join(sorted(conflicts))
        )
    return conflicts


def render_project(
    template: str,
    *,
    project: str,
    holder: str,
    year: str,
    devbase_source: str | None = None,
    output: str | Path,
    force: bool = False,
    repo_root: Path = REPO_ROOT,
) -> list[str]:
    templates = available_templates(repo_root)
    if template not in templates:
        available = ", ".join(templates) if templates else "(none)"
        raise BootstrapError(f"unknown template {template!r}; available templates: {available}")
    values = _validate_values(project, holder, year, devbase_source, repo_root)
    templates_root = repo_root / "templates" / "bootstrap"
    common_dir = templates_root / "_common"
    common_files = _collect_tree(common_dir)
    if not common_files:
        raise BootstrapError("missing common bootstrap skeleton: templates/bootstrap/_common")
    template_dir = templates_root / template
    agent_stem = _load_template_metadata(template_dir)
    template_files = _collect_tree(template_dir, skip_metadata=True)
    files = dict(common_files)
    files.update(template_files)

    planned: dict[str, bytes] = {}
    for destination in sorted(files):
        path = files[destination]
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise BootstrapError(f"cannot read template file {path}: {exc}") from exc
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            content = raw
        else:
            if "@@DEVBASE_COMMIT@@" in text and "@@DEVBASE_COMMIT@@" not in values:
                values["@@DEVBASE_COMMIT@@"] = _reviewed_commit(
                    repo_root, values["@@DEVBASE_TASKFILE_SHA256@@"]
                )
            content = substitute_text(text, values).encode("utf-8")
        planned[destination] = content
    planned["AGENTS.md"] = compose_agents(
        template, values, repo_root, agent_stem=agent_stem
    ).encode("utf-8")

    if (
        "@@DEVBASE_COMMIT@@" in values
        and "taskfile.yml" in planned
        and ".pre-commit-config.yaml" not in planned
    ):
        planned[".pre-commit-config.yaml"] = _starter_hooks(
            repo_root, planned["taskfile.yml"].decode("utf-8")
        )

    output_path = Path(output)
    _preflight_output(output_path, planned, force)

    output_path.mkdir(parents=True, exist_ok=True)
    for destination in sorted(planned):
        target = output_path / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink():
            target.unlink()
        target.write_bytes(planned[destination])
    return sorted(planned)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bootstrap.py", description="Render DevBase bootstrap project templates offline"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("list", help="List available bootstrap templates")
    render_parser = subparsers.add_parser("render", help="Render a bootstrap template")
    render_parser.add_argument("template", help="Template name from list")
    render_parser.add_argument("--project", required=True, help="Project name")
    render_parser.add_argument("--holder", required=True, help="Copyright holder")
    render_parser.add_argument("--year", required=True, help="Four-digit copyright year")
    render_parser.add_argument(
        "--devbase-source", help="Optional value for custom templates using @@DEVBASE_SOURCE@@"
    )
    render_parser.add_argument("--output", required=True, help="Output project directory")
    render_parser.add_argument(
        "--force", action="store_true", help="Overwrite existing rendered files"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            for template in available_templates():
                print(template)
            return 0
        if args.command == "render":
            files = render_project(
                args.template,
                project=args.project,
                holder=args.holder,
                year=args.year,
                devbase_source=args.devbase_source,
                output=args.output,
                force=args.force,
            )
            print(f"Rendered {len(files)} files for template {args.template} into {args.output}")
            return 0
    except BootstrapError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.path.insert(0, str(REPO_ROOT))
    sys.exit(main())
