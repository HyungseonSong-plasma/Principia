# Principia

**Principle-based, evidence-bounded reasoning.** A small independent Python
library for reusable reasoning; no training, models, network, browser, or domain
dependencies. An application supplies its own source adapters, interpretations,
facts, rules, and independently collected observations.

## 1.0.0: stable API release

| Module | Responsibility |
| --- | --- |
| `contracts` | Structured task, assertions and semantic extraction adapter protocol |
| `identity`, `provenance`, `evidence` | Canonical identities, strict JSON, pinned source/anchor verification |
| `scope` | MATCH / NO_MATCH / UNKNOWN applicability |
| `synthesis` | Join caller-defined evidence roles; preserve gaps, scope uncertainty and counterevidence |
| `reasoning` | Finite positive rule closure, proof traces, conservative rule composition and audit |
| `admission` | Declared positive, negative and regression fixtures for candidate rules |
| `workflow` | Dependency ordering and traceable execution of explicitly supplied handlers |
| `engine` | Evidence-bound structured task evaluation |
| `packet`, `rulepack` | Versioned semantic packet, exact raw-request coverage, typed requirements, scoped active/candidate rule selection |
| `discovery` | Demand-driven scoped local evidence retrieval with counterevidence and explicit budgets |
| `hypothesis` | Review-derived subject-only abstraction, explicit fixture validation, candidate finding preview |
| `implications` | Bounded multi-step proof-bearing logical composition |
| `investigation` | Guarded evidence → hypothesis → validation → preview pipeline |
| `verified_preview` | Evidence-bound candidate findings with validation, roster and policy binding |
| `benchmark` | Sealed check universe, separate truth/prediction receipts, recall/precision/coverage/abstention metrics |

Install locally (Python 3.10+):

```sh
python -m pip install .
python -m unittest discover -s tests -v
python -m examples.two_domains
```

The distribution is named `principia-core`; the Python import is `principia`.
MIT-licensed stable API release. Index publication requires owner authorization. See [release instructions](docs/RELEASE.md).

## Quick start

```python
from principia import rule, audit, compose_rules

rules = [
    rule("P", [("operation", "irreversible")],
         ("principle", "intent_confirmation"), "Irreversible actions need intentional confirmation."),
    rule("R", [("principle", "intent_confirmation")],
         ("requires:confirmation", "present"), "Confirmation is required."),
]
facts = [("delete", "operation", "irreversible")]
observations = [("delete", "confirmation", "absent")]
report = audit(facts, observations, rules)
assert report["findings"][0]["status"] == "mismatch"
candidates = compose_rules(rules)  # outputs candidates, never activates them
```

The low-level audit takes explicitly supplied facts, not verified source truth.
For evidence-bound execution, use `Task`, `Assertion`, `EvidenceRef` and
`evaluate(task, assertions, observations, rules, references, root)`.
Source documents are pinned by SHA-256; each referenced JSON value is separately
pinned by canonical SHA-256. Each assertion has explicit evidence IDs and an
interpretation. An unresolved Task blocks execution. Goal and constraints are
metadata: the application must translate them into rules/acceptance checks;
the library does not interpret natural-language constraints. The versioned JSON semantic packet in v0.2 adds clause-to-fact/requirement
traceability and explicit acceptance mappings. See [Semantic Contract](docs/SEMANTIC_CONTRACT.md).

## Boundaries

- No arbitrary natural-language understanding: the `SemanticExtractor` protocol
  defines an adapter boundary, not a language model implementation.
- No invented or automatically activated domain principle. Composition preserves
  exact antecedents; supported rules are positive and finite. Evidence synthesis
  requires an explicitly supplied pattern/role mapping and is provisional.
- Source hashes prove local integrity, not authenticity or semantic correctness.
  Distinct declared lineages are not proof of independent evidence. Absence of
  counterevidence in the inputs is not proof that no counterexamples exist.
- `unobserved` is different from `mismatch`; no automatic source modification.
- Candidate admission checks **declared** fixtures, not general truth or approval.
  The caller must explicitly choose an active rule roster. Exact regression
  closure is checked for the supplied regression cases only.
- Live retrieval, full decision/alternative scoring, arbitrary profile synthesis,
  semantic mapping validation, evidence-bound production target observation, and client migration remain future work.
- See [Phase 3 discovery contract](docs/DISCOVERY.md) for conditional proposals, bounded search, and validation limits.

## Origin and migration

This foundation extracts domain-independent algorithms from Trends Adaptive
Intelligence v0.9 (identity, strict provenance reads, scope matching,
dependency scheduling and evidence-role synthesis) and FrontReviewer v0.11
(positive triple inference, proof-producing audit and conservative rule
composition). The extracted logic is generalized and guarded; it is not a
drop-in replacement for the full original pipelines. No application data,
private source corpus, mock-ups, profile or production rule packs are included.

The two applications should remain independently testable. Next steps:

1. Versioned semantic packet and scoped rule pack are implemented in v0.2.
   Run comparative fixtures without changing either application's public API.
2. v0.4 integrates narrow adapters using exact baseline checks and negative
   tests; see [Phase 4 integration](docs/INTEGRATIONS.md).
3. v0.3 implements bounded local evidence demands, scoped principle proposals,
   counterexamples and multi-step composition. General decision criteria and live acquisition remain future work.
4. Add adapters for semantic extraction; ensure translations retain original
   intent, limitations and source anchors.

Principia itself must not depend on either application.

See [Development and distribution roadmap](docs/ROADMAP.md) for the phase gates and public development policy.

[Phase 5 evaluation](docs/EVALUATION.md) documents the public reproducible synthetic benchmark and the limits of its evidence.

**License:** MIT. The public source code and docs are licensed as described in [LICENSE](LICENSE); excluded private application data is not part of this distribution.
