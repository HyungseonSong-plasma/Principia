"""Versioned, domain-neutral structured task and observation contract."""
from dataclasses import dataclass
from typing import Protocol
from .identity import require

Triple = tuple[str, str, str]

def triple(value, *, pattern=False):
    require(isinstance(value, (tuple, list)) and len(value) == 3, "triple required")
    require(all(isinstance(x, str) and x.strip() and (pattern or not x.startswith("?")) for x in value), "invalid triple")
    return tuple(value)

@dataclass(frozen=True)
class Task:
    id: str
    request: str
    goal: str
    constraints: tuple[str, ...] = ()
    unresolved: tuple[str, ...] = ()
    def __post_init__(self):
        require(all(isinstance(x, str) and x.strip() for x in (self.id, self.request, self.goal)), "task identity")
        for name in ("constraints", "unresolved"):
            values = getattr(self, name)
            require(isinstance(values, (list, tuple)) and all(isinstance(x, str) and x.strip() for x in values), "invalid task field")
            object.__setattr__(self, name, tuple(values))

@dataclass(frozen=True)
class Assertion:
    """An explicitly interpreted fact, not a certified semantic truth."""
    value: Triple
    evidence_ids: tuple[str, ...]
    interpretation: str
    def __post_init__(self):
        object.__setattr__(self, "value", triple(self.value))
        require(isinstance(self.evidence_ids, (list, tuple)) and bool(self.evidence_ids) and all(isinstance(x, str) and x.strip() for x in self.evidence_ids), "fact evidence required")
        require(len(set(self.evidence_ids)) == len(self.evidence_ids), "duplicate evidence reference")
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))
        require(isinstance(self.interpretation, str) and self.interpretation.strip(), "interpretation required")

class SemanticExtractor(Protocol):
    """Caller adapter; no LLM or arbitrary natural-language inference in core."""
    def interpret(self, request: str) -> tuple[Task, tuple[Assertion, ...]]: ...
