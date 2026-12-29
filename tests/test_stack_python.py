"""Python settings and locked tools in customized projects."""

import re
import tomllib

from tests.test_stack_common import ROOT as REPO
from tests.test_stack_common import prepare, task

PYTHON_COMPONENTS = ("python.ruff", "python.ty", "python.uv", "python.pytest")
EXPECTED_PYTHON_CHECKS = {
    "ruff-check": ("python.ruff", "ruff", "ruff check .", ("fast", "full")),
    "ruff-format": ("python.ruff", "ruff", "ruff format --check .", ("fast", "full")),
    "ty": ("python.ty", "ty", "ty check .", ("fast", "full")),
    "uv-lock": ("python.uv", "uv", "uv lock --check", ("fast", "full")),
    "pytest": ("python.pytest", "pytest", "uv run pytest", ("pre-push", "full")),
}
FORBIDDEN_HOOK_WORDS = re.compile(
    r"\b(llm|ocr|openai|anthropic|claude|gpt|genai|generative|tesseract|curl|wget|http|https|ssh|scp)\b",
    re.IGNORECASE,
)


def test_checks_contract_includes_ruff_ty_uv_and_pytest() -> None:
    data = tomllib.loads((REPO / "stacks" / "python" / "checks.toml").read_text(encoding="utf-8"))
    actual = {
        check["id"]: (
            check["component"],
            check["tool"],
            check["command"],
            tuple(check["tiers"]),
        )
        for check in data["checks"]
    }
    assert actual == EXPECTED_PYTHON_CHECKS
    assert {check["component"] for check in data["checks"]} == set(PYTHON_COMPONENTS)
    for check in data["checks"]:
        assert check["description"].strip()
    assert not (REPO / "stacks" / "python" / "profile.toml").exists()
    assert not (REPO / "stacks" / "python" / "components").exists()


def test_uv_hook_snippet_scope_and_pytest_has_no_hook() -> None:
    hook_path = REPO / "templates" / "hooks" / "python.uv.yml"
    assert hook_path.is_file(), "missing python.uv hook snippet"
    text = hook_path.read_text(encoding="utf-8")
    assert FORBIDDEN_HOOK_WORDS.search(text) is None
    assert "@@" not in text
    assert re.search(r"(?m)^\s*(extends|remotes?|includes?):", text) is None
    assert "- id: uv-lock" in text
    assert r"^(pyproject\.toml|uv\.lock)$" in text
    assert "entry: uv lock --check" in text
    assert "{staged_files}" not in text
    assert not (REPO / "templates" / "hooks" / "python.pytest.yml").exists(), (
        "pytest must stay tier-only without a hook snippet"
    )


def test_tool_pins_and_backends_are_consistent(subtests) -> None:
    canonical = tomllib.loads((REPO / "core" / "tools.toml").read_text(encoding="utf-8"))
    mise = tomllib.loads((REPO / "mise.toml").read_text(encoding="utf-8"))
    canonical_tools = canonical["tools"]
    mise_tools = mise["tools"]
    profile_tools = canonical["profile_tools"]["python"]
    assert profile_tools == ["ruff", "ty", "uv", "pipx:pytest"]
    for tool in profile_tools:
        if tool == "pipx:pytest":
            continue
        with subtests.test(tool=tool):
            assert tool in canonical_tools
            assert tool in mise_tools
            assert canonical_tools[tool] == mise_tools[tool]
    assert canonical_tools["uv"] == "0.14.0"
    assert mise_tools["uv"] == "0.14.0"
    assert canonical_tools["pipx:pytest"] == "9.2.0"
    assert "pipx:pytest" not in mise_tools
    lock = tomllib.loads((REPO / "uv.lock").read_text())
    pins = {item["name"]: item["version"] for item in lock["package"]}
    assert pins["pytest"] == canonical_tools["pipx:pytest"]
    assert pins["pytest-xdist"] == "3.9.0"
    assert canonical_tools["ruff"] == "0.17.8"
    assert canonical_tools["ty"] == "1.5.0"


def test_profile_with_project_tests_can_exclude_pytest(tmp_path, monkeypatch):
    project = prepare(tmp_path, monkeypatch, profiles=["python"], exclude=["python.pytest"])
    task(project, "dev:sync")
    ruff = tomllib.loads((project / "ruff.toml").read_text())
    assert ruff["target-version"] == "py312"
    assert ruff["line-length"] == 100
    assert ruff["extend-exclude"] == []
    ty = tomllib.loads((project / "ty.toml").read_text())
    assert ty["environment"]["python-version"] == "3.12"
    assert {"build", "dist", ".venv", "vendor"} <= set(ty["src"]["exclude"])
    assert "unselected" in task(project, "dev:check-python-pytest", fail=True)
    assert not (project / "pyproject.toml").exists()
    assert not (project / "uv.lock").exists()
    hooks = (project / ".pre-commit-config.yaml").read_text()
    assert "name: uv-lock" in hooks and "pytest" not in hooks
    sample = project / "broken.py"
    sample.write_text("print(unknown)\n")
    output = task(project, "dev:check-python-ruff-check", fail=True)
    assert "F821" in output and "broken.py" in output
    assert "gates" not in output


def test_guidance_for_python_projects():
    for path in [
        "stacks/python/README.md",
        "docs/en/reference/stacks.md",
        "docs/ru/reference/stacks.md",
    ]:
        text = (REPO / path).read_text()
        for term in (
            "argparse",
            "pytest-xdist",
            "Poetry",
            "Conda",
            "pip-tools",
            "Black",
            "isort",
            "Flake8",
            "Pylint",
            "mypy",
            "pyright",
        ):
            assert term in text, (path, term)
