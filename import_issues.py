
import os
import json
import argparse
import requests

from dotenv import load_dotenv
from jira_client import JiraClient

load_dotenv()

PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY", "KAN")
DATASET_LABEL = "tyn-release-assessment-v2"
ISSUE_TYPE_ID = "10007"  # Task


def load_dataset():
    with open("dataset.json", "r", encoding="utf-8") as file:
        return json.load(file)


def load_mapping():
    if os.path.exists("source_id_mapping.json"):
        with open("source_id_mapping.json", "r") as file:
            return json.load(file)
    return {}


def save_mapping(mapping):
    temp_file = "source_id_mapping.tmp"

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(mapping, file, indent=2)

    os.replace(temp_file, "source_id_mapping.json")


def create_adf(text):
    paragraphs = []

    for line in str(text).splitlines() or [""]:
        paragraphs.append({
            "type": "paragraph",
            "content": [
                {
                    "type": "text",
                    "text": line
                }
            ] if line else []
        })

    return {
        "type": "doc",
        "version": 1,
        "content": paragraphs
    }


def build_description(record):

    content = f"""
Original Source ID: {record['source_id']}
Original Record Type: {record['kind']}
Original Recorded Status: {record.get('recorded_status', 'Unknown')}

Original Description:
{record.get('description', '')}

Original Linked Source IDs:
{json.dumps(record.get('links', []), ensure_ascii=False)}

Dataset Label: {DATASET_LABEL}
"""

    return create_adf(content)


def create_issue(jira, record):

    source_id = record["source_id"]

    source_label = f"source-{source_id.lower()}"

    labels = [
        DATASET_LABEL,
        source_label,
        f"kind-{record['kind'].lower()}"
    ]

    payload = {
        "fields": {
            "project": {
                "key": PROJECT_KEY
            },
            "issuetype": {
                "id": ISSUE_TYPE_ID
            },
            "summary": f"[{source_id}] {record['summary']}",
            "description": build_description(record),
            "labels": labels
        }
    }

    url = f"{jira.base_url}/rest/api/3/issue"

    response = jira.session.post(url, json=payload)
    response.raise_for_status()

    return response.json()


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of new issues to create"
    )

    args = parser.parse_args()

    dataset = load_dataset()
    records = dataset["records"]

    mapping = load_mapping()

    jira = JiraClient()

    print("Dataset records:", len(records))
    print("Already imported:", len(mapping))

    created = 0
    skipped = 0

    for record in records:

        source_id = record["source_id"]

        if source_id in mapping:
            skipped += 1
            continue

        if args.limit is not None and created >= args.limit:
            break

        try:

            issue = create_issue(jira, record)

            mapping[source_id] = {
                "jira_id": issue["id"],
                "jira_key": issue["key"]
            }

            save_mapping(mapping)

            created += 1

            print(
                f"[{created}] Created {source_id} "
                f"-> {issue['key']}"
            )

        except requests.exceptions.RequestException as error:

            print(f"Failed: {source_id}: {error}")
            print("Stopping import to avoid incomplete processing.")
            break

    print("\nImport summary")
    print("Created:", created)
    print("Skipped:", skipped)
    print("Total mapped:", len(mapping))


if __name__ == "__main__":
    main()
