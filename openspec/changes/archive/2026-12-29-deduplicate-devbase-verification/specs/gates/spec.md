# Spec Delta

## ADDED Requirements

### Requirement: Equivalent local verification in DevBase

From the 0.3.0 self-hosted baseline, DevBase MUST run public full on final inputs. Success MAY cover
a local tier only for an identical ordered prefix with equal commands, environment, inputs and failure
semantics. Evidence MUST name synced base, candidate, checks run, skips and covered tiers. Missing
required checks never pass. This rule MUST NOT suppress hooks, CI jobs or consumer gates.

#### Scenario: Equal long tiers

- **WHEN** both local tiers resolve to the same 16 tasks on unchanged inputs and full passes all required checks
- **THEN** one execution of the suite suffices for both and the report labels pre-push as covered
- **AND** the report does not claim that a separate pre-push command ran

#### Scenario: Different paths or uncertain equivalence

- **WHEN** a wrapper changes, a project overrides a task, inputs change or equivalence is uncertain
- **THEN** each affected public entrypoint is exercised and the final full gate must pass on current inputs
- **AND** a failure unique to pre-push blocks acceptance even after a green full

#### Scenario: Interrupted or stale execution

- **WHEN** full was interrupted, failed, used a different checkout or skipped a required check
- **THEN** it provides no successful final coverage and a fresh complete result is required
