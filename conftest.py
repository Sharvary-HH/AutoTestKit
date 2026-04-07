import pytest
from faker import Faker
from utils.api_client import APIClient
from utils.jira_client import JiraClient
import os
import datetime
import platform
import sys

try:
    from pytest_html import extras
except ImportError:
    extras = None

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
            test_name     = item.nodeid
            error_message = str(report.longrepr)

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

# ── HTML Report Plugin ───────────────────────────────────────────────────────

class ReportPlugin:
    """
    Extends pytest-html with:
      - Environment metadata table
      - Custom CSS (pass=green, fail=red, clean fonts)
      - Per-failure extra section with error summary
      - Summary counts injected into the report title
    """

    def __init__(self):
        self.environment  = os.getenv("ENV", "dev")
        self.base_url     = os.getenv("BASE_URL", "https://jsonplaceholder.typicode.com")
        self.passed       = 0
        self.failed       = 0
        self.skipped      = 0
        self.errors       = 0
        self.failed_tests = []  # collect failures for analysis section

    # ── inject custom CSS into the report ────────────────────────────────────

    def pytest_html_report_title(self, report):
        report.title = "AutoTestKit — Test Execution Report"

    def pytest_html_results_summary(self, prefix, summary, postfix):
        prefix.extend([
            f"<div style='"
            f"display:flex;gap:24px;flex-wrap:wrap;align-items:center;"
            f"background:rgba(255,255,255,0.85);backdrop-filter:blur(10px);"
            f"padding:16px 24px;border-radius:14px;margin:12px 0;"
            f"border:1px solid rgba(0,0,0,0.06);"
            f"box-shadow:0 2px 8px rgba(0,0,0,0.04);font-size:14px;color:#64748b'>"
            f"<span>🌐 <strong style='color:#1e293b'>{self.environment.upper()}</strong></span>"
            f"<span>🔗 <strong style='color:#1e293b'>{self.base_url}</strong></span>"
            f"<span>🕒 <strong style='color:#1e293b'>{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}</strong></span>"
            f"</div>"
        ])

    # ── track pass/fail counts ────────────────────────────────────────────────

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        outcome = yield
        report  = outcome.get_result()

        if report.when == "call":
            if report.passed:
                self.passed += 1
            elif report.failed:
                self.failed += 1
                self.failed_tests.append({
                    "name" : item.nodeid,
                    "error": str(report.longrepr)[:500]
                })
            elif report.skipped:
                self.skipped += 1

        # inject a styled extra block into each failed test row
        if report.when == "call" and report.failed and extras:
            error_snippet = str(report.longrepr)[:400]
            extra_html = (
                f"<div style='"
                f"background:#fef2f2;border-left:4px solid #ef4444;"
                f"padding:14px 18px;margin:10px 0;border-radius:10px;"
                f"font-family:JetBrains Mono, monospace;font-size:12.5px;color:#991b1b;"
                f"white-space:pre-wrap;line-height:1.6;"
                f"box-shadow:0 1px 4px rgba(239,68,68,0.1)'>"
                f"{error_snippet}"
                f"</div>"
            )
            report.extras = getattr(report, "extras", [])
            report.extras.append(extras.html(extra_html))

    # ── write failure analysis section at end of report ──────────────────────

    def pytest_sessionfinish(self, session, exitstatus):
        """Write a plain-text failure summary to reports/failures.txt for CI logs."""
        if not self.failed_tests:
            return
        os.makedirs("reports", exist_ok=True)
        with open("reports/failures.txt", "w") as f:
            f.write(f"AutoTestKit — Failure Summary\n")
            f.write(f"Run: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Environment: {self.environment}\n")
            f.write("=" * 60 + "\n\n")
            for i, t in enumerate(self.failed_tests, 1):
                f.write(f"{i}. {t['name']}\n")
                f.write(f"   {t['error'][:300]}\n\n")
        print(f"\n[ReportPlugin] Failure summary written to reports/failures.txt")


# ── module-level hooks ───────────────────────────────────────────────────────

def pytest_configure(config):
    """Register both plugins, generate CSS, and inject environment metadata."""
    os.makedirs("reports", exist_ok=True)
    css = r"""
    /* ── AutoTestKit · Premium Report Theme ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap');

    :root {
      --bg:        #f8f6f3;
      --card:      rgba(255,255,255,0.82);
      --border:    rgba(0,0,0,0.07);
      --text:      #1e293b;
      --muted:     #64748b;
      --accent:    #6366f1;
      --pass:      #10b981;
      --fail:      #ef4444;
      --skip:      #f59e0b;
      --radius:    14px;
    }

    *, *::before, *::after { box-sizing: border-box; }

    body {
      font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
      background: var(--bg) !important;
      color: var(--text) !important;
      margin: 0 !important;
      padding: 32px 48px 48px !important;
      min-height: 100vh;
      font-size: 14px !important;
    }

    /* ── Title ── */
    h1 {
      font-size: 2.2rem !important;
      font-weight: 900 !important;
      background: linear-gradient(135deg, #6366f1, #a855f7, #ec4899) !important;
      background-size: 200% 200% !important;
      animation: shimmer 4s ease infinite !important;
      -webkit-background-clip: text !important;
      -webkit-text-fill-color: transparent !important;
      color: transparent !important;
      margin: 0 0 4px !important;
      letter-spacing: -0.5px !important;
    }
    @keyframes shimmer { 0%,100%{background-position:0% 50%} 50%{background-position:100% 50%} }

    h1 + p { color: var(--muted) !important; font-size: 13px !important; margin-bottom: 28px !important; }
    h1 + p a { color: var(--accent) !important; text-decoration: none !important; }

    h2 {
      font-size: 1.1rem !important;
      font-weight: 700 !important;
      color: var(--text) !important;
      border: none !important;
      margin: 0 0 16px !important;
    }
    p { color: var(--muted) !important; }

    /* ── Glass Cards ── */
    #environment {
      background: var(--card) !important;
      backdrop-filter: blur(14px) !important;
      -webkit-backdrop-filter: blur(14px) !important;
      border: 1px solid var(--border) !important;
      border-radius: var(--radius) !important;
      padding: 20px 24px !important;
      margin-bottom: 28px !important;
      box-shadow: 0 4px 20px rgba(0,0,0,0.04) !important;
      border-collapse: collapse !important;
    }
    #environment tr { border: none !important; }
    #environment tr:nth-child(odd) { background: rgba(99,102,241,0.03) !important; }
    #environment td, #environment th {
      padding: 11px 16px !important; font-size: 13.5px !important;
      border: none !important; border-bottom: 1px solid var(--border) !important;
    }
    #environment th { color: var(--muted) !important; font-weight: 600 !important; width: 200px !important; }
    #environment td { color: var(--text) !important; font-weight: 500 !important; }

    /* ── Summary Area ── */
    .summary { margin-bottom: 28px !important; }
    .run-count { font-size: 15px !important; font-weight: 600 !important; color: var(--text) !important; }
    .filter { font-size: 13px !important; color: var(--muted) !important; }

    /* filter checkboxes */
    .filters span { font-size: 13px !important; font-weight: 600 !important; margin-right: 8px !important; }
    .filters span.passed  { color: var(--pass) !important; }
    .filters span.failed  { color: var(--fail) !important; }
    .filters span.skipped { color: var(--skip) !important; }
    .filters span.error   { color: var(--fail) !important; }
    .filters span.xfailed { color: var(--skip) !important; }
    .filters span.xpassed { color: var(--skip) !important; }
    .filters span.rerun   { color: var(--muted) !important; }
    .filters span.retried { color: var(--muted) !important; }
    .filters input[type="checkbox"] { accent-color: var(--accent) !important; }

    .collapse button {
      color: var(--accent) !important; font-weight: 600 !important;
      text-decoration: none !important; font-size: 13px !important;
      transition: opacity 0.2s !important;
    }
    .collapse button:hover { opacity: 0.7 !important; }

    /* ── Results Table ── */
    #results-table {
      width: 100% !important;
      border: none !important;
      border-collapse: separate !important;
      border-spacing: 0 6px !important;
      font-size: 13.5px !important;
      color: var(--text) !important;
      background: transparent !important;
    }
    #results-table th {
      background: rgba(99,102,241,0.06) !important;
      color: var(--muted) !important;
      font-weight: 700 !important;
      font-size: 11px !important;
      text-transform: uppercase !important;
      letter-spacing: 0.8px !important;
      padding: 12px 16px !important;
      border: none !important;
    }
    #results-table th:first-child { border-radius: var(--radius) 0 0 var(--radius) !important; }
    #results-table th:last-child  { border-radius: 0 var(--radius) var(--radius) 0 !important; }

    #results-table tbody tr {
      transition: transform 0.15s ease, box-shadow 0.15s ease !important;
    }
    #results-table tbody tr:hover {
      transform: translateY(-1px) !important;
      box-shadow: 0 4px 16px rgba(99,102,241,0.10) !important;
    }
    #results-table td {
      padding: 13px 16px !important;
      border: none !important;
      background: var(--card) !important;
      vertical-align: middle !important;
      border-top: 1px solid var(--border) !important;
      border-bottom: 1px solid var(--border) !important;
    }
    #results-table td:first-child {
      border-left: 1px solid var(--border) !important;
      border-radius: var(--radius) 0 0 var(--radius) !important;
    }
    #results-table td:last-child {
      border-right: 1px solid var(--border) !important;
      border-radius: 0 var(--radius) var(--radius) 0 !important;
    }

    /* ── Row tinting ── */
    .passed td {
      border-color: rgba(16,185,129,0.25) !important;
      background: linear-gradient(90deg, rgba(16,185,129,0.06), var(--card)) !important;
    }
    .failed td {
      border-color: rgba(239,68,68,0.25) !important;
      background: linear-gradient(90deg, rgba(239,68,68,0.06), var(--card)) !important;
    }
    .skipped td {
      border-color: rgba(245,158,11,0.25) !important;
      background: linear-gradient(90deg, rgba(245,158,11,0.06), var(--card)) !important;
    }
    .error td {
      border-color: rgba(239,68,68,0.25) !important;
      background: linear-gradient(90deg, rgba(239,68,68,0.06), var(--card)) !important;
    }
    .passed td:first-child  { border-left: 3px solid var(--pass) !important; }
    .failed td:first-child  { border-left: 3px solid var(--fail) !important; }
    .skipped td:first-child { border-left: 3px solid var(--skip) !important; }
    .error td:first-child   { border-left: 3px solid var(--fail) !important; }

    /* ── Result badge ── */
    .col-result {
      font-weight: 800 !important; text-transform: uppercase !important;
      font-size: 0.75rem !important; letter-spacing: 0.6px !important;
    }
    .passed  .col-result { color: var(--pass) !important; }
    .failed  .col-result { color: var(--fail) !important; }
    .skipped .col-result { color: var(--skip) !important; }
    .error   .col-result { color: var(--fail) !important; }

    .passed  .col-result::before { content: "\2713\00a0" !important; }
    .failed  .col-result::before { content: "\2717\00a0" !important; }
    .skipped .col-result::before { content: "\25CB\00a0" !important; }

    /* ── Test name ── */
    .col-testId {
      font-family: 'JetBrains Mono', monospace !important;
      font-size: 12.5px !important;
      color: #334155 !important;
      word-break: break-word !important;
    }

    /* ── Duration ── */
    .col-duration {
      color: var(--muted) !important;
      font-family: 'JetBrains Mono', monospace !important;
      font-size: 12.5px !important;
      font-weight: 500 !important;
    }

    /* ── Log block ── */
    .logwrapper { background: #fef2f2 !important; border-radius: var(--radius) !important; overflow: hidden !important; }
    .logwrapper .log {
      background: #fef2f2 !important;
      color: #991b1b !important;
      border: none !important;
      border-radius: var(--radius) !important;
      padding: 16px 20px !important;
      font-family: 'JetBrains Mono', monospace !important;
      font-size: 12px !important;
      line-height: 1.65 !important;
    }
    .logwrapper .logexpander {
      background: #fecaca !important;
      color: #991b1b !important;
      border-color: #fca5a5 !important;
      border-radius: 8px !important;
      font-size: 12px !important;
      font-weight: 600 !important;
    }

    /* ── Extras ── */
    .extra { padding: 0 !important; }

    /* ── Sorting arrows ── */
    .sortable { cursor: pointer !important; }
    .sortable.desc:after, .sortable.asc:after { border-color: var(--accent) transparent transparent transparent !important; }
    .sortable.asc:after { border-color: transparent transparent var(--accent) transparent !important; }

    /* ── Environment header toggle ── */
    #environment-header { cursor: pointer !important; }
    #environment-header h2:hover::after,
    #environment-header.collapsed h2:hover::after {
      color: var(--muted) !important; font-size: 12px !important;
    }
    .col-result:hover::after,
    .col-result.collapsed:hover::after {
      color: var(--muted) !important; font-style: italic !important;
    }
    """
    with open("reports/style.css", "w") as f:
        f.write(css)

    config.pluginmanager.register(JiraPlugin(),  "jira_plugin")
    config.pluginmanager.register(ReportPlugin(), "report_plugin")
    config._metadata = {
        "Project"       : "AutoTestKit",
        "Environment"   : os.getenv("ENV", "dev"),
        "Base URL"      : os.getenv("BASE_URL", "https://jsonplaceholder.typicode.com"),
        "Python version": sys.version.split()[0],
        "Platform"      : platform.platform(),
        "Run time"      : datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

def pytest_html_results_table_header(cells):
    """Add a 'Category' column to the results table."""
    cells.insert(2, "<th>Category</th>")


def pytest_html_results_table_row(report, cells):
    """Populate the Category column with pill badges."""
    name = report.nodeid.lower()
    pill = (
        "display:inline-block;padding:3px 10px;border-radius:20px;"
        "font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.5px;"
    )
    if "edge" in name or "boundary" in name or "negative" in name:
        category = f"<td><span style='{pill}background:#fef3c7;color:#92400e'>Edge</span></td>"
    elif "create" in name or "post" in name:
        category = f"<td><span style='{pill}background:#dbeafe;color:#1e40af'>Create</span></td>"
    elif "update" in name or "put" in name or "patch" in name:
        category = f"<td><span style='{pill}background:#ede9fe;color:#5b21b6'>Update</span></td>"
    elif "delete" in name:
        category = f"<td><span style='{pill}background:#fee2e2;color:#991b1b'>Delete</span></td>"
    else:
        category = f"<td><span style='{pill}background:#d1fae5;color:#065f46'>Read</span></td>"
    cells.insert(2, category)