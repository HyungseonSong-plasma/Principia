# Engineering and distribution roadmap

Principia is an evidence-bounded, domain-neutral reasoning engine. The public
repository is the reusable foundation, not a training corpus.

## Development gates

| Phase | Target | Exit evidence |
|---|---|---|
| 1 / 0.1 | Independent core | Core tests; extraction compatibility proof |
| 2 / 0.2 | Versioned semantic contracts | Strict packet schema, loss/ambiguity detection, evidence-bound requirements and observations, cross-domain fixtures |
| 3 / 0.3 | Generalizable discovery | Explicit evidence demands and scoped hypothesis/counterexample tests; candidate-only generation; no unsupported global claims |
| 4 / 0.4 | Client integration | FrontReviewer and Trends adapters, exact baseline replay, independent negative cases; no copied rule packs in core |
| 5 / 0.5 | Independent problem discovery | Blinded/held-back task variants, cross-domain evaluation, baseline comparisons, false positives/misses/unknowns, reproducible reports |
| 6 / 1.0 candidate | Packaging and release | Versioned public API, installation from release tag, clean-environment wheel/sdist tests, documentation, ownership/licensing and publication review |

A phase is not complete just because the module exists. Its exit evidence must
be measured on the declared scope. Passing a synthetic fixture cannot establish
general correctness, autonomous understanding, or actual time saved.

## Proposed distribution boundary (not a license or an announcement)

- Public core: versioned contracts and interfaces, provenance, scoped logic,
  conservative composition, technical validation and basic workflow.
- Potential commercial extensions: advanced evidence acquisition, new
  principle proposal/validation workflows, autonomous remediation, enterprise
  integration and support. Keep unpublished implementation and project data
  outside the public repository until the owner approves the release scope.
- Client adapters own domain mapping. Do not publish private reference
  documents, screenshots, application mock-ups, credentials or corpora.
- Package names and paid features are provisional. No production price,
  commercial terms, license grant or PyPI publication is decided here.
  Check ownership, upstream rights, licensing and name availability before
  public release. Public repository visibility is not itself a license.

Clients should depend on pinned releases rather than copy source files.
A proprietary extension should use public interfaces rather than require
the public core to import the extension.
