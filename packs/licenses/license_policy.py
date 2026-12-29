"""Offline advisory report. Trivy discovers terms, jq reads exact OSADL pairs."""

import argparse
import gzip
import hashlib
import json
import os
import re
import selectors
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import zlib
from collections import Counter, defaultdict
from pathlib import Path

LOCKS = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "uv.lock",
    "Cargo.lock",
    "go.mod",
    "go.sum",
    "bun.lock",
    "bun.lockb",
    "poetry.lock",
    "Pipfile.lock",
    "requirements.txt",
}
IGNORED = {".git", ".venv", "node_modules", "target", "__pycache__", ".cache"}
MAX_JSON = 32 * 1024 * 1024
TIMEOUT = 90
MATRIX = Path(__file__).with_name("matrixseqexpl.json.gz")
MATRIX_SHA256 = "db82f8ce4e62e20c5872d8be152f011d5dc7c5063a13aa81a8c1a82d24f20019"
# Do not interpret OR, AND or WITH, even for an expression present in the matrix.
SINGLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+-]{0,127}")
ROW = """
.timestamp as $date | .licenses[] | select(.name == $project)
| {date: $date, pairs: (.compatibilities | INDEX(.name))}
"""


def label(value):
    """Keep control characters, URLs and arbitrary diagnostic text out of CI logs."""
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[\w@./:+ ()\[\]#-]{1,240}", value)
        or "://" in value
    ):
        return "<unavailable>"
    return value


def read_local(path, load, problems):
    if not path.exists():
        return {}
    try:
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= 2**20:
            data = load(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except (OSError, ValueError, RecursionError):
        pass
    problems.add(f"unreadable metadata: {path.name}")
    return {}


def run_tool(command, tmp, *, stdin=subprocess.DEVNULL, limit=MAX_JSON):
    """Bound each external process and keep its environment separate from the project."""
    with selectors.DefaultSelector() as selector:
        with subprocess.Popen(
            command,
            stdin=stdin,
            cwd=tmp,
            env={"PATH": os.environ.get("PATH", os.defpath), "HOME": tmp},
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as result:
            assert result.stdout is not None
            selector.register(result.stdout, selectors.EVENT_READ)
            deadline = time.monotonic() + TIMEOUT
            output = bytearray()
            try:
                while (remaining := deadline - time.monotonic()) > 0 and selector.select(remaining):
                    chunk = os.read(result.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    output.extend(chunk)
                    if len(output) > limit:
                        raise ValueError("report too large")
                else:
                    raise subprocess.TimeoutExpired(command, TIMEOUT)
                result.wait(timeout=max(0, deadline - time.monotonic()))
            finally:
                if result.poll() is None:
                    result.kill()
        if result.returncode in {-signal.SIGINT, -signal.SIGTERM, 130, 143}:
            raise SystemExit(
                128 + abs(result.returncode) if result.returncode < 0 else result.returncode
            )
        if result.returncode:
            raise subprocess.CalledProcessError(result.returncode, command)
        return bytes(output)


def scan(root):
    with tempfile.TemporaryDirectory(prefix="devbase-trivy-") as tmp:
        command = [
            "trivy",
            "fs",
            "--scanners",
            "license",
            "--license-full",
            "--include-dev-deps",
            "--offline-scan",
            "--disable-telemetry",
            "--config=",
            "--skip-db-update",
            "--skip-check-update",
            "--skip-version-check",
            "--format",
            "json",
            "--cache-dir",
            tmp,
            str(root),
        ]
        return json.loads(run_tool(command, tmp))


def matrix_row(project, problems):
    """Read one outbound row once. The database supplies all decisions and their reasons."""
    if not SINGLE.fullmatch(project):
        if project:
            problems.add("unsupported project expression: need a single license identifier")
        return {}
    try:
        with gzip.open(MATRIX, "rb") as file:
            data = file.read(4 * 1024 * 1024 + 1)
        if hashlib.sha256(data).hexdigest() != MATRIX_SHA256:
            raise ValueError
    except (OSError, EOFError, ValueError, zlib.error):
        problems.add("OSADL snapshot missing or invalid: restore the reviewed pack")
        return {}

    try:
        with (
            tempfile.TemporaryDirectory(prefix="devbase-jq-") as tmp,
            tempfile.TemporaryFile() as stream,
        ):
            stream.write(data)
            stream.seek(0)
            jq_version = run_tool(["jq", "--version"], tmp, limit=128).decode().strip()
            row = json.loads(
                run_tool(
                    ["jq", "-c", "--arg", "project", project, ROW],
                    tmp,
                    stdin=stream,
                    limit=1024 * 1024,
                )
                or b"{}"
            )
        if not isinstance(row, dict) or not isinstance(row.get("pairs"), dict):
            problems.add(
                "no OSADL row for this project: check the project identifier and jq output"
            )
            return {}
        print(f"Compatibility: OSADL {label(row.get('date'))} via {label(jq_version)} (CC BY 4.0)")
        return row["pairs"]
    except (OSError, subprocess.SubprocessError, ValueError, RecursionError):
        problems.add("jq unavailable or failed: check local jq and the OSADL snapshot")
        return {}


def expectations(root, problems):
    try:
        license_cfg = json.loads(os.environ.get("DEVBASE_LICENSE_JSON", "{}"))
    except ValueError:
        license_cfg = None
    if not isinstance(license_cfg, dict):
        problems.add("invalid license configuration")
        license_cfg = {}
    for key in ("policy", "compatibility", "exceptions"):
        if key in license_cfg:
            print(f"Retired setting ignored: license.{key}")
            if key == "policy" and isinstance(license_cfg[key], dict):
                for setting in ("allow", "deny", "exceptions"):
                    if setting in license_cfg[key]:
                        print(f"Retired setting ignored: license.policy.{setting}")
    inventory = license_cfg.get("inventory", {})
    required = inventory.get("required_locks", []) if isinstance(inventory, dict) else None
    if not isinstance(required, list) or not all(isinstance(p, str) for p in required):
        problems.add("invalid license.inventory.required_locks")
        required = []
    expected = set(required)
    for folder, dirs, files in os.walk(
        root, onerror=lambda _: problems.add("directory scan incomplete")
    ):
        dirs[:] = [d for d in dirs if d not in IGNORED]
        parent = Path(folder).relative_to(root)
        expected.update((parent / f).as_posix() for f in LOCKS.intersection(files))
        for name in {"bun.lock", "bun.lockb"}.intersection(files):
            problems.add(f"unsupported Bun input: {label(str(parent / name))}")
        if "package.json" in files and not {
            "package-lock.json",
            "pnpm-lock.yaml",
            "yarn.lock",
        }.intersection(files):
            problems.add(f"unverified npm inventory: {label(str(parent / 'package.json'))}")
    for path in ("mise.toml", ".mise.toml"):
        tools = read_local(root / path, tomllib.loads, problems).get("tools", {})
        if not isinstance(tools, dict):
            problems.add(f"invalid tool list in {path}")
            continue
        for tool, pin in tools.items():
            problems.add(
                f"development tool {label(tool)} {label(pin)} ({path}): grant and delivery unverified"
            )
    return expected


def package_key(package):
    key = package["name"], package["versionInfo"], package["licenseConcluded"]
    if not all(isinstance(value, str) and value.strip() for value in key):
        raise ValueError
    return key


def release_roles(root, project, problems):
    """Accept only explicit direct relationships in an optional release SPDX document."""
    path = root / "release.spdx.json"
    roles = defaultdict(set)
    if not path.exists():
        return roles
    doc = read_local(path, json.loads, problems)
    try:
        if doc["spdxVersion"] != "SPDX-2.3":
            raise ValueError
        packages = {p["SPDXID"]: p for p in doc["packages"]}
        [app] = doc["documentDescribes"]
        if app not in packages or len(packages) != len(doc["packages"]):
            raise ValueError
        release = package_key(packages[app])
        print("Release:", *map(label, release))
        if not project or release[2] != project:
            problems.add("release.spdx.json project grant mismatch: verify the artifact")
            return roles
        for link in doc["relationships"]:
            left, right, role = (
                link["spdxElementId"],
                link["relatedSpdxElement"],
                link["relationshipType"],
            )
            if left == app and role == "STATIC_LINK":
                package = packages[right]
            elif right == app and role in {"BUILD_TOOL_OF", "DEV_TOOL_OF", "TEST_TOOL_OF"}:
                package = packages[left]
            elif app in (left, right) and role != "DESCRIBES":
                problems.add(f"unsupported release relationship: {label(role)}")
                continue
            else:
                continue
            roles[package_key(package)].add(role)
    except (KeyError, TypeError, ValueError):
        problems.add("invalid release.spdx.json: verify release relationships")
        roles.clear()
    return roles


def inventory(data, problems):
    terms, covered = set(), set()
    groups = defaultdict(set)
    if not isinstance(data, dict) or not isinstance(data.get("Results"), list):
        raise ValueError
    scanner = data.get("Trivy", {})
    print("Inventory: Trivy", label(scanner.get("Version") if isinstance(scanner, dict) else None))
    for result in data["Results"]:
        if not isinstance(result, dict):
            problems.add("invalid Trivy result")
            continue
        files = result.get("Licenses", [])
        if isinstance(files, list):
            for item in files:
                if (
                    isinstance(item, dict)
                    and item.get("FilePath")
                    in (
                        "LICENSE",
                        "LICENSE.md",
                        "LICENSE.txt",
                        "COPYING",
                    )
                    and not item.get("PkgName")
                    and isinstance(item.get("Name"), str)
                ):
                    terms.add((item["FilePath"], item["Name"]))
        target = result.get("Target")
        packages = result.get("Packages", [])
        if not isinstance(packages, list) or not isinstance(target, str):
            problems.add("invalid package inventory")
            continue
        for package in packages:
            if not isinstance(package, dict) or not isinstance(package.get("Name"), str):
                problems.add(f"invalid package record: {label(target)}")
                continue
            covered.add(target)
            licenses = package.get("Licenses")
            grant = (
                licenses[0]
                if isinstance(licenses, list)
                and len(licenses) == 1
                and isinstance(licenses[0], str)
                else ""
            )
            ver = package.get("Version")
            if not isinstance(ver, str) or not ver:
                ver = ""
                problems.add(f"missing version: {label(package['Name'])}")
            use = "development" if package.get("Dev") else "dependency"
            platform = package.get("Platform")
            if isinstance(platform, dict):
                platform = "/".join(label(platform.get(field)) for field in ("os", "architecture"))
            occurrence = label(target)
            if platform:
                occurrence += f" ({label(platform)})"
            groups[package["Name"], ver, grant, use, label(result.get("Type"))].add(occurrence)
    return terms, covered, groups


def audit(root, problems):
    expected = expectations(root, problems)
    terms, covered, groups = set(), set(), {}
    try:
        terms, covered, groups = inventory(scan(root), problems)
    except subprocess.TimeoutExpired:
        problems.add("Trivy timeout")
    except subprocess.CalledProcessError as e:
        problems.add(f"Trivy exited {e.returncode}")
    except OSError:
        problems.add("Trivy unavailable: check local installation and permissions")
    except (ValueError, TypeError, RecursionError):
        problems.add("invalid or oversized Trivy output")
    for target in expected - covered:
        problems.add(f"missing inventory: {label(target)}")
    if not groups:
        problems.add("no package evidence")
    project_terms = {grant for _, grant in terms}
    project = next(iter(project_terms)) if len(project_terms) == 1 else ""
    if not project:
        problems.add("missing or ambiguous project grant: verify root LICENSE")
    print(
        "Project:",
        label(project),
        "source:",
        ", ".join(sorted(path for path, _ in terms)) or "unknown",
    )
    print("Scope: OSADL combined work only. Verify distribution, notices and source obligations.")
    pairs = matrix_row(project, problems)
    roles = release_roles(root, project, problems)
    matched = set()

    multiplicity = Counter(k[:3] for k in groups)
    for (name, ver, grant, use, ecosystem), paths in sorted(groups.items()):
        key = (name, ver, grant)
        evidence = roles.get(key, set())
        if evidence and (len(paths) > 1 or multiplicity[key] > 1):
            problems.add(f"ambiguous release mapping: {label(name)}@{label(ver)}")
            evidence = set()
        if evidence:
            matched.add(key)
        link = "STATIC_LINK" in evidence
        scope = (
            "release.spdx.json " + ",".join(sorted(evidence))
            if evidence
            else "distribution unknown"
        )
        if not evidence:
            problems.add(
                "missing release evidence: confirm actual uses before relying on pair results"
            )
        result = "unknown"
        single = SINGLE.fullmatch(grant)
        if single and evidence and not link:
            result = "tool use documented; distribution unverified"
        elif single:
            pair = pairs.get(grant)
            status = pair.get("compatibility") if isinstance(pair, dict) else None
            if status in ("Same", "Yes", "No"):
                result = (
                    "compatible" if status != "No" else "conflict: review terms before distribution"
                )
                if not link:
                    result = "if combined: " + result
            elif status == "Check dependency":
                problems.add(f"OSADL requests a dependency review: {label(name)}")
        if result == "unknown":
            problems.add("unsupported or missing license evidence: inspect upstream terms")
        print(
            f"{label(name)}@{label(ver)} {label(grant)} [{ecosystem}; {use}; {scope}] {result} | "
            + ", ".join(sorted(paths))
        )
    for name, ver, _ in roles.keys() - matched:
        problems.add(f"unmatched release evidence: {label(name)}@{label(ver)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["licenses"])
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    print("DevBase license audit (advisory)")
    problems = set()
    try:
        audit(args.project.resolve(), problems)
    except (OSError, ValueError, RecursionError):
        problems.add("unable to read project inputs: verify local files")
    for problem in sorted(problems):
        print(f"WARNING: {problem}")
    print(
        "Coverage:",
        "incomplete" if problems else "observed inputs only",
        "| advisory, no release verdict",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
