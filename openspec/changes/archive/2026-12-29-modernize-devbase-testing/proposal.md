# Proposal

## Why

At `373ac18`, DevBase spent 298.366 of 317.85 seconds in 484 sequential tests during
`task full`. The Python starter also excludes pytest, so contributors learn a different
test workflow from the one the Python stack recommends.

## What Changes

- **BREAKING** Replace unittest discovery and TestCase suites in DevBase and the Python
  starter with native pytest tests. Supply pytest and pytest-xdist as locked development
  dependencies through uv in both projects. Prepare them before offline execution.
- Keep Task as the entry point. Run tests in parallel by default with a serial debugging
  option. Reduce repeated subprocess work while retaining behavioral coverage.
- Target a complete local DevBase `task full` in 60 seconds on the reference machine.
  Measure the whole gate and report any shortfall. No time-based CI failure.
- Apply before `allow-project-config-edits`. That change carries the same testing
  behavior into the root Taskfile selection model.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gates` — DevBase test execution, isolation, failure propagation and timing evidence.
- `bootstrap` — Python starter, offline smoke tests and runnable documentation.
- `stacks` — Python check selection and project-local test dependency ownership.
- `ci` — prepare the locked environment before offline test execution.
- `docs-site`, `tauri`, `skill` — migrate DevBase's offline contract tests to pytest.

## Impact

Changes DevBase tests, development dependencies, Task and CI preparation, Python
scaffolding, documentation and examples. The renderer and generated CLI keep their
standard-library runtime. Existing projects retain their test choices. Excludes automatic
consumer migration, unrelated template changes, new hooks, a custom runner, reduced
gates and release work.
