import pytest
from faker import Faker
from utils.api_client import APIClient
from utils.jira_client import JiraClient
import os

fake = Faker()

# ── existing fixtures ────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def client():
    return APIClient()

@pytest.fixture
def sample_todo_payload():
    return {
        "title": fake.sentence(nb_words=4),
        "completed": False,
        "userId": fake.random_int(min=1, max=10)
    }

@pytest.fixture
def sample_post_payload():
    return {
        "title": fake.sentence(nb_words=5),
        "body": fake.paragraph(nb_sentences=3),
        "userId": fake.random_int(min=1, max=10)
    }

# ── JIRA plugin ──────────────────────────────────────────────────────────────

class JiraPlugin:
    def __init__(self):
        self.jira = JiraClient()
        self.environment = os.getenv("ENV", "dev")

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        outcome = yield
        report  = outcome.get_result()

        # Only trigger on the actual test call (not setup/teardown)
        # and only when the test has genuinely failed
        if report.when == "call" and report.failed:
            test_name     = item.nodeid                        # e.g. tests/functional/test_todos.py::TestGetTodos::test_get_all_todos_status_200
            error_message = str(report.longrepr)               # full traceback as string

            repro_steps = (
                f"1. Activate venv and install requirements.\n"
                f"2. Set ENV={self.environment} in .env file.\n"
                f"3. Run: pytest '{test_name}' -v\n"
                f"4. Observe failure: {error_message[:300]}"
            )

            self.jira.create_defect(
                test_name    = test_name,
                error_message= error_message,
                repro_steps  = repro_steps,
                environment  = self.environment
            )


def pytest_configure(config):
    """Register the JIRA plugin when pytest starts up."""
    config.pluginmanager.register(JiraPlugin(), "jira_plugin")