
from workflow import assessment_workflow


def main():

    initial_state = {
        "project_key": "KAN",
        "dataset_label": "tyn-release-assessment-v2",

        "current_requirement_id": "REQ-12",

        "target_release": "R2.4",
        "target_commit": "b7a91f2",
        "target_service": "atlas-assistant",
        "target_environment": "production",
        "target_prompt": "p7",

        "token_usage": {},
        "requirement_results": [],
        "investigation_trace": []
    }

    print("\nStarting Jira Release Evidence Assessment...")
    print("Requirement:", initial_state["current_requirement_id"])

    # Execute the complete LangGraph workflow.
    result = assessment_workflow.invoke(initial_state)

    # Display the final requirement decision.
    final_result = result.get("final_decision")

    print("\n========== FINAL WORKFLOW RESULT ==========")

    if not final_result:
        print("No final decision was produced.")
        return

    print("Requirement:", final_result["requirement_id"])
    print("Evaluator decision:", final_result["proposed_decision"])
    print("Reviewer status:", final_result["review_status"])
    print("Final decision:", final_result["final_decision"])

    print("\nReasoning:")
    print(final_result["reasoning"])

    print("\nValidation errors:")
    print(final_result["validation_errors"])

    print("\nToken usage:")
    print(result.get("token_usage", {}))

    print("\nInvestigation trace:")
    for item in result.get("investigation_trace", []):
        print(item)

    print("\nWorkflow completed.")


if __name__ == "__main__":
    main()
