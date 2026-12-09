
from investigator import investigate_requirement

from evidence_interpreter import (
    run_evidence_analyst
)

from evidence_evaluator import (
    run_evidence_evaluator
)

from schemas import EvidenceAnalysis


# ==========================================
# 1. INVESTIGATE REQUIREMENT
# ==========================================

requirement_id = "REQ-01"

print("\nInvestigating requirement:", requirement_id)

investigation = investigate_requirement(
    requirement_id
)


# ==========================================
# 2. GET REQUIREMENT CONTEXT
# ==========================================

requirement_issue = investigation[
    "requirement"
]["issue"]

requirement_context = {
    "summary": requirement_issue.get(
        "summary", ""
    ),

    "description": requirement_issue.get(
        "description", ""
    )
}


# ==========================================
# 3. TARGET CONTEXT
# ==========================================

target_context = {
    "release": "R2.4",
    "commit": "b7a91f2",
    "service": "atlas-assistant",
    "environment": "production",
    "prompt": "p7"
}


# ==========================================
# 4. LLM CALL 1: EVIDENCE ANALYST
# ==========================================

print("\nRunning Evidence Analyst...")

analyst_result = run_evidence_analyst(
    investigation
)

# Convert dictionary output into a Pydantic object.
evidence_analysis = EvidenceAnalysis.model_validate(
    analyst_result["analysis"]
)


print("\nEvidence Analyst completed.")

print(
    "Requirement:",
    evidence_analysis.requirement_id
)

print(
    "Evidence events:",
    len(evidence_analysis.evidence_events)
)


# ==========================================
# 5. LLM CALL 2: EVIDENCE EVALUATOR
# ==========================================

print("\nRunning Evidence Evaluator...")

evaluator_result = run_evidence_evaluator(
    evidence_analysis=evidence_analysis,
    requirement_context=requirement_context,
    target_context=target_context
)


# ==========================================
# 6. DISPLAY RESULTS
# ==========================================

assessment = evaluator_result[
    "assessment"
]

print("\n========== EVALUATOR RESULT ==========")

print(
    "Requirement:",
    assessment["requirement_id"]
)

print(
    "Proposed decision:",
    assessment["proposed_decision"]
)

print("\nReasoning:")

print(
    assessment["reasoning_summary"]
)


print("\nSupporting evidence:")

for item in assessment["supporting_evidence"]:
    print(item)


print("\nContradicting evidence:")

for item in assessment["contradicting_evidence"]:
    print(item)


print("\nEvidence gaps:")

for item in assessment["evidence_gaps"]:
    print(item)


print("\nUnresolved issues:")

for item in assessment["unresolved_issues"]:
    print(item)


# ==========================================
# 7. TOKEN USAGE
# ==========================================

print("\nToken usage:")

print(
    evaluator_result["token_usage"]
)


print("\nTest completed.")
