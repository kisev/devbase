# Design

## Context

At `8b3f5cf` the root Taskfile and explicit arrays disagree on order. Measurement supports compact
prefixes after `measure-compact-tiers-once`.

## Goals / Non-Goals

Share one order without changing project overrides, generated templates or the merge requirement.

## Decisions

Delegate each root command to its matching offline `dev:` task. Keep only leaf tasks in `required`.
Map the two local core wrappers explicitly and infer generated checks. Preserve direct `dev:check`.
Use no network, receipts or cross-command reuse. Shared measurements cannot certify independent gates.

## Risks / Trade-offs

Direct mapped tiers change failure order. Invalid gates can stop dispatch before the first leaf.
Test direct diagnostics, real Task resolution and bounded execution with harmless leaves.
