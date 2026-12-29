# Spec Delta

## MODIFIED Requirements

### Requirement: Skill describes the license pack and permissive-only rule

The skill MUST distinguish optional MIT delivery from the actual project grant, the historical
permissive-only policy from advisory reporting on supporting revisions after 0.3.0, and a
successful task from complete analysis. It MUST describe offline tools, use and delivery evidence,
unsupported inputs, retired settings and remaining local policy.

#### Scenario: License policy guidance matches the pack contract

- **WHEN** the skill package is validated for license guidance
- **THEN** it covers core.license, core.license-policy, dev:check-core-license-policy, incomplete
  coverage, dependency and tool usage, project evidence and the legacy migration
- **AND** it never advises replacing a dependency, granting an exception or relicensing solely due to a warning

#### Scenario: License check placement is not weakened

- **WHEN** the skill describes the license policy gate
- **THEN** it keeps the selected report in pre-push and full, outside fast and commit hooks
- **AND** it explains that even confirmed conflicts and scanner errors are advisory through release

#### Scenario: Core license logic is not copied

- **WHEN** the skill package is reviewed for foundation boundaries
- **THEN** it describes core as license-agnostic with generic `@@CONFIG:<path>@@` placeholders and attributes
  the report adapter and template to `packs/licenses/`
