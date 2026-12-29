# Design

## Context

At `0407fe2` expansion loses declaration provenance. CI uploads schema 1 JSON after full.

## Goals / Non-Goals

Observe compact boundaries once. Preserve public tasks, independent arrays and CI.

## Decisions

Retain the declaration type in memory after parsing. Avoid rereading TOML and guessing
from matching names. Measure offline launches sequentially, snapshot cumulative wall
time at each boundary and retain the first error. Keep JSON fields additive. Reusing
outcomes by name could reorder checks or hide side effects. Network fallback and
replacing mandatory gates with measurement would violate the existing contracts.

## Risks / Trade-offs

Shared prefixes see one cache history. Label them and distinguish diagnostic work after
failure from fail-fast execution. Require fresh evidence if inputs change.
