"""Principia: explicit evidence and principle-based reasoning."""
from .contracts import Task, Assertion, SemanticExtractor
from .evidence import EvidenceRef, verify, verify_all
from .reasoning import Rule, rule, infer, audit, compose_rules
from .synthesis import synthesize
from .admission import assess_candidate

__version__ = "0.1.0"

from .engine import evaluate
