
import json
from pathlib import Path
from datetime import datetime, timezone

from workflow import assessment_workflow


# ----------------------------------
# 1. Assessment configuration
# ----------------------------------

PROJECT_KEY = "KAN"
DATASET_LABEL = "tyn-release-assessment-v2"

TARGET_CONTEXT = {
    "target_release": "R2.4",
    "target_commit": "b7a91f2",
    "target_service": "atlas-assistant",
    "target_environment": "production",
    "target_prompt": "p7",
}

# All 12 requirements are mandatory according to the Jira manifest.
REQUIREMENT_IDS = [
    f"REQ-{number:02d}"
    for number in range(1, 13)
]

PROGRESS_FILE = Path("assessment_progress.json")
REPORT_FILE = Path("assessment_report.json")


# ----------------------------------
# 2. Save and load progress
# ----------------------------------

def save_json(file_path, data):
    temporary_path = file_path.with_suffix(".tmp")

    with open(temporary_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)

    temporary_path.replace(file_path)


def load_progress():
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, "r", encoding="utf-8") as file:
            progress = json.load(file)

        print("Existing assessment progress found.")
        return progress

    return {
        "project_key": PROJECT_KEY,
        "dataset_label": DATASET_LABEL,
        "target": TARGET_CONTEXT,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "requirement_results": [],
        "investigation_trace": [],
        "token_usage": {
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
        },
        "execution_errors": [],
    }


# ----------------------------------
# 3. Aggregate token usage
# ----------------------------------

def add_token_usage(total, current):
    current = current or {}

    for key in ("input_tokens", "output_tokens", "total_tokens"):
        total[key] = total.get(key, 0) + current.get(key, 0)

    return total


# ----------------------------------
# 4. Calculate overall release status
# ----------------------------------

def calculate_overall_status(results):

    mandatory_results = [
        result
        for result in results
        if result.get("mandatory", True)
    ]

    if not mandatory_results:
        return "NEEDS_REVIEW"

    decisions = [
        result.get("final_decision")
        for result in mandatory_results
    ]

    if any(decision == "FAIL" for decision in decisions):
        return "BLOCKED"

    if any(
        decision == "INSUFFICIENT_EVIDENCE"
        for decision in decisions
    ):
        return "NEEDS_REVIEW"

    if all(decision == "PASS" for decision in decisions):
        return "READY"

    return "NEEDS_REVIEW"


# ----------------------------------
# 5. Run one requirement
# ----------------------------------

def run_requirement(requirement_id):

    initial_state = {
        "project_key": PROJECT_KEY,
        "dataset_label": DATASET_LABEL,
        "current_requirement_id": requirement_id,

        **TARGET_CONTEXT,

        "token_usage": {},
        "requirement_results": [],
        "investigation_trace": [],
    }

    print("\n" + "=" * 55)
    print("Starting assessment:", requirement_id)
    print("=" * 55)

    result = assessment_workflow.invoke(initial_state)

    final_decision = result.get("final_decision")

    if not final_decision:
        raise RuntimeError(
            f"No final decision was produced for {requirement_id}"
        )

    if final_decision.get("requirement_id") != requirement_id:
        raise ValueError(
            f"Requirement ID mismatch for {requirement_id}"
        )

    print("\nRequirement:", requirement_id)
    print("Proposed decision:", final_decision.get("proposed_decision"))
    print("Reviewer status:", final_decision.get("review_status"))
    print("Final decision:", final_decision.get("final_decision"))

    return {
        "result": final_decision,
        "token_usage": result.get("token_usage", {}),
        "investigation_trace": result.get("investigation_trace", []),
    }


# ----------------------------------
# 6. Main assessment runner
# ----------------------------------

def main():

    progress = load_progress()

    completed_ids = {
        item["requirement_id"]
        for item in progress["requirement_results"]
    }

    pending_ids = [
        requirement_id
        for requirement_id in REQUIREMENT_IDS
        if requirement_id not in completed_ids
    ]

    print("\nJira Release Evidence Assessment")
    print("Target release:", TARGET_CONTEXT["target_release"])
    print("Total requirements:", len(REQUIREMENT_IDS))
    print("Already completed:", len(completed_ids))
    print("Remaining:", len(pending_ids))

    for requirement_id in pending_ids:

        try:
            output = run_requirement(requirement_id)

            requirement_result = output["result"]

            progress["requirement_results"].append(
                requirement_result
            )

            progress["investigation_trace"].extend(
                output["investigation_trace"]
            )

            progress["token_usage"] = add_token_usage(
                progress["token_usage"],
                output["token_usage"],
            )

            # Save immediately after each successful requirement.
            save_json(PROGRESS_FILE, progress)

            print("\nProgress saved for", requirement_id)

        except Exception as exc:

            error = {
                "requirement_id": requirement_id,
                "error": str(exc),
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
            }

            progress["execution_errors"].append(error)

            save_json(PROGRESS_FILE, progress)

            print("\nAssessment stopped due to an error.")
            print("Requirement:", requirement_id)
            print("Error:", exc)
            print("Completed results have been saved.")

            break

    # ----------------------------------
    # 7. Generate final report
    # ----------------------------------

    completed_ids = {
        item["requirement_id"]
        for item in progress["requirement_results"]
    }

    pending_ids = [
        requirement_id
        for requirement_id in REQUIREMENT_IDS
        if requirement_id not in completed_ids
    ]

    is_complete = len(pending_ids) == 0

    overall_status = (
        calculate_overall_status(
            progress["requirement_results"]
        )
        if is_complete
        else "IN_PROGRESS"
    )

    report = {
        "assessment_name": "Jira Release Evidence Assessment",
        "project_key": PROJECT_KEY,
        "dataset_label": DATASET_LABEL,
        "target": TARGET_CONTEXT,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "assessment_complete": is_complete,
        "overall_status": overall_status,
        "completed_requirements": len(completed_ids),
        "total_requirements": len(REQUIREMENT_IDS),
        "pending_requirements": pending_ids,
        "requirement_results": progress["requirement_results"],
        "investigation_trace": progress["investigation_trace"],
        "token_usage": progress["token_usage"],
        "execution_errors": progress["execution_errors"],
    }

    save_json(REPORT_FILE, report)

    print("\n" + "=" * 55)
    print("ASSESSMENT SUMMARY")
    print("=" * 55)

    print("Completed:", len(completed_ids), "/", len(REQUIREMENT_IDS))
    print("Pending:", pending_ids)
    print("Overall status:", overall_status)
    print("Token usage:", progress["token_usage"])

    print("\nReport saved to:", REPORT_FILE)
    print("Progress saved to:", PROGRESS_FILE)


if __name__ == "__main__":
    main()
