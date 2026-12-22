"""Same core, two unrelated synthetic rule packs. No production data."""
from principia import rule, audit, compose_rules

control_rules = [
    rule("P1", [("action", "destructive"), ("recoverable", "no")], ("principle", "intent_confirmation"), "Irreversible action needs intentional confirmation."),
    rule("R1", [("principle", "intent_confirmation")], ("requires:confirmation", "present"), "Confirm before execution."),
]
document_rules = [
    rule("P2", [("claim", "quantitative"), ("source", "external")], ("principle", "traceability"), "Externally sourced quantitative claims need traceability."),
    rule("R2", [("principle", "traceability")], ("requires:citation", "present"), "Provide attributable evidence."),
]

if __name__ == "__main__":
    import json
    for facts, observations, rules in [
        ([("erase", "action", "destructive"), ("erase", "recoverable", "no")], [("erase", "confirmation", "absent")], control_rules),
        ([("claim1", "claim", "quantitative"), ("claim1", "source", "external")], [], document_rules),
    ]:
        print(json.dumps({"audit": audit(facts, observations, rules), "candidates": compose_rules(rules)}, indent=2))
