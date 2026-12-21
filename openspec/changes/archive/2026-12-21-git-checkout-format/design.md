# Design

## Context

Temporary Task and CI repositories currently inherit the client default before fetching the selected upstream.

## Goals / Non-Goals

Support both object formats, retain cleanup and exact provenance, and leave the consumer and global settings intact.
No release or changes to existing consumers.

## Decisions

Use shallow `git clone --branch` for named branches and tags. Git negotiates the format within the clone,
avoiding a second network request for discovery. Distinguish the raw SHA include by URL.
For raw pins and CI, initialize explicitly with `--object-format=sha1` for 40 digits or `sha256` for 64,
fetch the exact validated commit and compare HEAD before use. Preserve CI cache identity and strict validation.
Reject forcing a global hash default because that breaks the other format. Never retry a pin as a branch.

## Risks / Trade-offs

Requires Git with SHA-256 support for SHA-256 sources. Test offline with two upstream formats, a clean
consumer and a mismatched pin. Test public access separately from the offline suite.
