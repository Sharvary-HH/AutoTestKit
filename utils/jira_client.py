import os
import requests
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv

load_dotenv()

class JiraClient:
    def __init__(self):
        self.base_url   = os.getenv("JIRA_URL")
        self.email      = os.getenv("JIRA_EMAIL")
        self.token      = os.getenv("JIRA_API_TOKEN")
        self.project    = os.getenv("JIRA_PROJECT_KEY", "AUT")
        self.auth       = HTTPBasicAuth(self.email, self.token)
        self.headers    = {
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        self._enabled   = all([self.base_url, self.email, self.token])

    # ── severity classifier ──────────────────────────────────────────────────

    def classify_severity(self, test_name: str, error_message: str) -> str:
        """
        Rules:
          critical → auth, login, security tests
          high     → post, put, delete, create, update
          medium   → get, list, filter tests
          low      → edge cases, boundary, performance
        """
        name = test_name.lower()
        if any(kw in name for kw in ["auth", "login", "security", "token"]):
            return "Critical"
        if any(kw in name for kw in ["post", "create", "put", "delete", "update"]):
            return "High"
        if any(kw in name for kw in ["get", "list", "filter", "fetch"]):
            return "Medium"
        return "Low"

    # ── duplicate detection ──────────────────────────────────────────────────

    def ticket_already_exists(self, test_name: str) -> bool:
        """Search JIRA for an open ticket with the same test name summary."""
        if not self._enabled:
            return False
        jql = (
            f'project = {self.project} '
            f'AND summary ~ "{test_name}" '
            f'AND status != Done '
            f'ORDER BY created DESC'
        )
        url = f"{self.base_url}/rest/api/3/issue/search"
        try:
            response = requests.get(
                url,
                headers=self.headers,
                auth=self.auth,
                params={"jql": jql, "maxResults": 1}
            )
            if response.status_code == 200:
                return response.json().get("total", 0) > 0
        except requests.RequestException:
            pass
        return False

    # ── ticket creation ──────────────────────────────────────────────────────

    def create_defect(
        self,
        test_name: str,
        error_message: str,
        repro_steps: str,
        environment: str = "dev"
    ) -> dict:
        """
        Creates a JIRA bug ticket. Skips silently if:
          - credentials are missing (local dev without .env)
          - a ticket for this test already exists (open)
        Returns the created issue key or a status dict.
        """
        if not self._enabled:
            print(f"[JiraClient] Skipping — JIRA credentials not configured.")
            return {"status": "skipped", "reason": "no credentials"}

        if self.ticket_already_exists(test_name):
            print(f"[JiraClient] Skipping — open ticket already exists for: {test_name}")
            return {"status": "skipped", "reason": "duplicate"}

        severity = self.classify_severity(test_name, error_message)

        summary = f"[AutoTestKit] Test failed: {test_name}"

        # JIRA's Atlassian Document Format (ADF) for the description field
        description = {
            "version": 1,
            "type": "doc",
            "content": [
                {
                    "type": "heading",
                    "attrs": {"level": 3},
                    "content": [{"type": "text", "text": "Test failure details"}]
                },
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "Test name: ", "marks": [{"type": "strong"}]},
                        {"type": "text", "text": test_name}
                    ]
                },
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "Environment: ", "marks": [{"type": "strong"}]},
                        {"type": "text", "text": environment}
                    ]
                },
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "Severity: ", "marks": [{"type": "strong"}]},
                        {"type": "text", "text": severity}
                    ]
                },
                {
                    "type": "heading",
                    "attrs": {"level": 3},
                    "content": [{"type": "text", "text": "Error message"}]
                },
                {
                    "type": "codeBlock",
                    "content": [{"type": "text", "text": error_message[:2000]}]
                },
                {
                    "type": "heading",
                    "attrs": {"level": 3},
                    "content": [{"type": "text", "text": "Reproduction steps"}]
                },
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": repro_steps}]
                }
            ]
        }

        payload = {
            "fields": {
                "project":     {"key": self.project},
                "summary":     summary,
                "description": description,
                "issuetype":   {"name": "Bug"},
                "priority":    {"name": severity if severity != "Critical" else "Highest"},
                "labels":      ["AutoTestKit", environment, severity.lower()]
            }
        }

        url = f"{self.base_url}/rest/api/3/issue"
        try:
            response = requests.post(
                url,
                json=payload,
                headers=self.headers,
                auth=self.auth
            )
            if response.status_code == 201:
                key = response.json().get("key")
                print(f"[JiraClient] Created ticket: {key} | {severity} | {test_name}")
                return {"status": "created", "key": key, "severity": severity}
            else:
                print(f"[JiraClient] Failed to create ticket: {response.status_code} {response.text}")
                return {"status": "error", "code": response.status_code}
        except requests.RequestException as e:
            print(f"[JiraClient] Request error: {e}")
            return {"status": "error", "reason": str(e)}