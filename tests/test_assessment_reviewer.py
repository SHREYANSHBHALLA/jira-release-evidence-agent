
from investigator import investigate_requirement

from evidence_interpreter import (
    run_evidence_analyst
)

from evidence_evaluator import (
    run_evidence_evaluator
)

from assessment_reviewer import (
    run_assessment_reviewer
)

from schemas import EvidenceAnalysis


# ==========================================
# 1. INVESTIGATE REQUIREMENT
# ==========================================

requirement_id = "REQ-01"

print("\nInvestigating:", requirement_id)

investigation = investigate_requirement(
    requirement_id
)


# ==========================================
# 2. REQUIREMENT CONTEXT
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

evidence_analysis = EvidenceAnalysis.model_validate(
    analyst_result["analysis"]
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

proposed_assessment = evaluator_result[
    "assessment"
]


# ==========================================
# 6. LLM CALL 3: ASSESSMENT REVIEWER
# ==========================================

print("\nRunning Assessment Reviewer...")

reviewer_result = run_assessment_reviewer(
    evidence_analysis=evidence_analysis,
    proposed_assessment=proposed_assessment,
    requirement_context=requirement_context,
    target_context=target_context
)


# ==========================================
# 7. DISPLAY REVIEW
# ==========================================

review = reviewer_result["review"]

print("\n========== REVIEW RESULT ==========")

print(
    "Requirement:",
    requirement_id
)

print(
    "Evaluator decision:",
    proposed_assessment["proposed_decision"]
)

print(
    "Reviewer status:",
    review["review_status"]
)

print(
    "\nReview reasoning:"
)

print(
    review["review_reasoning"]
)

print(
    "\nIdentified issues:"
)

for issue in review["identified_issues"]:
    print("-", issue)

print(
    "\nMissing evidence:"
)

for item in review["missing_evidence"]:
    print("-", item)

print(
    "\nSuggested decision:",
    review["suggested_decision"]
)

print(
    "\nReviewer token usage:",
    reviewer_result["token_usage"]
)

print("\nAll three LLM calls completed.")
