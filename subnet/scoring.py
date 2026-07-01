"""
Jireh Subnet — Miner Response Scoring

Three components weighted by neuron_config constants:
  1. Semantic similarity — Jaccard token overlap vs ground truth
  2. Structure score    — JSON completeness for the given task type
  3. Latency score      — faster responses earn a bonus

Jaccard is lightweight (no model needed) and works well for
technical domain text. Upgrade path: swap in cosine similarity
from sentence-transformers if score quality needs improvement.
"""
from typing import Optional, Dict, Any
from subnet.neuron_config import (
    SCORE_WEIGHT_SEMANTIC,
    SCORE_WEIGHT_STRUCTURE,
    SCORE_WEIGHT_LATENCY,
    LATENCY_FULL_SCORE_S,
    LATENCY_ZERO_SCORE_S,
)


def _jaccard(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    ta = set(a.lower().split())
    tb = set(b.lower().split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def semantic_score(miner_response: Dict[str, Any], ground_truth_text: str) -> float:
    parts = []
    if miner_response.get("business_rules"):
        parts.extend(str(r) for r in miner_response["business_rules"])
    if miner_response.get("procedure_summary"):
        parts.append(miner_response["procedure_summary"])
    if miner_response.get("variable_map"):
        for k, v in miner_response["variable_map"].items():
            parts.append(f"{k}: {v}")
    if miner_response.get("analysis_text"):
        parts.append(miner_response["analysis_text"])
    return _jaccard(" ".join(parts), ground_truth_text)


def structure_score(response: Dict[str, Any], task_type: str) -> float:
    if task_type == "extract_rules":
        rules = response.get("business_rules") or []
        if not isinstance(rules, list):
            return 0.0
        valid = [r for r in rules if isinstance(r, str) and len(r.strip()) > 8]
        return min(1.0, len(valid) / 3.0)

    if task_type == "summarize_procedure":
        summary = (response.get("procedure_summary") or "").strip()
        if len(summary) < 20:
            return 0.0
        return min(1.0, len(summary) / 120.0)

    if task_type == "identify_variables":
        vmap = response.get("variable_map") or {}
        if not isinstance(vmap, dict):
            return 0.0
        valid = {k: v for k, v in vmap.items() if isinstance(v, str) and len(v.strip()) > 3}
        return min(1.0, len(valid) / 3.0)

    return 0.0


def latency_score(processing_time_s: Optional[float]) -> float:
    if processing_time_s is None:
        return 0.5   # neutral if not reported
    if processing_time_s <= LATENCY_FULL_SCORE_S:
        return 1.0
    if processing_time_s >= LATENCY_ZERO_SCORE_S:
        return 0.0
    span = LATENCY_ZERO_SCORE_S - LATENCY_FULL_SCORE_S
    return 1.0 - (processing_time_s - LATENCY_FULL_SCORE_S) / span


def compute_score(
    miner_response: Dict[str, Any],
    ground_truth_text: str,
    task_type: str,
    response_time_s: Optional[float] = None,
) -> float:
    """Return a single [0, 1] composite score for a miner's response."""
    sem = semantic_score(miner_response, ground_truth_text)
    struct = structure_score(miner_response, task_type)
    lat = latency_score(response_time_s)
    return round(
        SCORE_WEIGHT_SEMANTIC * sem +
        SCORE_WEIGHT_STRUCTURE * struct +
        SCORE_WEIGHT_LATENCY * lat,
        6,
    )
