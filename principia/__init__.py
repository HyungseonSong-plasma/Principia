"""Principia: explicit evidence and principle-based reasoning."""
from .contracts import Task, Assertion, SemanticExtractor
from .evidence import EvidenceRef, verify, verify_all
from .reasoning import Rule, rule, infer, audit, compose_rules
from .synthesis import synthesize
from .admission import assess_candidate

__version__ = "1.0.0rc1"

from .engine import evaluate
from .packet import SCHEMA, validate_packet, read_packet, write_packet, packet_digest, evaluate_packet

from .rulepack import RULEPACK_SCHEMA, prepare_rules

from .rulepack import evaluate_scoped_packet
from .discovery import discover, evidence_demands
from .hypothesis import propose_review, validate_hypothesis, preview_findings

from .implications import derive_implications

from .investigation import investigate_review

from .verified_preview import preview_packet

from .benchmark import seal_manifest, project_audit, prediction_receipt, score, compare
