
import json
from pathlib import Path
from datetime import datetime, timezone

from workflow import assessment_workflow


# =====================================================
# CONFIGURATION
# =====================================================

REQUIREMENTS_TO_TEST = [
    "REQ-05",
    "REQ-09"
]

OUTPUT_FILE = Path("targeted_review_results.json")


def build_initial_state(requirement_id):

    return {
        "project_key": "KAN",
        "dataset_label": "tyn-release-assessment-v2",

        "current_requirement_id": requirement_id,

        "target_release": "R2.4",
        "target_commit": "b7a91f2",
        "target_service": "atlas-assistant",
        "target_environment": "production",
        "target_prompt": "p7",

        "token_usage": {},
        "requirement_results": [],
        "investigation_trace": []
    }


def save_results(results):

    output = {
        "assessment_type": "TARGETED_REVIEW_RERUN",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "requirements": results
    }

    OUTPUT_FILE.write_text(
        json.dumps(output, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


# =====================================================
# RUN TARGETED REQUIREMENTS
# =====================================================

def main():

    print("\n==========================================")
    print("TARGETED ASSESSMENT REVIEW TEST")
    print("==========================================")

    print("Requirements:", REQUIREMENTS_TO_TEST)
    print("Existing checkpoint and report will not be modified.")

    results = {}

    for requirement_id in REQUIREMENTS_TO_TEST:

        print("\n------------------------------------------")
        print("Starting:", requirement_id)
        print("------------------------------------------")

        initial_state = build_initial_state(requirement_id)

        try:

            result = assessment_workflow.invoke(initial_state)

            final_result = result.get("final_decision")

            if not final_result:
                print("No final decision was produced.")
                results[requirement_id] = {
                    "status": "FAILED",
                    "error": "No final decision was produced."
                }

            else:

                print("\n========== RESULT ==========")

                print(
                    "Evaluator decision:",
                    final_result.get("proposed_decision")
                )

                print(
                    "Reviewer status:",
                    final_result.get("review_status")
                )

                print(
                    "Reviewer suggestion:",
                    final_result.get("review_suggested_decision")
                )

                print(
                    "Final decision:",
                    final_result.get("final_decision")
                )

                print("\nReasoning:")
                print(final_result.get("reasoning"))

                print("\nReviewer reasoning:")
                print(final_result.get("review_reasoning"))

                print("\nValidation errors:")
                print(final_result.get("validation_errors"))

                results[requirement_id] = {
                    "status": "COMPLETED",
                    "final_decision": final_result,
                    "proposed_assessment": result.get(
                        "proposed_assessment"
                    ),
                    "review_result": result.get(
                        "review_result"
                    ),
                    "validation_results": result.get(
                        "validation_results"
                    ),
                    "token_usage": result.get("token_usage", {}),
                    "investigation_trace": result.get(
                        "investigation_trace", []
                    )
                }

        except Exception as error:

            print(
                f"\nError while processing {requirement_id}: {error}"
            )

            results[requirement_id] = {
                "status": "FAILED",
                "error": str(error)
            }

        # Save after each requirement so completed tests
        # are preserved even if the next test fails.
        save_results(results)

    print("\n==========================================")
    print("TARGETED TEST SUMMARY")
    print("==========================================")

    for requirement_id, data in results.items():

        if data["status"] == "COMPLETED":
            decision = data["final_decision"]["final_decision"]

            print(f"{requirement_id}: {decision}")

        else:
            print(f"{requirement_id}: FAILED")

    print("\nResults saved to:", OUTPUT_FILE)
    print("Existing assessment files were not modified.")


if __name__ == "__main__":
    main()
