
import json
import argparse
import requests
from collections import Counter
from dotenv import load_dotenv

from jira_client import JiraClient

load_dotenv()

DATASET_FILE = "dataset.json"
MAPPING_FILE = "source_id_mapping.json"


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def normalize_text(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def text_to_adf(text):
    """Convert original comment text into Jira ADF."""

    paragraphs = []

    for line in text.split("\n"):
        paragraphs.append({
            "type": "paragraph",
            "content": [{"type": "text", "text": line}] if line else []
        })

    return {
        "type": "doc",
        "version": 1,
        "content": paragraphs
    }


def adf_to_text(node):
    """Extract readable text from Jira ADF."""

    if isinstance(node, str):
        return node

    if not isinstance(node, dict):
        return ""

    node_type = node.get("type")

    if node_type == "text":
        return node.get("text", "")

    if node_type == "hardBreak":
        return "\n"

    content = "".join(
        adf_to_text(child)
        for child in node.get("content", [])
    )

    if node_type in ("paragraph", "heading"):
        return content + "\n"

    return content


def get_existing_comments(jira, issue_key):
    """Fetch all existing Jira comments with pagination."""

    url = f"{jira.base_url}/rest/api/3/issue/{issue_key}/comment"

    comments = []
    start_at = 0

    while True:
        response = jira.session.get(
            url,
            params={"startAt": start_at, "maxResults": 100}
        )
        response.raise_for_status()

        data = response.json()
        batch = data.get("comments", [])

        comments.extend(batch)
        start_at += len(batch)

        if not batch or start_at >= data.get("total", 0):
            break

    return comments


def add_comment(jira, issue_key, comment_text):
    """Create a comment in Jira."""

    url = f"{jira.base_url}/rest/api/3/issue/{issue_key}/comment"

    payload = {"body": text_to_adf(comment_text)}

    response = jira.session.post(url, json=payload)
    response.raise_for_status()

    return response.json()


def import_record_comments(jira, record, mapping):
    """Import comments for one source record."""

    source_id = record["source_id"]

    if source_id not in mapping:
        print(f"Skipping {source_id}: Jira issue not imported.")
        return 0, 0, 0

    issue_key = mapping[source_id]["jira_key"]
    original_comments = record.get("comments", [])

    existing_comments = get_existing_comments(jira, issue_key)

    existing_texts = Counter(
        normalize_text(
            adf_to_text(comment.get("body", {})).removesuffix("\n")
        )
        for comment in existing_comments
    )

    created = 0
    skipped = 0
    failed = 0

    for original_comment in original_comments:

        comment_text = normalize_text(original_comment)

        if existing_texts[comment_text] > 0:
            existing_texts[comment_text] -= 1
            skipped += 1
            continue

        try:
            result = add_comment(jira, issue_key, comment_text)

            existing_texts[comment_text] += 1
            created += 1

            print(
                f"Created comment on {issue_key} "
                f"(ID: {result.get('id')})"
            )

        except requests.exceptions.RequestException as error:
            failed += 1
            print(
                f"FAILED: {source_id} on {issue_key}: {error}"
            )

    return created, skipped, failed


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--source-id",
        help="Import comments for one source record only"
    )

    args = parser.parse_args()

    dataset = load_json(DATASET_FILE)
    mapping = load_json(MAPPING_FILE)

    jira = JiraClient()

    total_created = 0
    total_skipped = 0
    total_failed = 0
    total_unmapped = 0

    for record in dataset["records"]:

        source_id = record["source_id"]

        if args.source_id and source_id != args.source_id:
            continue

        if source_id not in mapping:
            total_unmapped += len(record.get("comments", []))
            print(f"Skipping {source_id}: no Jira mapping.")
            continue

        print(f"\nProcessing {source_id}...")

        created, skipped, failed = import_record_comments(
            jira,
            record,
            mapping
        )

        total_created += created
        total_skipped += skipped
        total_failed += failed

    print("\n" + "=" * 40)
    print("COMMENT IMPORT SUMMARY")
    print("=" * 40)
    print("Newly created:", total_created)
    print("Already present:", total_skipped)
    print("Failed:", total_failed)
    print("Unmapped:", total_unmapped)
    print(
        "Total accounted for:",
        total_created + total_skipped + total_failed + total_unmapped
    )
    print("=" * 40)


if __name__ == "__main__":
    main()
