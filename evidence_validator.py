
import re


TARGET = {
    "release": "R2.4",
    "commit": "b7a91f2",
    "service": "atlas-assistant",
    "environment": "production",
    "prompt": "p7",
}


PATTERNS = {
    "release": r"\brelease\s*(?::|=)?\s*(R[\d.]+)\b",
    "commit": r"\bcommit\s*(?::|=)?\s*([a-f0-9]{7,40})\b",
    "service": r"\bservice\s*(?::|=)?\s*([a-zA-Z0-9_-]+)\b",
    "environment": r"\benvironment\s*(?::|=)?\s*([a-zA-Z0-9_-]+)\b",
    "prompt": r"\bprompt(?:\s+version)?\s*(?::|=)?\s*([a-zA-Z0-9_-]+)\b",
}


def extract_scope(text):
    """Extract scope fields from one individual evidence event."""

    extracted = {}

    for field, pattern in PATTERNS.items():
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            extracted[field] = match.group(1).lower()

    return extracted


def validate_event(text, require_prompt=False):
    """Validate scope fields found within one event."""

    required_fields = [
        "release",
        "commit",
        "service",
        "environment",
    ]

    if require_prompt:
        required_fields.append("prompt")

    extracted = extract_scope(text)

    missing = []
    mismatches = {}

    for field in required_fields:
        actual = extracted.get(field)

        if actual is None:
            missing.append(field)
            continue

        expected = TARGET[field].lower()

        if actual != expected:
            mismatches[field] = {
                "expected": expected,
                "actual": actual,
            }

    if mismatches:
        status = "MISMATCH"
    elif missing:
        status = "INCOMPLETE_SCOPE"
    else:
        status = "MATCH"

    return {
        "validation_status": status,
        "extracted_scope": extracted,
        "missing_fields": missing,
        "mismatches": mismatches,
    }


def validate_scope(record, require_prompt=False):
    """Validate each description/comment independently."""

    issue = record.get("issue", {})

    events = []

    description = issue.get("description", "").strip()

    if description:
        events.append({
            "event_source": "description",
            "event_id": None,
            "text": description,
        })

    for comment in record.get("comments", []):
        comment_text = comment.get("text", "").strip()

        if comment_text:
            events.append({
                "event_source": "comment",
                "event_id": comment.get("comment_id"),
                "text": comment_text,
            })

    event_results = []

    for event in events:
        result = validate_event(
            event["text"],
            require_prompt=require_prompt,
        )

        event_results.append({
            "event_source": event["event_source"],
            "event_id": event["event_id"],
            **result,
        })

    # A complete matching event is sufficient to establish
    # that this record contains target-scoped evidence.
    matching_events = [
        event for event in event_results
        if event["validation_status"] == "MATCH"
    ]

    mismatched_events = [
        event for event in event_results
        if event["validation_status"] == "MISMATCH"
    ]

    if matching_events:
        status = "MATCH"
    elif mismatched_events:
        status = "MISMATCH"
    else:
        status = "INCOMPLETE_SCOPE"

    return {
        "issue_key": issue.get("issue_key"),
        "source_id": issue.get("source_id"),
        "validation_status": status,
        "event_results": event_results,
    }


def validate_records(investigation, require_prompt=False):
    """Validate all candidate records."""

    matching = []
    mismatched = []
    incomplete = []

    for record in investigation.get("candidate_evidence", []):

        result = validate_scope(
            record,
            require_prompt=require_prompt,
        )

        enriched_record = {
            **record,
            "scope_validation": result,
        }

        if result["validation_status"] == "MATCH":
            matching.append(enriched_record)

        elif result["validation_status"] == "MISMATCH":
            mismatched.append(enriched_record)

        else:
            incomplete.append(enriched_record)

    return {
        "requirement": investigation.get("requirement"),
        "matching_evidence": matching,
        "mismatched_evidence": mismatched,
        "incomplete_evidence": incomplete,
        "validation_summary": {
            "matching": len(matching),
            "mismatched": len(mismatched),
            "incomplete_scope": len(incomplete),
        },
    }
