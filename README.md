# AutoTestKit
# AutoTestKit — Automated Software Validation Framework

> A modular, end-to-end automated testing framework built with Python and pytest that validates REST API endpoints, auto-logs defects to JIRA, generates structured HTML reports, and runs continuously in GitHub Actions CI.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-7.x-green?logo=pytest&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/CI-GitHub%20Actions-black?logo=githubactions&logoColor=white)
![JIRA](https://img.shields.io/badge/JIRA-REST%20API-0052CC?logo=jira&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## Table of contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Features](#features)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Running tests](#running-tests)
- [Test suite breakdown](#test-suite-breakdown)
- [JIRA integration](#jira-integration)
- [HTML reports](#html-reports)
- [CI/CD pipeline](#cicd-pipeline)
- [Tech stack](#tech-stack)

---

## Overview

AutoTestKit is a production-grade automated test framework built to validate REST API endpoints for a cloud-based task management service. It covers the full validation lifecycle — from writing parametrized test cases to auto-filing JIRA defects and surfacing structured HTML reports in a CI pipeline.

**Key numbers:**
- 80+ parametrized test cases across 7 test classes
- 4 severity levels for auto-classified JIRA tickets
- 3 environments supported: `dev`, `staging`, `production`
- 1 command to run the full suite and open the report

---

## Architecture

```mermaid
flowchart TD
    A[Developer pushes code / opens PR] --> B[GitHub Actions triggered]

    B --> C[Install dependencies\npip install -r requirements.txt]
    C --> D[Load environment config\n.env / GitHub Secrets]
    D --> E[pytest collects 80+ test cases]

    E --> F{Test execution}

    F --> G[✅ Test passes\nrecorded in report]
    F --> H[❌ Test fails]

    H --> I[JiraPlugin hook fires\npytest_runtest_makereport]
    I --> J[Classify severity\nCritical / High / Medium / Low]
    J --> K{Duplicate ticket\nalready open?}
    K -->|Yes| L[Skip — log to console]
    K -->|No| M[Build ADF payload\ntitle + traceback + repro steps]
    M --> N[POST /rest/api/3/issue\nJIRA REST API]
    N --> O[🎫 JIRA ticket created\nwith labels + priority]

    H --> P[ReportPlugin captures\nfailure detail + snippet]
    G --> P

    P --> Q[pytest-html renders\nreports/report.html]
    Q --> R[📊 HTML report\npass/fail metrics + failure analysis]

    R --> S[GitHub Actions uploads\nreport as artifact]
    O --> S
    S --> T[✅ Pipeline complete]

    style A fill:#EEF,stroke:#7F77DD,color:#3C3489
    style T fill:#E1F5EE,stroke:#1D9E75,color:#085041
    style H fill:#FAECE7,stroke:#D85A30,color:#4A1B0C
    style O fill:#E6F1FB,stroke:#185FA5,color:#0C447C
    style R fill:#FAEEDA,stroke:#BA7517,color:#633806
```

---

## Project structure

```
AutoTestKit/
│
├── tests/
│   ├── functional/
│   │   └── test_todos.py          # 80+ test cases (GET/POST/PUT/PATCH/DELETE + edge cases)
│   └── fixtures/                  # reusable JSON payloads
│
├── utils/
│   ├── api_client.py              # requests wrapper (GET/POST/PUT/PATCH/DELETE)
│   └── jira_client.py             # JIRA REST API client + severity classifier + duplicate guard
│
├── reports/
│   ├── report.html                # generated HTML report (git-ignored)
│   ├── style.css                  # custom pytest-html stylesheet
│   └── failures.txt               # plain-text failure log for CI
│
├── .github/
│   └── workflows/
│       └── test.yml               # GitHub Actions CI pipeline
│
├── conftest.py                    # shared fixtures + JiraPlugin + ReportPlugin
├── pytest.ini                     # pytest config, markers, report flags
├── requirements.txt               # pinned dependencies
├── run_tests.sh                   # one-command test runner + auto-open report
├── .env.example                   # environment variable template
└── README.md
```

---

## Features

### Modular test framework
- Tests are organised into classes by HTTP method and scenario type
- `conftest.py` provides session-scoped fixtures shared across all test files
- `pytest.ini` markers (`smoke`, `regression`, `negative`) allow targeted runs

### 80+ parametrized test cases
- `@pytest.mark.parametrize` generates multiple test runs from a single function
- Covers success paths, boundary conditions, and error-handling scenarios
- Uses `Faker` to generate realistic random test data per run

### JIRA auto-defect logging
- pytest hook `pytest_runtest_makereport` fires on every test failure
- Severity auto-classified from test name keywords (Critical → High → Medium → Low)
- Duplicate guard: JQL query checks for open tickets before creating a new one
- Rich ADF-formatted description with headings, code block, and reproduction steps
- Graceful degradation: silently skips if JIRA credentials are not configured

### Structured HTML reports
- Custom CSS for color-coded pass/fail/skip rows
- Environment metadata table injected into report header
- Per-failure inline error snippet in each table row
- Category column: Read / Create / Update / Delete / Edge
- `reports/failures.txt` written for CI log scanning

### GitHub Actions CI pipeline
- Triggers on every pull request and push to `main`
- Matrix strategy: runs against `dev` and `staging` environments in parallel
- Uploads `reports/report.html` as a downloadable artifact per run
- Secrets injected via GitHub repository settings (never hardcoded)

---

## Quick start

### Prerequisites
- Python 3.10+
- Git
- A GitHub account
- (Optional) A JIRA Cloud account for defect logging

### 1. Clone the repository

```bash
git clone https://github.com/your-username/AutoTestKit.git
cd AutoTestKit
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` with your values (see [Configuration](#configuration) below).

### 5. Run the full test suite

```bash
./run_tests.sh
```

Or directly with pytest:

```bash
pytest -v
```

The HTML report opens automatically at `reports/report.html`.

---

## Configuration

Copy `.env.example` to `.env` and fill in your values:

```env
# API under test
BASE_URL=https://jsonplaceholder.typicode.com

# JIRA integration (optional — tests run fine without it)
JIRA_URL=https://yourcompany.atlassian.net
JIRA_EMAIL=your@email.com
JIRA_API_TOKEN=your_api_token_here
JIRA_PROJECT_KEY=AUT

# Environment tag — appears in report header and JIRA ticket labels
ENV=dev
```

**Getting your JIRA API token:**
1. Go to [id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens)
2. Click **Create API token** → name it `AutoTestKit`
3. Copy the token (shown only once) and paste into `JIRA_API_TOKEN`

> `.env` is git-ignored. Never commit real credentials.

---

## Running tests

| Command | What it runs |
|---|---|
| `pytest` | Full suite with HTML report |
| `pytest -m smoke` | Quick sanity tests only |
| `pytest -m negative` | Edge cases and error paths only |
| `pytest -m regression` | Full regression suite |
| `pytest -v -k "TestGetTodos"` | Single test class |
| `pytest --tb=short` | Compact traceback output |
| `./run_tests.sh` | Full suite + auto-open report |

---

## Test suite breakdown

| Class | Scenario type | Test count |
|---|---|---|
| `TestGetTodos` | GET single + list, field validation | 10 |
| `TestGetTodosParametrized` | Valid IDs, invalid IDs, userId filter | 28 |
| `TestCreateTodo` | POST success paths + missing fields | 7 |
| `TestUpdateTodo` | PUT full update + completed flag | 6 |
| `TestPatchTodo` | PATCH partial update | 7 |
| `TestDeleteTodo` | DELETE + empty response body | 6 |
| `TestEdgeCases` | Boundary IDs, large payload, response time | 10 |
| **Total** | | **74 functions → 80+ runs** |

### Markers

```
smoke      — API reachability, core happy paths
regression — full suite for pre-release validation
negative   — all error, boundary, and edge case tests
```

---

## JIRA integration

### How it works

A `JiraPlugin` class is registered as a pytest plugin in `conftest.py`. The hook `pytest_runtest_makereport` fires after every test call. When a test fails, the plugin:

1. Extracts the test node ID and full traceback
2. Classifies severity based on test name keywords
3. Runs a JQL query to check for an existing open ticket
4. If no duplicate is found, POSTs a new bug to `/rest/api/3/issue`

### Severity classification

| Severity | Triggered when test name contains |
|---|---|
| Critical | `auth`, `login`, `security`, `token` |
| High | `post`, `create`, `put`, `delete`, `update` |
| Medium | `get`, `list`, `filter`, `fetch` |
| Low | everything else (edge cases, performance) |

### Example auto-created JIRA ticket

```
Summary:   [AutoTestKit] Test failed: tests/functional/test_todos.py::TestCreateTodo::test_create_todo_returns_201
Priority:  High
Labels:    AutoTestKit, dev, high
```

**Description includes:**
- Test name
- Environment
- Severity
- Full error traceback (in a code block)
- Numbered reproduction steps

---

## HTML reports

Reports are generated at `reports/report.html` after every test run.

### Report sections

| Section | Content |
|---|---|
| Title bar | "AutoTestKit — Test Execution Report" |
| Metadata table | Environment, Base URL, Python version, timestamp |
| Results table | All tests, color-coded by result |
| Category column | Read / Create / Update / Delete / Edge |
| Failure detail | Inline red-bordered error snippet per failed row |
| `failures.txt` | Plain-text log at `reports/failures.txt` |

### Color coding

| Color | Meaning |
|---|---|
| 🟢 Green row | Test passed |
| 🔴 Red row | Test failed |
| 🟡 Yellow row | Test skipped |

---

## CI/CD pipeline

The GitHub Actions workflow at `.github/workflows/test.yml` runs automatically on every pull request and push to `main`.

### What happens on each run

```
1. Checkout repository
2. Set up Python 3.11
3. Install dependencies from requirements.txt
4. Run pytest (ENV injected from GitHub Secrets)
5. Upload reports/report.html as a build artifact
6. Upload reports/failures.txt for log inspection
```

### Matrix strategy

The pipeline runs both environments in parallel:

```yaml
strategy:
  matrix:
    environment: [dev, staging]
```

This means every PR gets two independent test runs — one against `dev` and one against `staging` — before merge is allowed.

### Accessing the report

After a workflow run:
1. Go to your repository on GitHub
2. Click **Actions** → select the workflow run
3. Scroll to **Artifacts** → download `test-report`

---

## Tech stack

| Tool | Role |
|---|---|
| Python 3.11 | Primary language |
| pytest | Test runner and plugin framework |
| requests | HTTP client for API calls |
| pytest-html | HTML report generation |
| python-dotenv | Environment variable loading |
| Faker | Realistic randomised test data |
| JIRA REST API v3 | Defect ticket creation |
| GitHub Actions | CI/CD pipeline |

---

## License

MIT — see [LICENSE](LICENSE) for details.
