
import os
import json
import requests

from dotenv import load_dotenv
from langchain_core.tools import tool
from jira_client import JiraClient

load_dotenv()

jira = JiraClient()

PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY", "KAN")
DATASET_LABEL = os.getenv(
    "DATASET_LABEL",
    "tyn-release-assessment-v2"
)

ISSUE_FIELDS = (
    "project,labels,summary,description,"
    "issuetype,status,issuelinks,created,updated"
)


def jira_get(path, params=None):
    """Make an authenticated Jira GET request."""

    url = f"{jira.base_url}/rest/api/3/{path}"

    response = jira.session.get(url, params=params)
    response.raise_for_status()

    return response.json()


def check_scope(issue_key):
    """Ensure an issue belongs to our assessment dataset."""

    data = jira_get(
        f"issue/{issue_key}",
        params={"fields": ISSUE_FIELDS}
    )

    fields = data.get("fields", {})
    labels = fields.get("labels", [])
    project = fields.get("project", {}).get("key")

    if project != PROJECT_KEY:
        raise ValueError("Issue is outside the assessment project.")

    if DATASET_LABEL not in labels:
        raise ValueError("Issue is outside the assessment dataset.")

    return data


def format_issue(data):
    """Return useful issue information."""

    fields = data.get("fields", {})

    return {
        "issue_key": data.get("key"),
        "summary": fields.get("summary"),
        "description": fields.get("description"),
        "issue_type": fields.get("issuetype", {}).get("name"),
        "status": fields.get("status", {}).get("name"),
        "labels": fields.get("labels", []),
        "links": fields.get("issuelinks", [])
    }


@tool
def search_issues(
    query: str = "",
    source_id: str = "",
    max_results: int = 10
) -> str:
    """
    Search Jira assessment records.

    Use source_id to find a specific imported source record,
    or query to search issue text.

    Searches are always restricted to the configured project
    and assessment dataset label.
    """

    if not query.strip() and not source_id.strip():
        return "Provide a search query or source_id."

    max_results = max(1, min(max_results, 50))

    jql_parts = [
        f'project = "{PROJECT_KEY}"',
        f'labels = "{DATASET_LABEL}"'
    ]

    if source_id.strip():
        source_label = "source-" + source_id.strip().lower()
        jql_parts.append(f'labels = "{source_label}"')

    if query.strip():
        safe_query = (
            query.strip()
            .replace("\\", "\\\\")
            .replace('"', '\\"')
        )
        jql_parts.append(f'text ~ "{safe_query}"')

    jql = " AND ".join(jql_parts) + " ORDER BY key ASC"

    results = []
    next_page_token = None

    while len(results) < max_results:

        params = {
            "jql": jql,
            "maxResults": min(50, max_results - len(results)),
            "fields": ISSUE_FIELDS
        }

        if next_page_token:
            params["nextPageToken"] = next_page_token

        data = jira_get("search/jql", params=params)

        batch = data.get("issues", [])
        results.extend(format_issue(issue) for issue in batch)

        next_page_token = data.get("nextPageToken")

        if not next_page_token or not batch:
            break

    return json.dumps(results, default=str)


@tool
def get_issue(issue_key: str) -> str:
    """
    Retrieve a Jira issue only if it belongs to the
    configured assessment project and dataset label.
    """

    data = check_scope(issue_key)

    return json.dumps(format_issue(data), default=str)


@tool
def get_comments(issue_key: str) -> str:
    """
    Retrieve all comments for an in-scope Jira issue.

    Comment body contains the original scenario evidence.
    Jira-native author and timestamps are intentionally omitted
    because they belong to the importer, not the source scenario.
    """

    check_scope(issue_key)

    comments = []
    start_at = 0

    while True:

        data = jira_get(
            f"issue/{issue_key}/comment",
            params={
                "startAt": start_at,
                "maxResults": 100
            }
        )

        batch = data.get("comments", [])

        for comment in batch:
            comments.append({
                "comment_id": comment.get("id"),
                "body": comment.get("body")
            })

        start_at += len(batch)

        if not batch or start_at >= data.get("total", 0):
            break

    return json.dumps(comments, default=str)


@tool
def get_linked_issues(issue_key: str) -> str:
    """
    Retrieve linked issues that also belong to the
    configured assessment project and dataset label.
    """

    data = check_scope(issue_key)

    links = data.get("fields", {}).get("issuelinks", [])

    linked_results = []

    for link in links:

        link_type = link.get("type", {}).get("name")

        for direction in ("inwardIssue", "outwardIssue"):

            linked_issue = link.get(direction)

            if not linked_issue:
                continue

            linked_key = linked_issue.get("key")

            try:
                linked_data = check_scope(linked_key)

                linked_results.append({
                    "link_type": link_type,
                    "direction": direction,
                    "issue": format_issue(linked_data)
                })

            except (ValueError, requests.exceptions.RequestException):
                # Do not expose issues outside the assessment scope.
                continue

    return json.dumps(linked_results, default=str)


# Tools available to the LangGraph agent.
jira_tools = [
    search_issues,
    get_issue,
    get_comments,
    get_linked_issues
]
