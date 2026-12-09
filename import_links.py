import json
import requests
from dotenv import load_dotenv

from jira_client import JiraClient

load_dotenv()

DATASET_FILE = "dataset.json"
MAPPING_FILE = "source_id_mapping.json"
LINK_TYPE = "Relates"


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def get_existing_links(jira, issue_key):
    """Retrieve existing Jira issue links."""

    url = f"{jira.base_url}/rest/api/3/issue/{issue_key}"

    response = jira.session.get(
        url,
        params={"fields": "issuelinks"}
    )

    response.raise_for_status()

    links = response.json()["fields"].get("issuelinks", [])

    existing_pairs = set()

    for link in links:
        inward = link.get("inwardIssue", {}).get("key")
        outward = link.get("outwardIssue", {}).get("key")

        if inward and outward:
            existing_pairs.add(frozenset([inward, outward]))

    return existing_pairs


def create_link(jira, source_key, target_key):

    url = f"{jira.base_url}/rest/api/3/issueLink"

    payload = {
        "type": {"name": LINK_TYPE},
        "inwardIssue": {"key": source_key},
        "outwardIssue": {"key": target_key}
    }

    response = jira.session.post(url, json=payload)
    response.raise_for_status()


def main():

    dataset = load_json(DATASET_FILE)
    mapping = load_json(MAPPING_FILE)

    jira = JiraClient()

    processed_pairs = set()

    created = 0
    skipped = 0
    missing = 0
    failed = 0

    print("Starting Jira relationship import...")

    for record in dataset["records"]:

        source_id = record["source_id"]

        if source_id not in mapping:
            missing += 1
            continue

        source_key = mapping[source_id]["jira_key"]

        existing_pairs = get_existing_links(
            jira,
            source_key
        )

        for target_id in record.get("links", []):

            if target_id not in mapping:
                missing += 1
                print(f"Missing mapping: {target_id}")
                continue

            target_key = mapping[target_id]["jira_key"]

            if source_key == target_key:
                continue

            pair = frozenset([source_id, target_id])

            if pair in processed_pairs:
                continue

            processed_pairs.add(pair)

            jira_pair = frozenset([source_key, target_key])

            if jira_pair in existing_pairs:
                skipped += 1
                continue

            try:

                create_link(
                    jira,
                    source_key,
                    target_key
                )

                existing_pairs.add(jira_pair)
                created += 1

                print(
                    f"Linked {source_id} ({source_key}) "
                    f"to {target_id} ({target_key})"
                )

            except requests.exceptions.RequestException as error:

                failed += 1

                print(
                    f"Failed linking {source_id} "
                    f"to {target_id}: {error}"
                )

    print("\nRelationship import summary")
    print("Created:", created)
    print("Already existing:", skipped)
    print("Missing mappings:", missing)
    print("Failed:", failed)


if __name__ == "__main__":
    main()
