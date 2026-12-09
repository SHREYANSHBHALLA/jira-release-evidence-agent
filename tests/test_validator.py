
import json

from evidence_validator import validate_records


with open(
    "req01_investigation.json",
    "r",
    encoding="utf-8"
) as file:
    investigation = json.load(file)


result = validate_records(investigation)

print(json.dumps(
    result["validation_summary"],
    indent=2
))

print("\nMatching evidence:")

for record in result["matching_evidence"]:
    issue = record["issue"]
    print(issue["source_id"], issue["issue_key"])

print("\nMismatched evidence:")

for record in result["mismatched_evidence"]:
    issue = record["issue"]
    print(
        issue["source_id"],
        issue["issue_key"],
        record["scope_validation"]["mismatches"]
    )

print("\nIncomplete evidence:")

for record in result["incomplete_evidence"]:
    issue = record["issue"]
    print(
        issue["source_id"],
        issue["issue_key"],
        record["scope_validation"]["missing_fields"]
    )
