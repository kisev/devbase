#!/usr/bin/env python3
"""Standalone offline license policy pack CLI for DevBase projects.

Python 3.12+ standard-library only. This module intentionally has no imports
from the DevBase core engine; it is materialized next to its policy table under
.devbase/packs/licenses/ and invoked directly by the generated license check.
"""

from __future__ import annotations

import argparse
import email.parser
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import dataclass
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
    "License :: OSI Approved :: BSD License": "BSD-3-Clause",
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
    "bsd license": "BSD-3-Clause",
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
    lowered = text.lower()
    if "gnu affero general public license" in lowered:
        if "version 3" in lowered:
            return "AGPL-3.0-only"
        return ""
    if "gnu lesser general public license" in lowered:
        if "version 3" in lowered:
            return "LGPL-3.0-only"
        if "version 2.1" in lowered:
            return "LGPL-2.1-only"
        return ""
    if "gnu general public license" in lowered:
        if "version 3" in lowered:
            return "GPL-3.0-only"
        if "version 2" in lowered:
            return "GPL-2.0-only"
        return ""
    if "mozilla public license" in lowered and "2.0" in lowered:
        return "MPL-2.0"
    if "apache license" in lowered and "version 2.0" in lowered:
        return "Apache-2.0"
    if "permission is hereby granted, free of charge" in lowered:
        return "MIT"
    if "permission to use, copy, modify, and/or distribute this software" in lowered:
        return "ISC"
    if "redistribution and use in source and binary forms" in lowered:
        if "neither the name" in lowered:
            return "BSD-3-Clause"
        return "BSD-2-Clause"
    if "this is free and unencumbered software released into the public domain" in lowered:
        return "Unlicense"
    if "zlib license" in lowered or "altered source versions must be plainly marked" in lowered:
        return "Zlib"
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
    mapped_ids: list[str] = []
    for classifier in classifiers:
        mapped = _PYTHON_CLASSIFIER_MAP.get(str(classifier).strip())
        if mapped and mapped not in mapped_ids:
            mapped_ids.append(mapped)
    if not mapped_ids:
        return ""
    if len(mapped_ids) == 1:
        return mapped_ids[0]
    return " OR ".join(mapped_ids)


def _python_site_packages(project: Path) -> list[Path]:
    venv = project / ".venv"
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


def _read_python_environment_packages(
    project: Path,
) -> dict[tuple[str, str], LicensePackage]:
    packages: dict[tuple[str, str], LicensePackage] = {}
    for site_packages in _python_site_packages(project):
        for dist_info in sorted(site_packages.glob("*.dist-info")):
            metadata_path = dist_info / "METADATA"
            if not metadata_path.is_file():
                continue
            try:
                text = metadata_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            message = email.parser.Parser().parsestr(text)
            raw_name = message.get("Name")
            raw_version = message.get("Version")
            if not isinstance(raw_name, str) or not raw_name.strip():
                continue
            name = _normalize_pypi_name(raw_name.strip())
            version = raw_version.strip() if isinstance(raw_version, str) else ""
            expression = _license_from_python_metadata(message)
            tokens = (expression,) if expression else ()
            packages[(name, version)] = LicensePackage(
                "pypi", name, version, tokens, source="python-env"
            )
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


def _recognized_manifests(project: Path) -> list[str]:
    recognized: list[str] = []
    for name in _root_file_names(project):
        if name in _RECOGNIZED_MANIFEST_FILES or (
            name.startswith("requirements") and name.endswith(".txt")
        ):
            recognized.append(name)
    return recognized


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
    if name in ("package-lock.json", "npm-shrinkwrap.json"):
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
    if name in ("pnpm-lock.yaml", "yarn.lock"):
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
    return [name for name in manifests if _manifest_declares_dependencies(project, name)]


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


def _trivy_inventory(project: Path) -> list[LicensePackage]:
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
    packages: list[LicensePackage] = []
    results = report.get("Results") if isinstance(report, dict) else None
    if not isinstance(results, list):
        return packages
    for result in results:
        if not isinstance(result, dict) or result.get("Class") != "lang-pkgs":
            continue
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
            packages.append(LicensePackage(ecosystem, name, version, tokens, source="trivy"))
    return packages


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
    uv_lock = project / "uv.lock"
    if uv_lock.is_file():
        try:
            data = tomllib.loads(uv_lock.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
            data = {}
        for entry in data.get("package", []) if isinstance(data, dict) else []:
            if not isinstance(entry, dict):
                continue
            source = entry.get("source")
            local_source = isinstance(source, dict) and any(
                key in source for key in ("virtual", "editable", "directory")
            )
            name = entry.get("name")
            version = entry.get("version")
            if local_source and isinstance(name, str) and name.strip():
                identities.add(
                    f"pypi:{_normalize_pypi_name(name.strip())}@"
                    f"{str(version).strip() if version is not None else ''}"
                )
    return identities


def _supplement_python(project: Path, inventory: list[LicensePackage]) -> list[LicensePackage]:
    if not _python_manifests(project):
        return inventory
    environment = _read_python_environment_packages(project)
    python_packages = [package for package in inventory if package.ecosystem == "pypi"]
    other_packages = [package for package in inventory if package.ecosystem != "pypi"]
    if python_packages:
        missing: list[str] = []
        for package in python_packages:
            if (package.name, package.version) not in environment:
                missing.append(package.identity)
        if missing:
            names = ", ".join(sorted(missing))
            raise DevbaseError(
                f"Python dependency metadata missing in project .venv for {names}; "
                "run `uv sync` to install Python dependencies before the license check"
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
        return (license_value.strip(),)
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
        packages[(normalized_name, version_text)] = LicensePackage(
            "cargo", normalized_name, version_text, tokens, source="cargo-metadata"
        )
    return packages


def _cargo_lock_external_packages(project: Path) -> list[tuple[str, str]]:
    lock_path = project / "Cargo.lock"
    if not lock_path.is_file():
        return []
    try:
        data = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise DevbaseError(f"invalid Cargo.lock: {exc}") from exc
    external: list[tuple[str, str]] = []
    for entry in data.get("package", []):
        if not isinstance(entry, dict):
            continue
        if not entry.get("source"):
            continue
        name = entry.get("name")
        version = entry.get("version")
        if isinstance(name, str) and name.strip():
            external.append((name.strip(), str(version).strip() if version is not None else ""))
    return external


def _cargo_registry_cache_packages(
    external: list[tuple[str, str]],
) -> tuple[dict[tuple[str, str], LicensePackage], list[tuple[str, str]]]:
    cargo_home_env = os.environ.get("CARGO_HOME")
    cargo_home = Path(cargo_home_env).expanduser() if cargo_home_env else Path.home() / ".cargo"
    registry_src = cargo_home / "registry" / "src"
    packages: dict[tuple[str, str], LicensePackage] = {}
    missing: list[tuple[str, str]] = []
    for name, version in external:
        candidates: list[Path] = []
        if registry_src.is_dir():
            candidates = sorted(registry_src.glob(f"*/{name}-{version}/Cargo.toml"))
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
            packages[(name, version)] = LicensePackage(
                "cargo", name, version, tokens, source="cargo-cache"
            )
            matched = True
            break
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
            cache_packages, cache_missing = _cargo_registry_cache_packages(missing_metadata)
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


def _build_license_inventory(project: Path) -> list[LicensePackage]:
    trivy_packages = _trivy_inventory(project)
    local_identities = _local_project_identities(project)
    filtered = [package for package in trivy_packages if package.identity not in local_identities]
    supplemented = _supplement_python(project, filtered)
    supplemented = _supplement_rust(project, supplemented)
    deduplicated: dict[str, LicensePackage] = {}
    for package in supplemented:
        existing = deduplicated.get(package.identity)
        if existing is None:
            deduplicated[package.identity] = package
            continue
        if (package.source != "trivy" and existing.source == "trivy") or (
            not existing.licenses and package.licenses
        ):
            deduplicated[package.identity] = package
    return [deduplicated[identity] for identity in sorted(deduplicated)]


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
    for index, exception in enumerate(exceptions):
        for field_name in ("package", "license", "reason"):
            if not exception[field_name].strip():
                raise DevbaseError(
                    f"license.policy.exceptions[{index}].{field_name} must be a non-empty string"
                )
    return {
        "license": {
            "policy": {
                "allow": allow,
                "deny": deny,
                "exceptions": exceptions,
            }
        }
    }


def cmd_licenses(project: Path, policy_path: Path, output_format: str) -> int:
    config = load_project_config(project)
    policy = load_license_policy(policy_path)
    unsupported = _unsupported_manifests(project)
    if unsupported:
        return _print_unsupported_manifests(output_format, unsupported)
    manifests = _recognized_manifests(project)
    if not manifests:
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
    packages = _build_license_inventory(project)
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
                    "findings": [
                        {
                            "package": decision.package,
                            "license": decision.license_expression,
                            "decision": decision.decision,
                            "tier": decision.tier,
                            "selected_license": decision.selected_license,
                            "reason": decision.detail,
                        }
                        for decision in decisions
                    ],
                },
                sort_keys=True,
            )
        )
    else:
        for decision in decisions:
            print(_format_license_decision(decision))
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
    args = parser.parse_args(argv)
    if args.command != "licenses":
        return 2
    project = Path(args.project if args.project is not None else os.getcwd()).expanduser().resolve()
    default_policy = Path(__file__).resolve().with_name("license-policy.toml")
    policy_path = (
        Path(args.policy).expanduser().resolve() if args.policy is not None else default_policy
    )
    try:
        return cmd_licenses(project, policy_path, args.format)
    except DevbaseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
