# Design

## Context

The third pilot reported three identical normalized wrapper digests starting with `16c06f23`.
A fresh Linux x86-64 mise installation of Lefthook 2.3.3 reproduced `98368b7a`, the reviewed
template at `d3c67ea`. The report provides no complete alternate template for independent review.
Both pilots reported incompatible live worktrees. One also reported an old shared remote checkout.

## Goals / Non-Goals

Separate these refusal reasons and give owners a safe way forward. Preserve the stock matcher,
approval, backup and offline verification contracts. Leave staged dispatch and policy untouched.

## Decisions

Use the same setup-only candidate check for early pre-commit validation and configured wrappers.
Reject unknown bytes, links and unsafe modes before replacing any hook. Keep path diagnostics
free of script contents. Compare both sides of the shared input check for linked files.
Retain the existing checkout refusal and recommend an independent clone.

Require complete source review and independent reproduction before adding any template.
Neither a reported digest, version, path nor an online lookup establishes ownership.
Put the update sequence in the existing skill so it remains available without extra tools.

## Risks / Trade-offs

Setup reports the first blocker. A successful independent rehearsal cannot authorize shared writes.
Preview can prepare runtime and cache files. Owners must stop other Git operations during migration.
