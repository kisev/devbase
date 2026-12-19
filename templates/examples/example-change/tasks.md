# Tasks

## Planning record

- Owned paths: `1.1` owns `src/greeting/__init__.py`, `src/greeting/render.py`, `src/greeting/cli.py`,
  `tests/test_greeting.py`, `pyproject.toml`; `2.1` owns `src/greeting/locale.py`, `tests/test_locale.py`; `3.1` owns
  `README.md`, `docs/greeting.md`.
- Dependencies: `1.1` has none; `2.1` depends on `1.1` (formatting contract); `3.1` depends on `1.1` and `2.1`
  (documents shipped CLI and locale behavior).
- Contract/interface changes: `1.1` adds `format_greeting(name: str, locale: str = "en") -> str` and the
  `python -m greeting <name> [--locale LOCALE]` CLI; `2.1` adds `supported_locales() -> tuple[str, ...]` without
  changing `format_greeting`; `3.1` changes no interface.
- Acceptance tests: `1.1` → `tests/test_greeting.py::GreetingContractTests`; `2.1` →
  `tests/test_locale.py::LocaleLookupTests`; `3.1` → documented examples checked by `README.md`/`docs/greeting.md`
  fixture review and `task fast`.
- Serialization points: `pyproject.toml` is a shared manifest owned by task `1.1`; no other task writes it.
  `README.md` is owned by task `3.1`; no parallel task edits it.
- Parallelism: disabled for this example while `1.1` owns the contract; after `1.1` lands, `2.1` and `3.1` have
  disjoint write sets except for read-only references to the contract, so `3.1` waits only for the documented surface.
- Ceremony: full record (shared example behavior referenced by DevBase planning rules).
- Closeout: `task fast`, `task full` and `openspec validate --all` remain required; advisory
  `openspec-verify-change` (`opsx verify`) runs before archive, fixes CRITICAL findings and records the result; verify is
  not a required task gate or CI step.

## 1. Greeting contract and CLI slice

- [ ] 1.1 Add greeting rendering and the CLI entrypoint

  - Owned paths: `src/greeting/__init__.py`, `src/greeting/render.py`, `src/greeting/cli.py`,
    `tests/test_greeting.py`, `pyproject.toml`
  - Dependencies: none; this task is the contract task for the rest of the change.
  - Contract: adds `greeting.render.format_greeting(name: str, locale: str = "en") -> str` and the CLI
    `python -m greeting <name> [--locale LOCALE]`; rejects an empty name with `ValueError` and exits non-zero from the
    CLI.
  - Acceptance tests: `tests/test_greeting.py::GreetingContractTests` covers the default locale, an explicit locale
    and empty-name rejection.
  - Serialization points: `pyproject.toml` console entrypoint is shared/generated; this task is its single owner for
    the change and no other task writes `pyproject.toml`.
  - Verification: `task fast`; `python3 -m unittest tests.test_greeting -v`.

## 2. Locale behavior slice

- [ ] 2.1 Add locale lookup behind the existing greeting contract

  - Owned paths: `src/greeting/locale.py`, `tests/test_locale.py`
  - Dependencies: `1.1` (consumes the `format_greeting` contract introduced by `1.1`).
  - Contract: adds `greeting.locale.supported_locales() -> tuple[str, ...]` and keeps
    `format_greeting(name: str, locale: str = "en") -> str` unchanged; unknown locale raises `ValueError`.
  - Acceptance tests: `tests/test_locale.py::LocaleLookupTests` covers the supported locale list, an English greeting
    and unknown-locale rejection.
  - Serialization points: none; write set is disjoint from task `1.1` and reads the contract only.
  - Verification: `task fast`; `python3 -m unittest tests.test_locale -v`.

## 3. Documentation slice

- [ ] 3.1 Document the greeting CLI and locale behavior

  - Owned paths: `README.md`, `docs/greeting.md`
  - Dependencies: `1.1`, `2.1` (documents the shipped CLI and locale behavior).
  - Contract: unchanged; documents the CLI flags, exit behavior and supported locales.
  - Acceptance tests: `README.md` and `docs/greeting.md` examples match the CLI contract; checked by `task fast`.
  - Serialization points: `README.md` is owned by task `3.1`; no other task edits it.
  - Verification: `task fast`; `openspec validate --all`.

## Closeout

- Required verification: `task fast`; `task full`; `openspec validate --all`.
- Advisory review: run `openspec-verify-change` (`opsx verify`) before archive, fix CRITICAL findings and record the
  result here; verify is advisory only and does not replace the required verification or operator archive approval. If
  the skill is missing, enable it with `openspec config profile` and `openspec update`.
