"""Isolated synthetic local Git probe for simple unconditional pre-push dispatch.

Writes JSONL to stdout. Redirect to a fresh temporary path; update the saved
change evidence only after reviewing and comparing the output.

Run from the repository root with:

    python3 -I -B openspec/changes/unconditional-push-commands/probe.py
"""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
URL = "https://github.com/kisev/devbase.git"
ENTRY = (
    (ROOT / "templates/bootstrap/_common/lefthook.yml.tmpl")
    .read_text()
    .replace("@@PROJECT_NAME@@", "fixture")
)
BODY = """import json, os, sys
from pathlib import Path
event = {
    "entry": os.environ.get("BODY_NAME", ""),
    "argv": sys.argv[1:],
    "stdin": sys.stdin.buffer.read().decode(),
    "code": int(os.environ.get("BODY_CODE", "0")),
}
with (Path(os.environ["HOME"]) / "push-events").open("a", encoding="utf-8") as stream:
    stream.write(json.dumps(event, ensure_ascii=False) + "\\n")
sys.exit(event["code"])
"""
ZERO = "0" * 40
OUT = []
BASE = None


def emit(**fields):
    line = json.dumps(fields, ensure_ascii=False)
    if BASE is not None:
        line = line.replace(str(BASE), "$PROBE")
    OUT.append(line)
    print(line, flush=True)


def run(cmd, *, cwd, env, ok=True, timeout=60):
    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    if ok and result.returncode:
        raise RuntimeError((cmd, result.returncode, result.stdout[-1000:], result.stderr[-1000:]))
    return result


def git(cwd, env, *args, ok=True):
    return run(["git", *args], cwd=cwd, env=env, ok=ok).stdout.strip()


def make_env(base, home, lefthook):
    home.mkdir(parents=True)
    (home / "tmp").mkdir()
    (home / "bin").mkdir()
    wrapper = home / "bin/lefthook"
    wrapper.write_text(
        f'#!/bin/sh\nprintf "%s\\n" "$*" >> "$HOME/lefthook-calls"\nexec "{lefthook}" "$@"\n'
    )
    wrapper.chmod(0o755)
    return {
        "HOME": str(home),
        "TMPDIR": str(home / "tmp"),
        "XDG_CACHE_HOME": str(home / "cache"),
        "PATH": f"{home / 'bin'}:{os.environ['PATH']}",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": str(home / "config"),
        "GIT_ALLOW_PROTOCOL": "file",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_AUTHOR_NAME": "Fixture",
        "GIT_AUTHOR_EMAIL": "fixture@example.org",
        "GIT_COMMITTER_NAME": "Fixture",
        "GIT_COMMITTER_EMAIL": "fixture@example.org",
        "LC_ALL": "C",
        "NO_COLOR": "1",
    }


def entry_lines(form, name, run_text, extra=()):
    lines = [f"    - name: {name}" if form == "jobs" else f"    {name}:"]
    lines.extend(("      use_stdin: true", "      env:", f"        BODY_NAME: {name}"))
    lines.extend(f"      {line}" for line in extra)
    lines.extend(("      run: >-", f"        {run_text}"))
    return lines


def push_yaml(form, names=("verify",)):
    lines = ["pre-push:", "  commands:" if form == "commands" else "  jobs:"]
    for name in names:
        lines.extend(entry_lines(form, name, "python3 push_body.py {1} {2}", ("tags: local",)))
    return "\n".join(lines) + "\n"


def custom_yaml(form, run_text):
    lines = ["pre-push:", "  commands:" if form == "commands" else "  jobs:"]
    lines.extend(entry_lines(form, "verify", run_text, ("tags: local",)))
    return "\n".join(lines) + "\n"


def setup_project(base, upstream, form, local="", label=None):
    key = label or form
    home = base / key / "home"
    project = base / key / "project"
    sink = base / key / "local sink.git"
    project.mkdir(parents=True)
    env = make_env(base, home, shutil.which("lefthook"))
    git(project, env, "init", "-qb", "main")
    (project / "taskfile.yml").write_text(
        "version: '3'\nincludes:\n  devbase:\n"
        f"    taskfile: {URL}//remote/taskfile.yml?ref=main\n"
        "    flatten: true\n"
    )
    (project / "lefthook.yml").write_text(ENTRY + push_yaml(form))
    (project / "push_body.py").write_text(BODY)
    if local:
        (project / "lefthook-local.yml").write_text(local)
    state = project / ".devbase"
    state.mkdir()
    (state / "config.toml").write_text(
        '[devbase]\ncomponents = ["shell.shfmt"]\n'
        'exclude_components = ["core.lefthook", "core.license"]\n'
    )
    setup_env = env | {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": f"url.{upstream.as_uri()}.insteadOf",
        "GIT_CONFIG_VALUE_0": URL,
    }
    run(["task", "-y", "dev:setup"], cwd=project, env=setup_env)
    git(project, env, "add", ".")
    git(project, env, "commit", "--no-verify", "-qm", "test: seed")
    git(base, env, "init", "-q", "--bare", "-b", "main", str(sink))
    git(project, env, "remote", "add", "origin", str(sink))
    return env, home, project, sink


def read_events(home):
    path = home / "push-events"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def read_calls(home):
    path = home / "lefthook-calls"
    return path.read_text().splitlines() if path.exists() else []


def snapshot_refs(sink, env):
    text = git(sink, env, "for-each-ref", "--format=%(refname) %(objectname)")
    return dict(line.split(maxsplit=1) for line in text.splitlines())


def clear(home):
    for name in ("push-events", "lefthook-calls", "shell-calls"):
        (home / name).unlink(missing_ok=True)


def record(
    case,
    *,
    transport,
    env,
    home,
    project,
    sink,
    cmd,
    code,
    expect_rc,
    expect_entries,
    expect_stdin,
    expect_argv,
    expect_ref_changes=None,
    expect_shell=None,
):
    before = snapshot_refs(sink, env)
    clear(home)
    result = run(cmd, cwd=project, env=env | {"BODY_CODE": str(code)}, ok=False)
    after = snapshot_refs(sink, env)
    events = read_events(home)
    calls = read_calls(home)
    runs = [line for line in calls if line.startswith("run pre-push")]
    assert result.returncode == expect_rc, (case, result.returncode, result.stderr)
    assert len(runs) == 1, (case, runs, result.stderr)
    assert [event["entry"] for event in events] == list(expect_entries), (case, events)
    for event in events:
        want_stdin = (
            expect_stdin[event["entry"]] if isinstance(expect_stdin, dict) else expect_stdin
        )
        assert event["code"] == code, (case, event)
        assert event["argv"] == expect_argv, (case, event, expect_argv)
        assert event["stdin"] == want_stdin, (case, event, want_stdin)
    expected_after = dict(before)
    for ref, oid in (expect_ref_changes or {}).items():
        if oid is None:
            expected_after.pop(ref, None)
        else:
            expected_after[ref] = oid
    assert after == expected_after, (case, before, after, expected_after)
    if expect_shell is not None:
        shell = home / "shell-calls"
        actual = shell.read_text() if shell.exists() else None
        assert actual == expect_shell, (case, actual, expect_shell)
    emit(
        case=case,
        transport=transport,
        code=code,
        rc=result.returncode,
        lefthook_runs=len(runs),
        events=events,
        refs_before=before,
        refs_after=after,
    )
    return events


def support_probe(base, upstream, form):
    env, home, project, sink = setup_project(base, upstream, form)
    sink_url = str(sink)
    argv = ["origin", sink_url]
    clear(home)
    run(["git", "push", "-q", "-u", "origin", "main"], cwd=project, env=env | {"BODY_CODE": "0"})
    initial = read_events(home)
    assert len(initial) == 1 and initial[0]["argv"] == argv, initial
    head = git(project, env, "rev-parse", "HEAD")
    clear(home)

    def push_case(
        case,
        args,
        code,
        expect_rc,
        expect_entries,
        expect_stdin,
        expect_ref_changes=None,
    ):
        return record(
            f"{form}:{case}",
            transport="git-push",
            env=env,
            home=home,
            project=project,
            sink=sink,
            cmd=["git", "push", "-q", *args],
            code=code,
            expect_rc=expect_rc,
            expect_entries=expect_entries,
            expect_stdin=expect_stdin,
            expect_argv=argv,
            expect_ref_changes=expect_ref_changes,
        )

    push_case("empty-input", ["origin", "main"], 0, 0, ["verify"], "")

    refs = base / form / "equal-refs"
    equal = f"refs/heads/main {head} refs/heads/main {head}\n"
    refs.write_text(equal)
    record(
        f"{form}:equal-upstream",
        transport="git-hook-run",
        env=env,
        home=home,
        project=project,
        sink=sink,
        cmd=["git", "hook", "run", f"--to-stdin={refs}", "pre-push", "--", "origin", sink_url],
        code=42,
        expect_rc=1,
        expect_entries=["verify"],
        expect_stdin=equal,
        expect_argv=argv,
        expect_ref_changes={},
    )

    branch = f"refs/heads/{form}-new"
    new_stdin = f"refs/heads/main {head} {branch} {ZERO}\n"
    push_case(
        "new-ref-reject", ["origin", f"main:{branch}"], 42, 1, ["verify"], new_stdin, {branch: None}
    )
    push_case(
        "new-ref-allow", ["origin", f"main:{branch}"], 0, 0, ["verify"], new_stdin, {branch: head}
    )

    run(
        ["git", "commit", "--allow-empty", "--no-verify", "-qm", "test: empty ahead"],
        cwd=project,
        env=env,
    )
    ahead = git(project, env, "rev-parse", "HEAD")
    ahead_stdin = f"refs/heads/main {ahead} refs/heads/main {head}\n"
    push_case(
        "empty-commit-reject",
        ["origin", "main"],
        42,
        1,
        ["verify"],
        ahead_stdin,
        {"refs/heads/main": head},
    )
    push_case(
        "empty-commit-allow",
        ["origin", "main"],
        0,
        0,
        ["verify"],
        ahead_stdin,
        {"refs/heads/main": ahead},
    )

    multi_a, multi_b = f"refs/heads/{form}-multi-a", f"refs/heads/{form}-multi-b"
    multi_stdin = (
        f"refs/heads/main {ahead} {multi_a} {ZERO}\nrefs/heads/main {ahead} {multi_b} {ZERO}\n"
    )
    push_case(
        "multiple-reject",
        ["origin", f"main:{multi_a}", f"main:{multi_b}"],
        42,
        1,
        ["verify"],
        multi_stdin,
        {multi_a: None, multi_b: None},
    )
    push_case(
        "multiple-allow",
        ["origin", f"main:{multi_a}", f"main:{multi_b}"],
        0,
        0,
        ["verify"],
        multi_stdin,
        {multi_a: ahead, multi_b: ahead},
    )

    delete_branch = f"refs/heads/{form}-delete"
    delete_prepare_stdin = f"refs/heads/main {ahead} {delete_branch} {ZERO}\n"
    delete_stdin = f"(delete) {ZERO} {delete_branch} {ahead}\n"
    push_case(
        "delete-prepare",
        ["origin", "main:" + delete_branch],
        0,
        0,
        ["verify"],
        delete_prepare_stdin,
        {delete_branch: ahead},
    )
    push_case(
        "delete-reject",
        ["origin", ":" + delete_branch],
        42,
        1,
        ["verify"],
        delete_stdin,
        {},
    )
    push_case(
        "delete-allow",
        ["origin", ":" + delete_branch],
        0,
        0,
        ["verify"],
        delete_stdin,
        {delete_branch: None},
    )

    (project / "lefthook.yml").write_text(ENTRY + push_yaml(form, ("zeta", "alpha")))
    order_branch = f"refs/heads/{form}-order"
    order_stdin = f"refs/heads/main {ahead} {order_branch} {ZERO}\n"
    order = ["zeta", "alpha"] if form == "jobs" else ["alpha", "zeta"]
    record(
        f"{form}:order",
        transport="git-push",
        env=env,
        home=home,
        project=project,
        sink=sink,
        cmd=["git", "push", "-q", "origin", "main:" + order_branch],
        code=0,
        expect_rc=0,
        expect_entries=order,
        expect_stdin=order_stdin,
        expect_argv=argv,
        expect_ref_changes={order_branch: ahead},
    )

    shell_run = 'echo "${profiles:-prod}" >> "$HOME/shell-calls" && python3 push_body.py {1} {2}'
    (project / "lefthook.yml").write_text(ENTRY + custom_yaml(form, shell_run))
    shell_branch = f"refs/heads/{form}-shell"
    shell_stdin = f"refs/heads/main {ahead} {shell_branch} {ZERO}\n"
    record(
        f"{form}:shell-parameter-reject",
        transport="git-push",
        env=env,
        home=home,
        project=project,
        sink=sink,
        cmd=["git", "push", "-q", "origin", "main:" + shell_branch],
        code=42,
        expect_rc=1,
        expect_entries=["verify"],
        expect_stdin=shell_stdin,
        expect_argv=argv,
        expect_ref_changes={shell_branch: None},
        expect_shell="prod\n",
    )

    template_run = 'echo "${push_files}" >> "$HOME/shell-calls" && python3 push_body.py {1} {2}'
    (project / "lefthook.yml").write_text(ENTRY + custom_yaml(form, template_run))
    template_branch = f"refs/heads/{form}-template"
    template_stdin = f"refs/heads/main {ahead} {template_branch} {ZERO}\n"
    record(
        f"{form}:file-template-native",
        transport="git-push",
        env=env,
        home=home,
        project=project,
        sink=sink,
        cmd=["git", "push", "-q", "origin", "main:" + template_branch],
        code=0,
        expect_rc=0,
        expect_entries=[],
        expect_stdin=template_stdin,
        expect_argv=argv,
        expect_ref_changes={template_branch: ahead},
    )


def personal_probe(base, upstream):
    local = (
        "pre-push:\n  jobs:\n    - name: personal\n      glob: '*.rs'\n"
        "      env:\n        BODY_NAME: personal\n"
        "      run: python3 push_body.py {1} {2}\n"
    )
    env, home, project, sink = setup_project(base, upstream, "jobs", local, label="personal")
    sink_url = str(sink)
    argv = ["origin", sink_url]
    clear(home)
    run(["git", "push", "-q", "-u", "origin", "main"], cwd=project, env=env | {"BODY_CODE": "0"})
    head = git(project, env, "rev-parse", "HEAD")
    clear(home)
    record(
        "personal:empty-input",
        transport="git-push",
        env=env,
        home=home,
        project=project,
        sink=sink,
        cmd=["git", "push", "-q", "origin", "main"],
        code=0,
        expect_rc=0,
        expect_entries=[],
        expect_stdin="",
        expect_argv=argv,
        expect_ref_changes={},
    )
    (project / "sample.txt").write_text("text\n")
    git(project, env, "add", "sample.txt")
    git(project, env, "commit", "--no-verify", "-qm", "test: text")
    next_head = git(project, env, "rev-parse", "HEAD")
    record(
        "personal:glob-unmatched",
        transport="git-push",
        env=env,
        home=home,
        project=project,
        sink=sink,
        cmd=["git", "push", "-q", "origin", "main"],
        code=0,
        expect_rc=0,
        expect_entries=["verify"],
        expect_stdin=f"refs/heads/main {next_head} refs/heads/main {head}\n",
        expect_argv=argv,
        expect_ref_changes={"refs/heads/main": next_head},
    )
    head = next_head
    (project / "sample.rs").write_text("fn main() {}\n")
    git(project, env, "add", "sample.rs")
    git(project, env, "commit", "--no-verify", "-qm", "test: rust")
    next_head = git(project, env, "rev-parse", "HEAD")
    record(
        "personal:glob-matched",
        transport="git-push",
        env=env,
        home=home,
        project=project,
        sink=sink,
        cmd=["git", "push", "-q", "origin", "main"],
        code=0,
        expect_rc=0,
        expect_entries=["verify", "personal"],
        expect_stdin={
            "verify": f"refs/heads/main {next_head} refs/heads/main {head}\n",
            "personal": "",
        },
        expect_argv=argv,
        expect_ref_changes={"refs/heads/main": next_head},
    )


def main():
    global BASE
    with tempfile.TemporaryDirectory(prefix="devbase-push-probe-") as tmp:
        base = Path(tmp)
        BASE = base
        upstream = base / "upstream"
        upstream.mkdir()
        for name in ("remote", "scripts", "core", "templates/hooks", "stacks", "packs/licenses"):
            shutil.copytree(
                ROOT / name, upstream / name, ignore=shutil.ignore_patterns("__pycache__")
            )
        env = make_env(base, base / "upstream-home", shutil.which("lefthook"))
        git(upstream, env, "init", "-qb", "main")
        git(upstream, env, "add", ".")
        git(upstream, env, "commit", "-qm", "test: synthetic upstream")
        for form in ("jobs", "commands"):
            support_probe(base, upstream, form)
        personal_probe(base, upstream)


if __name__ == "__main__":
    main()
