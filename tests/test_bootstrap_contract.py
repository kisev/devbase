"""Offline contract tests for the bootstrap renderer, common skeleton and core agent."""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import TypedDict

import pytest

from tests.bootstrap_checks import (
    SECRET_PATTERNS,
    assert_commit_rule,
    assert_yaml_structure,
    combined,
    expand_tasks,
    offline_env,
    run_command,
    snapshot_tree,
    task_block,
    task_calls,
)

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "bootstrap.py"
BOOTSTRAP_ROOT = REPO / "templates" / "bootstrap"
COMMON = BOOTSTRAP_ROOT / "_common"
CORE_AGENT = REPO / "templates" / "agents" / "core.md"

COMMON_FILES = {
    ".devbase/config.toml.tmpl",
    ".devbase/gates.toml.tmpl",
    ".github/workflows/ci.yml.tmpl",
    "CHANGELOG.md",
    "changelog/en.md",
    "changelog/ru.md",
    "docs/en/README.md",
    "docs/ru/README.md",
    "mise.toml.tmpl",
    "taskfile.yml.tmpl",
}
COMMON_DESTINATIONS = {
    ".devbase/config.toml",
    ".devbase/gates.toml",
    ".github/workflows/ci.yml",
    "CHANGELOG.md",
    "changelog/en.md",
    "changelog/ru.md",
    "docs/en/README.md",
    "docs/ru/README.md",
    "mise.toml",
    "taskfile.yml",
    "AGENTS.md",
}
EXPECTED_TOOLS = {
    "task": "3.55.0",
    "aqua:j178/prek": "0.6.2",
    "python": "3.15.3",
    "gitleaks": "8.30.1",
    "trivy": "0.77.0",
    "aqua:jqlang/jq": "1.8.2",
    "aqua:rhysd/actionlint": "1.7.12",
    "aqua:zizmorcore/zizmor": "1.33.1",
}
EXPECTED_PROFILE_CHECKS = {
    "core.sync-check": "devbase-check",
    "core.prek-validate": "prek-validate",
    "core.license-policy": "dev:check-core-license-policy",
    "ci.actionlint": "dev:check-ci-actionlint",
    "ci.zizmor": "dev:check-ci-zizmor",
}
ZIZMOR_IGNORE = "# zizmor: ignore[self-repository] actionlint 1.7.12 lacks $/ support"
LONG_SOURCE = "/srv/workspace/" + "/".join(["devbase-segment"] * 5) + "/checkout"


def load_bootstrap_module():
    spec = importlib.util.spec_from_file_location("bootstrap_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_minimal_source(root: Path) -> None:
    (root / "scripts").mkdir(parents=True)
    shutil.copy2(SCRIPT, root / "scripts" / "bootstrap.py")
    (root / "remote").mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO / "remote" / "taskfile.yml", root / "remote" / "taskfile.yml")
    common = root / "templates" / "bootstrap" / "_common"
    (common / ".devbase").mkdir(parents=True)
    (common / ".devbase" / "config.toml.tmpl").write_text(
        "\n".join(
            [
                "[devbase]",
                'profiles = ["core", "ci"]',
                'source = "@@DEVBASE_SOURCE@@"',
                "",
                "[license]",
                'copyright_holder = "@@COPYRIGHT_HOLDER@@"',
                'copyright_year = "@@COPYRIGHT_YEAR@@"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    (common / "all.txt.tmpl").write_text(
        "\n".join(
            [
                "project=@@PROJECT_NAME@@",
                "holder=@@COPYRIGHT_HOLDER@@",
                "year=@@COPYRIGHT_YEAR@@",
                "source=@@DEVBASE_SOURCE@@",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (common / "raw.bin").write_bytes(b"\xff\xfe@@IGNORED_BINARY@@\x00")
    agents = root / "templates" / "agents"
    agents.mkdir(parents=True)
    (agents / "core.md").write_text(
        "# Core agent rules\n\nRules for `@@PROJECT_NAME@@` from `@@DEVBASE_SOURCE@@`.\n",
        encoding="utf-8",
    )
    stack = root / "templates" / "bootstrap" / "extra-stack"
    stack.mkdir(parents=True)
    (stack / "README.md.tmpl").write_text("# Extra stack for @@PROJECT_NAME@@\n", encoding="utf-8")
    (stack / "stack.txt").write_text("source=@@DEVBASE_SOURCE@@\n", encoding="utf-8")
    (agents / "extra-stack.md").write_text(
        "# Extra stack agent rules\n\n"
        "```text\n"
        "# not a heading\n"
        "```\n\n"
        "Use `@@PROJECT_NAME@@` for stack work.\n",
        encoding="utf-8",
    )


def make_actual_common_source(
    root: Path,
    *,
    template: str = "base",
    extra_files: dict[str, str | bytes] | None = None,
) -> None:
    (root / "scripts").mkdir(parents=True)
    shutil.copy2(SCRIPT, root / "scripts" / "bootstrap.py")
    (root / "remote").mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO / "remote" / "taskfile.yml", root / "remote" / "taskfile.yml")
    shutil.copytree(COMMON, root / "templates" / "bootstrap" / "_common")
    (root / "templates" / "agents").mkdir(parents=True)
    shutil.copy2(CORE_AGENT, root / "templates" / "agents" / "core.md")
    template_dir = root / "templates" / "bootstrap" / template
    template_dir.mkdir(parents=True)
    for relative, content in (extra_files or {}).items():
        path = template_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")


class RenderOverrides(TypedDict, total=False):
    project: str
    holder: str
    year: str
    devbase_source: str
    force: bool


def render_args(
    source_repo: Path,
    template: str,
    output: Path,
    *,
    project: str = "sample-project",
    holder: str = "Sample Holder",
    year: str = "2026",
    devbase_source: str | None = LONG_SOURCE,
    force: bool = False,
) -> list[str]:
    command = [
        sys.executable,
        str(source_repo / "scripts" / "bootstrap.py"),
        "render",
        template,
        "--project",
        project,
        "--holder",
        holder,
        "--year",
        year,
        "--output",
        str(output),
    ]
    if devbase_source is not None:
        command.extend(["--devbase-source", devbase_source])
    if force:
        command.append("--force")
    return command


def h1_headings(text: str) -> list[str]:
    headings: list[str] = []
    fence_char = ""
    fence_length = 0
    previous: str | None = None
    for line in text.splitlines():
        if fence_char:
            stripped = line.lstrip(" ")
            if (
                len(line) - len(stripped) <= 3
                and stripped.startswith(fence_char * fence_length)
                and set(stripped.rstrip()) == {fence_char}
            ):
                fence_char = ""
                fence_length = 0
            previous = None
            continue
        fence_match = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence_match is not None:
            marker = fence_match.group(1)
            fence_char = marker[0]
            fence_length = len(marker)
            previous = None
            continue
        if (
            re.match(r"^ {0,3}=+[ \t]*$", line) is not None
            and previous is not None
            and previous.strip()
            and re.match(r"^ {0,3}#(?=[ \t]|$)", previous) is None
        ):
            headings.append(previous)
            previous = None
            continue
        if re.match(r"^ {0,3}#(?=[ \t]|$)", line):
            headings.append(line)
            previous = None
        else:
            previous = line
    return headings


class TestRendererCliContract:
    def test_list_discovers_templates_deterministically_without_hardcoding(self) -> None:
        script_text = SCRIPT.read_text(encoding="utf-8")
        assert "KNOWN_TEMPLATES" not in script_text
        assert "docs-site" not in script_text
        assert "tauri-rust-gui" not in script_text
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            templates = root / "templates" / "bootstrap"
            for name in ("zeta", "alpha"):
                directory = templates / name
                directory.mkdir()
                (directory / "item.txt.tmpl").write_text("@@PROJECT_NAME@@\n", encoding="utf-8")
            hidden = templates / ".hidden"
            hidden.mkdir()
            (hidden / "item.txt.tmpl").write_text("hidden\n", encoding="utf-8")
            (templates / "not-a-directory.txt").write_text("ignored\n", encoding="utf-8")
            env = offline_env()
            first = run_command(
                [sys.executable, str(root / "scripts/bootstrap.py"), "list"], root, env
            )
            second = run_command(
                [sys.executable, str(root / "scripts/bootstrap.py"), "list"], root, env
            )
            assert first.returncode == 0, combined(first)
            assert second.returncode == 0, combined(second)
            assert first.stdout == second.stdout
            assert first.stdout.splitlines() == ["alpha", "extra-stack", "zeta"]
            assert "_common" not in first.stdout
            assert ".hidden" not in first.stdout

    def test_unknown_template_fails_closed_without_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            output = root / "project"
            proc = run_command(render_args(root, "does-not-exist", output), root, offline_env())
            assert proc.returncode != 0
            assert "does-not-exist" in combined(proc)
            assert "extra-stack" in combined(proc)
            assert not output.exists()

    def test_render_is_deterministic_offline_and_replaces_all_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            first = root / "first"
            second = root / "second"
            env = offline_env()
            proc_one = run_command(render_args(root, "extra-stack", first), root, env)
            proc_two = run_command(render_args(root, "extra-stack", second), root, env)
            assert proc_one.returncode == 0, combined(proc_one)
            assert proc_two.returncode == 0, combined(proc_two)
            assert snapshot_tree(first) == snapshot_tree(second)

            rendered_paths = set(snapshot_tree(first))
            assert "all.txt" in rendered_paths
            assert "README.md" in rendered_paths
            assert not any(path.endswith(".tmpl") for path in rendered_paths)
            assert (first / "all.txt").read_text(encoding="utf-8") == (
                "\n".join(
                    [
                        "project=sample-project",
                        "holder=Sample Holder",
                        "year=2026",
                        f"source={LONG_SOURCE}",
                        "",
                    ]
                )
            )
            assert (first / "README.md").read_text(
                encoding="utf-8"
            ) == "# Extra stack for sample-project\n"
            assert (first / "stack.txt").read_text(encoding="utf-8") == f"source={LONG_SOURCE}\n"
            assert (first / "raw.bin").read_bytes() == b"\xff\xfe@@IGNORED_BINARY@@\x00"
            for path in sorted(first.rglob("*")):
                if not path.is_file() or path.name == "raw.bin":
                    continue
                text = path.read_text(encoding="utf-8")
                assert "@@" not in text, f"unresolved placeholder in {path}"
            agents = (first / "AGENTS.md").read_text(encoding="utf-8")
            assert h1_headings(agents) == ["# Core agent rules"]
            assert "## Extra stack agent rules" in agents
            assert "\n# Extra stack agent rules" not in agents
            assert "Rules for `sample-project` from" in agents
            assert f"Rules for `sample-project` from `{LONG_SOURCE}`." in agents
            assert agents.index("# Core agent rules") < agents.index("## Extra stack agent rules")
            core_part, stack_part = agents.split("## Extra stack agent rules", 1)
            assert core_part.endswith("\n\n"), "sections must be separated by one blank line"
            assert "# not a heading" in stack_part
            assert "Use `sample-project` for stack work." in stack_part

    def test_template_metadata_selects_alternate_agent_and_is_not_materialized(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            template_dir = root / "templates" / "bootstrap" / "metadata-stack"
            template_dir.mkdir(parents=True)
            (template_dir / "README.md.tmpl").write_text(
                "# Metadata stack for @@PROJECT_NAME@@\n", encoding="utf-8"
            )
            (template_dir / ".bootstrap.toml").write_text(
                'schema_version = 1\nagent = "shared-agent"\n', encoding="utf-8"
            )
            agents_root = root / "templates" / "agents"
            (agents_root / "metadata-stack.md").write_text(
                "# Default metadata stack agent\n", encoding="utf-8"
            )
            (agents_root / "shared-agent.md").write_text(
                "# Shared agent rules\n\nSelected for `@@PROJECT_NAME@@`.\n",
                encoding="utf-8",
            )
            output = root / "project"
            proc = run_command(render_args(root, "metadata-stack", output), root, offline_env())
            assert proc.returncode == 0, combined(proc)
            rendered = snapshot_tree(output)
            assert ".bootstrap.toml" not in rendered
            assert not any(path.endswith(".bootstrap.toml") for path in rendered), (
                "template metadata must not be materialized"
            )
            agents = (output / "AGENTS.md").read_text(encoding="utf-8")
            assert h1_headings(agents) == ["# Core agent rules"]
            assert "## Shared agent rules" in agents
            assert "Selected for `sample-project`." in agents
            assert "Default metadata stack agent" not in agents

    def test_template_metadata_validation_fails_closed_before_writes(self, subtests) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            template_dir = root / "templates" / "bootstrap" / "metadata-stack"
            template_dir.mkdir(parents=True)
            (template_dir / "README.md.tmpl").write_text("# Metadata stack\n", encoding="utf-8")
            metadata = template_dir / ".bootstrap.toml"
            invalid_cases = {
                "invalid_toml": "schema_version = \n",
                "wrong_schema": 'schema_version = 2\nagent = "extra-stack"\n',
                "bool_schema": 'schema_version = true\nagent = "extra-stack"\n',
                "string_schema": 'schema_version = "1"\nagent = "extra-stack"\n',
                "missing_schema": 'agent = "extra-stack"\n',
                "missing_agent": "schema_version = 1\n",
                "empty_agent": 'schema_version = 1\nagent = ""\n',
                "path_agent": 'schema_version = 1\nagent = "../extra-stack"\n',
                "slash_agent": 'schema_version = 1\nagent = "rust/evil"\n',
                "space_agent": 'schema_version = 1\nagent = "bad agent"\n',
                "nonstring_agent": "schema_version = 1\nagent = 5\n",
                "unknown_key": 'schema_version = 1\nagent = "extra-stack"\nextra = true\n',
                "missing_agent_file": 'schema_version = 1\nagent = "missing-agent"\n',
            }
            for name, content in invalid_cases.items():
                with subtests.test(case=name):
                    metadata.write_text(content, encoding="utf-8")
                    output = root / f"out-{name}"
                    proc = run_command(
                        render_args(root, "metadata-stack", output), root, offline_env()
                    )
                    assert proc.returncode != 0, combined(proc)
                    assert "metadata" in combined(proc).lower()
                    if name == "missing_agent_file":
                        assert "missing-agent" in combined(proc)
                    assert not output.exists()

            outside = root / "outside-metadata.toml"
            outside.write_text('schema_version = 1\nagent = "extra-stack"\n', encoding="utf-8")
            metadata.unlink()
            metadata.symlink_to(outside)
            symlink_output = root / "out-symlink-metadata"
            proc = run_command(
                render_args(root, "metadata-stack", symlink_output),
                root,
                offline_env(),
            )
            assert proc.returncode != 0
            assert "symlink" in combined(proc).lower()
            assert ".bootstrap.toml" in combined(proc)
            assert not symlink_output.exists()

            metadata.unlink()
            metadata.write_text("schema_version = 2\n", encoding="utf-8")
            sentinel_output = root / "sentinel-output"
            sentinel_output.mkdir()
            (sentinel_output / "notes.txt").write_text("keep\n", encoding="utf-8")
            proc = run_command(
                render_args(root, "metadata-stack", sentinel_output, force=True),
                root,
                offline_env(),
            )
            assert proc.returncode != 0
            assert snapshot_tree(sentinel_output) == {"notes.txt": b"keep\n"}

    def test_invalid_inputs_and_unknown_placeholders_fail_before_writes(self, subtests) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            invalid_cases: list[tuple[str, RenderOverrides]] = [
                ("empty-project", {"project": ""}),
                ("blank-project", {"project": "   "}),
                ("invalid-project", {"project": "../bad"}),
                ("project-space", {"project": "bad name"}),
                ("empty-holder", {"holder": ""}),
                ("multiline-holder", {"holder": "line1\nline2"}),
                ("control-holder", {"holder": "bad\tvalue"}),
                ("quote-holder", {"holder": 'bad"value'}),
                ("backslash-holder", {"holder": "bad\\value"}),
                ("empty-year", {"year": ""}),
                ("short-year", {"year": "26"}),
                ("long-year", {"year": "20266"}),
                ("alpha-year", {"year": "abcd"}),
                ("empty-source", {"devbase_source": ""}),
                ("multiline-source", {"devbase_source": "line1\nline2"}),
                ("quote-source", {"devbase_source": 'path"value'}),
                ("backslash-source", {"devbase_source": "path\\value"}),
            ]
            for name, overrides in invalid_cases:
                with subtests.test(case=name):
                    output = root / f"out-{name}"
                    proc = run_command(
                        render_args(root, "extra-stack", output, **overrides),
                        root,
                        offline_env(),
                    )
                    assert proc.returncode != 0, combined(proc)
                    assert not (output.exists() and any(output.rglob("*")))

            bad_tree = root / "bad-placeholder"
            make_minimal_source(bad_tree)
            (bad_tree / "templates/bootstrap/_common/bad.txt").write_text(
                "@@UNKNOWN_TOKEN@@\n", encoding="utf-8"
            )
            output = root / "out-unknown"
            proc = run_command(
                render_args(bad_tree, "extra-stack", output), bad_tree, offline_env()
            )
            assert proc.returncode != 0
            assert "@@UNKNOWN_TOKEN@@" in combined(proc)
            assert not output.exists()

            bad_agent_tree = root / "bad-agent-placeholder"
            make_minimal_source(bad_agent_tree)
            (bad_agent_tree / "templates/agents/core.md").write_text(
                "# Core\n\n@@UNKNOWN_AGENT@@\n", encoding="utf-8"
            )
            output = root / "out-agent-unknown"
            proc = run_command(
                render_args(bad_agent_tree, "extra-stack", output),
                bad_agent_tree,
                offline_env(),
            )
            assert proc.returncode != 0
            assert "@@UNKNOWN_AGENT@@" in combined(proc)
            assert not output.exists()

    def test_template_paths_symlinks_and_agents_md_are_rejected(self, subtests) -> None:
        module = load_bootstrap_module()
        for bad_destination in ("../escape.txt", "/absolute.txt", "a/../../b.txt", "a\\b.txt"):
            with subtests.test(destination=bad_destination):
                with pytest.raises(module.BootstrapError) as ctx:
                    module._validate_destination(bad_destination)
                assert "invalid template destination" in str(ctx.value)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_minimal_source(root)
            template_dir = root / "templates/bootstrap/extra-stack"
            agents_file = template_dir / "AGENTS.md"
            agents_file.write_text("# forbidden\n", encoding="utf-8")
            output = root / "out-agents"
            proc = run_command(render_args(root, "extra-stack", output), root, offline_env())
            assert proc.returncode != 0
            assert "AGENTS.md" in combined(proc)
            assert not output.exists()
            agents_file.unlink()

            agents_tmpl = template_dir / "AGENTS.md.tmpl"
            agents_tmpl.write_text("# forbidden\n", encoding="utf-8")
            output = root / "out-agents-tmpl"
            proc = run_command(render_args(root, "extra-stack", output), root, offline_env())
            assert proc.returncode != 0
            assert "AGENTS.md" in combined(proc)
            assert not output.exists()
            agents_tmpl.unlink()

            outside = root / "outside.txt"
            outside.write_text("outside\n", encoding="utf-8")
            symlink = template_dir / "linked.txt"
            symlink.symlink_to(outside)
            output = root / "out-symlink"
            proc = run_command(render_args(root, "extra-stack", output), root, offline_env())
            assert proc.returncode != 0
            assert "symlink" in combined(proc).lower()
            assert "linked.txt" in combined(proc)
            assert not output.exists()
            symlink.unlink()

            linked_dir = template_dir / "linked-dir"
            linked_dir.symlink_to(root, target_is_directory=True)
            output = root / "out-symlink-dir"
            proc = run_command(render_args(root, "extra-stack", output), root, offline_env())
            assert proc.returncode != 0
            assert "symlink" in combined(proc).lower()
            assert not output.exists()

    def test_output_file_and_conflict_preflight_with_force_only_rewrite_planned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_actual_common_source(root)
            output_file = root / "not-a-directory"
            output_file.write_text("keep file\n", encoding="utf-8")
            proc = run_command(render_args(root, "base", output_file), root, offline_env())
            assert proc.returncode != 0
            assert str(output_file) in combined(proc)
            assert output_file.read_text(encoding="utf-8") == "keep file\n"

            project = root / "project"
            initial = run_command(render_args(root, "base", project), root, offline_env())
            assert initial.returncode == 0, combined(initial)
            original = snapshot_tree(project)

            taskfile = project / "taskfile.yml"
            taskfile.write_text(taskfile.read_text(encoding="utf-8") + "edited\n", encoding="utf-8")
            edited_taskfile = taskfile.read_bytes()
            config = project / ".devbase/config.toml"
            config.unlink()
            notes = project / "notes.txt"
            notes.write_text("keep notes\n", encoding="utf-8")

            conflict = run_command(render_args(root, "base", project), root, offline_env())
            assert conflict.returncode != 0
            assert "taskfile.yml" in combined(conflict)
            assert taskfile.read_bytes() == edited_taskfile
            assert not config.exists(), "missing planned file must not be created on abort"
            assert notes.read_text(encoding="utf-8") == "keep notes\n"

            forced = run_command(
                render_args(root, "base", project, force=True), root, offline_env()
            )
            assert forced.returncode == 0, combined(forced)
            assert taskfile.read_bytes() == original["taskfile.yml"]
            assert config.read_bytes() == original[".devbase/config.toml"]
            assert notes.read_text(encoding="utf-8") == "keep notes\n"
            for destination, content in original.items():
                assert (project / destination).read_bytes() == content, (
                    f"--force changed planned file {destination}"
                )


class TestCommonSkeletonContract:
    def test_every_stack_renders_without_source_and_accepts_pinned_ci_include(
        self, subtests, tmp_path
    ) -> None:
        source = tmp_path
        for directory in ("remote", "core", "stacks", "templates/hooks", "packs/licenses"):
            shutil.copytree(
                REPO / directory, source / directory, ignore=shutil.ignore_patterns("__pycache__")
            )
        (source / "scripts").mkdir()
        shutil.copy2(REPO / "scripts/devbase.py", source / "scripts")
        git_env = {k: v for k, v in offline_env().items() if not k.startswith("GIT_")}
        git_env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "test: freeze runtime"]):
            git = run_command(
                ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", *args],
                source,
                git_env,
            )
            assert git.returncode == 0, combined(git)

        source_commit = run_command(["git", "rev-parse", "HEAD"], source, git_env).stdout.strip()
        source_digest = (
            __import__("hashlib")
            .sha256((source / "remote" / "taskfile.yml").read_bytes())
            .hexdigest()
        )
        for template in load_bootstrap_module().available_templates():
            with subtests.test(template=template), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                project = root / "project"
                env = git_env.copy()
                env["XDG_CACHE_HOME"] = str(root / "cache")
                render = run_command(
                    render_args(REPO, template, project, devbase_source=None), REPO, env
                )
                assert render.returncode == 0, combined(render)
                config = tomllib.loads((project / ".devbase/config.toml").read_text())
                assert "source" not in config["devbase"]
                hooks = project / ".pre-commit-config.yaml"
                assert not hooks.exists()
                before = snapshot_tree(project)
                sync = run_command(
                    [
                        sys.executable,
                        "-I",
                        "-B",
                        str(source / "scripts/devbase.py"),
                        "sync",
                        "--project",
                        ".",
                        "--devbase",
                        str(source),
                        "--remote",
                        "--expected-commit",
                        source_commit,
                        "--expected-include-sha256",
                        source_digest,
                    ],
                    project,
                    env,
                )
                assert sync.returncode == 0, combined(sync)
                config_text = hooks.read_text()
                assert "repo: local" in config_text
                assert "language: unsupported" in config_text
                assert "id: actionlint" in config_text
                assert "id: zizmor-workflows" in config_text
                assert "commit-msg" not in config_text
                assert "commitlint" not in config_text
                assert "pre-push" not in config_text
                hooks.write_text(
                    config_text + "      - id: project-check\n"
                    "        name: project-check\n"
                    "        language: unsupported\n"
                    "        entry: git status --short\n"
                    "        pass_filenames: false\n"
                )
                after = snapshot_tree(project)
                for path, content in before.items():
                    assert after[path] == content, path
                env.update(
                    CI="true",
                    DEVBASE_SOURCE=str(source),
                    DEVBASE_TASKFILE=str(source / "remote/taskfile.yml"),
                )
                for args in (
                    ["dev:sync"],
                    ["dev:sync", "--", "--dry-run"],
                    ["devbase-check"],
                    ["prek-validate"],
                ):
                    result = run_command(["task", "--offline", *args], project, env)
                    assert result.returncode == 0, combined(result)
                    if args[0] == "dev:sync":
                        assert result.stdout.strip() == "No changes"
                    assert snapshot_tree(project) == after

    def _render_common(self, root: Path, *, template: str = "base") -> Path:
        make_actual_common_source(root, template=template)
        project = root / "project"
        proc = run_command(render_args(root, template, project), root, offline_env())
        assert proc.returncode == 0, combined(proc)
        return project

    def test_common_files_exist_as_exact_owned_skeleton(self) -> None:
        actual = {
            path.relative_to(COMMON).as_posix() for path in COMMON.rglob("*") if path.is_file()
        }
        assert actual == COMMON_FILES
        for relative in sorted(COMMON_FILES):
            text = (COMMON / relative).read_text(encoding="utf-8")
            assert text.strip(), f"empty common template: {relative}"
            for line in text.splitlines():
                assert len(line) <= 120, f"long line in {relative}: {line}"

    def test_rendered_common_config_gates_and_mise_parse_and_match_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            assert (
                {
                    path.relative_to(project).as_posix()
                    for path in project.rglob("*")
                    if path.is_file()
                }
            ) == COMMON_DESTINATIONS
            for path in sorted(project.rglob("*")):
                if path.is_file():
                    text = path.read_text(encoding="utf-8")
                    assert "@@" not in text, f"unresolved token in rendered {path}"
                    lowered = text.lower()
                    assert "core.secrets" not in lowered
                    assert "core.vulnerabilities" not in lowered
                    assert "spdx" not in lowered

            config = tomllib.loads((project / ".devbase/config.toml").read_text(encoding="utf-8"))
            assert config["devbase"]["profiles"] == ["core", "ci"]
            assert config["devbase"]["components"] == []
            assert config["devbase"]["exclude_components"] == []
            assert "source" not in config["devbase"]
            assert config["devbase"]["extensions"] == []
            assert "spdx" not in config["license"]
            assert config["license"]["copyright_holder"] == "Sample Holder"
            assert config["license"]["copyright_year"] == "2026"
            assert set(config["license"]) == {"copyright_holder", "copyright_year"}
            assert "overrides" in config
            assert config["overrides"].get("exclude") == []
            assert config["overrides"].get("excluded_tools") == []

            gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
            assert gates["profile_checks"] == EXPECTED_PROFILE_CHECKS
            assert "core.secrets" not in gates["profile_checks"]
            assert "core.vulnerabilities" not in gates["profile_checks"]
            assert "dev:check-core-license-policy" not in gates["fast"]
            assert "dev:check-core-license-policy" in gates["required"]
            assert "dev:check-core-license-policy" in gates["pre-push"]
            assert "dev:check-core-license-policy" in gates["full"]
            for task_name in ("dev:check-ci-actionlint", "dev:check-ci-zizmor"):
                assert task_name in gates["required"]
                assert task_name in gates["fast"]
                assert task_name in gates["pre-push"]
                assert task_name in gates["full"]
            assert "test" in gates["required"]
            assert "test" in gates["pre-push"]
            assert "test" in gates["full"]
            assert "test" not in gates["fast"]
            for task_name in gates["required"]:
                assert task_name in gates["full"]
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                assert task_name in gates["full"]

            mise = tomllib.loads((project / "mise.toml").read_text(encoding="utf-8"))
            assert mise["tools"] == EXPECTED_TOOLS
            assert "bun" not in (project / "mise.toml").read_text(encoding="utf-8").lower()
            raw_mise = tomllib.loads((COMMON / "mise.toml.tmpl").read_text(encoding="utf-8"))
            assert raw_mise["tools"] == EXPECTED_TOOLS

            raw_config = tomllib.loads(
                (COMMON / ".devbase/config.toml.tmpl").read_text(encoding="utf-8")
            )
            assert raw_config["devbase"]["profiles"] == ["core", "ci"]
            assert "source" not in raw_config["devbase"]
            assert "source =" not in (COMMON / ".devbase/config.toml.tmpl").read_text(
                encoding="utf-8"
            )
            raw_gates = tomllib.loads(
                (COMMON / ".devbase/gates.toml.tmpl").read_text(encoding="utf-8")
            )
            assert raw_gates["profile_checks"] == EXPECTED_PROFILE_CHECKS

    def test_taskfile_prek_and_ci_caller_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            taskfile = (project / "taskfile.yml").read_text(encoding="utf-8")
            assert (
                "taskfile: '{{.DEVBASE_TASKFILE | default \"https://github.com/kisev/devbase.git//remote/taskfile.yml?ref=main\"}}'"
                in taskfile
            )
            assert "flatten: true" in taskfile
            assert ".devbase/taskfile.yml" not in taskfile
            assert "remotes:" not in taskfile
            assert "core.secrets" not in taskfile
            assert "core.vulnerabilities" not in taskfile
            assert "task --offline dev:check" in task_block(taskfile, "devbase-check")
            assert "prek validate-config .pre-commit-config.yaml" in task_block(
                taskfile, "prek-validate"
            )

            fast_calls = task_calls(task_block(taskfile, "fast"))
            assert "devbase-check" in fast_calls
            assert "prek-validate" in fast_calls
            assert "dev:check-ci-actionlint" in fast_calls
            assert "dev:check-ci-zizmor" in fast_calls
            assert "dev:check-core-license-policy" not in fast_calls
            assert "test" not in fast_calls
            pre_push_calls = task_calls(task_block(taskfile, "pre-push"))
            assert "fast" in pre_push_calls
            assert "test" in pre_push_calls
            assert "dev:check-core-license-policy" in pre_push_calls
            full_calls = task_calls(task_block(taskfile, "full"))
            assert "fast" in full_calls
            assert "test" in full_calls
            assert "dev:check-core-license-policy" in full_calls
            full_expanded = expand_tasks(taskfile, "full")
            gates = tomllib.loads((project / ".devbase/gates.toml").read_text(encoding="utf-8"))
            for task_name in gates["required"]:
                assert task_name in full_expanded
            for task_name in EXPECTED_PROFILE_CHECKS.values():
                assert task_name in full_expanded
            assert "dev:check-core-license-policy" not in expand_tasks(taskfile, "fast")
            for commit_gate in ("commit-msg", "commitlint"):
                assert commit_gate not in taskfile.lower()

            assert "task: dev:setup" in task_block(taskfile, "hooks")
            assert "prek install" not in taskfile

            ci_text = (project / ".github/workflows/ci.yml").read_text(encoding="utf-8")
            assert "pull_request:" in ci_text
            assert "workflow_dispatch:" in ci_text
            assert "branches:\n      - main" in ci_text
            assert "write-all" not in ci_text.lower()
            assert "devbase-security.yml" not in ci_text
            assert "devbase-docs-site.yml" not in ci_text
            uses_lines = [
                line.strip() for line in ci_text.splitlines() if line.strip().startswith("uses:")
            ]
            assert len(uses_lines) == 3
            expected_uses = {
                "./.github/workflows/devbase-fast.yml",
                "./.github/workflows/devbase-pre-push.yml",
                "./.github/workflows/devbase-full.yml",
            }
            assert {line.split()[1] for line in uses_lines} == expected_uses
            for line in uses_lines:
                assert ZIZMOR_IGNORE in line
                assert "@" not in line
            assert "permissions:\n  contents: read" in ci_text
            assert "contents: read" in ci_text
            assert "commitlint" not in ci_text.lower()

            for path in (project / "taskfile.yml", project / "mise.toml"):
                lowered = path.read_text(encoding="utf-8").lower()
                assert "commitlint" not in lowered, f"commitlint added in {path}"

    def test_common_yaml_toml_parse_checks(self, subtests) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            for relative in (
                ".devbase/config.toml",
                ".devbase/gates.toml",
                "mise.toml",
            ):
                with subtests.test(toml=relative):
                    tomllib.loads((project / relative).read_text(encoding="utf-8"))
            for raw in sorted(COMMON_FILES):
                if raw.endswith(".toml.tmpl"):
                    tomllib.loads((COMMON / raw).read_text(encoding="utf-8"))
            yaml_paths = {
                project / "taskfile.yml": ("version", "includes", "tasks"),
                project / ".github/workflows/ci.yml": (
                    "name",
                    "on",
                    "permissions",
                    "jobs",
                ),
            }
            for path, root_keys in yaml_paths.items():
                with subtests.test(yaml=path.name):
                    assert_yaml_structure(path, root_keys)
            raw_yaml = {
                COMMON / "taskfile.yml.tmpl": ("version", "includes", "tasks"),
                COMMON / ".github/workflows/ci.yml.tmpl": (
                    "name",
                    "on",
                    "permissions",
                    "jobs",
                ),
            }
            for raw, root_keys in raw_yaml.items():
                with subtests.test(raw_yaml=raw.name):
                    assert_yaml_structure(raw, root_keys)

    def test_common_docs_have_links_commit_rule_and_safe_line_lengths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            en_path = project / "docs/en/README.md"
            ru_path = project / "docs/ru/README.md"
            en = en_path.read_text(encoding="utf-8")
            ru = ru_path.read_text(encoding="utf-8")
            assert "(../ru/README.md)" in en
            assert "(../en/README.md)" in ru
            assert "sample-project" in en
            assert "sample-project" in ru
            for doc in (en, ru):
                assert "https://github.com/kisev/devbase.git" in doc
                assert "task dev:setup" in doc
                assert ".pre-commit-config.yaml" in doc
                assert "prek" in doc
                assert "dev:sync" in doc
            for path, text in ((en_path, en), (ru_path, ru)):
                for line in text.splitlines():
                    assert len(line) <= 120, f"long rendered line in {path}: {line}"
            assert_commit_rule(en, en_path)
            assert_commit_rule(ru, ru_path)
            for text, is_en in ((en, True), (ru, False)):
                assert "commitlint" not in text.lower()
                assert "task dev:sync" in text
                assert "task full" in text
                assert "CHANGELOG.md" in text
                for needle in (
                    "changelog/en.md",
                    "changelog/ru.md",
                    "Keep a Changelog",
                    "Unreleased",
                    "human-written" if is_en else "вручную",
                    "no automatic" if is_en else "не используется",
                ):
                    assert needle in text, f"missing {needle!r} in rendered docs"

            chooser_path = project / "CHANGELOG.md"
            en_changelog_path = project / "changelog/en.md"
            ru_changelog_path = project / "changelog/ru.md"
            chooser = chooser_path.read_text(encoding="utf-8")
            en_changelog = en_changelog_path.read_text(encoding="utf-8")
            ru_changelog = ru_changelog_path.read_text(encoding="utf-8")
            assert "(changelog/en.md)" in chooser
            assert "(changelog/ru.md)" in chooser
            assert "Keep a Changelog" in chooser
            assert "no automatic generator" in chooser.lower()
            assert "(ru.md)" in en_changelog
            assert "(en.md)" in ru_changelog
            for path, text in (
                (chooser_path, chooser),
                (en_changelog_path, en_changelog),
                (ru_changelog_path, ru_changelog),
            ):
                assert ("sample-project" if path != chooser_path else "# Changelog") in text
                assert "@@" not in text
                for line in text.splitlines():
                    assert len(line) <= 120, f"long rendered line in {path}: {line}"
            for text in (en_changelog, ru_changelog):
                assert "## [Unreleased]" in text
                assert "### Added" in text
                assert "Conventional Commits 1.0.0" in text
                assert "(../CHANGELOG.md)" in text

    def test_core_agent_and_rendered_agents_include_commit_rule_and_boundaries(self) -> None:
        core = CORE_AGENT.read_text(encoding="utf-8")
        for line in core.splitlines():
            assert len(line) <= 120, f"long line in core agent: {line}"
        flat_core = re.sub(r"\s+", " ", core).lower()
        for needle in (
            "openspec",
            "openspec validate --all",
            "openspec-verify-change",
            "opsx verify",
            "critical",
            "owned paths",
            "dependencies",
            "serialization points",
            "english",
            "secrets",
            "task full",
            "mandatory merge gate",
            "profile_checks",
            "hooks deterministic",
            "offline",
            "generative llm/ocr review",
            "core.license-policy",
            "pre-push",
            "never `fast`",
            "task dev:setup",
            "task dev:sync",
            "task dev:check",
            "remote github",
            "https://github.com/kisev/devbase.git",
            "no local devbase checkout is required",
            "temporary setup fetch",
            "project-owned",
            ".pre-commit-config.yaml",
            "prek",
            ".github/workflows/ci.yml",
            "multilingual changelog",
            "changelog/en.md",
            "changelog/ru.md",
            "changelog/<locale>.md",
            "language-switch",
            "keep a changelog-style sections",
            "unreleased",
            "added",
            "changed",
            "fixed",
            "removed",
            "security",
            "human-written",
            "user-visible",
            "no automatic",
            "new required gate",
        ):
            assert needle in flat_core, f"core agent missing {needle!r}"
        assert_commit_rule(core, CORE_AGENT)
        assert "not a new required gate" in flat_core
        assert "explicit operator command" in flat_core
        assert "CHANGELOG.md" in core
        assert "@@DEVBASE_SOURCE@@" not in core
        assert "local devbase source" not in flat_core
        assert "remain in the local devbase checkout" not in flat_core
        for token in re.findall(r"@@[^@\r\n]*@@", core):
            assert token in (
                {
                    "@@PROJECT_NAME@@",
                    "@@DEVBASE_TASKFILE_SHA256@@",
                    "@@COPYRIGHT_HOLDER@@",
                    "@@COPYRIGHT_YEAR@@",
                }
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = self._render_common(root)
            agents = (project / "AGENTS.md").read_text(encoding="utf-8")
            assert h1_headings(agents) == ["# DevBase core agent rules"]
            assert "Project: `sample-project`." in agents
            assert "## Python" not in agents
            assert "@@" not in agents
            assert_commit_rule(agents, project / "AGENTS.md")
            flat_agents = re.sub(r"\s+", " ", agents).lower()
            for needle in (
                "task dev:setup",
                "https://github.com/kisev/devbase.git",
                "no local devbase checkout is required",
                "multilingual changelog",
                "changelog/en.md",
                "changelog/ru.md",
                "changelog/<locale>.md",
                "keep a changelog-style sections",
                "human-written",
                "user-visible",
                "no automatic",
                "new required gate",
            ):
                assert needle in flat_agents, f"rendered AGENTS.md missing {needle!r}"
            assert "@@DEVBASE_SOURCE@@" not in agents
            assert "local devbase source" not in flat_agents

            source = root / "custom-source"
            make_actual_common_source(
                source,
                template="generic",
                extra_files={"README.md": "# Generic\n"},
            )
            (source / "templates/agents/generic.md").write_text(
                "# Generic stack agent rules\n\nStack guidance for `@@PROJECT_NAME@@`.\n",
                encoding="utf-8",
            )
            custom_project = root / "custom-project"
            proc = run_command(
                render_args(source, "generic", custom_project), source, offline_env()
            )
            assert proc.returncode == 0, combined(proc)
            custom_agents = (custom_project / "AGENTS.md").read_text(encoding="utf-8")
            assert h1_headings(custom_agents) == ["# DevBase core agent rules"]
            assert "## Generic stack agent rules" in custom_agents
            assert "\n# Generic stack agent rules" not in custom_agents
            assert custom_agents.index("# DevBase core agent rules") < custom_agents.index(
                "## Generic stack agent rules"
            )
            assert "Stack guidance for `sample-project`." in custom_agents
            assert "# DevBase core agent rules\n" in custom_agents
            core_rendered, stack_rendered = custom_agents.split("## Generic stack agent rules", 1)
            assert core_rendered.endswith("\n\n")
            assert "@@" not in custom_agents
            assert stack_rendered.strip().endswith("Stack guidance for `sample-project`.")

    def test_agent_composition_demotes_setext_h1_and_preserves_fences(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            make_actual_common_source(
                source,
                template="setext-stack",
                extra_files={"README.md": "# Setext stack\n"},
            )
            (source / "templates/agents/setext-stack.md").write_text(
                "Setext stack agent rules\n"
                "========================\n"
                "\n"
                "Use `@@PROJECT_NAME@@` for stack work.\n"
                "\n"
                "```text\n"
                "Not a heading\n"
                "=============\n"
                "```\n"
                "\n"
                "## Existing H2\n"
                "\n"
                "Second section\n"
                "--------------\n",
                encoding="utf-8",
            )
            first = root / "first"
            second = root / "second"
            proc_one = run_command(
                render_args(source, "setext-stack", first), source, offline_env()
            )
            proc_two = run_command(
                render_args(source, "setext-stack", second), source, offline_env()
            )
            assert proc_one.returncode == 0, combined(proc_one)
            assert proc_two.returncode == 0, combined(proc_two)
            assert snapshot_tree(first) == snapshot_tree(second)
            agents = (first / "AGENTS.md").read_text(encoding="utf-8")
            assert h1_headings(agents) == ["# DevBase core agent rules"]
            assert "Setext stack agent rules\n------------------------" in agents
            assert "Setext stack agent rules\n========================" not in agents
            assert "Not a heading\n=============" in agents
            assert "## Existing H2" in agents
            assert "Second section\n--------------" in agents
            assert "Use `sample-project` for stack work." in agents


class TestBootstrapSafetyScan:
    def test_templates_agents_and_rendered_output_have_no_secret_patterns(self) -> None:
        paths = sorted(path for path in COMMON.rglob("*") if path.is_file())
        paths.append(CORE_AGENT)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_actual_common_source(root)
            project = root / "project"
            proc = run_command(render_args(root, "base", project), root, offline_env())
            assert proc.returncode == 0, combined(proc)
            paths.extend(sorted(path for path in project.rglob("*") if path.is_file()))
            for path in paths:
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                for name, pattern in SECRET_PATTERNS:
                    assert pattern.search(text) is None, f"secret pattern {name} matched in {path}"
                if path.is_relative_to(project):
                    assert "@@" not in text, f"unresolved placeholder in {path}"

    def test_only_supported_placeholders_are_used_by_common_and_core_agent(self) -> None:
        allowed = {
            "@@PROJECT_NAME@@",
            "@@DEVBASE_TASKFILE_SHA256@@",
            "@@COPYRIGHT_HOLDER@@",
            "@@COPYRIGHT_YEAR@@",
        }
        paths = sorted(path for path in COMMON.rglob("*") if path.is_file())
        paths.append(CORE_AGENT)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            for token in re.findall(r"@@[^@\r\n]*@@", text):
                assert token in allowed, f"unknown placeholder {token} in {path}"
