# Profiles Specification (delta)

## Purpose

Lets consuming repositories compose the shared DevBase baseline from named profiles and components while keeping
project-specific exceptions explicit and reviewable. This MODIFIED delta matches the foundation requirement names and
adds the thin license components and their check contract.

## MODIFIED Requirements

### Requirement: Templates and checks are independently selectable components

Each profile MUST be composed of named components that bundle a template artifact, its executable checks or both.
A consuming project MUST be able to select profile presets and/or individual components and exclude non-mandatory
components in `.devbase/config.toml`. Unselected components MUST NOT materialize artifacts, hook jobs or generated
check tasks. Mandatory runtime components MUST NOT be excludable. The `core` preset MUST include non-mandatory
`core.license` (artifact-only MIT `LICENSE` rendered from `packs/licenses/LICENSE.tmpl`) and `core.license-policy`
(check-only; no artifact beyond its synced pack files and no hook). Both license components MUST be thin catalog
descriptors pointing at `packs/licenses/` files, MUST be excludable, and MUST NOT cause core to import or validate
license domain logic.

#### Scenario: Single component is attached

- **WHEN** a project selects only the `core` preset and one optional component
- **THEN** sync materializes the core artifacts plus only that component's artifacts, generates only its selected check
  tasks and hook jobs, and produces no other profile artifacts

#### Scenario: Profile preset is equivalent to its components

- **WHEN** a project selects a profile preset whose components are selected explicitly instead
- **THEN** it receives the same artifacts, checks and hook jobs

#### Scenario: Component exclusion is explicit and safe

- **WHEN** a project excludes `core.license` or `core.license-policy` from the `core` preset
- **THEN** the excluded component's `LICENSE` destination or license check task and gate requirement are omitted while
  the other core components remain; excluding a mandatory runtime component fails before writing any file

#### Scenario: DevBase dogfoods component selection

- **WHEN** DevBase itself syncs its managed files
- **THEN** its `.devbase/config.toml` selects only the components it uses, its license pack files are managed outputs
  recorded in the manifest, and its materialized root configs are managed files rather than template sources

### Requirement: Profiles define executable check contracts

Each profile MUST declare the required checks it provides, how they execute and their verification tiers. Every
required profile check MUST be mapped to at least one tier and to `full`. Configuration-only adoption that never
invokes a selected tool is not a valid profile gate. For the core license pack, `core.license` is artifact-only and has
no check, while `core.license-policy` declares check `license-policy` in `stacks/core/checks.toml` with tiers
`["pre-push", "full"]` only and command
`python3 .devbase/packs/licenses/license_policy.py licenses --project .`.

#### Scenario: Python profile includes its declared checks

- **WHEN** a project selects the Python profile and it declares lint, format and type checks
- **THEN** the generated gate mapping contains executable invocations for each declared check, and `full` runs all of
  them

#### Scenario: Rust profile cannot omit clippy

- **WHEN** a Rust profile declares lint coverage
- **THEN** the generated gate mapping includes a clippy invocation rather than only rustfmt configuration

#### Scenario: License policy check contract is pre-push/full only

- **WHEN** `core.license-policy` is selected and sync renders its check contract
- **THEN** generated task `dev:check-core-license-policy` runs the synced pack CLI in `pre-push` and `full`, is absent
  from `fast`, and has no staged hook job

#### Scenario: Profile check missing from full is rejected

- **WHEN** a project mapping omits a required check supplied by a selected profile or component
- **THEN** gate validation fails and names the missing profile or component check
