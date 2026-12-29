"""Exercise actual settings, selection and recovery with a disposable project."""

import json
import os
import shutil
import stat
import subprocess
import tomllib
from pathlib import Path

import pytest

from scripts import devbase as db

ROOT = Path(__file__).resolve().parents[1]


def git(project, *args):
    return subprocess.check_output(["git", *args], cwd=project)


def select(project, **values):
    variables = {
        "DEVBASE_COMPONENTS": ["python.ruff"],
        "DEVBASE_EXCLUDE_COMPONENTS": ["core.gates", "core.license", "core.prek"],
        **{"DEVBASE_" + name.upper(): value for name, value in values.items()},
    }
    (project / db.CONFIG_REL).write_text(json.dumps({"version": "3", "vars": variables}))
    return db.load_config(project / db.CONFIG_REL)


@pytest.fixture
def project(tmp_path, monkeypatch):
    for name in ("CI", "DEVBASE_ROOT_JSON"):
        monkeypatch.delenv(name, raising=False)
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Fixture")
    git(tmp_path, "config", "user.email", "fixture@example.invalid")
    select(tmp_path)
    return tmp_path


def run(project, *args, base=ROOT, error=None):
    command = [
        str(ROOT / "scripts/devbase.py"),
        "--project",
        str(project),
        "--devbase",
        str(base),
        *args,
    ]
    result = subprocess.run(["python3", "-I", "-B", *command], capture_output=True, text=True)
    if error is None:
        assert result.returncode == 0, result.stderr
    else:
        assert result.returncode != 0
        assert error in result.stderr, result.stderr
    return result.stdout


def commit(project):
    git(project, "add", ".")
    git(project, "commit", "-qm", "test: preserve settings", "--no-verify")


@pytest.mark.parametrize("profile", db.PROFILES)
@pytest.mark.parametrize("selector", ["profiles", "presets"])
def test_presets_are_additive_and_equivalent_to_explicit_components(project, profile, selector):
    items = [name for name in db.COMPONENTS if name.startswith(profile + ".")]
    by_name = select(project, **{selector: [profile]}, components=[], exclude_components=[])
    explicit = select(project, **{selector: []}, components=items, exclude_components=[])
    selected = db.effective_components(by_name)
    assert selected == db.effective_components(explicit)
    defaults = (
        {c for c in db.COMPONENTS if c.startswith("core.")}
        if selector == "profiles"
        else set(db.MANDATORY_COMPONENTS)
    )
    assert set(selected) == set(items) | defaults
    assert db.load_profile_checks(ROOT, None, by_name) == db.load_profile_checks(
        ROOT, None, explicit
    )
    for check in db.load_profile_checks(ROOT, None, by_name):
        assert check.component in selected
        assert "full" in check.tiers
    assert db.render_hooks(ROOT, selected) == db.render_hooks(
        ROOT, db.effective_components(explicit)
    )


def test_legacy_defaults_and_explicit_core_agree(project):
    for selector in ({}, {"profiles": []}, {"presets": ["core"]}):
        config = select(project, **selector, components=[], exclude_components=[])
        assert db.canonical_profiles(config) == ["core"]
        assert db.effective_components(config) == [
            c for c in db.COMPONENTS if c.startswith("core.")
        ]


def test_only_preset_users_inherit_new_members(project, monkeypatch):
    pure = select(project, presets=["python"], components=[], exclude_components=[])
    mixed = select(
        project,
        presets=["python"],
        components=["shell.shfmt"],
        exclude_components=["python.pytest"],
    )
    exact = select(project, presets=[], components=["python.ruff"], exclude_components=[])
    assert db.canonical_profiles(exact) == []
    assert db.effective_components(exact) == [*db.MANDATORY_COMPONENTS, "python.ruff"]
    assert db.effective_components(mixed) == [
        *db.MANDATORY_COMPONENTS,
        "shell.shfmt",
        "python.ruff",
        "python.ty",
        "python.uv",
    ]
    assert "python.pytest" in db.effective_components(pure)
    # Simulate the earlier catalog, before the Python preset gained type checking.
    with monkeypatch.context() as old:
        old.setattr(db, "COMPONENTS", tuple(c for c in db.COMPONENTS if c != "python.ty"))
        for config in (pure, mixed, exact):
            assert "ty.toml" not in db.build_desired(project, ROOT, config, None)
    for config in (pure, mixed, exact):
        assert ("ty.toml" in db.build_desired(project, ROOT, config, None)) == (config != exact)
        tasks = [c.key for c in db.load_profile_checks(ROOT, None, config)]
        assert ("python.ty" in tasks) == (config != exact)
        assert ("python.pytest" in tasks) == (config == pure)
    preview = run(project, "sync", "--dry-run")
    assert "Components: core.sync core.taskfile python.ruff" in preview
    assert "Tools: git prek python3 ruff task" in preview
    assert "Destinations: ruff.toml .pre-commit-config.yaml" in preview
    select(
        project,
        presets=["python"],
        components=["shell.shfmt"],
        exclude_components=["python.pytest"],
    )
    run(project, "sync")
    assert (project / "ty.toml").exists() and (project / "ruff.toml").exists()
    hooks = (project / db.HOOK_CONFIG).read_text()
    assert all(f"id: {job}" in hooks for job in ("ruff-check", "ruff-format", "uv-lock", "shfmt"))
    assert "secret-scan" not in hooks
    run(project, "run-check", "dev:check-python-pytest", error="unselected")


@pytest.mark.parametrize(
    ("variables", "error"),
    [
        ({"presets": [], "profiles": []}, "either DEVBASE_PROFILES or DEVBASE_PRESETS"),
        ({"presets": ["not-real"]}, "unknown preset: not-real"),
        ({"presets": None}, "array of strings"),
        ({"presets": [], "exclude_components": ["bad"]}, "unknown component"),
        ({"presets": [], "exclude_components": ["core.sync"]}, "mandatory"),
        ({"profiles": ["unknown"]}, "unknown profile"),
        ({"profiles": "python"}, "array of strings"),
        ({"components": ["bad"]}, "unknown component"),
        ({"profiles": ["typescript", "node"]}, "collision"),
        ({"overrides": {"map": {"excluded_tools": ["ruff"]}}}, "required tool"),
        *[({"exclude_components": [key]}, "mandatory") for key in db.MANDATORY_COMPONENTS],
    ],
)
def test_bad_inputs_before_writes(project, variables, error):
    with pytest.raises(db.DevbaseError, match=error):
        select(project, **variables)
    run(project, "sync", error=error)
    run(project, "check", error=error)
    assert {p.name for p in project.iterdir()} == {".git", db.CONFIG_REL}


def test_preserve_override_across_explicit_refresh(project, tmp_path_factory):
    base = tmp_path_factory.mktemp("base")
    for folder in ("stacks", "templates/hooks"):
        shutil.copytree(ROOT / folder, base / folder)
    (base / "scripts").mkdir()
    shutil.copyfile(ROOT / "scripts/devbase.py", base / "scripts/devbase.py")
    run(project, "setup", base=base)
    path = project / "ruff.toml"
    original = path.read_text()
    assert 'target-version = "py312"' in original
    path.write_text(original.replace("100", "120"))
    commit(project)
    template = base / "stacks/python/files/ruff.toml.tmpl"
    template.write_text(template.read_text().replace("py312", "py313"))
    run(project, "setup", base=base)
    run(project, "check", base=base)
    preview = run(project, "sync", "--dry-run", base=base)
    assert preview.strip() == "UPDATE ruff.toml"
    assert not git(project, "status", "--porcelain")
    assert run(project, "sync", base=base) == preview
    assert "py313" in path.read_text()
    assert b"-line-length = 120" in git(project, "diff")
    before = path.stat()
    assert run(project, "sync", base=base).strip() == "No changes"
    assert path.stat().st_mtime_ns == before.st_mtime_ns
    path.write_text(git(project, "show", "HEAD:ruff.toml").decode().replace("py312", "py313"))
    run(project, "check", base=base)
    run(project, "run-check", "dev:check-python-ruff-check", base=base)
    commit(project)
    assert run(project, "sync", "--dry-run", base=base) == preview
    assert "120" in path.read_text()
    assert not (project / ".devbase").exists()


@pytest.mark.parametrize(
    "kind",
    [
        "unstaged",
        "staged",
        "partial",
        "mode",
        "delete",
        "staged-delete",
        "untracked",
        "ignored",
        "ignored-new",
        "symlink",
        "hardlink",
        "assume",
        "filtered",
    ],
)
def test_conflicts_abort_all_writes_even_with_overwrite(project, kind):
    path = project / "ruff.toml"
    path.write_text("line-length = 120\n")
    if kind not in {"untracked", "ignored", "ignored-new"}:
        commit(project)
    if kind in {"unstaged", "staged", "partial", "assume", "filtered"}:
        if kind == "assume":
            git(project, "update-index", "--assume-unchanged", path.name)
        if kind == "filtered":
            (project / ".gitattributes").write_text("ruff.toml text\n")
            path.write_bytes(b"line-length = 120\r\n")
        else:
            path.write_text("line-length = 130\n")
        if kind in {"staged", "partial"}:
            git(project, "add", path.name)
        if kind == "partial":
            path.write_text("line-length = 120\n")
    if kind.startswith("ignored"):
        (project / ".gitignore").write_text("ruff.toml\n")
    if kind in {"ignored-new", "delete", "staged-delete", "symlink"}:
        path.unlink()
    if kind == "staged-delete":
        git(project, "add", "-u")
    if kind == "symlink":
        path.symlink_to("taskfile.yml")
    if kind == "hardlink":
        os.link(path, project / "other")
    if kind == "mode":
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
    index = git(project, "ls-files", "--stage")
    for extra in (["--dry-run"], ["--resolve", "overwrite"]):
        run(project, "sync", *extra, error="ruff.toml")
        assert not (project / ".editorconfig").exists()
        assert git(project, "ls-files", "--stage") == index


def test_new_files_deselection_and_unrelated_work(project):
    notes = project / "notes"
    notes.write_text("save")
    commit(project)
    notes.write_text("pending")
    preview = run(project, "sync", "--dry-run")
    assert "CREATE ruff.toml" in preview
    assert not (project / "ruff.toml").exists()
    assert run(project, "sync") == preview
    select(project, components=[])
    assert run(project, "sync").strip() == "No changes"
    assert notes.read_text() == "pending" and (project / "ruff.toml").exists()
    assert not git(project, "diff", "--cached")
    run(project, "run-check", "dev:check-python-ruff-check", error="unselected")


def test_custom_settings_are_data(project):
    marker = project / "unexpected"
    pattern = f"$(touch {marker})"
    select(project, overrides={"map": {"paths": {"ruff": ["vendor/**", pattern]}}})
    run(project, "sync")
    path = project / "ruff.toml"
    assert tomllib.loads(path.read_text())["extend-exclude"] == ["vendor/**", pattern]
    assert not marker.exists()
    path.write_text("bad = [")
    run(project, "check", error="ruff.toml")
    path.unlink()
    run(project, "check", error="ruff.toml")


def test_existing_license_requires_explicit_exclusion(project):
    path = project / "LICENSE"
    select(
        project,
        exclude_components=["core.gates"],
        license={"map": {"copyright_holder": "Owner", "copyright_year": "2026"}},
    )
    run(project, "sync")
    assert "2026 Owner" in path.read_text()
    path.write_text("project license")
    commit(project)
    for action in ("setup", "sync"):
        run(project, action, error="LICENSE")
    select(project)
    run(project, "sync")
    assert path.read_text() == "project license"


def test_tool_drift_only_warns(project):
    path = project / "mise.toml"
    for version, prefix in [
        ('{"version": "0.17.8"}', ""),
        ('"1.0.0"', "TOOL_DRIFT"),
        ('"latest"', "TOOL_AMBIGUOUS"),
    ]:
        path.write_text("[tools]\nruff = " + version.replace('":', '" =') + "\n")
        assert [x.split()[0] for x in db._tool_drift_warnings(project, ROOT)] == (
            [prefix] if prefix else []
        )


def test_unknown_token_and_check_metadata_rejected(tmp_path):
    with pytest.raises(db.DevbaseError, match="unknown placeholder"):
        db.render_template("@@BAD@@", "sample", {})
    config = db.validate_config({"devbase": {}})
    folder = tmp_path / "stacks/core"
    folder.mkdir(parents=True)
    with pytest.raises(db.DevbaseError, match="missing profile checks"):
        db.load_profile_checks(tmp_path, None, config)
    content = (ROOT / "stacks/core/checks.toml").read_text()
    for data in (content * 2, content.replace("core.sync", "unknown"), "[invalid"):
        (folder / "checks.toml").write_text(data)
        with pytest.raises(db.DevbaseError):
            db.load_profile_checks(tmp_path, None, config)
