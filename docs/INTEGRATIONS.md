# Phase 4: client integration (0.4)

Principia is imported as an independent package. Application rule packs and
domain data remain in their respective clients.

## Compatibility

- Core default deterministic ordering stays sorted by rule ID and scope field.
  The explicit compatibility modes `rule_order="declared"` and
  `field_order="declared"` retain the original clients' declared priority.
  The first proof, roster identity and candidate ordering are checked.
- FrontReviewer keeps its application rules and public API, delegates infer,
  audit and composition to Principia, and calls the structured packet and
  verified preview interfaces.
- Trends Adaptive delegates canonical identities, strict provenance reads,
  scope matching and dependency scheduling, with a supplementary mapping
  adapter for its existing interpreted insight catalog. Its method/consent
  policy, domain-specific evidence loop and decision logic remain in Trends.
  Historical runtime-pinned receipts cannot be replayed under a changed runtime;
  the adapter pins imported package source bytes and version in new receipts.

## Evidence-bound candidate preview

`preview_packet(packet, proposal, validation, active_rules, context, root,
**limits)` requires a candidate validation receipt tied to the proposal,
selected rule roster and inference options; it rechecks local target evidence
pins, original request mappings and scope in the semantic packet. Baseline and
candidate reports are evaluated independently, and new findings are returned
without changing active rules. The receipt is not a signature, a guarantee of
semantic validity, or automatic user authorization. The caller still owns
interpretation and independent collection of real target measurements.

## Verification gates

- Core 72 tests, including compatibility order.
- FrontReviewer baseline 85 tests, integrated 89 tests (4 adapter tests).
  Direct comparison of the original and delegated engine on 175 rule-derived
  input rosters preserves full closure and first-proof audit equality; all 98
  existing composition candidates are equal, including ordering.
- Trends Adaptive baseline 222 tests and integrated 225 tests, including 3
  adapter tests that use its existing staged evidence catalog, inspect shared
  imports and verify unknown applicability.
- Historical/private data are not copied into the public Principia repo.
  The installed runtime is checked separately from source checkout testing.

These are integration and regression checks. They do not establish false-
positive/miss rates on independently held-back real tasks. Phase 5 will use
separate acceptance cases and compare baseline versus candidate discovery.
