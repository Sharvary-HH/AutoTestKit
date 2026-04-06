from utils.jira_client import JiraClient

jira = JiraClient()

result = jira.create_defect(
    test_name     = "tests/functional/test_todos.py::TestGetTodos::test_get_all_todos_status_200",
    error_message = "AssertionError: assert 404 == 200\n  where 404 = response.status_code",
    repro_steps   = "1. Run pytest tests/functional/test_todos.py::TestGetTodos::test_get_all_todos_status_200\n2. Observe status code mismatch",
    environment   = "dev"
)

print(result)