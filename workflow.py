
from langgraph.graph import StateGraph, START, END

from state import AssessmentState

from investigator import investigate_requirement
from evidence_interpreter import run_evidence_analyst
from evidence_evaluator import run_evidence_evaluator
from assessment_reviewer import run_assessment_reviewer

from schemas import (
    EvidenceAnalysis,
    ProposedAssessment,
    AssessmentReview
)


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def to_dict(value):
    """Convert a Pydantic model into a dictionary."""
    if hasattr(value, "model_dump"):
        return value.model_dump()

    return value


def update_token_usage(current_usage, new_usage):
    """Accumulate token usage from all LLM calls."""

    current_usage = current_usage or {}
    new_usage = new_usage or {}

    updated_usage = dict(current_usage)

    for key in ("input_tokens", "output_tokens", "total_tokens"):
        updated_usage[key] = (
            updated_usage.get(key, 0)
            + (new_usage.get(key, 0) or 0)
        )

    return updated_usage


def add_trace(state, stage, details):
    """Append an entry to the investigation trace."""

    trace = list(state.get("investigation_trace") or [])

    trace.append({
        "stage": stage,
        "details": details
    })

    return trace


def get_target_context(state):
    """Get the target release scope from the shared state."""

    return {
        "release": state.get("target_release"),
        "commit": state.get("target_commit"),
        "service": state.get("target_service"),
        "environment": state.get("target_environment"),
        "prompt": state.get("target_prompt")
    }


# =====================================================
# NODE 1: JIRA INVESTIGATION
# =====================================================

def investigation_node(state: AssessmentState):

    requirement_id = state["current_requirement_id"]

    print(f"\nInvestigating {requirement_id}...")

    investigation = investigate_requirement(requirement_id)

    retrieval_summary = investigation.get(
        "retrieval_summary", {}
    )

    print("Jira investigation completed.")
    print("Retrieval summary:", retrieval_summary)

    return {
        "investigation_data": investigation,

        "investigation_trace": add_trace(
            state,
            "JIRA_INVESTIGATION",
            retrieval_summary
        )
    }


# =====================================================
# NODE 2: LLM 1 - EVIDENCE ANALYST
# =====================================================

def evidence_analyst_node(state: AssessmentState):

    print("\nRunning LLM 1: Evidence Analyst...")

    result = run_evidence_analyst(
        state["investigation_data"]
    )

    analysis = to_dict(result["analysis"])

    token_usage = update_token_usage(
        state.get("token_usage"),
        result.get("token_usage")
    )

    verification_results = {
        "metadata_corrections": result.get(
            "metadata_corrections", []
        ),
        "coverage_corrections": result.get(
            "coverage_corrections", []
        )
    }

    print("Evidence analysis completed.")
    print(
        "Evidence events extracted:",
        len(analysis.get("evidence_events", []))
    )

    return {
        "evidence_analysis": analysis,
        "verification_results": verification_results,
        "token_usage": token_usage,

        "investigation_trace": add_trace(
            state,
            "EVIDENCE_ANALYST",
            {
                "events_extracted": len(
                    analysis.get("evidence_events", [])
                ),
                "records_covered": len(
                    analysis.get("record_coverage", [])
                )
            }
        )
    }


# =====================================================
# NODE 3: LLM 2 - EVIDENCE EVALUATOR
# =====================================================

def evidence_evaluator_node(state: AssessmentState):

    print("\nRunning LLM 2: Evidence Evaluator...")

    investigation = state["investigation_data"]

    requirement_context = (
        investigation["requirement"]["issue"]
    )

    target_context = get_target_context(state)

    evidence_analysis = dict(state["evidence_analysis"])
    evidence_analysis["requirement_id"] = (
        state["current_requirement_id"]
    )

    print(
        "Current requirement ID:",
        state["current_requirement_id"]
    )

    print(
        "Evidence analysis ID:",
        evidence_analysis["requirement_id"]
    )

    result = run_evidence_evaluator(
        evidence_analysis,
        requirement_context=requirement_context,
        target_context=target_context
    )

    assessment = to_dict(result["assessment"])

    token_usage = update_token_usage(
        state.get("token_usage"),
        result.get("token_usage")
    )

    print(
        "Evaluator proposed:",
        assessment["proposed_decision"]
    )

    return {
        "proposed_assessment": assessment,
        "token_usage": token_usage,

        "investigation_trace": add_trace(
            state,
            "EVIDENCE_EVALUATOR",
            {
                "proposed_decision": assessment[
                    "proposed_decision"
                ]
            }
        )
    }


# =====================================================
# NODE 4: LLM 3 - ASSESSMENT REVIEWER
# =====================================================

def assessment_reviewer_node(state: AssessmentState):

    print("\nRunning LLM 3: Assessment Reviewer...")

    investigation = state["investigation_data"]

    requirement_context = (
        investigation["requirement"]["issue"]
    )

    target_context = get_target_context(state)

    result = run_assessment_reviewer(
        state["evidence_analysis"],
        state["proposed_assessment"],
        requirement_context=requirement_context,
        target_context=target_context
    )

    review = to_dict(result["review"])

    token_usage = update_token_usage(
        state.get("token_usage"),
        result.get("token_usage")
    )

    print("Reviewer status:", review["review_status"])

    print(
        "Reviewer suggested decision:",
        review.get("suggested_decision")
    )

    return {
        "review_result": review,
        "token_usage": token_usage,

        "investigation_trace": add_trace(
            state,
            "ASSESSMENT_REVIEWER",
            {
                "review_status": review["review_status"],
                "suggested_decision": review.get(
                    "suggested_decision"
                )
            }
        )
    }


# =====================================================
# NODE 5: PYTHON - FINAL DECISION
# =====================================================

def final_decision_node(state: AssessmentState):

    print("\nApplying final Python decision rules...")

    analysis = EvidenceAnalysis.model_validate(
        state["evidence_analysis"]
    )

    assessment = ProposedAssessment.model_validate(
        state["proposed_assessment"]
    )

    review = AssessmentReview.model_validate(
        state["review_result"]
    )

    requirement_id = state["current_requirement_id"]
    proposed_decision = assessment.proposed_decision

    validation_errors = []

    # -------------------------------------------------
    # 1. Verify requirement ID.
    # -------------------------------------------------

    if assessment.requirement_id != requirement_id:
        validation_errors.append(
            "Assessment requirement ID does not match "
            "the current requirement."
        )

    # -------------------------------------------------
    # 2. Build valid evidence references.
    # -------------------------------------------------

    valid_references = {
        (
            event.source_id,
            event.jira_issue_key,
            event.comment_id,
            event.evidence_location
        )
        for event in analysis.evidence_events
    }

    # -------------------------------------------------
    # 3. Verify evaluator citations.
    # -------------------------------------------------

    all_references = (
        assessment.supporting_evidence
        + assessment.contradicting_evidence
    )

    for reference in all_references:

        reference_key = (
            reference.source_id,
            reference.jira_issue_key,
            reference.comment_id,
            reference.evidence_location
        )

        if reference_key not in valid_references:
            validation_errors.append(
                f"Unverified evidence reference: "
                f"{reference.source_id}, "
                f"{reference.jira_issue_key}, "
                f"{reference.comment_id}"
            )

    # -------------------------------------------------
    # 4. PASS and FAIL need supporting references.
    # -------------------------------------------------

    if (
        proposed_decision in ("PASS", "FAIL")
        and not assessment.supporting_evidence
    ):
        validation_errors.append(
            f"{proposed_decision} decision has no "
            "supporting evidence references."
        )

    # -------------------------------------------------
    # 5. Apply reviewer and validation results.
    # -------------------------------------------------

    if review.review_status == "CHALLENGE":

        # A challenge means the evaluator's conclusion
        # is disputed. Do not automatically adopt the
        # reviewer's suggested decision.
        #
        # Send the requirement for further review.

        final_decision = "INSUFFICIENT_EVIDENCE"

    elif review.review_status == "ACCEPT":

        if validation_errors:
            final_decision = "INSUFFICIENT_EVIDENCE"
        else:
            final_decision = proposed_decision

    else:

        validation_errors.append(
            f"Invalid reviewer status: {review.review_status}"
        )

        final_decision = "INSUFFICIENT_EVIDENCE"

    # -------------------------------------------------
    # 6. Build final requirement result.
    # -------------------------------------------------

    final_result = {
        "requirement_id": requirement_id,
        "mandatory": True,

        "proposed_decision": proposed_decision,
        "review_status": review.review_status,
        "review_suggested_decision": review.suggested_decision,
        "final_decision": final_decision,

        "reasoning": assessment.reasoning_summary,
        "review_reasoning": review.review_reasoning,

        "supporting_evidence": [
            item.model_dump()
            for item in assessment.supporting_evidence
        ],

        "contradicting_evidence": [
            item.model_dump()
            for item in assessment.contradicting_evidence
        ],

        "evidence_gaps": [
            item.model_dump()
            for item in assessment.evidence_gaps
        ],

        "validation_errors": validation_errors
    }

    print(
        f"{requirement_id} final decision: {final_decision}"
    )

    # -------------------------------------------------
    # 7. Keep one result per requirement.
    # -------------------------------------------------

    requirement_results = [
        item
        for item in (state.get("requirement_results") or [])
        if item.get("requirement_id") != requirement_id
    ]

    requirement_results.append(final_result)

    return {
        "final_decision": final_result,

        "validation_results": {
            "passed": not validation_errors,
            "errors": validation_errors
        },

        "requirement_results": requirement_results,

        "investigation_trace": add_trace(
            state,
            "FINAL_DECISION",
            {
                "final_decision": final_decision,
                "review_status": review.review_status,
                "review_suggested_decision": review.suggested_decision,
                "validation_errors": validation_errors
            }
        )
    }


# =====================================================
# BUILD LANGGRAPH WORKFLOW
# =====================================================

def build_workflow():

    graph = StateGraph(AssessmentState)

    graph.add_node("investigation", investigation_node)
    graph.add_node("evidence_analyst", evidence_analyst_node)
    graph.add_node("evidence_evaluator", evidence_evaluator_node)
    graph.add_node("assessment_reviewer", assessment_reviewer_node)
    graph.add_node("final_decision", final_decision_node)

    graph.add_edge(START, "investigation")
    graph.add_edge("investigation", "evidence_analyst")
    graph.add_edge("evidence_analyst", "evidence_evaluator")
    graph.add_edge("evidence_evaluator", "assessment_reviewer")
    graph.add_edge("assessment_reviewer", "final_decision")
    graph.add_edge("final_decision", END)

    return graph.compile()


# Compile the workflow.
assessment_workflow = build_workflow()
