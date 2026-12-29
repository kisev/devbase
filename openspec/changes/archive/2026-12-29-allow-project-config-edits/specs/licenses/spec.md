# Spec Delta

## MODIFIED Requirements

### Requirement: Projects default to a fixed MIT license artifact

`core.license` MUST be a non-mandatory, artifact-only component in the `core` preset with no executable check. It MUST
render a fixed canonical MIT `LICENSE` from `packs/licenses/LICENSE.tmpl` using the project Taskfile holder
and year inputs rendered through generic placeholders. Core and the template MUST NOT require or validate a
`spdx` field; the license text is fixed MIT. The managed `LICENSE` MUST follow the existing project license protections.

#### Scenario: Default core selection creates an MIT LICENSE

- **WHEN** a project selects the `core` preset with holder and year in its Taskfile and
  runs `dev:sync`
- **THEN** sync creates `LICENSE` containing the MIT license text with `Copyright (c) <year> <holder>` at the root
- **AND** the delivery is visible in Git without a DevBase state file

#### Scenario: Existing project license is not overwritten

- **WHEN** a project has an unmanaged `LICENSE` file and `core.license` is selected
- **THEN** sync refuses to overwrite it and reports a conflict for `LICENSE`; the project can keep its license by
  excluding `core.license` or explicitly resolve the conflict with overwrite

#### Scenario: License component can be excluded

- **WHEN** a project sets `exclude_components` so that `core.license` is excluded
- **THEN** no `LICENSE` destination, check or gate requirement for `core.license` is materialized or required
