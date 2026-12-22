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

## Public development policy

- Develop the entire general-purpose Principia engine in this public repository,
  including evidence discovery, principle proposal, counterexample checks,
  autonomous improvement infrastructure and packaging. No planned paid-only
  engine split.
- Client applications own domain mappings. Never publish private reference
  documents, screenshots, QPX mock-ups, credentials, or private corpora.
  Synthetic examples and reusable generic algorithms are public.
- Release review still checks intellectual property, upstream rights, package
  name availability and the selected open-source license. The owner selected MIT for the public engine;
  excluded private data and third-party rights are not included.
- No PyPI upload, release license, or external service deployment is authorized
  merely by this roadmap.

Clients should depend on pinned public releases rather than copy source files.
