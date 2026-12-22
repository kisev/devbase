# Tasks

## 1. Reviewed Cargo evidence

- [x] 1.1 After required lock support, own `packs/licenses/{license_policy.py,license-policy.toml,README.md}`,
  `tests/test_pack_license.py`, `docs/{en,ru}/{reference/license-policy,how-to/choose-license-policy}.md` and
  `docs/{en,ru}/how-to/bootstrap-project.md`, `templates/bootstrap/tauri-rust-gui/README.md.tmpl` and
  `changelog/{en,ru}.md` together. Add the exact grant and Cargo pairs, document obligations, test conjunctions,
  project denial, unknown versions and ecosystem boundaries. Compare all 377 offline Cargo identities, requiring
  exactly 23 unknowns to become allowed and five MPL denials to remain. Run focused tests, Ruff, mdformat and
  `openspec validate --all`. Serialize patch transfer before manifest refresh and integration gates.

## Evidence

The original and updated `license_policy.py licenses --project evidence --format json` runs used the same
generated Cargo workspace, an empty project configuration and offline metadata. The lock SHA-256 was
`9fb664b89da8358497221e02c06fad8af60b54a25058056663bd743a6d76617d`.
Both reports contained the exact 377 external lock identities and exited 1. Only 23 decisions changed:
18 Unicode grants, one Unicode conjunction and four historical Cargo declarations moved from unknown to allowed.
All 349 previous approvals and five MPL-2.0 denials were unchanged, including their evidence.
The denials were cssparser 0.38.0, cssparser-macros 0.7.1, dtoa-short 0.3.5, option-ext 0.2.0 and selectors 0.41.0.
