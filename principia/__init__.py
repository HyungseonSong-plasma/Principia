"""Principia: explicit evidence and principle-based reasoning."""
from .contracts import Task, Assertion, SemanticExtractor
from .evidence import EvidenceRef, verify, verify_all
from .reasoning import Rule, rule, infer, audit, compose_rules
from .synthesis import synthesize
from .admission import assess_candidate

__version__ = "0.2.0"

from .engine import evaluate
from .packet import SCHEMA, validate_packet, read_packet, write_packet, packet_digest, evaluate_packet

from .rulepack import RULEPACK_SCHEMA, prepare_rules

from .rulepack import evaluate_scoped_packet
