# Remote compatibility checks

The pilot used DevBase `c21e842d5a57af45267e1d4e664600650b2ee293c7c0554965786c847bb9288f`.
Local reproductions used disposable consumers, a file-only Git mirror, private caches and loopback HTTP.

## Git and Task 3.55.0

- With `GIT_DIR` pointing at the consumer, `task --list-all` exited 1 with `invalid ref: "main"`.
  The documented shell function passed `git hook run pre-push` with explicit Git bindings and
  preserved the calling shell's index setting.
- Before the fix, `test_sha` failed with a missing engine in the temporary checkout (SHA-1) or
  `attempt to reinitialize repository with different hash` (SHA-256). The regression uses HTTP to
  reach the task body independently of Task's Git include loader. It checks the exact manifest SHA,
  consumer HEAD and staged index bytes after setup.
- In one shared disposable cache, five of eight simultaneous `task --list-all` processes failed
  with missing files or Git directory errors. Three subsequent serial runs succeeded. The failure
  count depends on timing. This command resolves the include without executing any DevBase task.
- With a reviewed checksum on `main`, `task dev:check` returned 0. Changing only an include comment
  produced exit 111 and a checksum mismatch. Reviewing and pinning the new digest restored exit 0.

## Zizmor 1.33.1

Run `zizmor --offline --format plain --no-progress --color never -` on a minimal push workflow
with `contents: read`. Test `kisev/devbase/.github/actions/devbase-setup` as a step and
`kisev/devbase/.github/workflows/devbase-full.yml` as a job separately. Both returned 14 with
`unpinned-uses` at the pilot commit. Both returned 0 with a synthetic 40-digit hexadecimal ref.
This tests local parsing only. No GitHub workflow ran.

## Focused verification

`mise exec -- python3 -m unittest discover -s tests -p test_remote_includes.py` passed 12 of 14
tests in 24.947 s. Both `test_existing` cases failed on Ruff SIM102 in the concurrently changing
license pack. After the pack correction, the same command with `-k test_existing` passed both
cases in 8.359 s. The final `pre-push` and `full` runs each passed all 376 tests, including
these cases in both object formats. See `docs/{en,ru}/reference/baseline.md` for timings.

## Verification report: pilot-remote-compatibility

| Dimension | Result |
| --- | --- |
| Completeness | 4/4 tasks, 2 added requirements |
| Correctness | 2/2 requirements, 4/4 scenarios |
| Coherence | Native includes, staged index and caller boundary preserved |

`remote/taskfile.yml:12` clears repository bindings before source access. `tests/test_remote_includes.py:287`
and `:304` exercise the documented hook and loaded task independently. `:257` checks the checksum change.
The cache and zizmor experiments above verify the limits documented in both `how-to/adopt-components.md`
and `how-to/configure-ci.md` locales. No scanner suppression or new gate was introduced.

No critical issues, warnings or suggestions. All advisory checks passed. No archive performed.
