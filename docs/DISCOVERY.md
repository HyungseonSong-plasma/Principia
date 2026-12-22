# Phase 3: evidence-driven principle discovery (0.3)

## Principle, not training

The engine does not fit a model to accumulated reviews. It uses explicit,
caller-authored semantics and bounded, traceable logical operations.

1. **Discover evidence.** An explicit role roster and scoped catalog identify
   the required evidence. Discover missing support, distinct source identities,
   unknown context and counterevidence. Verify each supplied source/anchor.
   Collect only applicable local records, subject to a budget. Absence in a
   bounded local catalog does not establish global absence.
2. **Propose a reusable conditional rule.** Given a review mapped to a normative
   expectation, applicable facts and independently observed mismatch, abstract
   the subject only, preserving every applicable premise and the explicit
   scope. The independent observation may not be reused as a factual premise.
   A rule is a hypothesis; the review is not proof of a universal principle.
3. **Validate the proposal.** Execute caller-authored origin, transfer to a
   different subject, in-scope counterexample and regression cases. An
   optional out-of-scope guard must remain excluded. Check exact new expected
   requirements (not simply whether one selected condition passes), introduced
   hard conflicts, and exact regression closure. Case inputs must be distinct.
4. **Preview new findings.** Contrast the baseline audit with the candidate
   added to a temporary rule roster. Report novel candidate findings with
   proof traces. A missing observation is unobserved, not proof of a defect.
5. **Do not activate or patch.** The candidate and test receipt are outputs,
   never automatic production rules. Choosing an active version and applying
   a modification belong to the application and its explicit governance.

The combined entry point is `investigate_review`. It requires an explicit
role mapping for normative evidence, applicable conditions, and measurement;
all cited review evidence must actually have been collected in the appropriate
role and the distinct support set must involve the mapped review basis.
Insufficient, contested, unknown, or incompletely searched evidence blocks
the downstream workflow. The function returns its search, proposal,
validation, and preview receipts.

## Logical implications

`derive_implications` composes two or more previously declared positive rules
by exact shared-pattern substitution and preserves all premises. This yields
reusable logical shortcuts and proof trees. Composition cannot establish new
non-entailed facts. The algorithm conservatively supports a shared subject
variable; it does not pretend to implement arbitrary first-order unification.
The selected rule set and limits determine the search boundary.

## Interfaces

```python
from principia import discover, propose_review, validate_hypothesis
from principia import preview_findings, derive_implications, investigate_review
```

- `discover(roles, initial, catalog, references, root, context, ...)`: catalog
  records carry ID, role, polarity, required scope, evidence ID and explicit
  interpretation. Evidence IDs resolve to `EvidenceRef` pins. Optional
  `required={role: [evidence_ids]}` requests specific anchors, even when roles
  already have support. Receipts distinguish missing roles, distinct-source
  requirements, unresolved scope, counterevidence, duplicate data and budgets.
- `propose_review(review, references, root)`: fields are `id`, `subject`,
  `facts` (concrete same-subject triples), `expected` and `observed` property
  triples (same subject/property, different explicit value), `scope`,
  `normative_evidence_id`, `observation_evidence_id`, one
  `fact_evidence_ids` entry per premise, and `rationale`.
- `validate_hypothesis(proposal, active_rules, cases)`: cases contain `id`,
  `kind` (origin, transfer, counterexample, regression or scope_negative),
  `context`, `facts`, and `expected_new_requirements`. Positive cases must
  require a novel requirement; negative and regression cases require no novel
  requirement. The test suite is supplied independently of the proposal.
- `preview_findings(proposal, facts, observations, context, active_rules)`:
  a conditional preview based on explicitly asserted target facts and
  observations, not certified measurements. Applications should use evidence-
  bound packet validation and independent runtime observation in production.
- `derive_implications(rules, max_steps=4, ...)`: returns bounded proof-bearing
  candidate rules; no active rule mutation.
- `investigate_review(review, initial, catalog, references, root, context, cases,
  active_rules=..., target_facts=..., target_observations=...)` combines the
  above evidence, proposal, validation and preview steps.

## Limits and evaluation

The fixture suite runs synthetic UI control preservation and technical-report
traceability examples, scope-negative cases, missing/modified source anchors,
false positives from over-broad rule premises, multi-hop implications and
regression guards. Manual/GPT interpretation of the normative evidence,
applicability, observed values, and fixture expectations is still required.
Distinct local byte/anchor hashes and declared lineages are not external source
authenticity or scientific independence. Target observation integrity and
integration into real client pipelines are Phase 4 work. Held-back evaluations
using independently authored real tasks are Phase 5 work. No performance
benefit, user-review-free workflow, or universal autonomous discovery is
claimed by these synthetic tests.
