
import json
from collections import deque

from jira_tools import (
    search_issues,
    get_issue,
    get_comments,
    get_linked_issues,
)


MAX_SEARCH_RESULTS = 10
MAX_LINK_DEPTH = 2
MAX_DISCOVERED_ISSUES = 30

ALLOWED_RECORD_TYPES = {"evidence", "work"}


def parse_json(result):
    if isinstance(result, str):
        return json.loads(result)
    return result


def extract_adf_text(value):
    """Extract readable text from Jira's Atlassian Document Format."""

    if isinstance(value, str):
        return value

    if isinstance(value, list):
        parts = [extract_adf_text(item) for item in value]
        return "\n".join(part for part in parts if part)

    if isinstance(value, dict):
        node_type = value.get("type")

        if node_type == "text":
            return value.get("text", "")

        if node_type == "hardBreak":
            return "\n"

        parts = [
            extract_adf_text(child)
            for child in value.get("content", [])
        ]
        parts = [part for part in parts if part]

        if node_type in ("paragraph", "heading"):
            return " ".join(parts)

        return "\n".join(parts)

    return ""


def get_source_id(issue):
    for label in issue.get("labels", []):
        if label.startswith("source-"):
            return label[len("source-"):].upper()
    return None


def get_record_type(issue):
    for label in issue.get("labels", []):
        if label.startswith("kind-"):
            return label[len("kind-"):].lower()
    return None


def normalize_issue(issue):
    return {
        "issue_key": issue.get("issue_key"),
        "source_id": get_source_id(issue),
        "record_type": get_record_type(issue),
        "summary": issue.get("summary", ""),
        "description": extract_adf_text(issue.get("description")),
        "status": issue.get("status"),
        "labels": issue.get("labels", []),
        "issue_type": issue.get("issue_type"),
    }


def fetch_issue_with_comments(issue_key):
    """Fetch full issue details and its comments."""

    issue = parse_json(
        get_issue.invoke({"issue_key": issue_key})
    )

    comments = parse_json(
        get_comments.invoke({"issue_key": issue_key})
    )

    normalized_comments = [
        {
            "comment_id": comment.get("comment_id"),
            "text": extract_adf_text(comment.get("body")),
        }
        for comment in comments
    ]

    return {
        "issue": normalize_issue(issue),
        "comments": normalized_comments,
    }


def investigate_requirement(source_id):
    """Retrieve relevant evidence using bounded Jira link traversal."""

    print(f"\nInvestigating {source_id}...")

    # 1. Find the requirement.
    requirement_results = parse_json(
        search_issues.invoke({
            "source_id": source_id,
            "max_results": 2,
        })
    )

    if not requirement_results:
        raise ValueError(f"Could not find {source_id} in Jira.")

    requirement_key = requirement_results[0]["issue_key"]

    # 2. Fetch the requirement and its comments.
    requirement_data = fetch_issue_with_comments(requirement_key)

    # 3. Initialize bounded BFS traversal.
    queue = deque([(requirement_key, 0)])
    visited = {requirement_key}

    evidence_records = []
    discovered_via = {}
    linked_calls = 0

    while queue and len(evidence_records) < MAX_DISCOVERED_ISSUES:

        current_key, current_depth = queue.popleft()

        # Fetch full details for evidence/work records.
        if current_key != requirement_key:
            try:
                record = fetch_issue_with_comments(current_key)
                normalized = record["issue"]

                # Defensive check: only evidence and work records
                # are allowed into the candidate evidence collection.
                if normalized["record_type"] not in ALLOWED_RECORD_TYPES:
                    continue

                record["discovery_depth"] = current_depth
                record["discovered_via"] = discovered_via.get(current_key)

                evidence_records.append(record)

                print(
                    f"Retrieved {current_key} "
                    f"({normalized['source_id']}, "
                    f"{normalized['record_type']}, "
                    f"depth {current_depth})"
                )

            except Exception as error:
                print(f"Could not retrieve {current_key}: {error}")
                continue

        # Stop at the configured depth.
        if current_depth >= MAX_LINK_DEPTH:
            continue

        # Follow links from the requirement and discovered evidence/work.
        linked_results = parse_json(
            get_linked_issues.invoke({
                "issue_key": current_key,
            })
        )

        linked_calls += 1

        for item in linked_results:
            linked_issue = item.get("issue", {})
            linked_key = linked_issue.get("issue_key")

            if not linked_key or linked_key in visited:
                continue

            # Skip manifests and other requirements.
            record_type = get_record_type(linked_issue)

            if record_type not in ALLOWED_RECORD_TYPES:
                continue

            if len(visited) - 1 >= MAX_DISCOVERED_ISSUES:
                break

            visited.add(linked_key)

            discovered_via[linked_key] = {
                "parent_issue": current_key,
                "link_type": item.get("link_type"),
                "direction": item.get("direction"),
            }

            queue.append((linked_key, current_depth + 1))

    return {
        "requirement": requirement_data,
        "candidate_evidence": evidence_records,
        "retrieval_summary": {
            "requirement_source_id": source_id,
            "requirement_issue_key": requirement_key,
            "evidence_records_retrieved": len(evidence_records),
            "link_traversal_calls": linked_calls,
            "maximum_link_depth": MAX_LINK_DEPTH,
            "maximum_discovered_issues": MAX_DISCOVERED_ISSUES,
        },
    }


if __name__ == "__main__":

    result = investigate_requirement("REQ-01")

    with open(
        "req01_investigation.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(result, file, indent=2, ensure_ascii=False)

    print("\nInvestigation completed.")
    print(json.dumps(result["retrieval_summary"], indent=2))
    print("\nSaved to req01_investigation.json")
