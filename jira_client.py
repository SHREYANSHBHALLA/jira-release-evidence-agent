
import os
import requests
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth

load_dotenv()

JIRA_BASE_URL = os.getenv("JIRA_BASE_URL")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")
JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY", "KAN")


class JiraClient:

    def __init__(self):

        if not all([JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN]):
            raise ValueError(
                "Missing Jira credentials. Check your .env file."
            )

        self.base_url = JIRA_BASE_URL.rstrip("/")

        self.session = requests.Session()

        self.session.auth = HTTPBasicAuth(
            JIRA_EMAIL,
            JIRA_API_TOKEN
        )

        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json"
        })

    # Test Jira authentication
    def test_connection(self):

        url = f"{self.base_url}/rest/api/3/myself"

        response = self.session.get(url)
        response.raise_for_status()

        user = response.json()

        return {
            "display_name": user.get("displayName"),
            "account_id": user.get("accountId"),
            "email": user.get("emailAddress")
        }

    # Get Jira project details
    def get_project(self, project_key):

        url = f"{self.base_url}/rest/api/3/project/{project_key}"

        response = self.session.get(url)
        response.raise_for_status()

        project = response.json()

        return {
            "id": project.get("id"),
            "name": project.get("name"),
            "key": project.get("key"),
            "project_type": project.get("projectTypeKey")
        }

    # Get available issue types
    def get_issue_types(self, project_id):

        url = f"{self.base_url}/rest/api/3/issuetype/project"

        response = self.session.get(
            url,
            params={"projectId": project_id}
        )

        response.raise_for_status()

        return [
            {
                "id": item["id"],
                "name": item["name"]
            }
            for item in response.json()
        ]

    # Get available Jira issue link types
    def get_link_types(self):

        url = f"{self.base_url}/rest/api/3/issueLinkType"

        response = self.session.get(url)
        response.raise_for_status()

        return [
            {
                "name": item["name"],
                "inward": item["inward"],
                "outward": item["outward"]
            }
            for item in response.json()["issueLinkTypes"]
        ]


if __name__ == "__main__":

    jira = JiraClient()

    try:

        # 1. Test authentication
        print("\nTesting Jira connection...")

        user = jira.test_connection()

        print("Jira connection successful!")
        print(user)

        # 2. Verify project
        print("\nChecking Jira project...")

        project = jira.get_project(JIRA_PROJECT_KEY)

        print("Project details:", project)

        # 3. Check issue types
        print("\nChecking available issue types...")

        issue_types = jira.get_issue_types(project["id"])

        for issue_type in issue_types:
            print(issue_type)

        # 4. Check issue link types
        print("\nChecking available issue link types...")

        link_types = jira.get_link_types()

        for link_type in link_types:
            print(link_type)

        print("\nAll Jira checks completed successfully!")

    except requests.exceptions.RequestException as e:

        print("\nJira request failed:", e)

    except Exception as e:

        print("\nError:", e)
