# License evidence

## ADDED Requirements

### Requirement: Required external evidence by owner

The synced base revision MUST require external inventory for each explicitly required lock.
Automatic discovery and unconfigured empty-lock semantics MUST remain unchanged.

#### Scenario: Populated sibling

- **WHEN** a listed lock is empty or local-only and another has external packages
- **THEN** the check fails naming each empty path in text and JSON

### Requirement: Verified colorama grant

The synced pack MUST recognize BSD-3-Clause for colorama 0.4.6 without License or License-Expression
only with the exact BSD classifier, declared LICENSE.txt and reviewed licenses/LICENSE.txt verified
by installed RECORD or a locked wheel hash.

#### Scenario: Four Windows dependencies

- **WHEN** four owners supply the reviewed evidence
- **THEN** each receives a separate BSD-3-Clause decision with proof

#### Scenario: Changed notice

- **WHEN** one grant is truncated or evidence conflicts
- **THEN** the recognition rule grants no license for that record

### Requirement: Distinct wheel failures

The synced pack MUST distinguish malformed wheel records, absent lock records and uncached files
for every unresolved version while retaining marker diagnostics.

#### Scenario: Unavailable targets

- **WHEN** one target lacks wheel records and another lacks cached files
- **THEN** both identities fail inventory with distinct reasons
