"""
Jireh Legacy Code Intelligence — Bittensor Synapse Protocol
Defines the request/response schema exchanged between validators and miners.
"""
import uuid
import bittensor as bt
from typing import Optional, List, Dict, Any


class CodeAnalysisSynapse(bt.Synapse):
    """
    Validator sends a COBOL snippet + task type.
    Miner returns structured analysis fields.

    Task types:
        extract_rules        — list business rules as plain English
        summarize_procedure  — describe what the PROCEDURE DIVISION does
        identify_variables   — document each variable's purpose
    """

    # ── Request (set by validator) ────────────────────────────────────────────
    code_snippet: str = ""
    task_type: str = "extract_rules"
    task_id: str = ""  # UUID for logging and dedup

    # ── Response (filled by miner) ────────────────────────────────────────────
    business_rules: Optional[List[str]] = None
    procedure_summary: Optional[str] = None
    variable_map: Optional[Dict[str, str]] = None
    analysis_text: Optional[str] = None
    model_used: Optional[str] = None
    processing_time_ms: Optional[float] = None

    def deserialize(self) -> Dict[str, Any]:
        return {
            "business_rules": self.business_rules,
            "procedure_summary": self.procedure_summary,
            "variable_map": self.variable_map,
            "analysis_text": self.analysis_text,
            "model_used": self.model_used,
            "processing_time_ms": self.processing_time_ms,
        }

    @classmethod
    def new_request(cls, code_snippet: str, task_type: str) -> "CodeAnalysisSynapse":
        return cls(
            code_snippet=code_snippet,
            task_type=task_type,
            task_id=str(uuid.uuid4()),
        )
