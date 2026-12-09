
from typing import TypedDict, Optional, Any


class AssessmentState(TypedDict, total=False):

    # Assessment configuration
    project_key: str
    dataset_label: str
    target_release: str
    target_commit: str
    target_service: str
    target_environment: str
    target_prompt: str

    # Manifest and requirements
    manifest: dict
    requirements: list[dict]
    current_requirement_id: str

    # Investigation data
    investigation_data: Optional[dict]

    # LLM Call 1
    evidence_analysis: Optional[dict]

    # Python verification
    verification_results: Optional[dict]

    # LLM Call 2
    proposed_assessment: Optional[dict]

    # Python validation
    validation_results: Optional[dict]

    # LLM Call 3
    review_result: Optional[dict]

    # Final requirement decision
    final_decision: Optional[dict]

    # Accumulated results across requirements
    requirement_results: list[dict]

    # Workflow control
    retry_count: int
    investigation_trace: list[dict]

    # Token tracking
    token_usage: dict

    # Final report
    overall_status: Optional[str]
    final_report: Optional[dict]
