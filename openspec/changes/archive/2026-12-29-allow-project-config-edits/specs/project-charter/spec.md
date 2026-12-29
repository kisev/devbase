# Spec Delta

## MODIFIED Requirements

### Requirement: Project ownership of delivered configuration

The charter MUST describe a Task include as the entry point for installation and updates.
The project owns editable settings at native paths. Git retains prior versions without a manifest.
A person or agent reviews the update in Git, reconciles customizations and checks the result. A local
difference alone MUST NOT be a failure
in the target model. Delivery MUST preserve work that Git cannot recover.

#### Scenario: A project customizes line length

- **WHEN** a project uses 120 columns and an updated Ruff template changes the Python target
- **THEN** the example retains 120 columns while taking the new target through review
- **AND** setup and checks preserve the reconciled file, while another explicit refresh may reoffer defaults
- **AND** required project checks and verification of executable inputs remain in force

#### Scenario: Git does not cover every destination

- **WHEN** an update adds a file or encounters uncommitted, untracked or ignored work at a destination
- **THEN** the example identifies new paths alongside the Git diff and protects existing work before writing
- **AND** it does not prescribe blanket forced overwrite
