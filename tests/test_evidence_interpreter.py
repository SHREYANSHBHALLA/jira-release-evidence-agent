
import json

from investigator import investigate_requirement
from schemas import RequirementInvestigation
from evidence_interpreter import run_evidence_analyst


# ----------------------------------
# 1. Retrieve Jira investigation
# ----------------------------------

print("\nRetrieving REQ-01 investigation...")

raw_data = investigate_requirement("REQ-01")

investigation = RequirementInvestigation.model_validate(
    raw_data
)


# ----------------------------------
# 2. Display expected records
# ----------------------------------

print("\n========== EXPECTED RECORDS ==========")

for item in investigation.candidate_evidence:
    print(
        item.issue.source_id,
        item.issue.issue_key,
        item.issue.record_type
    )

print(
    "\nTotal expected records:",
    len(investigation.candidate_evidence)
)


# ----------------------------------
# 3. Run Evidence Analyst
# ----------------------------------

print("\nRunning LLM Call 1: Evidence Analyst...")

result = run_evidence_analyst(investigation)

analysis = result["analysis"]


# ----------------------------------
# 4. Display Evidence Analysis
# ----------------------------------

print("\n========== EVIDENCE ANALYSIS ==========\n")

print(
    json.dumps(
        analysis,
        indent=2
    )
)


# ----------------------------------
# 5. Display actual record coverage
# ----------------------------------

print("\n========== ACTUAL RECORD COVERAGE ==========")

for item in analysis["record_coverage"]:
    print(
        item["source_id"],
        item["jira_issue_key"],
        item["relevance"],
        "-",
        item["explanation"]
    )

print(
    "\nTotal records covered:",
    len(analysis["record_coverage"])
)


# ----------------------------------
# 6. Compare expected and actual records
# ----------------------------------

expected_ids = {
    item.issue.source_id
    for item in investigation.candidate_evidence
}

actual_ids = {
    item["source_id"]
    for item in analysis["record_coverage"]
}

print("\n========== COVERAGE COMPARISON ==========")

print("Missing records:", expected_ids - actual_ids)
print("Unexpected records:", actual_ids - expected_ids)

if expected_ids == actual_ids:
    print("Record coverage: COMPLETE")
else:
    print("Record coverage: INCOMPLETE")


# ----------------------------------
# 7. Display token usage
# ----------------------------------

print("\n========== TOKEN USAGE ==========\n")

print(
    json.dumps(
        result["token_usage"],
        indent=2
    )
)


# ----------------------------------
# 8. Test completed
# ----------------------------------

print("\nEvidence Analyst test completed.")

print("\n========== COVERAGE CORRECTIONS ==========")

print(
    json.dumps(
        result["coverage_corrections"],
        indent=2
    )
)