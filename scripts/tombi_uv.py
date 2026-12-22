"""Supplement ordinary Tombi lint with one isolated, revision-bound tool.uv batch."""

import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any

# Consume complete TOML strings before recognizing comment directives. A literal in
# project metadata (including a multiline description) cannot change Tombi's rules.
TOKENS = re.compile(
    rb'"""(?:\\.|[^"\\]|"(?!""))*"""{1,3}'
    rb"|'''(?:[^']|'(?!''))*'''{1,3}"
    rb'|"(?:\\.|[^"\\])*"'
    rb"|'[^']*'"
    rb"|(?P<comment>#[^\r\n]*)",
    re.DOTALL,
)
DIRECTIVE = re.compile(rb"#[ \t]*(?::[ \t]*schema|tombi[ \t]*:)", re.IGNORECASE)


def has_directive(data: bytes) -> bool:
    return any(DIRECTIVE.match(token[0]) for token in TOKENS.finditer(data) if token["comment"])


def selection(rules: dict[str, Any]) -> str:
    """Keep native file selection and lint switches without importing other schemas."""
    lines = []
    for index, table in enumerate([rules, *rules.get("overrides", [])]):
        if index:
            lines.append("[[overrides]]")
        files = table.get("files", {})
        if not index:
            files = {**files, "exclude": [*files.get("exclude", []), "tombi.toml"]}
        for key in ("include", "exclude"):
            if key in files:
                patterns = json.dumps(files[key], ensure_ascii=False)
                lines.append(f"files.{key} = {patterns}")
        if "enabled" in table.get("lint", {}):
            lines.append(f"lint.enabled = {json.dumps(table['lint']['enabled'])}")
    lines.extend(["[[schemas]]", 'include = ["**/pyproject.toml"]', 'path = "../tool.json"'])
    return "\n".join(lines) + "\n"


def run(project: Path, targets: list[str], staged: list[str] | None) -> int:
    if staged is not None:
        selected = set(staged)
        targets = [name for name in targets if name in selected]
    if not targets:
        return 0
    rules = tomllib.loads((project / "tombi.toml").read_text(encoding="utf-8"))
    schema = Path(__file__).resolve().parents[1] / "stacks/docs/uv/uv.schema.json"
    tool = {
        "type": "object",
        "additionalProperties": True,
        "properties": {"uv": {"$ref": "uv.schema.json"}},
    }
    wrapper = {"type": "object", "additionalProperties": True, "properties": {"tool": tool}}
    with tempfile.TemporaryDirectory(prefix="devbase-tombi-") as raw:
        root = Path(raw)
        work = root / "project"
        work.mkdir()
        (root / "uv.schema.json").write_bytes(schema.read_bytes())
        (root / "tool.json").write_text(json.dumps(wrapper), encoding="utf-8")
        (work / "tombi.toml").write_text(selection(rules), encoding="utf-8")
        for name in targets:
            path = project / name
            if (
                not path.is_relative_to(project)
                or path.resolve() != path
                or not path.is_file()
                or path.name != "pyproject.toml"
            ):
                raise ValueError(f"expected a regular working copy: {name}")
            data = path.read_bytes()
            # Keep conflicts subject to Tombi's own exclusions. Never let a directive
            # redirect this batch to another schema or suppress validation.
            if has_directive(data):
                data = b'tool.uv."DevBase: conflicting Tombi directive" = true\n'
            dest = work / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        env = {k: v for k, v in os.environ.items() if not k.startswith("TOMBI_")}
        env["TOMBI_CACHE_HOME"] = str(root / "cache")
        # Tombi applies files.include during discovery, but treats named staged paths
        # as explicit inputs. Mirror each original invocation on the private subset.
        inputs = ["."] if staged is None else targets
        return subprocess.run(
            ["tombi", "lint", "--offline", "--no-cache", "--error-on-warnings", "--", *inputs],
            cwd=work,
            env=env,
            check=False,
        ).returncode


if __name__ == "__main__":
    try:
        paths = json.loads(os.environ["DEVBASE_TOMBI_UV"])
        sys.exit(run(Path.cwd(), paths, sys.argv[2:] if len(sys.argv) > 1 else None))
    except (OSError, ValueError) as exc:
        sys.exit(f"tombi_uv: {exc}")
