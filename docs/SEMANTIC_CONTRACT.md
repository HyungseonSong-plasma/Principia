# Semantic packet 0.2

The application/GPT interprets language; the core checks and uses an explicit,
versioned representation. This contract does not certify the correctness of
the interpretation. It rejects omitted original text, broken references,
contradictory mappings and unresolved scopes rather than guessing.

## Packet

```json
{
  "schema": "principia.semantic-packet/0.2",
  "task": {"id": "demo", "request": "Review. Cite."},
  "clauses": [
    {"id": "g", "kind": "goal", "span": [0, 7], "text": "Review.",
      "intent": "review claims", "fact_ids": [], "requirement_ids": ["r"]},
    {"id": "c", "kind": "constraint", "span": [8, 13], "text": "Cite.",
      "intent": "cite the claim", "fact_ids": [], "requirement_ids": ["r"]}
  ],
  "facts": [],
  "observations": [],
  "requirements": [
    {"id": "r", "triple": ["claim", "citation", "present"], "strength": "hard",
      "clause_ids": ["g", "c"], "interpretation": "one claim needs a citation"}
  ],
  "evidence": []
}
```

This **synthetic** example yields an unobserved requirement, not proof of a missing
citation. A real adapter must identify the relevant objects and observe their
properties independently.

- Spans are zero-based half-open Unicode code-point ranges in the exact raw
  request. Non-whitespace characters must be covered once. Each clause has the
  exact original substring plus the caller's interpretation.
- A goal and a hard constraint map to hard requirements. A preference maps to
  preference requirements, not hard requirements. Context maps to evidence-bound
  facts. Unknown clauses are explicit and block execution.
- A fact or observation is a record of `id`, `triple`, `evidence_ids` and
  `interpretation`. Observations are not inference premises. A requirement
  is an explicit clause mapping or a rule-derived obligation, not supplied as a
  fact. Triple values are literal strings, not numeric tolerances, logical
  negation or ontology objects.
- Evidence records contain `id`, `path`, `source_sha256`, `pointer`,
  `value_sha256`, `lineage`, `limit`. Paths are relative to a caller-selected
  local root. Exact JSON pointers and pins are validated. Identical source
  bytes cannot serve both declared facts and independent observations. This is
  a conservative anti-self-certification check, not authentication or proof of
  statistical independence.
- Explicit requirements and rule-derived requirements are checked with the
  same observation roster. Incompatible hard expectations are exposed as
  conflicts; missing data is distinguished from mismatch. A preference failure
  is reported without automatically failing hard requirements.
- Coverage is a structural check: an incorrectly classified complete clause
  can still pass structural validation. A reviewer or independent semantic
  adapter must test the interpretations, coverage of real objects, and rules.
  No free-text GPT generation is included.

```python
from principia import read_packet, evaluate_packet
packet = read_packet(json_text)
report = evaluate_packet(packet, trusted_active_rules, source_root)
```

## Rule pack

The optional application-owned roster is a separate `principia.rule-pack/0.2`
object: `schema`, `id`, `version`, `rules`. Every rule includes its ID,
premise triples, conclusion triple, rationale, explicit active/candidate/retired
state, context requirements and declared basis references. A rule proposal
cannot activate itself. The caller supplies the actual trusted pack and context;
hashes bind these inputs, not the truth of the supplied context.

```python
from principia import evaluate_scoped_packet
report = evaluate_scoped_packet(packet, trusted_pack, actual_context, source_root)
```

An active rule with unknown applicability blocks auditing. Excluded and candidate
rules are recorded in the receipt. Rule packs and packet identities are
canonical SHA-256 hashes. They are not signatures or external certifications.

## Migration

The v0.1 low-level interfaces remain available. Do not replace a client's rule
pack with another domain's rule pack. Translate safely at the adapter boundary,
compare the existing audit outputs and preserve independent observations.
