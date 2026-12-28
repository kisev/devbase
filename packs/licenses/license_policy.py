#!/usr/bin/env python3
"""Standalone offline license policy pack CLI for DevBase projects.

Python 3.12+ standard-library only. This module intentionally has no imports
from the DevBase core engine; it is materialized next to its policy table under
.devbase/packs/licenses/ and invoked directly by the generated license check.
"""

from __future__ import annotations

import argparse
import base64
import csv
import email.parser
import fnmatch
import gzip
import hashlib
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
import zlib
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any


class DevbaseError(Exception):
    """Domain error reported by the license pack CLI."""


@dataclass(frozen=True)
class LicensePackage:
    ecosystem: str
    name: str
    version: str
    licenses: tuple[str, ...]
    source: str = "trivy"
    lock: str = ""
    scope: str = ""
    evidence: tuple[str, ...] = ()
    file_path: str = ""

    @property
    def identity(self) -> str:
        return f"{self.ecosystem}:{self.name}@{self.version}"


@dataclass(frozen=True)
class LicenseDecision:
    package: str
    license_expression: str
    decision: str
    tier: str
    selected_license: str = ""
    detail: str = ""

    @property
    def failed(self) -> bool:
        return self.decision in ("DENIED", "UNKNOWN")


@dataclass(frozen=True)
class _LicenseResult:
    allowed: bool
    decision: str
    tier: str
    license: str
    detail: str = ""


_PYTHON_CLASSIFIER_MAP: dict[str, str] = {
    "License :: OSI Approved :: MIT License": "MIT",
    "License :: OSI Approved :: Apache Software License": "Apache-2.0",
    "License :: OSI Approved :: BSD License": "UNKNOWN",
    "License :: OSI Approved :: ISC License (ISCL)": "ISC",
    "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
    "License :: OSI Approved :: GNU General Public License v2 (GPLv2)": "GPL-2.0-only",
    "License :: OSI Approved :: GNU General Public License v3 (GPLv3)": "GPL-3.0-only",
    "License :: OSI Approved :: GNU Affero General Public License v3": "AGPL-3.0-only",
    "License :: OSI Approved :: GNU Affero General Public License v3 or later (AGPLv3+)": (
        "AGPL-3.0-or-later"
    ),
    "License :: OSI Approved :: GNU Lesser General Public License v2 (LGPLv2)": "LGPL-2.0-only",
    "License :: OSI Approved :: GNU Lesser General Public License v2 or later (LGPLv2+)": (
        "LGPL-2.0-or-later"
    ),
    "License :: OSI Approved :: GNU Lesser General Public License v3 (LGPLv3)": "LGPL-3.0-only",
    "License :: OSI Approved :: GNU Lesser General Public License v3 or later (LGPLv3+)": (
        "LGPL-3.0-or-later"
    ),
    "License :: OSI Approved :: The Unlicense (Unlicense)": "Unlicense",
    "License :: OSI Approved :: zlib/libpng License": "Zlib",
    "License :: OSI Approved :: Python Software Foundation License": "PSF-2.0",
}

_PYTHON_LICENSE_ALIASES: dict[str, str] = {
    "mit": "MIT",
    "mit license": "MIT",
    "apache-2.0": "Apache-2.0",
    "apache 2.0": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache software license": "Apache-2.0",
    "bsd-2-clause": "BSD-2-Clause",
    "bsd 2-clause": "BSD-2-Clause",
    "bsd-3-clause": "BSD-3-Clause",
    "bsd 3-clause": "BSD-3-Clause",
    "bsd license": "UNKNOWN",
    "isc": "ISC",
    "isc license": "ISC",
    "zlib": "Zlib",
    "zlib license": "Zlib",
    "unlicense": "Unlicense",
    "the unlicense": "Unlicense",
    "cc0-1.0": "CC0-1.0",
    "mpl-2.0": "MPL-2.0",
    "mozilla public license 2.0": "MPL-2.0",
    "gpl-2.0-only": "GPL-2.0-only",
    "gnu general public license v2 (gplv2)": "GPL-2.0-only",
    "gpl-3.0-only": "GPL-3.0-only",
    "gnu general public license v3 (gplv3)": "GPL-3.0-only",
    "agpl-3.0-only": "AGPL-3.0-only",
    "gnu affero general public license v3": "AGPL-3.0-only",
    "lgpl-2.1-only": "LGPL-2.1-only",
    "lgpl-3.0-only": "LGPL-3.0-only",
}


def _normalize_pypi_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _normalize_license_ws(value: str) -> str:
    return " ".join(value.split())


def _infer_license_from_text(text: str) -> str:
    # Only the heading can establish a grant. A version in another notice is unrelated.
    lowered = _normalize_license_ws(text).lower()
    for heading, license_id in (
        ("gnu affero general public license version 3", "AGPL-3.0-only"),
        ("gnu lesser general public license version 3", "LGPL-3.0-only"),
        ("gnu lesser general public license version 2.1", "LGPL-2.1-only"),
        ("gnu general public license version 3", "GPL-3.0-only"),
        ("gnu general public license version 2", "GPL-2.0-only"),
        ("mozilla public license version 2.0", "MPL-2.0"),
    ):
        if re.match(re.escape(heading) + r"(?:,| |$)", lowered):
            return license_id
    if re.search(
        r"\b(?:gnu|a?gpl|lgpl|mpl|copyleft|mozilla public|python software foundation|psf license|bundled)\b"
        r"|(?:^|\s)license:|spdx-license-identifier:",
        lowered,
    ):
        return ""
    body = re.sub(r"(?im)^\s*(?:copyright\b.*|all rights reserved\.)\s*$", "", text)
    body = _normalize_license_ws(body).lower()
    signatures = {
        "MIT": r"(?:mit license )?permission is hereby granted, free of charge",
        "ISC": r"(?:isc license )?permission to use, copy, modify, and/or distribute this software",
        "BSD": r"(?:bsd [23]-clause license )?redistribution and use in source and binary forms",
        "Unlicense": r"this is free and unencumbered software released into the public domain",
        "Zlib": r"zlib license\b",
        "Apache-2.0": r"apache license version 2\.0(?:,| |$)",
    }
    matches = [key for key, pattern in signatures.items() if re.search(pattern, body)]
    if len(matches) == 1 and re.match(signatures[matches[0]], body):
        if matches[0] == "BSD":
            return "BSD-3-Clause" if "neither the name" in body else "BSD-2-Clause"
        return matches[0]
    return ""


class _LicenseExpressionError(Exception):
    pass


def _tokenize_license_expression(expression: str) -> list[str]:
    tokens: list[str] = []
    position = 0
    while position < len(expression):
        char = expression[position]
        if char.isspace():
            position += 1
            continue
        if char in "()":
            tokens.append(char)
            position += 1
            continue
        match = re.match(r"[A-Za-z0-9][A-Za-z0-9.\-+:]*", expression[position:])
        if not match:
            raise _LicenseExpressionError(expression)
        tokens.append(match.group(0))
        position += len(match.group(0))
    if not tokens:
        raise _LicenseExpressionError(expression)
    return tokens


class _LicenseExpressionParser:
    def __init__(self, tokens: list[str]) -> None:
        self.tokens = tokens
        self.position = 0

    def peek(self) -> str | None:
        if self.position >= len(self.tokens):
            return None
        return self.tokens[self.position]

    def take(self) -> str:
        token = self.peek()
        if token is None:
            raise _LicenseExpressionError("unexpected end of expression")
        self.position += 1
        return token

    def peek_keyword(self, keyword: str) -> bool:
        token = self.peek()
        return token is not None and token.upper() == keyword

    def parse(self) -> Any:
        node = self.parse_or()
        if self.position != len(self.tokens):
            raise _LicenseExpressionError("trailing tokens")
        return node

    def parse_or(self) -> Any:
        nodes = [self.parse_and()]
        while self.peek_keyword("OR"):
            self.take()
            nodes.append(self.parse_and())
        return nodes[0] if len(nodes) == 1 else ("OR", nodes)

    def parse_and(self) -> Any:
        nodes = [self.parse_with()]
        while self.peek_keyword("AND"):
            self.take()
            nodes.append(self.parse_with())
        return nodes[0] if len(nodes) == 1 else ("AND", nodes)

    def parse_with(self) -> Any:
        node = self.parse_primary()
        if self.peek_keyword("WITH"):
            if not isinstance(node, str):
                raise _LicenseExpressionError("invalid WITH expression")
            self.take()
            exception = self.parse_identifier()
            return f"{node} WITH {exception}"
        return node

    def parse_identifier(self) -> str:
        token = self.peek()
        if token is None or token in ("(", ")") or token.upper() in ("AND", "OR", "WITH"):
            raise _LicenseExpressionError("expected license identifier")
        return self.take()

    def parse_primary(self) -> Any:
        token = self.peek()
        if token == "(":
            self.take()
            node = self.parse_or()
            if self.peek() != ")":
                raise _LicenseExpressionError("missing closing parenthesis")
            self.take()
            return node
        return self.parse_identifier()


def _parse_license_expression(expression: str) -> Any:
    tokens = _tokenize_license_expression(expression)
    return _LicenseExpressionParser(tokens).parse()


def _python_license_value_to_expression(value: str) -> str:
    collapsed = _normalize_license_ws(value)
    if not collapsed:
        return ""
    lowered = collapsed.lower()
    if lowered in ("unknown", "none", "noassertion"):
        return ""
    if lowered in _PYTHON_LICENSE_ALIASES:
        return _PYTHON_LICENSE_ALIASES[lowered]
    try:
        _parse_license_expression(collapsed)
    except _LicenseExpressionError:
        inferred = _infer_license_from_text(value)
        if inferred:
            return inferred
        return "UNKNOWN"
    return collapsed


def _license_from_python_metadata(message: Any) -> str:
    expression_header = message.get("License-Expression")
    if isinstance(expression_header, str) and expression_header.strip():
        return _normalize_license_ws(expression_header)
    license_header = message.get("License")
    if isinstance(license_header, str) and license_header.strip():
        mapped = _python_license_value_to_expression(license_header)
        if mapped:
            return mapped
    classifiers = message.get_all("Classifier") or []
    labels = {c.strip() for c in classifiers if c.strip().startswith("License ::")}
    if not labels:
        return ""
    if len(labels) != 1:
        return "UNKNOWN"
    return _PYTHON_CLASSIFIER_MAP.get(labels.pop(), "UNKNOWN")


def _python_evidence(message: Any) -> tuple[str, ...]:
    evidence = []
    if message.get("License-Expression"):
        evidence.append("License-Expression")
    raw = message.get("License", "")
    if raw:
        evidence.append("License")
        if _python_license_value_to_expression(raw) == "UNKNOWN":
            evidence.append("unresolved license text")
        for line in raw.splitlines():
            label, sep, value = line.strip().partition(":")
            if sep and label.lower() == "license":
                value = _normalize_license_ws(value)
                try:
                    _parse_license_expression(value)
                except _LicenseExpressionError:
                    value = "unresolved"
                evidence.append(f"bundled License: {value}")
    for classifier in message.get_all("Classifier", []):
        if classifier in _PYTHON_CLASSIFIER_MAP:
            evidence.append(f"classifier: {classifier}")
    return tuple(dict.fromkeys(evidence))


def _python_site_packages(venv: Path) -> list[Path]:
    candidates: list[Path] = []
    lib_dir = venv / "lib"
    if lib_dir.is_dir():
        for site_packages in sorted(lib_dir.glob("python*/site-packages")):
            if site_packages.is_dir():
                candidates.append(site_packages)
    windows_site = venv / "Lib" / "site-packages"
    if windows_site.is_dir():
        candidates.append(windows_site)
    return candidates


# SHA-256 over complete whitespace-normalized grants in tests/fixtures/license-grants.
# A heading or an isolated clause cannot establish the scope of a mixed license.
_GRANTS = {
    "psfl": (
        "e4d0b859e1421e3371ef171de7cd7c8701c1f860da82a903c9e4b4f9c8adcdac",
        "PSF-2.0",
        {"Python Software Foundation License"},
    ),
    "modified bsd license": (
        "5ff488cff71b87f55adb998692ca3afcdf83d724abfc3d338efd3af6299b1229",
        "BSD-3-Clause",
        {"BSD License"},
    ),
    "dual license": (
        "780b923b29ea59430caadcf39483344fdd2f11257db8934a43e44772b82b68b6",
        "BSD-3-Clause",
        {"BSD License", "Apache Software License"},
    ),
}


def _read_bounded(path: Path) -> bytes:
    if not path.is_file() or path.resolve(strict=True) != path:
        raise ValueError("linked or missing evidence")
    with path.open("rb") as stream:
        data = stream.read(_METADATA_LIMIT + 1)
    if len(data) > _METADATA_LIMIT:
        raise ValueError("oversized evidence")
    return data


def _installed_grant(origin: Path, text: str, relative: str) -> bytes:
    dist = origin.parent
    files = {"METADATA": text.encode(), relative: _read_bounded(dist / relative)}
    record = _read_bounded(dist / "RECORD").decode()
    rows = list(csv.reader(io.StringIO(record, newline=""), strict=True))
    for row in rows:
        if len(row) != 3:
            raise ValueError("invalid RECORD")
    for name, data in files.items():
        path = f"{dist.name}/{name}"
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        matches = [r for r in rows if os.path.normpath(r[0].replace("\\", "/")) == path]
        if matches != [[path, f"sha256={digest}", str(len(data))]]:
            raise ValueError("unverified RECORD entry")
    return files[relative]


def _grant_evidence(
    message: Any, text: str, origin: Path, archive: zipfile.ZipFile | None, directory: str
) -> tuple[str, str] | None:
    label = _normalize_license_ws(message.get("License", "")).lower()
    if "License-Expression" in message or message.defects:
        return None
    if "License" not in message:
        if (
            _normalize_pypi_name(message["Name"]) != "colorama"
            or message["Version"] != "0.4.6"
            or message.get_all("License-File") != ["LICENSE.txt"]
        ):
            return None
        digest = "9384ef020bec4dca54f36ac8b293a41d0ff2ec0df4140b649d90edaa7bc242a5"
        expression, classifiers = "BSD-3-Clause", {"BSD License"}
    elif label in _GRANTS:
        digest, expression, classifiers = _GRANTS[label]
    else:
        return None
    labels = {c for c in message.get_all("Classifier", []) if c.strip().startswith("License ::")}
    if labels != {f"License :: OSI Approved :: {c}" for c in classifiers}:
        return None
    dist = directory if archive else origin.parent.name
    stem = dist.removesuffix(".dist-info")
    name, _, version = stem.rpartition("-")
    if (
        _normalize_pypi_name(name) != _normalize_pypi_name(message["Name"])
        or version != message["Version"]
    ):
        return None
    declared = [v for v in message.get_all("License-File", []) if v != "AUTHORS"]
    if declared not in ([], ["LICENSE"], ["LICENSE.txt"]):
        return None
    try:
        if archive:
            names = [
                i.orig_filename.removeprefix(dist + "/")
                for i in archive.infolist()
                if i.orig_filename.startswith(dist + "/") and not i.is_dir()
            ]
        else:
            names = [p.name for p in origin.parent.iterdir() if p.name != "licenses"]
            folder = origin.parent / "licenses"
            if folder.is_symlink():
                return None
            if folder.is_dir():
                names.extend(f"licenses/{p.name}" for p in folder.iterdir())
        candidates = [
            n
            for n in names
            if (n.startswith("licenses/") and n != "licenses/AUTHORS")
            or re.search(r"licen[cs]e|copying|notice", Path(n).name, re.I)
        ]
        if len(candidates) != 1:
            return None
        relative = candidates[0]
        if not label and relative != "licenses/LICENSE.txt":
            return None
        filename = declared[0] if declared else "LICENSE"
        if relative not in (filename, "licenses/" + filename):
            return None
        if archive:
            item = archive.getinfo(f"{dist}/{relative}")
            if (
                item.file_size > _METADATA_LIMIT
                or item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                or (item.external_attr >> 16) & 0o170000 not in (0, 0o100000)
            ):
                return None
            with archive.open(item) as stream:
                data = stream.read(_METADATA_LIMIT + 1)
            if len(data) != item.file_size:
                return None
        else:
            data = _installed_grant(origin, text, relative)
        normalized = _normalize_license_ws(data.decode()).encode()
        if hashlib.sha256(normalized).hexdigest() != digest:
            return None
    except (OSError, ValueError, csv.Error, KeyError):
        return None
    proof = "wheel SHA-256" if archive else "RECORD SHA-256"
    scope = " (all code; Apache-2.0 partial)" if label == "dual license" else ""
    return expression, f"{proof}: {relative} {expression}{scope}"


def _python_package(
    text: str,
    origin: Path,
    source: str,
    archive: zipfile.ZipFile | None = None,
    directory: str = "",
) -> LicensePackage:
    message = email.parser.Parser().parsestr(text)
    raw_name = message.get("Name")
    raw_version = message.get("Version")
    if (
        not isinstance(raw_name, str)
        or not raw_name.strip()
        or not isinstance(raw_version, str)
        or not raw_version.strip()
        or (source == "python-wheel" and message.defects)
        or any(
            len(message.get_all(key, [])) > 1
            for key in ("Name", "Version", "License", "License-Expression")
        )
    ):
        raise DevbaseError(f"invalid or ambiguous {origin}; run `uv sync`")
    expression = _license_from_python_metadata(message)
    evidence = _python_evidence(message)
    grant = _grant_evidence(message, text, origin, archive, directory)
    if grant:
        expression, proof = grant
        evidence = (*(e for e in evidence if e != "unresolved license text"), proof)
    return LicensePackage(
        "pypi",
        _normalize_pypi_name(raw_name.strip()),
        raw_version.strip(),
        (expression,) if expression else (),
        source=source,
        evidence=evidence,
    )


def _read_python_environment_packages(
    project: Path,
) -> dict[tuple[str, str], LicensePackage]:
    packages: dict[tuple[str, str], LicensePackage] = {}
    origins: dict[tuple[str, str], Path] = {}
    venv = project / ".venv"
    sites = _python_site_packages(venv)
    if sites and (project / "uv.lock").is_file():
        for target in sorted(venv.iterdir()):
            sites.extend(_python_site_packages(target))
    for site_packages in sites:
        for dist_info in sorted(site_packages.glob("*.dist-info")):
            metadata_path = dist_info / "METADATA"
            if not metadata_path.resolve().is_relative_to(venv):
                raise DevbaseError(f"{metadata_path} outside owner .venv; rebuild with `uv sync`")
            try:
                text = metadata_path.read_bytes().decode("utf-8")
            except (OSError, UnicodeError) as exc:
                raise DevbaseError(f"unreadable {metadata_path}; run `uv sync`") from exc
            package = _python_package(text, metadata_path, "python-env")
            key = (package.name, package.version)
            if key in packages and packages[key].licenses != package.licenses:
                raise DevbaseError(
                    f"conflicting metadata for {package.identity}: {origins[key]} and "
                    f"{metadata_path}; refresh target environments with `uv sync`"
                )
            if key in packages:
                package = replace(
                    package, evidence=tuple(sorted(set(packages[key].evidence + package.evidence)))
                )
            packages[key] = package
            origins[key] = metadata_path
    return packages


def _python_manifests(project: Path) -> list[str]:
    manifests: list[str] = []
    for path in sorted(project.iterdir()):
        if not path.is_file():
            continue
        name = path.name
        if name in ("uv.lock", "poetry.lock", "Pipfile.lock", "pyproject.toml") or (
            name.startswith("requirements") and name.endswith(".txt")
        ):
            manifests.append(name)
    return manifests


def _python_manifest_has_dependencies(project: Path) -> bool:
    for name in _python_manifests(project):
        path = project / name
        if name.startswith("requirements"):
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for line in lines:
                stripped = line.strip()
                if stripped and not stripped.startswith("#") and not stripped.startswith("-"):
                    return True
        elif name == "pyproject.toml":
            try:
                data = tomllib.loads(path.read_text(encoding="utf-8"))
            except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
                continue
            project_table = data.get("project")
            if isinstance(project_table, dict):
                if project_table.get("dependencies"):
                    return True
                optional = project_table.get("optional-dependencies")
                if isinstance(optional, dict) and any(optional.values()):
                    return True
            poetry = (
                data.get("tool", {}).get("poetry", {}) if isinstance(data.get("tool"), dict) else {}
            )
            if isinstance(poetry, dict):
                deps = poetry.get("dependencies")
                if isinstance(deps, dict) and any(key != "python" for key in deps):
                    return True
        elif name == "uv.lock":
            try:
                data = tomllib.loads(path.read_text(encoding="utf-8"))
            except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
                continue
            packages = data.get("package")
            if isinstance(packages, list) and len(packages) > 1:
                return True
        elif name == "poetry.lock":
            try:
                data = tomllib.loads(path.read_text(encoding="utf-8"))
            except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
                continue
            packages = data.get("package")
            if isinstance(packages, list) and packages:
                return True
        elif name == "Pipfile.lock":
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError, UnicodeDecodeError):
                continue
            if isinstance(data, dict) and (data.get("default") or data.get("develop")):
                return True
    return False


SUPPORTED_NODE_LOCKFILES = (
    "package-lock.json",
    "npm-shrinkwrap.json",
    "pnpm-lock.yaml",
    "yarn.lock",
)
UNSUPPORTED_MANIFEST_FILES = frozenset(
    {
        "bun.lock",
        "bun.lockb",
        "deno.lock",
        "composer.json",
        "composer.lock",
        "Gemfile",
        "Gemfile.lock",
        "Package.resolved",
        "mix.lock",
        "go.work",
    }
)
_RECOGNIZED_MANIFEST_FILES = frozenset(
    {
        "package-lock.json",
        "npm-shrinkwrap.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "Cargo.toml",
        "Cargo.lock",
        "uv.lock",
        "poetry.lock",
        "Pipfile.lock",
        "pyproject.toml",
        "go.mod",
        "go.sum",
    }
)


def _root_file_names(project: Path) -> list[str]:
    return sorted(path.name for path in project.iterdir() if path.is_file())


_LOCK_TYPES = {
    "uv": "uv.lock",
    "cargo": "Cargo.lock",
    "pnpm": "pnpm-lock.yaml",
    "npm": "package-lock.json",
}


def _recognized_manifests(project: Path) -> list[str]:
    recognized: list[str] = []
    for name in _root_file_names(project):
        if name in _RECOGNIZED_MANIFEST_FILES or (
            name.startswith("requirements") and name.endswith(".txt")
        ):
            recognized.append(name)
    for root, dirs, files in project.walk(on_error=_walk_error):
        dirs[:] = [d for d in dirs if d not in {".git", ".venv", "node_modules"}]
        for name in set(files).intersection(_LOCK_TYPES.values()):
            path = root / name
            if path.is_symlink() or not path.is_file():
                raise DevbaseError(f"invalid lock path {path}; restore a regular lock file")
            if root != project:
                recognized.append(path.relative_to(project).as_posix())
    return sorted(recognized)


def _walk_error(error: OSError) -> None:
    raise DevbaseError(f"cannot discover dependency locks: {error}") from error


def _unsupported_manifests(project: Path) -> list[str]:
    names = _root_file_names(project)
    unsupported = [name for name in names if name in UNSUPPORTED_MANIFEST_FILES]
    if "package.json" in names and not any(lock in names for lock in SUPPORTED_NODE_LOCKFILES):
        unsupported.append("package.json")
    return sorted(dict.fromkeys(unsupported))


def _manifest_declares_dependencies(project: Path, name: str) -> bool:
    path = project / name
    if name.startswith("requirements") and name.endswith(".txt"):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return True
        return any(line.strip() and not line.strip().startswith(("#", "-")) for line in lines)
    if name == "pyproject.toml":
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            return True
        project_table = data.get("project")
        if isinstance(project_table, dict):
            if project_table.get("dependencies"):
                return True
            optional = project_table.get("optional-dependencies")
            if isinstance(optional, dict) and any(optional.values()):
                return True
            groups = project_table.get("dependency-groups")
            if isinstance(groups, dict) and any(groups.values()):
                return True
        tool_table = data.get("tool")
        poetry = tool_table.get("poetry") if isinstance(tool_table, dict) else None
        if isinstance(poetry, dict):
            deps = poetry.get("dependencies")
            if isinstance(deps, dict) and any(key != "python" for key in deps):
                return True
            group_deps = poetry.get("group")
            if isinstance(group_deps, dict) and any(
                isinstance(group, dict) and group.get("dependencies")
                for group in group_deps.values()
            ):
                return True
        return False
    if name == "uv.lock":
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            return True
        packages = data.get("package")
        if not isinstance(packages, list):
            return False
        for entry in packages:
            if not isinstance(entry, dict):
                continue
            source = entry.get("source")
            local_source = isinstance(source, dict) and any(
                key in source for key in ("virtual", "editable", "directory")
            )
            if not local_source:
                return True
        return False
    if name == "poetry.lock":
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            return True
        packages = data.get("package")
        return isinstance(packages, list) and bool(packages)
    if name == "Pipfile.lock":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            return True
        return isinstance(data, dict) and bool(data.get("default") or data.get("develop"))
    if name == "package-lock.json":
        return bool(_npm_identities(path)[0])
    if name == "npm-shrinkwrap.json":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            return True
        if not isinstance(data, dict):
            return True
        packages = data.get("packages")
        if isinstance(packages, dict) and any(key not in ("", ".") for key in packages):
            return True
        dependencies = data.get("dependencies")
        return isinstance(dependencies, dict) and bool(dependencies)
    if name == "pnpm-lock.yaml":
        return any(_pnpm_documents(path).values())
    if name == "yarn.lock":
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return True
        significant = [
            line.strip()
            for line in text.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        return bool(significant)
    if name in ("Cargo.toml", "Cargo.lock"):
        if name == "Cargo.lock":
            return bool(_cargo_lock_external_packages(project))
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            return True
        for key in ("dependencies", "dev-dependencies", "build-dependencies"):
            table = data.get(key)
            if isinstance(table, dict) and table:
                return True
        workspace = data.get("workspace")
        return isinstance(workspace, dict) and bool(workspace.get("dependencies"))
    if name == "go.mod":
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return True
        in_require_block = False
        for line in lines:
            stripped = line.split("//", 1)[0].strip()
            if not stripped:
                continue
            if in_require_block:
                if stripped == ")":
                    in_require_block = False
                    continue
                return True
            if stripped.startswith("require ("):
                in_require_block = True
                continue
            if stripped.startswith("require "):
                return True
        return False
    if name == "go.sum":
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return True
        return any(line.strip() and not line.strip().startswith("#") for line in lines)
    return True


def _declaring_manifests(project: Path, manifests: list[str]) -> list[str]:
    return [
        name
        for name in manifests
        if _manifest_declares_dependencies((project / name).parent, Path(name).name)
    ]


def _ecosystem_from_trivy_result(result: dict[str, Any], package: dict[str, Any]) -> str:
    identifier = package.get("Identifier")
    purl = ""
    if isinstance(identifier, dict):
        purl = str(identifier.get("PURL") or "")
    match = re.match(r"^pkg:([^/]+)/", purl)
    purl_type = match.group(1).lower() if match else ""
    mapping = {
        "npm": "npm",
        "pypi": "pypi",
        "cargo": "cargo",
        "golang": "golang",
        "gomod": "golang",
        "rubygems": "rubygems",
        "nuget": "nuget",
        "maven": "maven",
    }
    if purl_type in mapping:
        return mapping[purl_type]
    result_type = str(result.get("Type") or "").lower()
    result_mapping = {
        "npm": "npm",
        "yarn": "npm",
        "pnpm": "npm",
        "pip": "pypi",
        "pipenv": "pypi",
        "poetry": "pypi",
        "uv": "pypi",
        "cargo": "cargo",
        "gomod": "golang",
        "golang": "golang",
    }
    return result_mapping.get(result_type, result_type or "unknown")


_NPM_NAME = r"(?:@[\w.-]+/)?[\w.-]+"


def _unique_json(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise DevbaseError("duplicate npm lock key")
    return result


def _npm_identity(entry: Any, default: str) -> tuple[str, str]:
    if isinstance(entry, dict):
        name = entry.get("name", default)
        version = entry.get("version")
        if (
            isinstance(name, str)
            and re.fullmatch(_NPM_NAME, name)
            and isinstance(version, str)
            and version.strip()
        ):
            return name, version
    raise DevbaseError("invalid npm package identity; regenerate package-lock.json")


def _npm_identities(path: Path) -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    try:
        data = json.loads(path.read_bytes(), object_pairs_hook=_unique_json)
    except (ValueError, RecursionError) as exc:
        raise DevbaseError("invalid npm lock JSON") from exc
    if not isinstance(data, dict):
        raise DevbaseError("invalid npm lock")
    external: set[tuple[str, str]] = set()
    local: set[tuple[str, str]] = set()
    if type(data.get("lockfileVersion")) is not int:
        raise DevbaseError("invalid npm lock version")
    if data["lockfileVersion"] == 1:
        pending = [data.get("dependencies", {})]
        while pending:
            deps = pending.pop()
            if not isinstance(deps, dict):
                raise DevbaseError("invalid npm dependencies")
            for name, entry in deps.items():
                external.add(_npm_identity(entry, name))
                pending.append(entry.get("dependencies", {}))
        return external, local

    packages = data.get("packages")
    if data.get("lockfileVersion") not in (2, 3) or not isinstance(packages, dict):
        raise DevbaseError("unsupported npm lock; regenerate package-lock.json")
    root = packages.get("", {})
    if not isinstance(root, dict):
        raise DevbaseError("invalid npm root")
    # A private root can have a non-registry name. It cannot prove a local npm identity.
    if (
        isinstance(root.get("name"), str)
        and re.fullmatch(_NPM_NAME, root["name"])
        and root.get("version")
    ):
        local.add(_npm_identity(root, ""))
    members: set[str] = set()
    linked: set[str] = set()
    for location, entry in packages.items():
        if not location:
            continue
        if (
            not isinstance(entry, dict)
            or "\\" in location
            or any(part in ("", ".", "..") for part in location.split("/"))
        ):
            raise DevbaseError("invalid npm package path or entry")
        _, sep, default = ("/" + location).rpartition("/node_modules/")
        if sep and not re.fullmatch(_NPM_NAME, default):
            raise DevbaseError("invalid npm installation path")
        if not sep:
            members.add(location)
        elif entry.get("link") is True:
            target = entry.get("resolved")
            workspaces = root.get("workspaces", [])
            if (
                not isinstance(target, str)
                or not target
                or target not in packages
                or "node_modules" in target.split("/")
                or not isinstance(workspaces, list)
                or any(not isinstance(w, str) or w.startswith("!") for w in workspaces)
                or not any(
                    len(target.split("/")) == len(w.split("/"))
                    and all(
                        fnmatch.fnmatchcase(part, pattern)
                        for part, pattern in zip(target.split("/"), w.split("/"), strict=True)
                    )
                    for w in workspaces
                )
            ):
                raise DevbaseError("unresolved npm workspace link")
            member = packages[target]
            identity = _npm_identity(member, Path(target).name)
            if identity[0] != default or any(
                k in member for k in ("link", "resolved", "integrity")
            ):
                raise DevbaseError("ambiguous npm workspace link")
            local.add(identity)
            linked.add(target)
        else:
            external.add(_npm_identity(entry, default))
    if members != linked or external & local:
        raise DevbaseError("ambiguous npm workspace ownership")
    if not external:
        locals_by_name = {name for name, _ in local}
        for owner in [data, root, *(packages[p] for p in members)]:
            for key in ("dependencies", "devDependencies", "optionalDependencies"):
                declared = owner.get(key, {})
                if not isinstance(declared, dict) or set(declared) - locals_by_name:
                    raise DevbaseError("missing npm dependency records")
    return external, local


def _npm_inventory(path: Path, inventory: list[LicensePackage]) -> list[LicensePackage]:
    expected, local = _npm_identities(path)
    rows = [p for p in inventory if (p.name, p.version) not in local]
    difference = expected ^ {(p.name, p.version) for p in rows}
    if difference or any(p.ecosystem != "npm" for p in inventory):
        names = ", ".join(f"{n}@{v}" for n, v in sorted(difference))
        raise DevbaseError(f"npm Trivy inventory mismatch: {names}; check package-lock.json")
    return rows


_PNPM_ID = re.compile(rf"({_NPM_NAME})@(\d+\.\d+\.\d+[-+.\w]*)(.*)")


def _pnpm_id(value: str) -> tuple[str, str]:
    match = _PNPM_ID.fullmatch(value)
    if not match:
        raise DevbaseError("unsupported pnpm package key")
    name, version, peers = match.groups()
    depth = 0
    for char in peers:
        if char == "(":
            depth += 1
        elif char == ")" and depth:
            depth -= 1
        elif not depth or char == ")" or char.isspace():
            raise DevbaseError("invalid pnpm peer suffix")
    if depth or "()" in peers:
        raise DevbaseError("unbalanced pnpm peer suffix")
    return name, version


def _pnpm_reference(name: str, raw: str) -> tuple[str, str]:
    version = raw.strip("'\"")
    return _pnpm_id(version if "@" in version.split("(")[0] else f"{name}@{version}")


_PnpmPins = dict[tuple[str, str], str | None]


def _pnpm_document(lines: list[str]) -> tuple[str, _PnpmPins]:
    """Read the identity-bearing block mappings in generated pnpm v9 locks."""
    tables: dict[str, set[tuple[str, str]]] = {"packages": set(), "snapshots": set()}
    pins: _PnpmPins = {}
    current = ("", "")
    seen: set[tuple[str, str]] = set()
    references: set[tuple[str, str]] = set()
    sections: dict[str, str] = {}
    section = group = pending = ""
    snapshot_dependencies = False
    manager = project = False
    for line in lines:
        indent = len(line) - len(line.lstrip(" "))
        key, sep, raw = line.strip().partition(":")
        value = raw.strip()
        if pending and indent != 8:
            raise DevbaseError("missing pnpm importer dependency version")
        if indent == 0:
            if (
                not sep
                or key in sections
                or key
                not in {
                    "lockfileVersion",
                    "settings",
                    "overrides",
                    "importers",
                    "packages",
                    "snapshots",
                    "catalogs",
                    "patchedDependencies",
                    "pnpmfileChecksum",
                    "ignoredOptionalDependencies",
                }
            ):
                raise DevbaseError("unsupported or duplicate pnpm section")
            if key in (*tables, "importers") and value not in ("", "{}"):
                raise DevbaseError(f"unsupported inline pnpm {key}")
            section = key
            sections[key] = value
            continue
        if not section or indent % 2 or sections[section]:
            raise DevbaseError("invalid pnpm indentation")
        if section in tables:
            if indent > 2:
                if not tables[section]:
                    raise DevbaseError("missing pnpm package key")
                if section == "packages" and key.strip("'\"") == "resolution":
                    match = re.fullmatch(r"\{integrity: sha512-([A-Za-z0-9+/]{86}==)\}", value)
                    if indent != 4 or key != "resolution" or not match or pins[current] is not None:
                        raise DevbaseError("unsupported or duplicate pnpm resolution")
                    digest = base64.b64decode(match[1], validate=True)
                    if base64.b64encode(digest).decode() != match[1]:
                        raise DevbaseError("invalid pnpm SHA-512 integrity")
                    pins[current] = digest.hex()
                if section == "snapshots":
                    if indent == 4:
                        snapshot_dependencies = key in ("dependencies", "optionalDependencies")
                        if snapshot_dependencies and value not in ("", "{}"):
                            raise DevbaseError("unsupported inline pnpm snapshot dependencies")
                    elif snapshot_dependencies:
                        if indent != 6 or not sep:
                            raise DevbaseError("unsupported pnpm snapshot dependency")
                        references.add(_pnpm_reference(key.strip("'\""), value))
                continue
            snapshot_dependencies = False
            if not re.fullmatch(r"""(['"]?)[^'"]+\1""", key):
                raise DevbaseError("invalid pnpm quoting")
            key = key.strip("'\"")
            if not sep or value not in ("", "{}") or (section, key) in seen:
                raise DevbaseError(f"invalid or duplicate pnpm {section} entry")
            seen.add((section, key))
            current = _pnpm_id(key)
            if section == "packages":
                if current in pins:
                    raise DevbaseError("ambiguous pnpm package identity")
                pins[current] = None
            tables[section].add(current)
        elif section == "importers":
            if indent == 2:
                if not sep or value not in ("", "{}"):
                    raise DevbaseError("unsupported pnpm importer")
                group = ""
            elif indent == 4:
                if key not in {
                    "dependencies",
                    "devDependencies",
                    "optionalDependencies",
                    "packageManagerDependencies",
                    "configDependencies",
                } or value not in ("", "{}"):
                    raise DevbaseError("unsupported pnpm dependency group")
                group = key
                manager |= key == "packageManagerDependencies"
                project |= key in ("dependencies", "devDependencies", "optionalDependencies")
            elif indent == 6 and group and not pending and not value and sep:
                pending = key.strip("'\"")
            elif indent == 8 and key == "version" and pending:
                version = value.strip("'\"")
                if not version.startswith("link:"):
                    references.add(_pnpm_reference(pending, version))
                pending = ""
            elif indent != 8 or key != "specifier" or not pending:
                raise DevbaseError("unsupported pnpm importer dependency")
    if (
        sections.get("lockfileVersion", "").strip("'\"") != "9.0"
        or pending
        or (project and manager)
    ):
        raise DevbaseError("unsupported or ambiguous pnpm document")
    packages = tables["packages"]
    if packages != tables["snapshots"] or not references <= packages:
        raise DevbaseError("inconsistent pnpm packages, snapshots or importer references")
    return ("package-manager" if manager else "project"), pins


def _pnpm_documents(path: Path) -> dict[str, _PnpmPins]:
    documents: dict[str, _PnpmPins] = {}
    lines: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeError as exc:
        raise DevbaseError("invalid pnpm lock encoding") from exc
    for line in [*text.splitlines(), "---"]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line != "---":
            lines.append(line)
            continue
        if lines:
            scope, identities = _pnpm_document(lines)
            if scope in documents:
                raise DevbaseError(f"duplicate pnpm {scope} document")
            documents[scope] = identities
            lines = []
    if "project" not in documents:
        raise DevbaseError("missing pnpm project document")
    return documents


_TGZ_LIMIT = 256 * 1024 * 1024
_TAR_LIMIT = 512 * 1024 * 1024
_TAR_ENTRIES = 50_000


def _pnpm_manifest(
    archive: gzip.GzipFile, files: dict[str, str] | None = None
) -> tuple[str, bytes]:
    """Read ordinary tar records only. Never follow links or unpack package contents."""
    manifest = None
    root = None
    paths: set[str] = set()
    for count in range(_TAR_ENTRIES + 1):
        block = archive.read(512)
        if block == bytes(512):
            if archive.read(512) != bytes(512):
                raise ValueError("invalid tar terminator")
            while padding := archive.read(65536):
                if archive.tell() > _TAR_LIMIT or any(padding):
                    raise ValueError("unexpected data after tar terminator")
            if manifest is None or archive.tell() > _TAR_LIMIT:
                raise ValueError("missing manifest or oversized tar")
            return manifest
        if count == _TAR_ENTRIES:
            break
        member = tarfile.TarInfo.frombuf(block, "utf-8", "strict")
        name = member.name
        directory, separator, relative = name.partition("/")
        if root is None:
            root = directory
        size = member.size
        padded = (size + 511) // 512 * 512
        if (
            member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE)
            or (member.isdir() and size)
            or not name.isprintable()
            or "\\" in name
            or ":" in name
            or any(not part or part.endswith((".", " ")) for part in name.split("/"))
            or directory != root
            or (not separator and not member.isdir())
            or name in paths
            or size < 0
            or archive.tell() + padded > _TAR_LIMIT
        ):
            raise ValueError("unsafe or oversized tar entry")
        paths.add(name)
        if files is not None and member.isfile():
            if size > 16 << 20 or (relative == "package.json" and size > _METADATA_LIMIT):
                raise ValueError("oversized package file")
            content = archive.read(size)
            if len(content) != size:
                raise ValueError("truncated package file")
            files[relative] = _digest(content)
            if relative == "package.json":
                manifest = name, content
            padded -= size
        elif relative == "package.json":
            if manifest is not None or not member.isfile() or size > _METADATA_LIMIT:
                raise ValueError("ambiguous or oversized package manifest")
            manifest = name, archive.read(size)
            padded -= size
        while padded:
            data = archive.read(min(65536, padded))
            if not data:
                raise ValueError("truncated tar entry")
            padded -= len(data)
    raise ValueError("too many tar entries")


def _pnpm_terms(raw: bytes, package: LicensePackage) -> str:
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_json)
    if not isinstance(data, dict) or (data.get("name"), data.get("version")) != (
        package.name,
        package.version,
    ):
        raise ValueError("archive identity mismatch")
    term = data.get("license", "")
    if "licenses" in data:
        legacy = data["licenses"]
        if (
            "license" in data
            or not isinstance(legacy, list)
            or len(legacy) != 1
            or not isinstance(legacy[0], dict)
            or set(legacy[0]) - {"type", "url"}
        ):
            raise ValueError("ambiguous legacy licenses")
        term = legacy[0].get("type")
    if not isinstance(term, str) or not all(c.isprintable() for c in term):
        raise ValueError("invalid license declaration")
    return term.strip()


def _pnpm_archive(owner: Path, package: LicensePackage, digest: str | None) -> LicensePackage:
    if digest is None:
        return package
    path = owner / "node_modules" / ".devbase-archives" / f"{digest}.tgz"
    try:
        if path.resolve() != path or path.is_symlink():
            raise ValueError("linked archive path")
        if not path.exists():
            return package
        if not path.is_file():
            raise ValueError("invalid archive")
        with path.open("rb") as stream:
            info = os.fstat(stream.fileno())
            if info.st_nlink != 1 or info.st_size > _TGZ_LIMIT:
                raise ValueError("linked or oversized archive")
            raw = stream.read(info.st_size + 1)
        if len(raw) > _TGZ_LIMIT or hashlib.sha512(raw).hexdigest() != digest:
            raise ValueError("archive SHA-512 mismatch")
        with gzip.GzipFile(fileobj=io.BytesIO(raw), mode="rb") as archive:
            manifest, data = _pnpm_manifest(archive)
            term = _pnpm_terms(data, package)
        if not term:
            return package
        if package.licenses:
            if package.licenses != (term,):
                raise ValueError("archive conflicts with Trivy")
            return package
        return replace(
            package,
            licenses=(term,),
            source="pnpm-archive",
            evidence=(f"SHA-512 {digest}: {manifest}",),
        )
    except (
        OSError,
        EOFError,
        ValueError,
        RuntimeError,
        tarfile.TarError,
        zlib.error,
        DevbaseError,
    ) as exc:
        raise DevbaseError(
            f"{package.scope} {package.identity}: invalid pnpm archive; "
            "check SHA-512, tar entries and the top-level directory's package.json"
        ) from exc


def _pnpm_inventory(path: Path, inventory: list[LicensePackage]) -> list[LicensePackage]:
    documents = _pnpm_documents(path)
    actual = {(p.name, p.version) for p in inventory if p.ecosystem == "npm"}
    difference = documents["project"].keys() ^ actual
    if difference or any(p.ecosystem != "npm" for p in inventory):
        names = ", ".join(f"{n}@{v}" for n, v in sorted(difference))
        raise DevbaseError(f"pnpm project Trivy inventory mismatch: {names}; run `pnpm install`")
    # Trivy 0.77.0 only reports the project. Tool records have no Trivy license evidence.
    rows = [replace(p, scope="project") for p in inventory] + [
        LicensePackage("npm", n, v, (), source="pnpm-lock", scope="package-manager")
        for n, v in sorted(documents.get("package-manager", {}))
    ]
    return [_pnpm_archive(path.parent, p, documents[p.scope][(p.name, p.version)]) for p in rows]


_SETUPTOOLS_EGG = (
    "pkg_resources/tests/data/my-test-package_zipped-egg/my_test_package-1.0-py3.7.egg"
)


def _fixture_owner(
    project: Path, artifact: LicensePackage, owners: set[tuple[str, str]]
) -> dict[str, str] | None:
    """Require a single local owner whose distribution also goes through policy evaluation."""
    relative = Path(artifact.file_path)
    if (
        artifact.identity != "pypi:my-test-package@1.0"
        or relative.is_absolute()
        or relative.as_posix() != artifact.file_path
        or ".." in relative.parts
        or relative.parts.count(".venv") != 1
        or not artifact.file_path.endswith("/" + _SETUPTOOLS_EGG)
    ):
        return None
    root = Path(*relative.parts[: relative.parts.index(".venv")])
    venv = project / root / ".venv"
    egg = project / relative
    site = egg.parents[len(Path(_SETUPTOOLS_EGG).parts) - 1]
    lock = (root / "uv.lock").as_posix()
    try:
        primary = _python_site_packages(venv)
        if not primary or site not in primary:
            target = venv / egg.relative_to(venv).parts[0]
            if not primary or site not in _python_site_packages(target):
                return None
        distributions = list(site.glob("setuptools-*.dist-info"))
        if len(distributions) != 1:
            return None
        dist = distributions[0]
        metadata, record = dist / "METADATA", dist / "RECORD"
        if any(not p.is_file() or p.resolve(strict=True) != p for p in (metadata, record, egg)):
            return None
        owner = _python_package(metadata.read_text(encoding="utf-8"), metadata, "python-env")
        if (
            owner.name != "setuptools"
            or dist.name != f"setuptools-{owner.version}.dist-info"
            or (lock, owner.identity) not in owners
        ):
            return None
        matches = []
        with record.open(encoding="utf-8", newline="") as stream:
            for row in csv.reader(stream, strict=True):
                if len(row) != 3:
                    return None
                if Path(row[0]).as_posix() == _SETUPTOOLS_EGG:
                    matches.append(row)
        if len(matches) != 1 or matches[0][0] != _SETUPTOOLS_EGG:
            return None
        _, digest, size = matches[0]
        if size != str(egg.stat().st_size) or size == "0":
            return None
        with egg.open("rb") as stream:
            encoded = base64.urlsafe_b64encode(hashlib.file_digest(stream, "sha256").digest())
        if digest != "sha256=" + encoded.decode("ascii").rstrip("="):
            return None
    except (OSError, ValueError, RuntimeError, csv.Error, DevbaseError):
        return None
    return {
        "package": artifact.identity,
        "path": artifact.file_path,
        "owner": owner.identity,
        "lock": lock,
        "record": record.relative_to(project).as_posix(),
        "digest": digest,
        "size": size,
    }


def _trivy_inventory(project: Path, locks: set[str]) -> dict[str, list[LicensePackage]]:
    trivy_bin = shutil.which("trivy")
    if not trivy_bin:
        raise DevbaseError(
            "trivy executable not found; install the pinned DevBase toolchain (trivy 0.77.0)"
        )
    with tempfile.TemporaryDirectory(prefix="devbase-trivy-") as cache_dir:
        command = [
            trivy_bin,
            "fs",
            "--scanners",
            "license",
            "--include-dev-deps",
            "--offline-scan",
            "--skip-db-update",
            "--skip-check-update",
            "--skip-version-check",
            "--format",
            "json",
            "--cache-dir",
            cache_dir,
            str(project),
        ]
        try:
            proc = subprocess.run(
                command,
                cwd=str(project),
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:
            raise DevbaseError(f"failed to run trivy license scan: {exc}") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise DevbaseError(f"trivy license scan failed: {detail}")
    try:
        report = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise DevbaseError(f"trivy license scan returned invalid JSON: {exc}") from exc
    inventory: dict[str, list[LicensePackage]] = {lock: [] for lock in locks}
    inventory[""] = []
    results = report.get("Results") if isinstance(report, dict) else None
    if not isinstance(results, list):
        return inventory
    for result in results:
        if not isinstance(result, dict) or result.get("Class") != "lang-pkgs":
            continue
        lock_name = _LOCK_TYPES.get(str(result.get("Type", "")).lower())
        target = str(result.get("Target") or "").replace("\\", "/").removeprefix("./")
        if (
            lock_name == "package-lock.json"
            and target == "npm-shrinkwrap.json"
            and (project / target).is_file()
        ):
            lock_name = None
        lock = ""
        if lock_name:
            if target not in locks or Path(target).name != lock_name:
                raise DevbaseError(
                    f"unresolved Trivy {lock_name} target {target!r}; "
                    "check the scanner target against project lock paths"
                )
            lock = target
        packages = inventory[lock]
        raw_packages = result.get("Packages")
        if not isinstance(raw_packages, list):
            continue
        for raw_package in raw_packages:
            if not isinstance(raw_package, dict):
                continue
            name = raw_package.get("Name")
            if not isinstance(name, str) or not name.strip():
                continue
            version_value = raw_package.get("Version")
            version = str(version_value).strip() if version_value is not None else ""
            relationship = str(raw_package.get("Relationship") or "")
            if relationship in ("root", "workspace"):
                continue
            ecosystem = _ecosystem_from_trivy_result(result, raw_package)
            name = _normalize_pypi_name(name.strip()) if ecosystem == "pypi" else name.strip()
            raw_licenses = raw_package.get("Licenses")
            tokens: tuple[str, ...] = ()
            if isinstance(raw_licenses, list):
                tokens = tuple(
                    str(item).strip()
                    for item in raw_licenses
                    if isinstance(item, str) and item.strip()
                )
            if lock and not version:
                raise DevbaseError(f"{lock}: missing Trivy version for {name}; check lock entries")
            file_path = raw_package.get("FilePath")
            if not isinstance(file_path, str) or result.get("Type") not in (
                "python-pkg",
                "python-egg",
            ):
                file_path = ""
            packages.append(
                LicensePackage(
                    ecosystem, name, version, tokens, source="trivy", file_path=file_path
                )
            )
    return inventory


def _local_project_identities(project: Path) -> set[str]:
    identities: set[str] = set()
    package_json = project / "package.json"
    if package_json.is_file():
        try:
            data = json.loads(package_json.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            data = {}
        if isinstance(data, dict):
            name = data.get("name")
            version = data.get("version")
            if isinstance(name, str) and name.strip():
                identities.add(
                    f"npm:{name.strip()}@{str(version).strip() if isinstance(version, str) else ''}"
                )
    pyproject = project / "pyproject.toml"
    if pyproject.is_file():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            data = {}
        project_table = data.get("project") if isinstance(data, dict) else None
        if isinstance(project_table, dict):
            name = project_table.get("name")
            version = project_table.get("version")
            if isinstance(name, str) and name.strip():
                identities.add(
                    f"pypi:{_normalize_pypi_name(name.strip())}@"
                    f"{str(version).strip() if isinstance(version, str) else ''}"
                )
    cargo_toml = project / "Cargo.toml"
    if cargo_toml.is_file():
        try:
            data = tomllib.loads(cargo_toml.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            data = {}
        package_table = data.get("package") if isinstance(data, dict) else None
        if isinstance(package_table, dict):
            name = package_table.get("name")
            version = package_table.get("version")
            if isinstance(name, str) and name.strip():
                identities.add(
                    f"cargo:{name.strip()}@"
                    f"{str(version).strip() if isinstance(version, str) else ''}"
                )
    cargo_lock = project / "Cargo.lock"
    if cargo_lock.is_file():
        try:
            data = tomllib.loads(cargo_lock.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            data = {}
        for entry in data.get("package", []) if isinstance(data, dict) else []:
            if isinstance(entry, dict) and not entry.get("source"):
                name = entry.get("name")
                version = entry.get("version")
                if isinstance(name, str) and name.strip():
                    identities.add(
                        f"cargo:{name.strip()}@{str(version).strip() if version is not None else ''}"
                    )
    return identities


_METADATA_LIMIT = 1024 * 1024


def _wheel_package(cache: Path, digest: str) -> LicensePackage:
    path = cache / f"{digest}.whl"
    try:
        if not path.is_file() or path.is_symlink() or path.resolve() != path:
            raise DevbaseError(f"missing or linked wheel {path}")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise DevbaseError(f"wheel SHA-256 mismatch: {path}")
            stream.seek(0)
            with zipfile.ZipFile(stream) as archive:
                entries = [
                    item
                    for item in archive.infolist()
                    if item.filename.endswith(".dist-info/METADATA")
                ]
                if len(entries) != 1 or not re.fullmatch(
                    r"[^/\\\x00]+\.dist-info/METADATA", entries[0].orig_filename
                ):
                    raise DevbaseError(f"missing or ambiguous wheel METADATA: {path}")
                entry = entries[0]
                if entry.file_size > _METADATA_LIMIT or entry.compress_type not in (
                    zipfile.ZIP_STORED,
                    zipfile.ZIP_DEFLATED,
                ):
                    raise DevbaseError(f"oversized or unsupported wheel METADATA: {path}")
                with archive.open(entry) as metadata:
                    data = metadata.read(_METADATA_LIMIT + 1)
                if len(data) != entry.file_size:
                    raise DevbaseError(f"invalid wheel METADATA size: {path}")
                return _python_package(
                    data.decode("utf-8"),
                    path,
                    "python-wheel",
                    archive,
                    entry.filename.split("/")[0],
                )
    except (OSError, ValueError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error) as exc:
        raise DevbaseError(f"unreadable wheel {path}") from exc


def _cached_uv_package(
    cache: Path, locked: LicensePackage, wheels: Any, primary: bool
) -> LicensePackage:
    prefix = "" if primary else "missing primary .venv; "
    if wheels is None or wheels == []:
        raise DevbaseError(
            prefix + "no locked wheels; review the target resolution with the lock owner"
        )
    if not isinstance(wheels, list):
        raise DevbaseError(prefix + "invalid locked wheel list; restore uv.lock")
    digests = []
    for wheel in wheels:
        pin = wheel.get("hash") if isinstance(wheel, dict) else None
        if not isinstance(pin, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", pin):
            raise DevbaseError(prefix + "missing or invalid locked wheel SHA-256; restore uv.lock")
        digests.append(pin.removeprefix("sha256:"))
    if not primary:
        raise DevbaseError(prefix + "locked wheels require primary environment")
    result = None
    for digest in digests:
        package = _wheel_package(cache, digest)
        if (package.name, package.version) != (locked.name, locked.version):
            raise DevbaseError("wheel name or version mismatch")
        if result is not None and result.licenses != package.licenses:
            raise DevbaseError("conflicting wheel metadata")
        if result is not None:
            package = replace(
                package, evidence=tuple(sorted(set(result.evidence + package.evidence)))
            )
        result = package
    assert result is not None
    return result


def _uv_packages(project: Path) -> tuple[set[str], dict[str, LicensePackage], list[dict[str, Any]]]:
    try:
        entries = tomllib.loads((project / "uv.lock").read_text(encoding="utf-8")).get("package")
    except (OSError, ValueError) as exc:
        raise DevbaseError("cannot read uv.lock; restore the lock and run `uv sync`") from exc
    if not isinstance(entries, list):
        raise DevbaseError("invalid uv.lock package list; restore the lock and run `uv sync`")
    local: set[str] = set()
    external: dict[str, LicensePackage] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise DevbaseError("invalid uv.lock package; restore the lock and run `uv sync`")
        name, version, source = entry.get("name"), entry.get("version"), entry.get("source")
        if (
            not isinstance(name, str)
            or not name.strip()
            or not isinstance(source, dict)
            or not source
        ):
            raise DevbaseError("invalid uv.lock package source or name; regenerate the lock")
        kinds = source.keys() & {
            "virtual",
            "editable",
            "directory",
            "registry",
            "git",
            "url",
            "path",
        }
        if len(kinds) > 1:
            raise DevbaseError(f"ambiguous uv.lock source for {name}; regenerate the lock")
        is_local = bool(kinds & {"virtual", "editable", "directory"})
        if not is_local and (not isinstance(version, str) or not version.strip()):
            raise DevbaseError(f"missing locked version for {name}; regenerate uv.lock")
        package = LicensePackage("pypi", _normalize_pypi_name(name), version or "", ())
        if package.identity in external or (not is_local and package.identity in local):
            raise DevbaseError(f"ambiguous {package.identity} in uv.lock; check locked sources")
        if is_local:
            local.add(package.identity)
        else:
            external[package.identity] = package
    return local, external, entries


def _uv_markers(entries: list[dict[str, Any]], package: LicensePackage) -> str:
    """Report all candidate edges, without evaluating reachability on this host."""
    evidence: set[str] = set()
    for entry in entries:
        owner = f"{entry['name']}@{entry.get('version', '')}"
        if (_normalize_pypi_name(entry["name"]), entry.get("version")) == (
            package.name,
            package.version,
        ):
            for marker in entry.get("resolution-markers", []):
                evidence.add(f"resolution: {marker}")
        groups = [entry.get("dependencies", [])]
        for field in ("optional-dependencies", "dev-dependencies"):
            mapping = entry.get(field, {})
            if isinstance(mapping, dict):
                groups.extend(mapping.values())
        for group in groups:
            if not isinstance(group, list):
                continue
            for edge in group:
                if (
                    isinstance(edge, dict)
                    and _normalize_pypi_name(str(edge.get("name"))) == package.name
                    and edge.get("version", package.version) == package.version
                ):
                    evidence.add(f"incoming {owner}: {edge.get('marker', 'unconditional')}")
    return "; ".join(sorted(evidence))


def _supplement_python(project: Path, inventory: list[LicensePackage]) -> list[LicensePackage]:
    if not _python_manifests(project):
        return inventory
    environment = _read_python_environment_packages(project)
    python_packages = [package for package in inventory if package.ecosystem == "pypi"]
    other_packages = [package for package in inventory if package.ecosystem != "pypi"]
    if (project / "uv.lock").is_file():
        local, locked, entries = _uv_packages(project)
        for package in python_packages:
            if package.identity not in local and package.identity not in locked:
                raise DevbaseError(
                    f"Trivy package {package.identity} absent from uv.lock; check lock and target"
                )
        python_packages = list(locked.values())
        environment = {k: v for k, v in environment.items() if v.identity not in local}
        if not python_packages:
            return other_packages + list(environment.values())
        venv = project / ".venv"
        cache = venv / "devbase-wheels"
        primary = any(site.resolve().is_relative_to(venv) for site in _python_site_packages(venv))
        failures = []
        for entry in entries:
            key = (_normalize_pypi_name(entry["name"]), entry.get("version", ""))
            identity = f"pypi:{key[0]}@{key[1]}"
            if identity not in locked or key in environment:
                continue
            package = locked[identity]
            wheels = entry.get("wheels")
            try:
                environment[key] = _cached_uv_package(cache, package, wheels, primary)
            except DevbaseError as exc:
                markers = _uv_markers(entries, package)
                failures.append(f"{identity}: {exc}" + (f"; {markers}" if markers else ""))
        if failures:
            raise DevbaseError(
                "Python dependency metadata missing in project .venv: "
                + " | ".join(sorted(failures))
                + "; check lock markers, run `uv sync` per target under .venv/<target> "
                "or stage all wheels with valid lock records in .venv/devbase-wheels"
            )
    if python_packages:
        missing: list[str] = []
        for package in python_packages:
            if (package.name, package.version) not in environment:
                missing.append(package.identity)
        if missing:
            names = ", ".join(sorted(missing))
            raise DevbaseError(
                f"Python dependency metadata missing in project .venv for {names}; "
                "run `uv sync` in the lock directory and stage other platform environments "
                "under .venv/<target> or cache all locked wheels in .venv/devbase-wheels"
            )
        return other_packages + list(environment.values())
    if environment:
        return other_packages + list(environment.values())
    if _python_manifest_has_dependencies(project):
        raise DevbaseError(
            "Python dependency metadata not found in project .venv; "
            "run `uv sync` to install Python dependencies before the license check"
        )
    return other_packages


def _cargo_license_tokens(
    license_value: Any, license_file: Any, manifest_path: Any
) -> tuple[str, ...]:
    if isinstance(license_value, str) and license_value.strip():
        value = license_value.strip()
        left, _, right = value.partition("/")
        pair = (left.rstrip(" \t"), right.lstrip(" \t"))
        if pair in {
            ("MIT", "Apache-2.0"),
            ("Apache-2.0", "MIT"),
            ("Unlicense", "MIT"),
            ("BSD-3-Clause", "MIT"),
        }:
            return (" OR ".join(pair),)
        return (value,)
    if isinstance(license_file, str) and license_file.strip() and manifest_path:
        try:
            license_path = Path(str(manifest_path)).parent / license_file
            text = license_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ()
        inferred = _infer_license_from_text(text)
        if inferred:
            return (inferred,)
    return ()


def _cargo_metadata_packages(
    project: Path,
) -> dict[tuple[str, str], LicensePackage] | None:
    manifest = project / "Cargo.toml"
    if not manifest.is_file():
        return None
    cargo_bin = shutil.which("cargo")
    if not cargo_bin:
        return None
    try:
        proc = subprocess.run(
            [
                cargo_bin,
                "metadata",
                "--offline",
                "--locked",
                "--format-version",
                "1",
                "--manifest-path",
                str(manifest),
            ],
            cwd=str(project),
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    if data.get("workspace_root") and Path(data["workspace_root"]).resolve() != project:
        raise DevbaseError("unexpected Cargo workspace root; check the owning Cargo.toml")
    workspace_members = set(data.get("workspace_members") or [])
    packages: dict[tuple[str, str], LicensePackage] = {}
    raw_packages = data.get("packages")
    if not isinstance(raw_packages, list):
        return packages
    for raw_package in raw_packages:
        if not isinstance(raw_package, dict):
            continue
        if raw_package.get("id") in workspace_members:
            continue
        source = raw_package.get("source")
        if not source or (isinstance(source, str) and source.startswith("path")):
            continue
        name = raw_package.get("name")
        version = raw_package.get("version")
        if not isinstance(name, str) or not name.strip():
            continue
        version_text = str(version).strip() if version is not None else ""
        normalized_name = name.strip()
        tokens = _cargo_license_tokens(
            raw_package.get("license"),
            raw_package.get("license_file"),
            raw_package.get("manifest_path"),
        )
        if (normalized_name, version_text) in packages:
            raise DevbaseError(
                f"ambiguous cargo:{normalized_name}@{version_text}; check Cargo.toml sources"
            )
        packages[(normalized_name, version_text)] = LicensePackage(
            "cargo", normalized_name, version_text, tokens, source="cargo-metadata"
        )
    return packages


def _cargo_lock_external_packages(project: Path) -> dict[tuple[str, str], str]:
    lock_path = project / "Cargo.lock"
    if not lock_path.is_file():
        return {}
    try:
        data = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise DevbaseError(f"invalid Cargo.lock: {exc}") from exc
    external: dict[tuple[str, str], str] = {}
    entries = data.get("package")
    if not isinstance(entries, list):
        raise DevbaseError("invalid Cargo.lock package list; restore the lock")
    for entry in entries:
        if not isinstance(entry, dict):
            raise DevbaseError("invalid Cargo.lock package; restore the lock")
        if not entry.get("source"):
            continue
        name = entry.get("name")
        version = entry.get("version")
        if (
            not isinstance(name, str)
            or not name.strip()
            or not isinstance(version, str)
            or not version
        ):
            raise DevbaseError("invalid Cargo.lock dependency; restore the lock")
        key = (name.strip(), version.strip())
        if key in external:
            raise DevbaseError(f"ambiguous cargo:{name}@{version}; check Cargo.lock sources")
        external[key] = entry["source"]
    return external


def _cargo_registry_cache_packages(
    external: dict[tuple[str, str], str],
) -> tuple[dict[tuple[str, str], LicensePackage], list[tuple[str, str]]]:
    cargo_home_env = os.environ.get("CARGO_HOME")
    cargo_home = Path(cargo_home_env).expanduser() if cargo_home_env else Path.home() / ".cargo"
    registry_src = cargo_home / "registry" / "src"
    packages: dict[tuple[str, str], LicensePackage] = {}
    missing: list[tuple[str, str]] = []
    for (name, version), source in external.items():
        candidates: list[Path] = []
        if (
            registry_src.is_dir()
            and source == "registry+https://github.com/rust-lang/crates.io-index"
        ):
            candidates = sorted(registry_src.glob(f"index.crates.io-*/{name}-{version}/Cargo.toml"))
        matched = False
        for candidate in candidates:
            try:
                data = tomllib.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
                continue
            package_table = data.get("package")
            if not isinstance(package_table, dict):
                continue
            if package_table.get("name") != name:
                continue
            if str(package_table.get("version", "")).strip() != version:
                continue
            license_value = package_table.get("license")
            license_file = package_table.get("license-file") or package_table.get("license_file")
            tokens = _cargo_license_tokens(license_value, license_file, candidate)
            package = LicensePackage("cargo", name, version, tokens, source="cargo-cache")
            if matched and packages[(name, version)] != package:
                raise DevbaseError(
                    f"conflicting cargo cache metadata for {package.identity}; "
                    "check registry sources and run `cargo fetch --locked`"
                )
            packages[(name, version)] = package
            matched = True
        if not matched:
            missing.append((name, version))
    return packages, missing


def _build_rust_metadata(project: Path) -> dict[tuple[str, str], LicensePackage] | None:
    if not (project / "Cargo.toml").is_file() and not (project / "Cargo.lock").is_file():
        return None
    metadata_packages = _cargo_metadata_packages(project)
    external = _cargo_lock_external_packages(project)
    cache_packages: dict[tuple[str, str], LicensePackage] = {}
    cache_missing: list[tuple[str, str]] = []
    if metadata_packages is not None:
        missing_metadata = [entry for entry in external if entry not in metadata_packages]
        if missing_metadata:
            cache_packages, cache_missing = _cargo_registry_cache_packages(
                {key: external[key] for key in missing_metadata}
            )
            for key, package in cache_packages.items():
                metadata_packages[key] = package
            missing_metadata = [entry for entry in external if entry not in metadata_packages]
        if missing_metadata:
            names = ", ".join(f"cargo:{name}@{version}" for name, version in missing_metadata)
            raise DevbaseError(
                f"Rust dependency metadata missing in cargo metadata/cache for {names}; "
                "run `cargo fetch --locked` to populate the local crate cache"
            )
        return metadata_packages
    if not (project / "Cargo.lock").is_file():
        raise DevbaseError(
            "Rust dependency metadata unavailable offline from Cargo.toml; "
            "run `cargo fetch --locked` to populate the local crate cache"
        )
    cache_packages, cache_missing = _cargo_registry_cache_packages(external)
    if cache_missing:
        names = ", ".join(f"cargo:{name}@{version}" for name, version in cache_missing)
        raise DevbaseError(
            f"Rust dependency metadata not found in local cargo registry cache for {names}; "
            "run `cargo fetch --locked` to populate the local crate cache"
        )
    return cache_packages


def _supplement_rust(project: Path, inventory: list[LicensePackage]) -> list[LicensePackage]:
    if not (project / "Cargo.toml").is_file() and not (project / "Cargo.lock").is_file():
        return inventory
    metadata = _build_rust_metadata(project)
    if metadata is None:
        return inventory
    trivy_cargo = [package for package in inventory if package.ecosystem == "cargo"]
    other_packages = [package for package in inventory if package.ecosystem != "cargo"]
    missing_trivy = [
        package.identity
        for package in trivy_cargo
        if (package.name, package.version) not in metadata
    ]
    if missing_trivy:
        names = ", ".join(sorted(missing_trivy))
        raise DevbaseError(
            f"Rust dependency metadata missing for {names}; "
            "run `cargo fetch --locked` to populate the local crate cache"
        )
    return other_packages + list(metadata.values())


def _build_license_inventory(
    project: Path, manifests: list[str], fixtures: list[dict[str, str]] | None = None
) -> list[LicensePackage]:
    locks = {path for path in manifests if Path(path).name in _LOCK_TYPES.values()}
    groups = _trivy_inventory(project, locks)
    artifacts = [p for p in groups[""] if p.file_path]
    groups[""] = [p for p in groups[""] if not p.file_path]
    packages: list[LicensePackage] = []
    for lock in sorted(groups):
        owner = (project / lock).parent if lock else project
        name = Path(lock).name
        try:
            inventory = groups[lock]
            if name == "uv.lock":
                inventory = _supplement_python(owner, inventory)
            elif name == "Cargo.lock":
                local = _local_project_identities(owner)
                inventory = _supplement_rust(
                    owner, [p for p in inventory if p.identity not in local]
                )
            elif name == "pnpm-lock.yaml":
                inventory = _pnpm_inventory(owner / name, inventory)
            elif name == "package-lock.json":
                inventory = _npm_inventory(owner / name, inventory)
            else:
                local = _local_project_identities(owner)
                inventory = [p for p in inventory if p.identity not in local]
                if "uv.lock" not in locks:
                    inventory = _supplement_python(owner, inventory)
                if "Cargo.lock" not in locks:
                    inventory = _supplement_rust(owner, inventory)
            packages.extend(replace(p, lock=lock) for p in inventory)
        except (DevbaseError, OSError) as exc:
            raise DevbaseError(f"{lock or '.'}: {exc}") from exc
    owners = {(p.lock, p.identity) for p in packages if p.source == "python-env"}
    for artifact in sorted(artifacts, key=lambda p: p.file_path):
        proof = _fixture_owner(project, artifact, owners)
        if proof and fixtures is not None:
            fixtures.append(proof)
        else:
            packages.append(artifact)
    return sorted(
        set(packages), key=lambda p: (p.identity, p.lock, p.licenses, p.source, p.file_path)
    )


def load_license_policy(policy_path: str | Path) -> dict[str, frozenset[str]]:
    path = Path(policy_path)
    if not path.is_file():
        raise DevbaseError(f"missing license policy table: {path}")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise DevbaseError(f"invalid license policy table {path}: {exc}") from exc
    if data.get("schema_version") != 1:
        raise DevbaseError(f"invalid license policy table {path}: schema_version must be 1")
    policy: dict[str, frozenset[str]] = {}
    for key in ("allow", "deny_strong", "deny_weak"):
        raw_values = data.get(key)
        if not isinstance(raw_values, list) or not all(
            isinstance(item, str) and item.strip() for item in raw_values
        ):
            raise DevbaseError(
                f"invalid license policy table {path}: '{key}' must be an array of non-empty strings"
            )
        policy[key] = frozenset(item.strip() for item in raw_values)
    if "UNKNOWN" in policy["allow"]:
        raise DevbaseError(
            f"invalid license policy table {path}: "
            "'allow' must not contain the reserved marker UNKNOWN"
        )
    return policy


def _exception_matches_package(pattern: str, package_id: str) -> bool:
    if any(char in pattern for char in "*?["):
        return fnmatch.fnmatchcase(package_id, pattern)
    return pattern == package_id


def _classify_license_leaf(
    token: str,
    package_id: str,
    policy: dict[str, frozenset[str]],
    config: dict[str, Any],
) -> _LicenseResult:
    project_policy = config["license"]["policy"]
    project_deny = {item.strip() for item in project_policy["deny"]}
    project_allow = {item.strip() for item in project_policy["allow"]}
    if token in project_deny:
        return _LicenseResult(False, "DENIED", "project-deny", token)
    for exception in project_policy["exceptions"]:
        if _exception_matches_package(exception["package"].strip(), package_id) and (
            exception["license"].strip() == token
        ):
            return _LicenseResult(
                True, "EXCEPTION", "exception", token, exception["reason"].strip()
            )
    if token in policy["deny_strong"]:
        return _LicenseResult(False, "DENIED", "deny-strong", token)
    if token in policy["deny_weak"]:
        return _LicenseResult(False, "DENIED", "deny-weak", token)
    if token in project_allow or token in policy["allow"]:
        return _LicenseResult(True, "ALLOWED", "allow", token)
    return _LicenseResult(False, "UNKNOWN", "unknown", token)


def _evaluate_license_tree(
    node: Any,
    package_id: str,
    policy: dict[str, frozenset[str]],
    config: dict[str, Any],
) -> _LicenseResult:
    if isinstance(node, str):
        return _classify_license_leaf(node, package_id, policy, config)
    kind, children = node
    results = [_evaluate_license_tree(child, package_id, policy, config) for child in children]
    if kind == "AND":
        for result in results:
            if not result.allowed:
                return result
        chosen = next((result for result in results if result.decision == "EXCEPTION"), results[0])
        selected = " AND ".join(result.license for result in results)
        return _LicenseResult(True, chosen.decision, chosen.tier, selected, chosen.detail)
    if kind == "OR":
        for result in results:
            if result.allowed:
                return result
        priority = {
            "project-deny": 0,
            "deny-strong": 1,
            "deny-weak": 2,
            "unknown": 3,
            "allow": 4,
            "exception": 5,
        }
        return min(results, key=lambda result: priority.get(result.tier, 9))
    return _LicenseResult(False, "UNKNOWN", "unknown", "UNKNOWN")


def _package_license_expression(package: LicensePackage) -> str:
    if not package.licenses:
        return ""
    if len(package.licenses) == 1:
        return package.licenses[0]
    return " OR ".join(f"({token})" for token in package.licenses)


def _license_tree_leaves(node: Any) -> list[str]:
    if isinstance(node, str):
        return [node]
    _kind, children = node
    leaves: list[str] = []
    for child in children:
        leaves.extend(_license_tree_leaves(child))
    return leaves


def _raw_expression_exception(
    raw_expression: str,
    package_id: str,
    config: dict[str, Any],
) -> _LicenseResult | None:
    normalized_raw = _normalize_license_ws(raw_expression)
    for exception in config["license"]["policy"]["exceptions"]:
        if _exception_matches_package(exception["package"].strip(), package_id) and (
            _normalize_license_ws(exception["license"].strip()) == normalized_raw
        ):
            return _LicenseResult(
                True,
                "EXCEPTION",
                "exception",
                raw_expression,
                exception["reason"].strip(),
            )
    return None


def _project_denied_result(
    raw_expression: str,
    tree: Any | None,
    config: dict[str, Any],
) -> _LicenseResult | None:
    project_deny = {item.strip() for item in config["license"]["policy"]["deny"]}
    if _normalize_license_ws(raw_expression) in project_deny:
        return _LicenseResult(False, "DENIED", "project-deny", raw_expression)
    if tree is None:
        return None
    for token in _license_tree_leaves(tree):
        if token in project_deny:
            return _LicenseResult(False, "DENIED", "project-deny", token)
    return None


def evaluate_license_package(
    package: LicensePackage,
    policy: dict[str, frozenset[str]],
    config: dict[str, Any],
) -> LicenseDecision:
    expression = _package_license_expression(package)
    raw = expression or "UNKNOWN"
    tree: Any | None = None
    parse_failed = False
    if expression:
        try:
            tree = _parse_license_expression(expression)
        except _LicenseExpressionError:
            parse_failed = True
    denied = _project_denied_result(raw, tree, config)
    if denied is not None:
        return LicenseDecision(
            package.identity, raw, denied.decision, denied.tier, denied.license, denied.detail
        )
    raw_exception = _raw_expression_exception(raw, package.identity, config)
    if raw_exception is not None:
        return LicenseDecision(
            package.identity,
            raw,
            raw_exception.decision,
            raw_exception.tier,
            raw_exception.license,
            raw_exception.detail,
        )
    if not expression or parse_failed:
        result = _classify_license_leaf("UNKNOWN", package.identity, policy, config)
        return LicenseDecision(
            package.identity, raw, result.decision, result.tier, result.license, result.detail
        )
    result = _evaluate_license_tree(tree, package.identity, policy, config)
    return LicenseDecision(
        package.identity,
        raw,
        result.decision,
        result.tier,
        result.license,
        result.detail,
    )


def _format_license_decision(decision: LicenseDecision) -> str:
    line = (
        f"{decision.decision} {decision.package} {decision.license_expression} tier={decision.tier}"
    )
    if decision.selected_license and decision.selected_license != decision.license_expression:
        line += f" selected={decision.selected_license}"
    if decision.detail:
        line += f" reason={decision.detail}"
    return line


def _print_unsupported_manifests(output_format: str, files: list[str]) -> int:
    if output_format == "json":
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "ok": False,
                    "no_manifest": False,
                    "error": "unsupported dependency manifests",
                    "unsupported_manifests": files,
                    "findings": [],
                },
                sort_keys=True,
            )
        )
    else:
        for name in files:
            print(
                f"unsupported dependency manifest: {name}; "
                "license policy cannot verify this ecosystem yet"
            )
    return 1


def _print_empty_inventory(output_format: str, manifests: list[str]) -> int:
    if output_format == "json":
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "ok": False,
                    "no_manifest": False,
                    "error": "dependency inventory is empty",
                    "inventory_manifests": manifests,
                    "findings": [],
                },
                sort_keys=True,
            )
        )
    else:
        for name in manifests:
            print(
                f"dependency inventory is empty for manifest: {name}; "
                "license policy cannot verify dependencies"
            )
    return 1


def _str_list(value: Any, name: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise DevbaseError(f"{name} must be an array of strings")
    return list(value)


def _required_locks(license_config: dict[str, Any]) -> list[str]:
    if "inventory" not in license_config:
        return []
    inventory = license_config["inventory"]
    if not isinstance(inventory, dict) or set(inventory) != {"required_locks"}:
        raise DevbaseError("[license.inventory] requires only required_locks")
    locks = _str_list(inventory["required_locks"], "license.inventory.required_locks")
    if not locks or len(set(locks)) != len(locks):
        raise DevbaseError("license.inventory.required_locks must be nonempty and unique")
    for lock in locks:
        parts = lock.split("/")
        if (
            parts[-1] not in _LOCK_TYPES.values()
            or any(part.strip() != part or part in ("", ".", "..") for part in parts)
            or not lock.isprintable()
            or any(char in lock for char in "\\:*?[]")
        ):
            raise DevbaseError(f"invalid required_locks path: {lock!r}")
    return locks


def load_project_config(project: Path) -> dict[str, Any]:
    config_path = project / ".devbase" / "config.toml"
    if not config_path.is_file():
        raise DevbaseError(f"config not found: {config_path}")
    try:
        raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise DevbaseError(f"invalid config {config_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise DevbaseError("config root must be a TOML table")
    license_raw = raw.get("license", {})
    if license_raw is None:
        license_raw = {}
    if not isinstance(license_raw, dict):
        raise DevbaseError("[license] must be a TOML table")
    policy_raw = license_raw.get("policy", {})
    if policy_raw is None:
        policy_raw = {}
    if not isinstance(policy_raw, dict):
        raise DevbaseError("[license.policy] must be a TOML table")
    allow = _str_list(policy_raw.get("allow", []), "license.policy.allow")
    deny = _str_list(policy_raw.get("deny", []), "license.policy.deny")
    exceptions_raw = policy_raw.get("exceptions", [])
    if not isinstance(exceptions_raw, list):
        raise DevbaseError("license.policy.exceptions must be an array of tables")
    exceptions: list[dict[str, str]] = []
    for index, raw_exception in enumerate(exceptions_raw):
        where = f"license.policy.exceptions[{index}]"
        if not isinstance(raw_exception, dict):
            raise DevbaseError(f"{where} must be a table")
        exception_entry: dict[str, str] = {}
        for field_name in ("package", "license", "reason"):
            value = raw_exception.get(field_name)
            if not isinstance(value, str):
                raise DevbaseError(f"{where}.{field_name} must be a string")
            exception_entry[field_name] = value
        exceptions.append(exception_entry)
    for name, entries in (("allow", allow), ("deny", deny)):
        for policy_entry in entries:
            if not policy_entry.strip():
                raise DevbaseError(f"license.policy.{name} entries must be non-empty strings")
    if any(policy_entry.strip() == "UNKNOWN" for policy_entry in allow):
        raise DevbaseError("license.policy.allow must not contain the reserved marker UNKNOWN")
    for index, exception in enumerate(exceptions):
        for field_name in ("package", "license", "reason"):
            if not exception[field_name].strip():
                raise DevbaseError(
                    f"license.policy.exceptions[{index}].{field_name} must be a non-empty string"
                )
    return {
        "license": {
            **(
                {"compatibility": license_raw["compatibility"]}
                if "compatibility" in license_raw
                else {}
            ),
            "inventory": {"required_locks": _required_locks(license_raw)},
            "policy": {
                "allow": allow,
                "deny": deny,
                "exceptions": exceptions,
            },
        }
    }


# Compatibility reviews pin inputs, never a successful verdict.
_MIT_BODY = "fe2a9817987f862eaced948f0468c7f51d2fedfc48c5c505b246a49a3870e9a5"
# Complete MPL 2.0 including exhibits, whitespace normalized.
_MPL_TEXT = "a7fae6cb34ec631564f892e475d03e5d8781b78949caf5c54d404d384e30fffe"
_PRIVATE = {
    "MIT",
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "ISC",
    "BlueOak-1.0.0",
    "CC0-1.0",
    "0BSD",
    "MPL-2.0",
    "GPL-3.0-only",
    "LGPL-2.1-only",
    "LGPL-2.1-or-later",
    "LGPL-3.0-or-later",
}


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fingerprint(value: Any) -> str:
    return _digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def _review_bytes(path: Path, limit: int = 16 << 20) -> bytes:
    if (
        path.is_symlink()
        or any(p.is_symlink() for p in path.parents)
        or not path.is_file()
        or path.stat().st_nlink != 1
        or path.stat().st_size > limit
    ):
        raise DevbaseError(f"restore a bounded regular unlinked file: {path.name}")
    return path.read_bytes()


def _file_map(root: Path) -> dict[str, str]:
    if root.is_symlink() or not root.is_dir():
        raise DevbaseError(f"provide a regular directory: {root.name}")
    result = {}
    for folder, dirs, files in root.walk(on_error=_walk_error):
        for name in dirs + files:
            path = folder / name
            if path.is_symlink() or not name.isprintable() or "\\" in name:
                raise DevbaseError(f"unsafe entry in {root.name}")
        for name in files:
            path = folder / name
            if len(result) >= 50000:
                raise DevbaseError(f"too many files in {root.name}")
            result[path.relative_to(root).as_posix()] = _digest(_review_bytes(path))
    return result


def _mit_grant(raw: bytes) -> bool:
    lines = raw.decode().splitlines()
    return (
        len(lines) >= 5
        and lines[0].strip() == "MIT License"
        and not lines[1].strip()
        and re.fullmatch(r"Copyright \(c\) \d{4} \S[^\r\n]*", lines[2]) is not None
        and not lines[3].strip()
        and _digest(" ".join(" ".join(lines[4:]).split()).encode()) == _MIT_BODY
    )


def _mit_project(project: Path) -> str:
    raw = _review_bytes(project / "LICENSE")
    if not _mit_grant(raw):
        raise DevbaseError(
            "review LICENSE: expected the complete supported MIT grant and disclaimer"
        )
    return _digest(raw)


def _declarations(project: Path) -> dict[str, str]:
    result = {}
    for folder, dirs, files in project.walk(on_error=_walk_error):
        dirs[:] = [d for d in dirs if d not in {".git", ".venv", "node_modules"}]
        if folder == project:
            dirs[:] = [d for d in dirs if d != "dist"]
        for name in files:
            path = folder / name
            rel = path.relative_to(project).as_posix()
            if name.upper().startswith(("LICENSE", "COPYING")) and rel != "LICENSE":
                raise DevbaseError(f"review additional first-party terms at {rel}")
            if name not in ("package.json", "Cargo.toml", "pyproject.toml"):
                continue
            raw = _review_bytes(path)
            result[rel] = _digest(raw)
            if name == "package.json":
                tables = [json.loads(raw, object_pairs_hook=_unique_json)]
            else:
                doc = tomllib.loads(raw.decode())
                tables = [
                    doc.get("project", {}),
                    doc.get("package", {}),
                    doc.get("workspace", {}).get("package", {}),
                    doc.get("tool", {}).get("poetry", {}),
                ]
            for table in tables:
                if (
                    not isinstance(table, dict)
                    or table.get("license", "MIT") != "MIT"
                    or "license-file" in table
                    or "licenses" in table
                    or "license" in table.get("dynamic", [])
                ):
                    raise DevbaseError(
                        f"resolve conflicting or ambiguous license declaration: {rel}"
                    )
    return result


def _targets(options: dict) -> list[str]:
    cpu = {"x86_64": "x64", "AMD64": "x64", "aarch64": "arm64"}.get(
        platform.machine(), platform.machine()
    )
    targets = _str_list(options.get("targets", [f"{sys.platform}-{cpu}"]), "targets")
    if (
        not targets
        or len(set(targets)) != len(targets)
        or any(
            not re.fullmatch(r"(linux|darwin|win32|android)-(x64|arm64|arm|ia32)", t)
            for t in targets
        )
    ):
        raise DevbaseError("review targets: expected unique npm os-cpu pairs")
    return sorted(targets)


def _source_grants(project: Path, source: dict) -> None:
    for path in source:
        raw = _review_bytes(project / "src" / path)
        if b"\x00" in raw:
            raise DevbaseError(f"review non-text source: src/{path}")
        for line in raw.splitlines():
            if b"spdx-license-identifier" in line.lower() and not re.fullmatch(
                rb"(?i)[^a-z0-9]*SPDX-License-Identifier\s*:\s*MIT\s*(?:\*/|-->)?\s*", line
            ):
                raise DevbaseError(f"review explicit SPDX terms at src/{path} against root MIT")


def _inputs(project: Path, inventory: dict, options: dict, report: dict) -> dict:
    license_hash = _mit_project(project)
    report.update(project_license="MIT", license_sha256=license_hash)
    snapshot = {
        "mode": "mit-v1",
        "targets": _targets(options),
        "license_sha256": license_hash,
        "declarations": _declarations(project),
        "manifests": {m: _digest(_review_bytes(project / m)) for m in inventory["manifests"]},
        "inventory": _fingerprint(
            [(p.lock, p.identity, p.licenses, p.source, p.file_path) for p in inventory["packages"]]
        ),
    }
    report["snapshot"] = snapshot
    if not (project / "src").is_dir():
        raise DevbaseError(
            "unsupported_rule: no verified source-copy boundary; "
            "review the existing build and release records by owner below"
        )
    source = _file_map(project / "src")
    if not source or "LICENSE" in source:
        raise DevbaseError("provide original nonempty src/ without a second LICENSE")
    assets = sorted(
        path
        for path in source
        if re.search(
            r"\.(?:woff2?|otf|ttf|dll|dylib|so(?:\.\d+)*|wasm|exe|node|a|o|zip|whl|tgz)$",
            path,
            re.I,
        )
    )
    if assets:
        raise DevbaseError(
            "unsupported_rule: review embedded assets separately: " + ", ".join(assets)
        )
    _source_grants(project, source)
    snapshot["source"] = _fingerprint(source)
    return {**source, "LICENSE": license_hash}


def _excluded(entry: dict, targets: list[str]) -> bool:
    def permits(key: str, value: str) -> bool:
        values = _str_list(entry.get(key, []), key)
        supported = (
            {"linux", "darwin", "win32", "android", "freebsd", "openbsd", "sunos", "aix"}
            if key == "os"
            else {"x64", "arm64", "arm", "ia32", "ppc64", "s390x", "riscv64"}
        )
        if any(item.removeprefix("!") not in supported for item in values):
            raise DevbaseError(f"review unsupported npm {key} constraint")
        allowed = {item for item in values if not item.startswith("!")}
        return "!" + value not in values and (not allowed or value in allowed or "any" in allowed)

    return entry.get("optional") is True and not any(
        permits("os", os_name) and permits("cpu", cpu)
        for os_name, cpu in (t.split("-") for t in targets)
    )


def _installed_original(folder: Path, entry: dict, *, excluded: bool = False) -> dict:
    integrity = entry.get("integrity", "")
    digest = base64.b64decode(integrity.removeprefix("sha512-"), validate=True).hex()
    if not integrity.startswith("sha512-") or len(digest) != 128:
        raise DevbaseError("require SHA-512 npm integrity")
    cache = Path(os.environ.get("NPM_CONFIG_CACHE", Path.home() / ".npm"))
    archive = cache / "_cacache/content-v2/sha512" / digest[:2] / digest[2:4] / digest[4:]
    if not archive.is_file():
        raise DevbaseError(f"restore the pinned npm cache archive for {folder.name}")
    raw = _review_bytes(archive, 64 << 20)
    if hashlib.sha512(raw).hexdigest() != digest:
        raise DevbaseError(f"restore npm cache for {folder.name}")
    expected: dict[str, str] = {}
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        _, manifest = _pnpm_manifest(stream, expected)
    if not excluded and _file_map(folder) != expected:
        raise DevbaseError(f"restore unchanged npm files and notices for {folder.name}")
    if not any(
        Path(name).name.lower().startswith(("license", "copying")) and value != _digest(b"")
        for name, value in expected.items()
    ):
        raise DevbaseError(f"review original license notices for {folder.name}")
    return json.loads(manifest, object_pairs_hook=_unique_json)


def _tool_uses(project: Path, packages: list[LicensePackage], snapshot: dict, lock: str) -> dict:
    doc = json.loads(_review_bytes(project / lock), object_pairs_hook=_unique_json)
    project = (project / lock).parent
    root = json.loads(_review_bytes(project / "package.json"), object_pairs_hook=_unique_json)
    entries = doc["packages"]
    if (
        doc.get("lockfileVersion") != 3
        or any(
            data.get(key)
            for data in (root, entries[""])
            for key in ("optionalDependencies", "peerDependencies", "workspaces")
        )
        or root.get("devDependencies") != entries[""].get("devDependencies")
    ):
        raise DevbaseError("review runtime or workspace edges outside the flat private npm check")
    records = {p.name: p for p in packages if p.lock == lock}
    pending = list(root.get("devDependencies", {}))
    required = set(pending)
    if len(records) != sum(p.lock == lock for p in packages):
        raise DevbaseError("review multiple npm variants with the same name")
    commands = set()
    if pending:
        script = root.get("scripts", {}).get("check", "")
        if not script:
            raise DevbaseError(
                "unsupported_rule: trace existing build jobs and published assets; no verified private check"
            )
        log = _review_bytes(project / "compliance/tool.log")
        if not script or f"> {script}" not in log.decode().splitlines():
            raise DevbaseError("capture npm run check in compliance/tool.log")
        snapshot["check"] = _digest(log)
        commands = {part.strip().split()[0] for part in script.split("&&") if part.strip()}
    result: dict = {}
    runtime = root.get("dependencies", {})
    if runtime != entries[""].get("dependencies", {}) or set(runtime).intersection(pending):
        raise DevbaseError("review conflicting npm runtime roles")
    if runtime:
        if lock != "package-lock.json":
            raise DevbaseError(
                "unsupported_rule: review nested runtime components against release files"
            )
        spec = json.loads(
            _review_bytes(project / "compliance/components.json"), object_pairs_hook=_unique_json
        )
        if not isinstance(spec, dict) or set(spec) != set(runtime):
            raise DevbaseError("account for each shipped npm root")
        snapshot["components"] = spec
        if any(kind in ("EXECUTABLE", "GPL_COMBINATION_MIT_ONLY") for kind in spec.values()):
            reviewed = project / "compliance/binaries.json"
            if not reviewed.is_file():
                raise DevbaseError(
                    "obtain independently reviewed source and binary digests in compliance/binaries.json"
                )
            snapshot["binaries"] = json.loads(
                _review_bytes(reviewed), object_pairs_hook=_unique_json
            )
        for name, kind in spec.items():
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name) or kind not in (
                "SOURCE",
                "EXECUTABLE",
                "GPL_COMBINATION_MIT_ONLY",
                "MPL_SOURCE_MIT_ONLY",
            ):
                raise DevbaseError("unsupported_rule: review component and delivery form")
            package = records[name]
            entry = entries["node_modules/" + name]
            original = _installed_original(project / "node_modules" / name, entry)
            if (
                original["name"] != name
                or original["version"] != package.version
                or original["license"] != _package_license_expression(package)
                or any(
                    original.get(k)
                    for k in ("dependencies", "optionalDependencies", "peerDependencies")
                )
            ):
                raise DevbaseError("review shipped component origin and dependencies")
            result[lock, package.identity] = kind
    while pending:
        name = pending.pop()
        if name not in records or not re.fullmatch(_NPM_NAME, name) or name.endswith((".", "/")):
            raise DevbaseError("unresolved tool edge; check the complete npm graph")
        package = records[name]
        key = (lock, package.identity)
        if name in runtime:
            raise DevbaseError(f"review overlapping tool and shipment: {name}")
        if key in result:
            if name in required and result[key] == "NOT_APPLICABLE":
                raise DevbaseError(f"review required edge to excluded package: {name}")
            continue
        path = f"node_modules/{name}"
        entry = entries[path]
        folder = project / path
        if (
            entry.get("dev") is not True
            or entry.get("link")
            or entry.get("peerDependencies")
            or entry.get("version") != package.version
            or entry.get("name", name) != name
        ):
            raise DevbaseError(f"review ambiguous npm tool: {name}")
        excluded = _excluded(entry, snapshot["targets"])
        manifest = _installed_original(folder, entry, excluded=excluded)
        if any(manifest.get(k) != entry.get(k) for k in ("os", "cpu", "version")):
            raise DevbaseError(f"verify target constraints against original npm metadata: {name}")
        if manifest.get("name") != name or manifest.get("license") != _package_license_expression(
            package
        ):
            raise DevbaseError(f"resolve conflicting npm package evidence: {name}")
        if excluded:
            if name in required or folder.exists() or folder.is_symlink():
                raise DevbaseError(f"review unexpected installed excluded variant: {name}")
            result[key] = "NOT_APPLICABLE"
            continue
        if name in root["devDependencies"]:
            bins = manifest.get("bin", {})
            if isinstance(bins, str):
                bins = {name.split("/")[-1]: bins}
            if not commands.intersection(bins):
                raise DevbaseError(f"review unobserved tool root: {name}")
        result[key] = "PRIVATE_CHECK"
        for field in ("dependencies", "optionalDependencies"):
            if manifest.get(field, {}) != entry.get(field, {}):
                raise DevbaseError(f"resolve inconsistent dependency edges: {name}")
            if field == "dependencies":
                required.update(entry.get(field, {}))
            pending.extend(entry.get(field, {}))
    if len(result) != len(entries) - 1:
        raise DevbaseError("review unmatched or nested npm entries")
    snapshot["uses"] = {identity: use for (_, identity), use in result.items()}
    return result


def _component_delivery(
    project: Path, name: str, kind: str, actual: dict, approved: dict | None = None
) -> dict:
    """Compare the exact package source and recipient subtree, including all notices."""
    origin = project / "node_modules" / name
    files = _file_map(origin)
    prefix = f"vendor/{name}/"
    delivered = {
        key.removeprefix(prefix): actual.pop(key) for key in list(actual) if key.startswith(prefix)
    }
    if kind in ("EXECUTABLE", "GPL_COMBINATION_MIT_ONLY"):
        binary = _review_bytes(project / "build" / name)
        record = json.loads(
            _review_bytes(project / "build" / f"{name}.json"), object_pairs_hook=_unique_json
        )
        if (
            not binary
            or approved != {"source_sha256": _fingerprint(files), "binary_sha256": _digest(binary)}
            or record != {"source": files, "binary": _digest(binary)}
            or delivered.pop("binary", None) != _digest(binary)
        ):
            raise DevbaseError(f"verify build provenance and binary for {name}")
    if kind.endswith("_MIT_ONLY"):
        if delivered.pop("TERMS", None) != _digest(
            b"This entire work is licensed solely under MIT.\n"
        ):
            raise DevbaseError("confirm scope and actual exclusive recipient terms")
        if kind == "GPL_COMBINATION_MIT_ONLY":
            if delivered:
                raise DevbaseError("review unexpected combination files")
            return {}
        if not delivered:
            raise DevbaseError("verify the presence of covered MPL files")
    expected = {"source/" + path: digest for path, digest in files.items()}
    if kind == "EXECUTABLE":
        expected["SOURCE"] = _digest(
            b"Corresponding source and terms are in source/ at no additional charge.\n"
        )
    if any(expected.get(path) != digest for path, digest in delivered.items()):
        raise DevbaseError(f"review modified or unexpected {name} files and source correspondence")
    if set(expected) != set(delivered):
        return {
            "status": "ACTION_REQUIRED",
            "reason": f"include original source, instructions and notices for {name}",
        }
    verified = []
    for path in files:
        if not Path(path).name.lower().startswith(("license", "copying")):
            continue
        notice = _review_bytes(origin / path)
        if _mit_grant(notice):
            verified.append("MIT")
        if _digest(_normalize_license_ws(notice.decode()).encode()) == _MPL_TEXT:
            verified.append("MPL-2.0")
    return {
        "verified_terms": verified,
        "status": "SATISFIED" if verified else "REVIEW_REQUIRED",
        "reason": "verified unchanged source and terms in recipient files"
        if verified
        else "missing_evidence: verify original license text",
    }


def _delivery(project: Path, expected: dict, report: dict) -> None:
    actual = _file_map(project / "dist")
    report["delivery_sha256"] = _fingerprint(actual)
    if any(path.startswith("vendor/") for path in expected):
        raise DevbaseError("review third-party content inside src/")
    components = report["snapshot"].get("components", {})
    proofs = {
        name: _component_delivery(
            project, name, kind, actual, report["snapshot"].get("binaries", {}).get(name)
        )
        for name, kind in components.items()
    }
    unexpected = sorted(set(actual) - set(expected))
    changed = sorted(
        name for name in actual.keys() & expected.keys() if actual[name] != expected[name]
    )
    missing = sorted(set(expected) - set(actual))
    if unexpected or changed or any(name != "LICENSE" for name in missing):
        raise DevbaseError(
            f"reconcile dist/ with src/: unexpected={unexpected[:3]}, changed={changed[:3]}, missing={missing[:3]}"
        )
    if missing:
        report["delivery"] = "ACTION_REQUIRED"
        report["gaps"].append("include the original MIT LICENSE in dist/")
    else:
        report["delivery"] = "SATISFIED"
    report["proofs"] = proofs


def _rule(token: str, use: str, known: set[str], evidence: dict) -> dict:
    compatibility, status = "REVIEW_REQUIRED", "REVIEW_REQUIRED"
    reason = "unsupported_rule: review exact terms and use"
    if token not in known:
        status, reason = "UNKNOWN", "obtain recognized original license terms"
    elif use == "NOT_APPLICABLE":
        compatibility, status, reason = use, "SATISFIED", "excluded by locked target constraints"
    elif use in ("NO_CONVEYANCE", "PRIVATE_CHECK") and token in _PRIVATE:
        compatibility = "COMPATIBLE" if use == "NO_CONVEYANCE" else "CONDITIONAL"
        status = "SATISFIED" if use == "NO_CONVEYANCE" else "REVIEW_REQUIRED"
        reason = (
            "original terms retained; no delivery contribution"
            if status == "SATISFIED"
            else "missing_evidence: verify reviewed private scope and exact output"
        )
    elif use == "GPL_COMBINATION_MIT_ONLY" and token == "GPL-3.0-only":
        compatibility = status = "CONFLICT"
        reason = "GPLv3 section 5: resolve exclusive MIT terms on the confirmed covered combination"
    elif use == "MPL_SOURCE_MIT_ONLY" and token == "MPL-2.0":
        compatibility = status = "CONFLICT"
        reason = "MPL 3.1: remove the exclusive MIT restriction on covered files"
    elif (use == "SOURCE" and token in ("MIT", "MPL-2.0")) or (
        use == "EXECUTABLE" and token == "MPL-2.0"
    ):
        compatibility = "COMPATIBLE"
        status = evidence.get("status", "REVIEW_REQUIRED")
        reason = evidence.get(
            "reason", "missing_evidence: check original notices and corresponding source"
        )
        if status == "SATISFIED" and token not in evidence.get("verified_terms", []):
            status = "REVIEW_REQUIRED"
            reason = f"missing_evidence: verify complete original {token} terms"
    elif token.startswith("AGPL-"):
        reason = (
            "unsupported_rule: review modification, remote interaction and network source offer"
        )
    elif token.startswith("LGPL-") and use != "UNRESOLVED":
        reason = "unsupported_rule: review linkage, modification, library source, replacement and relinking"
    elif token in _PRIVATE and use == "UNRESOLVED":
        compatibility = "CONDITIONAL"
        reason = "missing_evidence: establish private use or trace delivery and its obligations"
        if token.startswith("LGPL-"):
            reason += "; check linkage and relinking if shipped"
    return {
        "selected_license": token,
        "compatibility": compatibility,
        "decision": status,
        "reason": reason,
    }


def _obligations(tree: Any, use: str, known: set[str], evidence: dict) -> dict:
    if isinstance(tree, str):
        return _rule(tree, use, known, evidence)
    op, nodes = tree
    children = [_obligations(node, use, known, evidence) for node in nodes]
    if op == "OR":
        selected = next((c for c in children if c["decision"] == "SATISFIED"), None)
        if selected:
            return {**selected, "alternatives": children}
        if all(c["decision"] == "UNKNOWN" for c in children):
            return {**children[0], "alternatives": children, "selected_license": ""}
        return {
            "decision": "REVIEW_REQUIRED",
            "compatibility": "REVIEW_REQUIRED",
            "alternatives": children,
            "reason": "missing_evidence: establish one complete alternative",
            "selected_license": "",
        }
    priority = ("UNKNOWN", "CONFLICT", "ACTION_REQUIRED", "REVIEW_REQUIRED", "SATISFIED")
    failed = min(children, key=lambda child: priority.index(child["decision"]))
    return {
        **failed,
        "required": children,
        "selected_license": " AND ".join(c["selected_license"] for c in children),
    }


def _finding(
    package: LicensePackage,
    config: dict,
    policy: dict,
    use: str,
    reviewed: bool,
    delivery: str,
    evidence: dict | None = None,
) -> dict:
    legacy = evaluate_license_package(package, policy, config)
    expression = _package_license_expression(package) or "UNKNOWN"
    if use == "PRIVATE_CHECK" and reviewed and delivery in ("SATISFIED", "ACTION_REQUIRED"):
        use = "NO_CONVEYANCE"
    if use == "NOT_APPLICABLE" and not reviewed:
        use = "UNRESOLVED"
    known = set().union(*policy.values())
    try:
        tree = _parse_license_expression(expression)
    except _LicenseExpressionError:
        tree = "UNKNOWN"
    denied = {item.strip() for item in config["license"]["policy"]["deny"]}
    if _project_denied_result(expression, tree, config) or any(
        leaf.split(" WITH ")[0] in denied for leaf in _license_tree_leaves(tree)
    ):
        outcome = {
            "decision": "POLICY_BLOCKED",
            "compatibility": "POLICY_BLOCKED",
            "selected_license": "",
            "reason": "respect explicit project deny",
        }
    else:
        outcome = _obligations(tree, use, known, evidence or {})
    if package.file_path and outcome["decision"] == "SATISFIED":
        outcome.update(
            decision="REVIEW_REQUIRED", reason="missing_evidence: trace bundled file independently"
        )
    return {
        "package": package.identity,
        "license": expression,
        "lock": package.lock,
        "path": package.file_path,
        "source": package.source,
        "scope": package.scope,
        "evidence": package.evidence,
        "tier": legacy.tier,
        "legacy": legacy.decision,
        "legacy_reason": legacy.detail,
        "use": use,
        **outcome,
    }


def _owner_action(row: dict) -> str:
    """Suggest evidence sources without turning ecosystem hints into a verdict."""
    owner = row["lock"] or "."
    if row["decision"] in {"UNKNOWN", "POLICY_BLOCKED"}:
        return f"{owner}: {row['reason']}"
    action = {
        "Cargo.lock": "compare build and runtime edges per target with link records and shipped binaries",
        "uv.lock": "compare locked versions with deployed wheels, installed files and bundled native libraries",
        "package-lock.json": "compare build jobs and bundle inputs with published files, fonts and native assets",
        "pnpm-lock.yaml": "compare workspace build jobs and bundle inputs with published files and assets",
    }.get(Path(owner).name, "trace each dependency from its owner to the release or private job")
    terms = row["license"]
    if " OR " in terms or " AND " in terms:
        duty = "document a complete OR choice and retain all required AND terms"
    elif terms == "MPL-2.0":
        duty = "identify covered files, modifications, notices and source access if shipped"
    elif terms in {"MIT", "BSD-2-Clause", "BSD-3-Clause", "ISC"}:
        duty = "locate original copyright and permission notices for copies"
    else:
        duty = f"{terms}: {row['reason'].removeprefix('unsupported_rule: ')}"
    return f"{owner}: {action}; {duty}"


def _assess(project: Path, config: dict, policy: dict, output: str, prepare: bool) -> int:
    report: dict[str, Any] = {
        "schema_version": 2,
        "mode": "mit-v1",
        "preview": prepare,
        "ok": False,
        "project_license": "UNKNOWN",
        "delivery": "REVIEW_REQUIRED",
        "gaps": [],
        "findings": [],
    }
    inventory: dict[str, Any] = {}
    reviewed = False
    uses: dict = {}
    errors = (
        DevbaseError,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        RecursionError,
        EOFError,
        tarfile.TarError,
        zlib.error,
    )
    try:
        _check_inventory(project, config, policy, "text", inventory)
    except errors as exc:
        report["gaps"].append(f"restore complete offline inventory: {exc}")
    options = config["license"].get("compatibility", {})
    try:
        manifest = project / ".devbase/manifest.json"
        if manifest.is_file():
            report["base_revision"] = json.loads(_review_bytes(manifest))["base_source"]["commit"]
        if not isinstance(options, dict):
            raise DevbaseError("license.compatibility must be a table")
        if "packages" not in inventory:
            report.update(license_sha256=_mit_project(project), project_license="MIT")
            raise DevbaseError("cannot bind incomplete inventory")
        expected = _inputs(project, inventory, options, report)
        snapshot = report["snapshot"]
        for lock in inventory["manifests"]:
            if Path(lock).name != "package-lock.json":
                continue
            owner = snapshot if lock == "package-lock.json" else {"targets": snapshot["targets"]}
            try:
                uses.update(_tool_uses(project, inventory["packages"], owner, lock))
            except errors as exc:
                raise DevbaseError(f"{lock}: {exc}") from exc
            if owner is not snapshot:
                snapshot.setdefault("nested", {})[lock] = owner
        pins = {
            "mode": "mit-v1",
            "project_license": "MIT",
            "license_sha256": report["license_sha256"],
            "targets": snapshot["targets"],
            "review_sha256": _fingerprint(snapshot),
        }
        report["candidate"] = pins
        if options != pins:
            report["gaps"].append(
                "review the single private check and source-copy boundary; pin exact [license.compatibility] inputs"
            )
        else:
            reviewed = True
        if prepare:
            report["gaps"].append(
                "preview only: build dist/ once and run the gate against that delivery"
            )
        elif reviewed:
            _delivery(project, expected, report)
    except errors as exc:
        report["gaps"].append(
            str(exc) if "unsupported_rule:" in str(exc) else f"missing_evidence: {exc}"
        )
    report["bundled_fixtures"] = inventory.get("bundled_fixtures", [])
    owners: dict[str, dict] = {}
    for package in inventory.get("packages", []):
        use = uses.get((package.lock, package.identity), "UNRESOLVED")
        proof = (
            report.get("proofs", {}).get(package.name)
            if package.lock == "package-lock.json"
            else None
        )
        if use.endswith("_MIT_ONLY") and proof is None:
            use = "UNRESOLVED"
        finding = _finding(package, config, policy, use, reviewed, report["delivery"], proof)
        owner = owners.setdefault(package.lock or ".", {"count": 0, "sources": [], "uses": []})
        owner["count"] += 1
        if package.source not in owner["sources"]:
            owner["sources"].append(package.source)
        if finding["use"] not in owner["uses"]:
            owner["uses"].append(finding["use"])
        if use == "UNRESOLVED" and finding["decision"] == "REVIEW_REQUIRED":
            finding["reason"] = "unsupported_rule: " + _owner_action(finding)
        report["findings"].append(finding)
    report["owners"] = owners
    groups: dict[str, int] = {}
    for row in report["findings"]:
        if row["decision"] != "SATISFIED":
            key = f"{row['decision']} {row['reason']}"
            groups[key] = groups.get(key, 0) + 1
            if row["use"] == "UNRESOLVED" and row["reason"] not in report["gaps"]:
                report["gaps"].append(row["reason"])
    report["groups"] = groups
    if groups and report["delivery"] == "SATISFIED":
        report["delivery"] = next(
            (
                state
                for state in (
                    "CONFLICT",
                    "ACTION_REQUIRED",
                    "REVIEW_REQUIRED",
                    "UNKNOWN",
                    "POLICY_BLOCKED",
                )
                if any(row["decision"] == state for row in report["findings"])
            ),
            "REVIEW_REQUIRED",
        )
    report["ok"] = not (prepare or report["gaps"] or groups) and report["delivery"] == "SATISFIED"
    if output == "json":
        print(json.dumps(report, sort_keys=True))
    else:
        print(
            f"Project: {report['project_license']} | delivery: {report['delivery']} | dependencies: {len(report['findings'])}"
        )
        if "candidate" in report and prepare:
            print("[license.compatibility]")
            for key, value in report["candidate"].items():
                print(f"{key} = {json.dumps(value)}")
        for lock, facts in owners.items():
            print(
                f"{lock}: {facts['count']} inventoried via {', '.join(facts['sources'])}; use: {', '.join(facts['uses'])}"
            )
        for gap in report["gaps"]:
            if not any(key.endswith(" " + gap) for key in groups):
                print(gap)
        for gap, count in groups.items():
            print(f"{count} x {gap}")
        for row in report["findings"]:
            print(
                f"{row['lock']} {row['package']} {row['license']} use={row['use']} compatibility={row['compatibility']} obligations={row['decision']} selected={row['selected_license']} legacy={row['legacy']}"
            )
    return int(not report["ok"])


def cmd_licenses(
    project: Path, policy_path: Path, output_format: str, prepare: bool = False
) -> int:
    config = load_project_config(project)
    policy = load_license_policy(policy_path)
    if prepare or "compatibility" in config["license"]:
        return _assess(project, config, policy, output_format, prepare)
    return _check_inventory(project, config, policy, output_format)


def _check_inventory(
    project: Path, config: dict, policy: dict, output_format: str, assessment: dict | None = None
) -> int:
    unsupported = _unsupported_manifests(project)
    if unsupported:
        if assessment is not None:
            raise DevbaseError("unsupported dependency manifests: " + ", ".join(unsupported))
        return _print_unsupported_manifests(output_format, unsupported)
    required = config["license"]["inventory"]["required_locks"]
    manifests = _recognized_manifests(project)
    missing = sorted(set(required).difference(manifests))
    if missing:
        if output_format == "json":
            print(
                json.dumps(
                    {
                        "schema_version": 1,
                        "ok": False,
                        "no_manifest": False,
                        "error": "missing required locks: " + ", ".join(missing),
                        "inventory_manifests": missing,
                        "findings": [],
                    },
                    sort_keys=True,
                )
            )
            return 1
        raise DevbaseError(f"missing required locks: {', '.join(missing)}")
    if not manifests and assessment is None:
        if output_format == "json":
            print(
                json.dumps(
                    {
                        "schema_version": 1,
                        "ok": True,
                        "no_manifest": True,
                        "findings": [],
                    },
                    sort_keys=True,
                )
            )
        else:
            print("OK no dependency manifests found")
        return 0
    fixtures: list[dict[str, str]] = []
    packages = _build_license_inventory(project, manifests, fixtures) if manifests else []
    if required:
        covered = {p.lock for p in packages}
        for lock in required:
            owner = (project / lock).parent
            # Installed tools can produce rows even for a lock containing only local projects.
            if Path(lock).name == "uv.lock" and not _uv_packages(owner)[1]:
                covered.discard(lock)
            if Path(lock).name == "Cargo.lock" and not _cargo_lock_external_packages(owner):
                covered.discard(lock)
        empty = sorted(set(required) - covered)
        if empty:
            if assessment is not None:
                raise DevbaseError("empty required inventory: " + ", ".join(empty))
            return _print_empty_inventory(output_format, empty)
    if assessment is not None:
        if not packages and (declaring := _declaring_manifests(project, manifests)):
            raise DevbaseError("empty dependency inventory: " + ", ".join(declaring))
        assessment.update(packages=packages, manifests=manifests, bundled_fixtures=fixtures)
        return 0
    if not packages:
        declaring = _declaring_manifests(project, manifests)
        if declaring:
            return _print_empty_inventory(output_format, declaring)
        if output_format == "json":
            print(
                json.dumps(
                    {
                        "schema_version": 1,
                        "ok": True,
                        "no_manifest": False,
                        "findings": [],
                    },
                    sort_keys=True,
                )
            )
        else:
            print("OK no dependency packages found")
        return 0
    decisions = [evaluate_license_package(package, policy, config) for package in packages]
    failed = any(decision.failed for decision in decisions)
    if output_format == "json":
        print(
            json.dumps(
                {
                    "schema_version": 1,
                    "ok": not failed,
                    "no_manifest": False,
                    **({"bundled_fixtures": fixtures} if fixtures else {}),
                    "findings": [
                        {
                            "package": decision.package,
                            "license": decision.license_expression,
                            "decision": decision.decision,
                            "tier": decision.tier,
                            "selected_license": decision.selected_license,
                            "reason": decision.detail,
                            **({"lock": package.lock} if package.lock else {}),
                            **(
                                {"scope": package.scope, "source": package.source}
                                if package.scope
                                else {}
                            ),
                            **({"evidence": package.evidence} if package.evidence else {}),
                            **({"path": package.file_path} if package.file_path else {}),
                        }
                        for decision, package in zip(decisions, packages, strict=True)
                    ],
                },
                sort_keys=True,
            )
        )
    else:
        for fixture in fixtures:
            print("BUNDLED_FIXTURE " + " ".join(f"{key}={value}" for key, value in fixture.items()))
        for decision, package in zip(decisions, packages, strict=True):
            suffix = f" lock={package.lock}" if package.lock else ""
            if package.file_path:
                suffix += f" path={package.file_path}"
            if package.scope:
                suffix += f" scope={package.scope} source={package.source}"
            if package.evidence:
                suffix += " evidence=" + "; ".join(package.evidence)
            print(_format_license_decision(decision) + suffix)
        if not decisions:
            print("OK no dependency packages found")
        elif not failed:
            print(f"OK {len(decisions)} packages checked")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="license_policy.py",
        description="Check dependency licenses offline against the DevBase license policy",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    licenses_parser = subparsers.add_parser(
        "licenses", help="Evaluate project dependency licenses against the policy"
    )
    licenses_parser.add_argument(
        "--project", metavar="DIR", default=None, help="Project directory (default: cwd)"
    )
    licenses_parser.add_argument(
        "--policy",
        metavar="PATH",
        default=None,
        help="Policy table path (default: license-policy.toml beside this script)",
    )
    licenses_parser.add_argument(
        "--format", choices=["text", "json"], default="text", help="Output format"
    )
    licenses_parser.add_argument(
        "--prepare",
        action="store_true",
        help="Preview MIT evidence and review pins before building (always nonzero)",
    )
    args = parser.parse_args(argv)
    if args.command != "licenses":
        return 2
    project = Path(args.project if args.project is not None else os.getcwd()).expanduser().resolve()
    default_policy = Path(__file__).resolve().with_name("license-policy.toml")
    policy_path = (
        Path(args.policy).expanduser().resolve() if args.policy is not None else default_policy
    )
    try:
        return cmd_licenses(project, policy_path, args.format, args.prepare)
    except DevbaseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
