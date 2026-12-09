
from investigator import investigate_requirement
from schemas import RequirementInvestigation

# Retrieve REQ-01 from Jira
result = investigate_requirement("REQ-01")

# Validate using Pydantic
validated = RequirementInvestigation.model_validate(result)

print("\nSchema validation successful!")

print(
    "Requirement:",
    validated.requirement.issue.source_id
)

print(
    "Requirement Jira key:",
    validated.requirement.issue.issue_key
)

print(
    "Evidence records:",
    len(validated.candidate_evidence)
)

for item in validated.candidate_evidence:
    print(
        item.issue.source_id,
        item.issue.issue_key,
        item.issue.record_type,
        "Comments:",
        len(item.comments)
    )
