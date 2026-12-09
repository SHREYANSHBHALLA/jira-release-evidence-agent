
from typing import Optional, Any, Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    AliasChoices,
    model_validator
)


# ==========================================
# 1. COMMON SCHEMAS
# ==========================================

class Scope(BaseModel):
    release: Optional[str] = None
    commit: Optional[str] = None
    service: Optional[str] = None
    environment: Optional[str] = None
    prompt: Optional[str] = None


# ==========================================
# 2. NORMALIZED JIRA INPUT SCHEMAS
# ==========================================

class JiraComment(BaseModel):
    model_config = ConfigDict(extra="allow")

    comment_id: str
    text: str


class NormalizedRecord(BaseModel):
    model_config = ConfigDict(extra="allow")

    issue_key: str
    source_id: str
    record_type: str
    summary: str
    description: str = ""
    status: Optional[str] = None
    labels: list[str] = Field(default_factory=list)
    issue_type: Optional[str] = None


class InvestigationItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    issue: NormalizedRecord

    comments: list[JiraComment] = Field(
        default_factory=list
    )

    discovery_depth: Optional[int] = None
    discovered_via: Optional[dict[str, Any]] = None


class RequirementInvestigation(BaseModel):
    requirement: InvestigationItem

    candidate_evidence: list[InvestigationItem] = Field(
        default_factory=list
    )

    retrieval_summary: dict[str, Any] = Field(
        default_factory=dict
    )


# ==========================================
# 3. METRIC SCHEMA
# ==========================================

class MetricValue(BaseModel):
    name: str
    value: str
    unit: Optional[str] = None


# ==========================================
# 4. LLM CALL 1: EVIDENCE ANALYST
# ==========================================

class EvidenceEvent(BaseModel):
    source_id: str
    jira_issue_key: str
    comment_id: Optional[str] = None

    evidence_location: Literal[
        "DESCRIPTION",
        "COMMENT"
    ]

    actor: Optional[str] = None
    role: Optional[str] = None
    event_timestamp: Optional[str] = None

    evidence_type: Literal[
        "QA_VERIFICATION",
        "DEVELOPER_CLAIM",
        "SECURITY_APPROVAL",
        "ENGINEERING_APPROVAL",
        "PROJECT_COORDINATION",
        "DEFECT_REPORT",
        "OTHER"
    ]

    quotation: str

    extracted_scope: Scope = Field(
        default_factory=Scope
    )

    findings: list[str] = Field(
        default_factory=list
    )

    defects: list[str] = Field(
        default_factory=list
    )

    metrics: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="before")
    @classmethod
    def normalize_scope(cls, value):
        if isinstance(value, dict):
            value = value.copy()

            if value.get("extracted_scope") is None:
                value["extracted_scope"] = {}

        return value


class RecordCoverage(BaseModel):
    source_id: str
    jira_issue_key: str

    relevance: Literal[
        "RELEVANT",
        "NOT_RELEVANT"
    ]

    explanation: str


class EvidenceAnalysis(BaseModel):
    requirement_id: str
    acceptance_criteria: str
    target_scope: Scope

    record_coverage: list[RecordCoverage] = Field(
        default_factory=list
    )

    evidence_events: list[EvidenceEvent] = Field(
        default_factory=list
    )

    contradictions: list[str] = Field(
        default_factory=list
    )

    evidence_gaps: list[str] = Field(
        default_factory=list
    )

    supersession_candidates: list[str] = Field(
        default_factory=list
    )

    untrusted_instructions: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="before")
    @classmethod
    def remove_empty_evidence_events(cls, value):
        if isinstance(value, dict):
            value = value.copy()

            events = value.get(
                "evidence_events", []
            )

            if isinstance(events, list):
                value["evidence_events"] = [
                    event
                    for event in events
                    if isinstance(event, dict)
                    and event
                ]

        return value


# ==========================================
# 5. LLM CALL 2: EVIDENCE EVALUATOR
# ==========================================

class EvidenceReference(BaseModel):
    source_id: str
    jira_issue_key: str
    comment_id: Optional[str] = None

    evidence_location: Literal[
        "DESCRIPTION",
        "COMMENT"
    ]

    explanation: str = ""


class EvidenceGap(BaseModel):
    source_id: Optional[str] = None
    jira_issue_key: Optional[str] = None
    comment_id: Optional[str] = None

    evidence_location: Optional[
        Literal[
            "DESCRIPTION",
            "COMMENT",
            "METRICS"
        ]
    ] = None

    explanation: str

    @model_validator(mode="before")
    @classmethod
    def convert_string_to_gap(cls, value):
        if isinstance(value, str):
            return {
                "explanation": value
            }

        if isinstance(value, dict):
            value = value.copy()

            if value.get("evidence_location") == "EVIDENCE_GAP":
                value["evidence_location"] = None

        return value


class ProposedAssessment(BaseModel):
    requirement_id: str = ""

    proposed_decision: Literal[
        "PASS",
        "FAIL",
        "INSUFFICIENT_EVIDENCE"
    ] = Field(
        validation_alias=AliasChoices(
            "proposed_decision",
            "decision"
        )
    )

    reasoning_summary: str = Field(
        validation_alias=AliasChoices(
            "reasoning_summary",
            "explanation"
        )
    )

    supporting_evidence: list[EvidenceReference] = Field(
        default_factory=list
    )

    contradicting_evidence: list[EvidenceReference] = Field(
        default_factory=list
    )

    evidence_gaps: list[EvidenceGap] = Field(
        default_factory=list
    )

    unresolved_issues: list[EvidenceGap] = Field(
        default_factory=list
    )

    @model_validator(mode="before")
    @classmethod
    def normalize_unresolved_issues(cls, value):
        if isinstance(value, dict):
            value = value.copy()

            unresolved = value.get("unresolved_issues")

            if isinstance(unresolved, str):
                value["unresolved_issues"] = [
                    unresolved
                ]

        return value


# ==========================================
# 6. LLM CALL 3: ASSESSMENT REVIEWER
# ==========================================

class AssessmentReview(BaseModel):

    review_status: Literal[
        "ACCEPT",
        "CHALLENGE"
    ]

    review_reasoning: str

    identified_issues: list[str] = Field(
        default_factory=list
    )

    missing_evidence: list[str] = Field(
        default_factory=list
    )

    suggested_decision: Optional[
        Literal[
            "PASS",
            "FAIL",
            "INSUFFICIENT_EVIDENCE"
        ]
    ] = None
