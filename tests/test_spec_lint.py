"""One good case and one bad case for each lint rule.

Good case: the rule gives no finding on the complete good spec.
Bad case: one small change to that spec makes the rule report.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/spec/scripts/spec_lint.py"
SPECS = ROOT / "tests/specs"
sys.path.insert(0, str(SCRIPT.parent))
import spec_lint

F, B, D, H = "good-feature", "good-bugfix", "good-design-first", "good-design-high"
U = "good-user-interface"
O = "good-before-flows"  # the design has File Changes, and Components and Interfaces in place of flows
DUP = "2. IF the loan has one renewal"
KEPT = "3. IF the Library refuses a second renewal, THEN THE Library SHALL keep the due date unchanged"
DECISION = "### Key Decisions\n\n| Decision | Choice | Rationale |\n|---|---|---|\n| Shape | %s | %s |\n\n---\n\n## Architecture"
# rule, severity, good spec, file, text to replace, new text, subject text in the message
BAD = [
    ("LEVEL_PART", "warning", H, "design.md", "```mermaid\nflowchart LR", "```text\nflowchart LR", "no diagram"),
    ("LEVEL_PART", "warning", H, "design.md", "| Component | Responsibility |", "| Name | Text |", "component table"),
    (
        "LEVEL_PART",
        "warning",
        H,
        "design.md",
        "| Message | From | To |",
        "| Message | From | Target |",
        "message table",
    ),
    (
        "LEVEL_PART",
        "warning",
        D,
        "design.md",
        "### `Library.renew(loan_id: int, today: date) -> Loan`\n\n```python\ndef renew",
        "### Library\n\nIt renews a loan.\n\n### `Library.renew(loan_id: int) -> Loan`\n\n```python\ndef renew",
        '"Library" has no signature',
    ),
    (
        "LEVEL_PART",
        "warning",
        D,
        "design.md",
        "```python\n@dataclass\nclass Loan:\n    due: date\n    renewals: int = 0  # new. Only `Library` writes it\n```",
        "No stored data changes.",
        "no exact type",
    ),
    (
        "LEVEL_PART",
        "warning",
        B,
        "design.md",
        "## Fix Implementation",
        "## Fix Implementation\n\nChange the guard.\n\n---\n\n## Code",
        "no code",
    ),
    (
        "CODE_FIRST",
        "warning",
        F,
        "design.md",
        "## Data Models",
        "## Renewal\n\n1. Read the loan\n2. Move the date\n\n---\n\n## Data Models",
        '"Renewal" has 2 steps and no code',
    ),
    (
        "CODE_FIRST",
        "warning",
        F,
        "design.md",
        "## Data Models",
        "## Renewal\n\n" + "One word more. " * 16 + "\n\n---\n\n## Data Models",
        '"Renewal" has 48 words of prose and no code',
    ),
    (
        "CODE_FIRST",
        "warning",
        U,
        "design.md",
        "### User Interface\n",
        "### User Interface\n\n" + "One word more. " * 27 + "\n",
        '"User Interface" has 92 words of prose.',
    ),
    (
        "UI_PART",
        "warning",
        U,
        "design.md",
        "### User Interface",
        "### Screens",
        "the flow changes the view LoanScreen.tsx",
    ),
    ("UI_PART", "warning", U, "design.md", "```diff\n <LoanScreen>", "```mermaid\n <LoanScreen>", "no component tree"),
    ("UI_PART", "warning", U, "design.md", "| When | The user sees |", "| State | Text |", "no table"),
    (
        "UI_PART",
        "warning",
        U,
        "design.md",
        "#### User Interface Tests",
        "#### Unit Tests",
        'no "#### User Interface Tests"',
    ),
    (
        "UI_PART",
        "warning",
        U,
        "design.md",
        "### Alternatives Considered",
        "### Theme\n\n```css\n:root { --primary: #123456; }\n```\n\n### Alternatives Considered",
        'Theme: Key Decisions has no row "Look"',
    ),
    (
        "UI_PART",
        "warning",
        U,
        "design.md",
        "### Alternatives Considered",
        "### Theme\n\n```css\n:root { --primary: <value>; }\n```\n\n### Alternatives Considered",
        "<value> is not a value",
    ),
    ("UI_BEHAVIOR", "warning", U, "design.md", "+<RenewButton>\n", "+useRenewLoan()\n", "does not start on the screen"),
    ("UI_BEHAVIOR", "warning", U, "design.md", " on(", " when ", "does not start on the screen"),
    ("SECTION_MISSING", "error", O, "design.md", "### File Changes", "### Files", "File Changes"),
    ("SECTION_MISSING", "error", F, "design.md", "### Flows", "### Paths", 'no "Flows" section'),
    (
        "FILE_CHANGES",
        "warning",
        D,
        "design.md",
        "```diff\n src/lending/",
        "```text\n src/lending/",
        "no file has a sign",
    ),
    (
        "FILE_CHANGES",
        "warning",
        F,
        "design.md",
        "!└── loans.py",
        "+└── loans.py",
        "each file is new",
    ),
    ("FILE_CHANGES", "warning", O, "design.md", "### File Changes", "### Folder Structure", "has only new files"),
    ("FILE_CHANGES", "warning", O, "design.md", "!└── loans.py", "+└── loans.py", "### Folder Structure"),
    (
        "FILE_CHANGES",
        "warning",
        F,
        "design.md",
        "### Alternatives Considered",
        "### Project Files\n\n```diff\n ruff.toml\n```\n\n### Alternatives Considered",
        "no file has a sign",
    ),
    ("FLOW_MISSING", "error", F, "design.md", "| Flow | Trigger |", "| Name | Trigger |", "Flows has no row"),
    ("FLOW_MISSING", "error", F, "design.md", "## Renew a loan", "## Renewal", 'Add "## Renew a loan"'),
    ("FLOW_MISSING", "error", F, "design.md", "### Files", "### Tree", '"### Files" is not there'),
    ("FLOW_MISSING", "error", F, "design.md", "### Call Tree", "### Calls", '"### Call Tree" is not there'),
    ("FLOW_MISSING", "error", F, "design.md", "### Implementation", "### Code", '"### Implementation" is not there'),
    ("FLOW_MISSING", "error", F, "design.md", "### Test Cases", "### Tests", '"### Test Cases" is not there'),
    (
        "FLOW_MISSING",
        "error",
        F,
        "design.md",
        "### Call Tree\n",
        "### Call Tree\n\nIt calls the library.\n\n### More\n",
        '"### Call Tree" has no code block',
    ),
    (
        "FLOW_MISSING",
        "error",
        F,
        "design.md",
        "### Test Cases\n",
        "### Test Cases\n\nSee below.\n\n### More\n",
        '"### Test Cases" has no test case',
    ),
    ("FLOW_PART", "warning", F, "design.md", "| Loan ID, today |", "| |", "has no data in"),
    ("FLOW_PART", "warning", F, "design.md", "Renew a loan", "Flow F1: Renew a loan", "has a number"),
    ("FLOW_PART", "warning", F, "design.md", "Renew a loan", "F1 Renew a loan", "has a number"),
    (
        "FLOW_PART",
        "warning",
        F,
        "design.md",
        "### Files\n",
        "### Implementation\n\n```text\nx\n```\n\n### Files\n",
        "the order is User Interface, Files, Call Tree, Implementation, Test Cases, Blast Radius",
    ),
    (
        "FLOW_PART",
        "warning",
        F,
        "design.md",
        "## Correctness Properties",
        "## Components and Interfaces\n\n### `f() -> int`\n\n---\n\n## Correctness Properties",
        "is a second place",
    ),
    *(
        (
            "FLOW_PART",
            "warning",
            F,
            "design.md",
            "## Correctness Properties",
            f"## {part}\n\nMore.\n\n---\n\n## Correctness Properties",
            f'"{part}" is a second place',
        )
        for part in ("Error Handling", "Testing Strategy", "User Interface")
    ),
    (
        "FLOW_PART",
        "warning",
        F,
        "design.md",
        "## Data Models",
        "## Return a loan\n\n### Call Tree\n\n```text\nx\n```\n\n---\n\n## Data Models",
        '"Return a loan" has no row in Flows',
    ),
    (
        "FLOW_PART",
        "warning",
        F,
        "design.md",
        "### Blast Radius",
        "### Unit Tests\n\nTest through `Library` (small):\n\n- **TC-9**: a loan → due is 2026-03-29 (1.1)\n\n### Blast Radius",
        "TC-9: no flow has this case",
    ),
    (
        "FLOW_PART",
        "warning",
        U,
        "design.md",
        "## Correctness Properties",
        "## Data Model\n\n```python\nx: int\n```\n\n---\n\n## Correctness Properties",
        "comes before the first flow",
    ),
    ("FLOW_PART", "warning", F, "design.md", "+Library.renew(", "+Library.extend(", "does not have renew"),
    (
        "FLOW_PART",
        "warning",
        F,
        "design.md",
        "#### `Library.renew(",
        "#### `Library.loan(loan_id: int) -> Loan`\n\nThe same.\n\n#### `Library.renew(",
        "has the code of loan two times",
    ),
    (
        "FLOW_PART",
        "warning",
        B,
        "design.md",
        "## Fix Implementation",
        "## Architecture\n\n### Flows\n\n| Flow | Trigger | Data in | Data out |\n|---|---|---|---|\n| Return a book | The desk | Loan ID | The fee |\n\n---\n\n## Fix Implementation",
        "a bugfix has no flows",
    ),
    (
        "FLOW_PART",
        "warning",
        F,
        "design.md",
        "+├── Library.loan(loan_id) -> Loan",
        "+├── Library.loan(loan_id)  # → Find a loan",
        "names no flow",
    ),
    (
        "FLOW_PART",
        "warning",
        F,
        "design.md",
        "# from the due date, so no day is lost (1.1)",
        "# 1.1, from the due date",
        "starts with the criterion 1.1",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "design.md",
        "!└── loans.py  # Loan.renewals and Library.renew\n",
        " # Loan.renewals and Library.renew\n!└── loans.py\n",
        "this comment is alone on its line",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "design.md",
        "```diff\n src/lending/\n",
        "```diff\n# the rules\n src/lending/\n",
        "this comment is alone on its line",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "design.md",
        " src/lending/\n!└── loans.py  # Loan.renewals and Library.renew\n tests/\n+└── test_renew.py\n",
        "!src/lending/loans.py\n+tests/test_renew.py\n",
        "list of paths and not a file tree",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "design.md",
        "### Alternatives Considered",
        "### Project Files\n\n```diff\n # the hook\n+lefthook.yml\n!README.md\n```\n\n### Alternatives Considered",
        "this comment is alone on its line",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "design.md",
        "!└── loans.py  # Loan.renewals and Library.renew\n",
        "!└── loans.py\n      # Loan.renewals and Library.renew\n",
        "this comment is alone on its line",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "design.md",
        "### Alternatives Considered",
        "### Project Files\n\n```diff\n+start.sh\n!README.md\n```\n\n```bash\n# the tables\nalembic upgrade head\n# the server\nuvicorn app:app\n```\n\n### Alternatives Considered",
        "empty line before the comment of each step",
    ),
    ("FLOW_PART", "warning", F, "design.md", "so no day is lost (1.1)", "so no day is lost (9.1)", "cites 9.1"),
    (
        "TASK_REF",
        "error",
        F,
        "tasks.md",
        '"design": ["Renew a loan"]',
        '"design": ["Call Tree"]',
        "each flow has that part",
    ),
    (
        "UI_ERROR",
        "warning",
        U,
        "design.md",
        '"renewal limit reached", inline message in `<Alert>` above the buttons',
        '"renewal limit reached" in `<RenewDialog>`',
        '"The server refuses the loan" does not say how',
    ),
    (
        "UI_ERROR",
        "warning",
        U,
        "design.md",
        '"Could not renew the loan", inline message in `<Alert>` above the buttons',
        '"Could not renew the loan", toast',
        '"No answer" does not say how',
    ),
    (
        "LEVEL_PART",
        "warning",
        B,
        "design.md",
        "--- a/src/lending/loans.py\n+++ b/src/lending/loans.py\n",
        "",
        "names no file",
    ),
    ("UI_CASE", "warning", U, "design.md", 'the button shows "Renewing…"', "the button waits", 'has "Renewing…"'),
    (
        "UI_CASE",
        "warning",
        U,
        "design.md",
        'the open dialog shows "Could not renew the loan"',
        "the dialog stays open",
        'User Interface: no case of "User Interface Tests" has "Could not renew the loan"',
    ),
    (
        "LONG",
        "warning",
        U,
        "design.md",
        "// the message of the route",
        "// " + "the message of the route " * 4,
        "this code comment has 20 words",
    ),
    (
        "MESSAGE_LOST",
        "warning",
        H,
        "design.md",
        "| `mail.sent` | Mail Worker | Library |",
        "| `mail.sent` | Mail Worker | Audit Log |",
        "Audit Log",
    ),
    (
        "MESSAGE_LOST",
        "warning",
        H,
        "design.md",
        "| `mail.sent` | Mail Worker | Library |",
        "| `mail.sent` | Mail Worker | |",
        "no receiver",
    ),
    ("SECTION_MISSING", "error", F, "requirements.md", "## Glossary", "## Words", "Glossary"),
    ("SECTION_MISSING", "error", F, "design.md", "### Blast Radius", "### Danger", "Blast Radius"),
    ("SECTION_MISSING", "error", B, "design.md", "## Root Cause", "## Reason", "Root Cause"),
    ("SECTION_MISSING", "error", B, "design.md", "## Testing Strategy", "## Tests", "Testing Strategy"),
    ("SECTION_MISSING", "error", D, "design.md", "## Introduction", "## Start", "Introduction"),
    (
        "SECTION_EMPTY",
        "error",
        O,
        "design.md",
        "`Loan.renewals: int = 0`. `Library` is the only writer.",
        "",
        "Data Models",
    ),
    (
        "REQ_HEADING",
        "error",
        F,
        "requirements.md",
        "### Requirement 2: Keep",
        "### Requirement 3: Keep",
        "Requirement 2",
    ),
    ("REQ_READY", "error", F, "requirements.md", "### Ready when", "### Later", 'no "- **Flow:**'),
    ("REQ_READY", "error", F, "requirements.md", "- **Flow:** A", "- A", 'no "- **Flow:**'),
    ("REQ_READY", "error", F, "requirements.md", "- **Typical input:** One", "- One", 'no "- **Typical input:**'),
    ("REQ_STORY", "error", F, "requirements.md", ", so that I can finish the book", "", "requirement 1"),
    (
        "CRIT_NONE",
        "error",
        F,
        "requirements.md",
        "1. WHEN a member returns a renewed loan, THE Library SHALL calculate the late fee from the new due date",
        "",
        "requirement 2",
    ),
    ("CRIT_ID", "error", F, "requirements.md", DUP, "1. IF the loan has one renewal", "1.1"),
    ("CRIT_ID", "error", F, "requirements.md", DUP, "3. IF the loan has one renewal", "must be 1.2"),
    (
        "CRIT_EARS",
        "error",
        F,
        "requirements.md",
        "THE Library SHALL refuse the renewal",
        "the library will refuse the renewal",
        "1.2",
    ),
    ("BUG_FORM", "error", B, "bugfix.md", "SHALL CONTINUE TO charge 0.75", "SHALL charge 0.75", "3.1"),
    ("BUG_FORM", "error", B, "bugfix.md", "the system charges", "the system SHALL charge", "1.1"),
    ("BUG_REPRO", "error", B, "bugfix.md", "### Reproduction Steps", "How it occurs:", "Reproduction"),
    ("SEAM_NONE", "error", F, "design.md", "through `Library`", "of `Library`", "no line above the test cases"),
    (
        "SEAM_NONE",
        "error",
        O,
        "design.md",
        "- **S1** (small): `Library`",
        "- `Library`",
        "the Testing Strategy names no seam",
    ),
    ("CASE_NONE", "error", B, "design.md", "- **TC-", "- **Case ", "no test case"),
    ("CASE_FIELD", "error", F, "design.md", "→ due is 2026-03-29", "", "TC-1"),
    ("CASE_REF", "error", F, "design.md", "(1.2)", "(9.9)", "9.9"),
    (
        "CASE_REF",
        "error",
        O,
        "design.md",
        "Test one operation at a time through `Library` (S1)",
        "Test through `Library` (S7)",
        "S7",
    ),
    (
        "CRIT_UNTESTED",
        "error",
        F,
        "design.md",
        '- **TC-2**: second renewal → LoanError "renewal limit reached" (1.2)\n',
        "",
        "1.2",
    ),
    ("PROP_FORM", "error", F, "design.md", "**Validates: Requirements 1.1**", "", "P1"),
    (
        "PROP_NONE",
        "error",
        B,
        "design.md",
        "**No property:** the rule has two exact cases, and the table covers each of them.",
        "None.",
        "no reason",
    ),
    ("ALT_SHAPE", "error", F, "design.md", "**Reason:** two modules own the due date in Shape B.", "", "Reason"),
    ("ALT_SHAPE", "error", F, "design.md", "#### Shape B: a Renewals module", "Other idea:", "Shape B"),
    ("BLAST_FACT", "error", F, "design.md", "**Proof:** TC-4", "**Proof:** trust me", "Proof"),
    ("BLAST_FACT", "error", F, "design.md", "**Safety fact:**", "It is safe:", "Safety fact"),
    ("TASK_FORMAT", "error", F, "tasks.md", "### 2. Keep the fee", "### 2 Keep the fee", "period"),
    (
        "TASK_FIELD",
        "error",
        F,
        "tasks.md",
        ',\n      "verify": "PYTHONPATH=src python3 -m unittest tests.test_fee_guard"',
        "",
        "_Verify_",
    ),
    ("TASK_FIELD", "error", F, "tasks.md", "**Acceptance:** the due date is 14 days later.\n", "", "Acceptance"),
    ("TASK_REF", "error", F, "tasks.md", "_Requirements: 1.2, 1.3, 2.1_", "_Requirements: 1.2, 1.3, 2.1, 7.1_", "7.1"),
    ("TASK_REF", "error", F, "tasks.md", '["Library.renew"]', '["Retry Policy"]', "Retry Policy"),
    ("REQ_ALL", "error", F, "tasks.md", "_Requirements: 1.2, 1.3, 2.1_", "_Requirements: All_", "All"),
    ("CRIT_UNCOVERED", "error", F, "tasks.md", "_Requirements: 1.2, 1.3, 2.1_", "_Requirements: 1.3, 2.1_", "1.2"),
    ("CASE_UNUSED", "error", F, "tasks.md", "TC-2, TC-3", "TC-2", "TC-3"),
    ("CASE_UNUSED", "error", F, "tasks.md", "(P1)", "(none)", "P1"),
    ("TEST_SLICE", "error", F, "tasks.md", '"kind": "guard"', '"kind": "behavior"', "only tests"),
    (
        "TEST_SLICE",
        "error",
        B,
        "tasks.md",
        '"src/lending/loans.py", "tests/test_due_date.py"',
        '"src/lending/loans.py"',
        "no test",
    ),
    ("GRAPH_MISSING", "error", F, "tasks.md", "## Task Dependency Graph", "## Order", "Dependency Graph"),
    ("GRAPH_JSON", "error", F, "tasks.md", '{ "id": 2, "tasks": ["4"] }\n', '{ "id": 2, "tasks": ["4"] },\n', "JSON"),
    ("GRAPH_ID", "error", F, "tasks.md", '"tasks": ["3"]', '"tasks": ["3. Reject a second renewal"]', 'Use "3"'),
    ("GRAPH_ID", "error", F, "tasks.md", '["1", "2"]', '["1.1", "1", "2"]', "subtask"),
    ("GRAPH_COVER", "error", F, "tasks.md", '["1", "2"]', '["1"]', "task 2"),
    (
        "TASK_FIELD",
        "error",
        F,
        "tasks.md",
        '"files": ["src/lending/loans.py", "tests/test_renew.py"],',
        '"depends_on": ["1"], "files": ["src/lending/loans.py", "tests/test_renew.py"],',
        "unknown keys: depends_on",
    ),
    (
        "WAVE_FILE",
        "error",
        F,
        "tasks.md",
        '["tests/test_fee_guard.py"]',
        '["tests/test_renew.py"]',
        "tests/test_renew.py",
    ),
    ("FACT_TASK", "error", F, "tasks.md", "before the change (TC-4)", "before the change", "safety fact"),
    ("LAST_TASK", "error", F, "tasks.md", '"kind": "final"', '"kind": "guard"', "final"),
    (
        "LAST_TASK",
        "error",
        F,
        "tasks.md",
        'unittest discover -s tests"',
        'unittest tests.test_renew"',
        "full test command",
    ),
    ("PLACEHOLDER", "warning", F, "design.md", "The desk renews an active", "TBD. The desk renews an active", "TBD"),
    ("CRIT_VAGUE", "warning", F, "requirements.md", "set the due date to", "quickly set the due date to", "quickly"),
    (
        "CRIT_COMPOUND",
        "warning",
        F,
        "requirements.md",
        "14 days after the old due date\n2.",
        "14 days after the old due date and SHALL count it\n2.",
        "1.1",
    ),
    (
        "CRIT_NONGOAL",
        "warning",
        F,
        "requirements.md",
        "THE Library SHALL calculate the late fee from the new due date",
        "THE Library SHALL NOT support refunds",
        "2.1",
    ),
    (
        "CRIT_NO_FAILURE",
        "warning",
        F,
        "requirements.md",
        '2. IF the loan has one renewal, THEN THE Library SHALL refuse the renewal with the message "renewal limit reached"\n'
        + KEPT,
        "2. THE Library SHALL count each renewal",
        "fails",
    ),
    (
        "REFUSAL_MIXED",
        "warning",
        F,
        "requirements.md",
        KEPT,
        KEPT + "\n4. IF the loan is returned, THEN THE Library SHALL refuse the renewal",
        "requirement 1",
    ),
    (
        "REFUSAL_STATE",
        "warning",
        F,
        "requirements.md",
        KEPT,
        "3. WHEN the Library renews a loan, THE Library SHALL keep the loan active",
        "refusal of 1.2",
    ),
    (
        "REQ_TECHNICAL",
        "warning",
        F,
        "requirements.md",
        "SHALL refuse the renewal with",
        "SHALL raise `LoanError` with",
        "`LoanError`",
    ),
    ("STORY_ACTOR", "warning", F, "requirements.md", "As a desk clerk", "As a system", "requirement 2"),
    (
        "BUG_OVERLAP",
        "warning",
        B,
        "bugfix.md",
        "returns a book 3 days late, THEN the system SHALL CONTINUE TO charge 0.75",
        "returns a book on its due date, THEN the system SHALL CONTINUE TO charge a late fee of 0.00",
        "2.1 and 3.1",
    ),
    ("CASE_VAGUE", "warning", F, "design.md", "→ fee 0.75", "→ works correctly", "TC-4"),
    (
        "CASE_VAGUE",
        "warning",
        F,
        "design.md",
        '→ LoanError "renewal limit reached" (1.2)',
        "→ `renew` raises, and the due date stays `2026-03-29` (1.2)",
        "TC-2",
    ),
    (
        "PATTERN_COST",
        "warning",
        F,
        "design.md",
        "---\n\n## Architecture",
        DECISION % ("Adapter: one class for each vendor", "The vendor classes differ"),
        "Adapter",
    ),
    (
        "PATTERN_COST",
        "warning",
        F,
        "design.md",
        "---\n\n## Architecture",
        DECISION % ("One class for each rule (`behavioral-strategy`)", "The rules differ"),
        "behavioral-strategy",
    ),
    (
        "CASE_ATTEMPTS",
        "warning",
        F,
        "requirements.md",
        "2. IF the loan has one renewal",
        "2. IF all 3 attempts fail and the loan has one renewal",
        "TC-2",
    ),
    ("BLAST_CITE", "warning", F, "design.md", "| `src/lending/loans.py:70` |", "| The code |", "file:line"),
    (
        "PLAN_DUPLICATE",
        "warning",
        F,
        "design.md",
        "## Correctness Properties",
        "## Implementation Plan\n\n1. Write it.\n\n## Correctness Properties",
        "tasks.md",
    ),
    (
        "TASK_SIZE",
        "warning",
        F,
        "tasks.md",
        '["src/lending/loans.py", "tests/test_renew.py"]',
        '["a.py", "b.py", "c.py", "d.py", "e.py", "tests/test_renew.py"]',
        "6 files",
    ),
    ("TASK_TITLE", "warning", F, "tasks.md", "1. Renew an active loan", "1. Implement renewal", "Implement"),
    (
        "TEST_FIRST",
        "warning",
        F,
        "tasks.md",
        "1.1 Write failing tests (TC-1)",
        "1.1 Add the method (TC-1)",
        "failing test first",
    ),
    ("LAYOUT", "warning", F, "requirements.md", DUP, "1.2 IF the loan has one renewal", "numbered list"),
    (
        "LAYOUT",
        "warning",
        F,
        "requirements.md",
        "---\n\n### Requirement 2",
        "### Requirement 2",
        "between two requirements",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "requirements.md",
        "\n\n---\n\n### Requirement 2",
        "\n---\n\n### Requirement 2",
        'before "---"',
    ),
    ("LAYOUT", "warning", F, "design.md", "\n\n**Proof:**", "\n**Proof:**", "bold label"),
    ("LAYOUT", "warning", F, "design.md", "## Overview\n\n", "## Overview\n", "after the heading"),
    ("LAYOUT", "warning", F, "design.md", "\n---\n\n## Data Models", "\n## Data Models", "## parts"),
    (
        "TASK_FORMAT",
        "error",
        F,
        "tasks.md",
        "- [ ] 3.1 Write failing tests (TC-2, TC-3, TC-5)\n- [ ] 3.2 Add the smallest code that passes\n",
        "Do the work (TC-2, TC-3).\n",
        "no checkbox",
    ),
    (
        "TASK_FIELD",
        "error",
        F,
        "tasks.md",
        '"verify": "PYTHONPATH=src python3 -m unittest tests.test_fee_guard"',
        '"verify": "PYTHONPATH=src python3 -m unittest tests.test_fee_guard", "owner": "me"',
        "owner",
    ),
    ("TASK_REF", "error", F, "tasks.md", '"details": {', '"details": {\n    "9": {"verify": "x"},', "task 9"),
    (
        "LAYOUT",
        "warning",
        F,
        "tasks.md",
        "_Requirements: 1.1_\n",
        "_Requirements: 1.1_\n\n_Files: src/lending/loans.py_\n",
        "Move it",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "tasks.md",
        "the due date is 14 days later.",
        "the due date is 14 days later. The count goes up.",
        "one sentence",
    ),
    (
        "LAYOUT",
        "warning",
        F,
        "design.md",
        "loan due 2026-03-15, renew on 2026-03-10 → due is 2026-03-29",
        "`lib.renew(1, d)` → `loan.due == date(2026, 3, 29)`",
        "has code",
    ),
    ("LAYOUT", "warning", F, "design.md", "### Unit Tests", "### Happy Paths", "not a test group"),
    (
        "LAYOUT",
        "warning",
        F,
        "design.md",
        "- **TC-1**: loan due 2026-03-15, renew on 2026-03-10 → due is 2026-03-29 (1.1)",
        "| TC-1 | S1 | loan due 2026-03-15 | due is 2026-03-29 | 1.1 |",
        "as a list",
    ),
    (
        "TASK_FORMAT",
        "error",
        F,
        "tasks.md",
        "- [ ] 1.2 Add the smallest",
        "- [ ] 1.2* Add the smallest",
        "step 1.2 is optional",
    ),
    (
        "CRIT_UNTESTED",
        "error",
        F,
        "design.md",
        "→ due is 2026-03-29 (1.1)",
        "→ due is 2026-03-29 (2.1)",
        "only a property or an end-to-end case covers criterion 1.1",
    ),
    (
        "TASK_WIDE",
        "warning",
        F,
        "tasks.md",
        '"design": ["Library.renew"]',
        '"design": ["Library.renew", "Unit Tests"]',
        "Unit Tests",
    ),
    ("TASK_FIELD", "error", F, "tasks.md", '"kind": "guard"', '"kind": "setup"', "is a setup task"),
    (
        "VERIFY_START",
        "warning",
        F,
        ".flow/state.json",
        '"workflow": "requirements-first"',
        '"workflow": "requirements-first", "start_command": "PYTHONPATH=src"',
        "runs the start command",
    ),
    (
        "CHECKS",
        "error",
        F,
        "tasks.md",
        '"kind": "final",',
        '"kind": "final", "checks": {"lint": "ruff check"},',
        "must be {",
    ),
    ("CHECKS", "error", F, "tasks.md", '"kind": "final",', '"kind": "final", "checks": {"style": ["x"]},', "must be {"),
    (
        "CHECKS",
        "error",
        F,
        "tasks.md",
        '"kind": "guard",',
        '"kind": "guard", "checks": {"lint": ["x"]},',
        "only the final",
    ),
    (
        "CHECKS",
        "error",
        F,
        ".flow/state.json",
        '"workflow": "requirements-first"',
        '"workflow": "requirements-first", "checks": {"want": ["lint", "types"]}',
        "no lint and no types command",
    ),
    ("SEAM_SIZE", "warning", F, "design.md", "`Library` (small):", "`Library`:", "`Library` has no size"),
    (
        "SEAM_SIZE",
        "warning",
        F,
        "design.md",
        "renewal through `Library` (small)",
        "renewal through `Library` (medium)",
        "is medium here and small above",
    ),
    ("SEAM_SIZE", "warning", O, "design.md", "- **S1** (small):", "- **S1**:", "S1 has no size"),
    ("TASK_FORMAT", "error", F, "design.md", "`Library` (small):", "`Library` (large):", "which use a large seam"),
    ("SEAM_TOOL", "warning", F, "design.md", "`Library` (small):", "`Library` (large):", "names no framework"),
    ("SEAM_TOOL", "warning", O, "design.md", "- **S1** (small):", "- **S1** (large):", "names no framework"),
    (
        "TASK_FIELD",
        "error",
        F,
        "tasks.md",
        '"design": ["Renew a loan"],',
        '"design": ["Renew a loan"], "start": "docker compose up -d --wait db",',
        "Only the setup task that makes the service",
    ),
    (
        "START_MISSING",
        "warning",
        F,
        "tasks.md",
        '"files": ["tests/test_fee_guard.py"]',
        '"files": ["tests/test_fee_guard.py", "docker-compose.yml"]',
        "no task gives the start command",
    ),
    (
        "LONG",
        "warning",
        F,
        "requirements.md",
        "Keep the late fee correct",
        "Keep the late fee correct for each loan that a member renews",
        "Requirement 2",
    ),
    ("LONG", "warning", F, "requirements.md", "This feature lets", "word " * 60 + "This feature lets", "introduction"),
    (
        "LONG",
        "warning",
        F,
        "requirements.md",
        "to 14 days after the old due date",
        "to 14 days after the old due date" + " word" * 20,
        "criterion 1.1",
    ),
    ("LONG", "warning", F, "requirements.md", "to 14 days later.", "to 14 days later." + " word" * 20, "glossary term"),
    (
        "LONG",
        "warning",
        F,
        "design.md",
        "`Library` owns all loans.",
        "`Library` owns all loans." + " word" * 55,
        "paragraph",
    ),
    (
        "LONG",
        "warning",
        F,
        "design.md",
        "# Loan.renewals and Library.renew",
        "# Loan.renewals and Library.renew" + " word" * 30,
        "code comment",
    ),
    (
        "LONG",
        "warning",
        F,
        "design.md",
        "It calculates the fee from `loan.due`",
        "It calculates the fee from `loan.due`" + " word" * 30,
        "table cell",
    ),
    ("LONG", "warning", F, "tasks.md", "1. Renew an active loan", "1. Renew an active loan" + " word" * 10, "task 1"),
    (
        "LONG",
        "warning",
        F,
        "tasks.md",
        "the due date is 14 days later",
        "the due date is 14 days later" + " word" * 20,
        "acceptance point",
    ),
    ("LONG", "warning", F, "tasks.md", "1.1 Write failing tests", "1.1 Write failing tests" + " word" * 20, "subtask"),
    ("OPTIONAL", "info", F, "tasks.md", "## Notes", "## Other", "Notes"),
    (
        "DESIGN_APPROACH",
        "warning",
        D,
        "design.md",
        "### Design Approach",
        "### Structure",
        'has no "### Design Approach"',
    ),
    (
        "DESIGN_APPROACH",
        "warning",
        D,
        "design.md",
        "### Design Approach\n\nOne module with the rules: the desk calls `Library`, and `Library` keeps the loans. The change keeps it.\n\n### Flows",
        "### Flows\n\n### Design Approach\n\nOne module.",
        "comes before Flows",
    ),
    (
        "DESIGN_APPROACH",
        "error",
        D,
        ".flow/state.json",
        '"verify_skills"',
        '"project": {"approaches": {"app": "Layered"}}, "verify_skills"',
        "**App:** Layered",
    ),
    (
        "DESIGN_APPROACH",
        "error",
        D,
        ".flow/state.json",
        '"verify_skills"',
        '"project": {"approaches": {"app": "Layered"}}, "verify_skills"',
        "two ```text blocks",
    ),
    (
        "DESIGN_APPROACH",
        "error",
        D,
        ".flow/state.json",
        '"verify_skills"',
        '"project": {"approaches": {"app": "Layered"}}, "verify_skills"',
        'no table "| Folder',
    ),
    (
        "FOLDER_NEW",
        "error",
        D,
        ".flow/state.json",
        '"verify_skills"',
        '"project": {"folders": ["src"]}, "verify_skills"',
        "top folder tests/",
    ),
    (
        "VERIFY_MISSING",
        "error",
        D,
        "design.md",
        "### App Verification",
        "### Manual Checks",
        "no case for the running app",
    ),
    (
        "VERIFY_MISSING",
        "error",
        D,
        "tasks.md",
        '"kind": "verify-app"',
        '"kind": "guard"',
        "no task drives the running app",
    ),
    ("VERIFY_CASE", "error", D, "design.md", "→ the report shows the due date 2026-03-29", "", "V1 is not complete"),
    (
        "VERIFY_CASE",
        "error",
        D,
        "design.md",
        '"renewal limit reached" (1.2)\n\n### Blast',
        '"renewal limit reached" (9.9)\n\n### Blast',
        "V2 covers 9.9",
    ),
    (
        "VERIFY_CASE",
        "error",
        D,
        "design.md",
        '"renewal limit reached" (1.2)\n\n### Blast',
        '"renewal limit reached"\n\n### Blast',
        "V2 covers no criterion",
    ),
    ("VERIFY_CASE", "error", D, "design.md", "with `verify-lending`", "with `verify-shop`", "V1 uses verify-shop"),
    ("CASE_VAGUE", "warning", D, "design.md", "the report shows the due date 2026-03-29", "it works", "V1"),
    ("CASE_UNUSED", "error", D, "tasks.md", "(V1, V2)", "(V1)", "case V2"),
    ("TASK_REF", "error", D, "tasks.md", "(V1, V2)", "(V1, V2, V7)", "V7"),
    (
        "TASK_FORMAT",
        "error",
        D,
        "tasks.md",
        "- [ ] 4.1 Run all tests",
        "- [ ] 4.1 Run all tests (V1)",
        "task 4 names V1",
    ),
    ("TASK_FORMAT", "error", D, "tasks.md", "- [ ] 5.1 Drive", "- [ ] 5.1* Drive", "step 5.1 is optional"),
    (
        "TASK_FIELD",
        "error",
        D,
        "tasks.md",
        '"kind": "verify-app"',
        '"kind": "verify-app",\n      "verify": "true"',
        "has a verify command",
    ),
    (
        "TASK_FIELD",
        "error",
        D,
        "tasks.md",
        '"kind": "verify-app"',
        '"kind": "verify-app",\n      "files": ["src/lending/loans.py"]',
        "only feature files",
    ),
    ("TASK_FIELD", "error", D, "tasks.md", "(V1, V2)", "(TC-1)", "Those cases are tests"),
    ("TASK_FIELD", "error", D, "tasks.md", " (V1, V2)", "", "names no case"),
    ("TASK_FIELD", "error", D, "tasks.md", "_Requirements: 1.1, 1.2_\n", "", "task 5 does not have"),
    (
        "LAST_TASK",
        "error",
        D,
        "tasks.md",
        '"tasks": ["4"] },\n    { "id": 3, "tasks": ["5"] }',
        '"tasks": ["4", "5"] }',
        "alone in the last wave",
    ),
]


VERIFY_FOLDER = ".claude/skills/verify-lending"


def add_skill_task(folder, skill=VERIFY_FOLDER):
    """Give the good design-first spec the task that creates the verify skill, before the verify-app task."""
    p = Path(folder) / "tasks.md"
    text = p.read_text(encoding="utf-8")
    for old, new in (
        ("### 5. Verify", "### 6. Verify"),
        ("- [ ] 5.1 Drive", "- [ ] 6.1 Drive"),
        ('{ "id": 3, "tasks": ["5"] }', '{ "id": 3, "tasks": ["5"] },\n    { "id": 4, "tasks": ["6"] }'),
        (
            '"5": {\n',
            f'"5": {{\n      "kind": "verify-skill",\n      "files": ["{skill}/SKILL.md"]\n    }},\n    "6": {{\n',
        ),
        (
            "### 6. Verify",
            "### 5. Create the skill that drives the app\n\n- [ ] 5.1 Create `verify-lending`\n\n**Acceptance:** the skill passes its lint.\n\n### 6. Verify",
        ),
    ):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    p.write_text(text, encoding="utf-8")


def add_e2e(folder, required=False, group="End-to-End Tests", files=("design", "tasks")):
    """Give the good feature spec a browser seam, one end-to-end case and the e2e task before the final task."""
    if "design" in files:
        add_e2e_design(folder, group)
    if "tasks" in files:
        add_e2e_tasks(folder, required)


def add_e2e_design(folder, group):
    d = folder / "design.md"
    line = "Test the renewal in the framework Playwright, through the browser (large):"
    case = f"{line}\n\n- **TC-6**: renew in the browser → due is 2026-03-29 (1.1)\n\n"
    head = f"#### {group}\n\n" if group == "End-to-End Tests" else ""
    d.write_text(d.read_text().replace("### Blast Radius", f"{head}{case}### Blast Radius", 1))


def add_e2e_tasks(folder, required):
    t = folder / "tasks.md"
    star = "" if required else "*"
    text = t.read_text().replace(
        "### 4. Verify the full suite\n\n- [ ] 4.1 Run all tests\n- [ ] 4.2 Check",
        f"### 4. Check the renewal end to end\n\n_Requirements: 1.1_\n\n- [ ] 4.1{star} Write end-to-end tests (TC-6)\n\n**Acceptance:** the browser shows the new due date.\n\n"
        "### 5. Verify the full suite\n\n- [ ] 5.1 Run all tests\n- [ ] 5.2 Check",
    )
    text = text.replace('{ "id": 2, "tasks": ["4"] }', '{ "id": 2, "tasks": ["4"] },\n    { "id": 3, "tasks": ["5"] }')
    text = text.replace(
        '"4": {\n      "kind": "final",\n      "design": ["Blast Radius"],',
        '"4": {\n      "kind": "e2e",\n      "files": ["tests/test_e2e.py"],\n'
        '      "verify": "PYTHONPATH=src python3 -m unittest tests.test_e2e"\n    },\n    "5": {\n      "kind": "final",\n      "design": ["Blast Radius"],',
    )
    t.write_text(text)


class LintCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def copy(self, name):
        target = Path(self.tmp.name) / name
        shutil.copytree(SPECS / name, target, dirs_exist_ok=True)
        return target


class RuleTests(LintCase):
    def test_good_specs_have_no_error_and_no_warning(self):
        for name in (F, B, D, H, U):
            with self.subTest(name):
                bad = [str(f) for f in spec_lint.lint(SPECS / name) if f.severity != "info"]
                self.assertEqual(bad, [])

    def test_each_rule_reports_its_bad_case(self):
        for n, (rule, severity, spec, file, old, new, subject) in enumerate(BAD):
            with self.subTest(f"{n} {rule}"):
                # good case: the rule is silent for this subject
                self.assertFalse(
                    [
                        f
                        for f in spec_lint.lint(SPECS / spec)
                        if f.rule == rule and f.file == file and subject in f.message
                    ]
                )
                folder = self.copy(spec)
                text = (folder / file).read_text()
                self.assertIn(old, text)
                (folder / file).write_text(text.replace(old, new))
                hits = [f for f in spec_lint.lint(folder) if f.rule == rule and subject in f.message]
                self.assertTrue(hits, f"{rule} did not report")
                self.assertEqual({f.severity for f in hits}, {severity})
                shutil.rmtree(folder)

    def test_table_has_each_rule_of_the_script(self):
        rules = set(re.findall(r'"(?:error|warning|info)",\s+"([A-Z_]+)"', SCRIPT.read_text()))
        self.assertEqual(rules, {b[0] for b in BAD})


class TechnicalTests(LintCase):
    """requirements.md has no name of the code."""

    def found(self, words):
        folder = self.copy(F)
        p = folder / "requirements.md"
        p.write_text(p.read_text().replace("keep the due date unchanged", words))
        try:
            return [f.subject for f in spec_lint.lint(folder, "requirements") if f.rule == "REQ_TECHNICAL"]
        finally:
            shutil.rmtree(folder)

    def test_names_of_the_code(self):
        for words, name in (
            ("raise `LoanError`", "LoanError"),
            ("raise a LoanError", "LoanError"),
            ("call `renew(loan)`", "renew(loan)"),
            ("keep `due_date` unchanged", "due_date"),
            ("keep `dueDate` unchanged", "dueDate"),
            ("read `MAX_LOANS`", "MAX_LOANS"),
            ("answer `POST /loans`", "POST /loans"),
            ("answer `/api/loans`", "/api/loans"),
            ("obey src/lending/loans.py:12", "src/lending/loans.py:12"),
            ("obey `loans.py`", "loans.py"),
        ):
            with self.subTest(words):
                self.assertEqual(self.found(words), [name])

    def test_words_that_a_person_sees(self):
        for words in (
            "show `renewal limit reached: <loan_id>`",
            "show the status `ready`",
            "write a file `report.csv`",
            "run `desk renew 1 --json`",
            "store a WebP copy on GitHub",
        ):
            with self.subTest(words):
                self.assertEqual(self.found(words), [])


class RulesFileTests(unittest.TestCase):
    """The author reads the limits in the templates, not in the source of the lint."""

    def test_limits(self):
        text = (Path(spec_lint.__file__).parents[1] / "templates" / "rules.md").read_text()
        rows = {k: int(v) for k, v in re.findall(r"^\| ([a-z ]+) \| (\d+) \|$", text, re.MULTILINE)}
        self.assertEqual(rows, spec_lint.LIMIT)

    def test_task_title_verbs(self):
        text = (Path(spec_lint.__file__).parents[1] / "templates" / "tasks.md").read_text()
        verbs = re.split(r", | or ", re.findall(r"the verb of a code step: ([^.]+)\.", text)[0])
        self.assertEqual([v for v in verbs if not spec_lint.STEP_TITLE.match(v)], [])
        self.assertEqual(len(verbs), spec_lint.STEP_TITLE.pattern.count("|") + 1)


class FormatTests(LintCase):
    def test_refusals_with_one_message_or_an_inline_state_are_complete(self):
        """Two sides of one boundary have the same message. A refusal can also state in its own text what it keeps."""
        for extra in (
            '4. IF the loan has two renewals, THEN THE Library SHALL refuse the renewal with the message "renewal limit reached"',
            "4. IF the loan is returned, THEN THE Library SHALL refuse the renewal and leave the loan unchanged",
        ):
            folder = self.copy(F)
            p = folder / "requirements.md"
            p.write_text(p.read_text().replace(KEPT, KEPT + "\n" + extra))
            self.assertFalse(
                [str(f) for f in spec_lint.lint(folder, "requirements") if f.rule.startswith("REFUSAL")], extra
            )
        folder = self.copy(F)  # an example value and its placeholder are one message
        p = folder / "requirements.md"
        p.write_text(
            p.read_text()
            .replace('"renewal limit reached"', "`loan already renewed: 1`")
            .replace(
                KEPT,
                KEPT
                + "\n4. IF a late loan also has one renewal, THEN THE Library SHALL refuse it with the message `loan already renewed: <id>`",
            )
        )
        self.assertFalse([str(f) for f in spec_lint.lint(folder, "requirements") if f.rule.startswith("REFUSAL")])
        folder = self.copy(F)  # different messages are different refusals
        p = folder / "requirements.md"
        p.write_text(
            p.read_text().replace(
                KEPT,
                KEPT
                + "\n4. IF the loan is returned, THEN THE Library SHALL refuse it with the message `loan already returned: <id>`",
            )
        )
        self.assertTrue([f for f in spec_lint.lint(folder, "requirements") if f.rule == "REFUSAL_MIXED"])

    def test_dotted_criterion_numbers_keep_their_ids(self):
        folder = self.copy(F)
        p = folder / "requirements.md"
        first, second = p.read_text().split("\n---\n")
        p.write_text(
            "\n---\n".join(
                re.sub(r"^(\d)\. ", rf"{n}.\1 ", t, flags=re.MULTILINE) for n, t in ((1, first), (2, second))
            )
        )
        self.assertEqual([c.id for c in spec_lint.Spec(folder).criteria], ["1.1", "1.2", "1.3", "2.1"])
        self.assertFalse([f for f in spec_lint.lint(folder) if f.severity == "error"])

    def test_story_needs_no_article(self):
        folder = self.copy(F)
        p = folder / "requirements.md"
        p.write_text(p.read_text().replace("As a member, I", "As branch staff, I"))
        self.assertFalse([f for f in spec_lint.lint(folder) if f.severity == "error"])

    def test_code_fences_are_not_structure(self):
        folder = self.copy(F)
        p = folder / "design.md"
        p.write_text(p.read_text().replace("#### Shape A", "```\n## Not a section\n```\n\n#### Shape A"))
        self.assertFalse([f for f in spec_lint.lint(folder) if f.severity == "error"])

    def test_old_task_format_still_works(self):
        """Specs from before the heading format: a checkbox with each field on its own line, and a case table."""
        folder = self.copy(O)
        old = []
        for t in spec_lint.Spec(folder).tasks:
            old += [f"- [ ] {t.id}. {t.title}"] + [f"  - Acceptance: {a}" for a in t.acceptance]
            old += (
                [f"  - _{k.capitalize()}: {v}_" for k, v in t.fields.items()]
                + [f"  - [ ] {i} {x}" for i, x, _ in t.subtasks]
                + [""]
            )
        waves = '{"waves": [{"id": 0, "tasks": ["1", "2"]}, {"id": 1, "tasks": ["3"]}, {"id": 2, "tasks": ["4"]}]}'
        (folder / "tasks.md").write_text(
            "\n".join(
                [
                    "# Plan",
                    "",
                    "## Overview",
                    "",
                    "Order.",
                    "",
                    "## Tasks",
                    "",
                    *old,
                    "## Task Dependency Graph",
                    "",
                    "```json",
                    waves,
                    "```",
                    "",
                ]
            )
        )
        design = (folder / "design.md").read_text()
        rows = "".join(f"| {c} | {' | '.join(v)} |\n" for c, (_, v) in spec_lint.Spec(folder).cases.items())
        head, tail = design.split("### Unit Tests")[0], design.split("### Blast Radius")[1]
        (folder / "design.md").write_text(
            f"{head}### Test Cases\n\n| ID | Seam | Input | Expected | Criteria |\n|---|---|---|---|---|\n{rows}\n### Blast Radius{tail}"
        )
        found = [f for f in spec_lint.lint(folder) if f.severity != "info"]
        self.assertEqual([(f.rule, f.severity, f.file) for f in found], [("LAYOUT", "warning", "design.md")])

    def test_broken_json_gives_one_error(self):
        folder = self.copy(F)
        p = folder / "tasks.md"
        p.write_text(p.read_text().replace('"waves": [', '"waves": [,'))
        self.assertEqual([f.rule for f in spec_lint.lint(folder) if f.severity == "error"], ["GRAPH_JSON"])

    def test_the_trees_of_the_template_are_good(self):
        """An agent copies the example. It has a tree with each comment next to its file, and the steps of a script."""
        text = (ROOT / "skills/spec/templates/design.md").read_text()
        part = text[text.index("### Project Files\n\n<") :]
        example = part[part.index("```text") : part.index("### Alternatives Considered")]
        self.assertIn("```bash\n", example)
        more = "```bash\n# the server\n# it answers on port 8000\nif true; then\n  # the default\n  uvicorn app:app\nfi\n```\n\n"
        folder = self.copy(F)
        p = folder / "design.md"
        p.write_text(
            p.read_text().replace(
                "### Alternatives Considered",
                f"### Project Files\n\n{example}{more}### Alternatives Considered",
            )
        )
        found = [f for f in spec_lint.lint(folder) if f.rule in ("LAYOUT", "FILE_CHANGES")]
        self.assertEqual(found, [])

    def test_a_long_line_is_no_fault(self):
        """The old limit of 58 characters moved comments away from their files."""
        folder = self.copy(F)
        p = folder / "design.md"
        long = "# the renewal, the limit of one renewal and each error of the desk"
        text = p.read_text()
        for line in ("!└── loans.py", "+├── Library.loan(loan_id) -> Loan", "    loan.renewals += 1"):
            old = next(l for l in text.splitlines() if l.startswith(line))
            text = text.replace(f"{old}\n", f"{line}  {long}\n", 1)
        p.write_text(text)
        self.assertEqual([f for f in spec_lint.lint(folder) if f.rule == "LAYOUT"], [])

    def test_the_form_of_a_selected_design_approach(self):
        good = "**Server:** Layered\n\n- **Why:** the rules are few.\n- **Rejected:** By type, because all flows share the rules.\n"
        rest = "\n```text\ndesk -> Library\n```\n\n```text\nsrc/\n└── lending/\ntests/\n```\n\n| Folder | Holds | Can import |\n|---|---|---|\n| `src/` | The rules | Nothing |\n"
        for text, ok in (
            (good, True),
            (good.replace("Server", "server"), False),
            (
                "**Server:** Layered, because the rules are few. Rejected: By type, because all flows share the rules.\n",
                False,
            ),
            (good.replace("- **Why:** the rules are few.\n", ""), False),
            (good[: good.index("- **Rejected")], False),
        ):
            with self.subTest(text):
                folder = self.copy(D)
                state = folder / ".flow/state.json"
                state.write_text(
                    state.read_text().replace(
                        '"verify_skills"', '"project": {"approaches": {"server": "Layered"}}, "verify_skills"'
                    )
                )
                p = folder / "design.md"
                before, after = p.read_text().split("### Design Approach\n\n")
                p.write_text(f"{before}### Design Approach\n\n{text}{rest}\n### Flows{after.split('### Flows', 1)[1]}")
                found = [f.severity for f in spec_lint.lint(folder) if f.rule == "DESIGN_APPROACH"]
                self.assertEqual(found, [] if ok else ["warning"])

    def test_the_name_of_an_app(self):
        names = {"server": "Server", "web app": "Web app", "iOS": "iOS", "Web": "Web"}
        self.assertEqual({n: spec_lint.app_title(n) for n in names}, names)

    def test_checkbox_layout_is_also_brief(self):
        """The checkbox layout: a checkbox for each task, and a criteria line below each step."""
        folder = self.copy(F)
        p = folder / "tasks.md"
        text = re.sub(r"^### (\d+)\. ", r"- [ ] \1. ", p.read_text(), flags=re.MULTILINE)
        text = re.sub(r"^(- \[ \] \d+\.\d+)", r"  \1", text, flags=re.MULTILINE).replace("_Requirements: 1.1_\n\n", "")
        text = text.replace(
            "  - [ ] 1.1 Write failing tests (TC-1)\n",
            "  - [ ] 1.1 Write failing tests (TC-1)\n    - _Requirements: 1.1_\n",
        )
        p.write_text(text)
        self.assertEqual([f.rule for f in spec_lint.lint(folder) if f.severity != "info"], [])
        self.assertEqual(spec_lint.Spec(folder).tasks[0].requirements, ["1.1"])

    def test_setup_task_has_no_file_limit_and_covers_no_criterion(self):
        folder = self.copy(F)
        p = folder / "tasks.md"
        files = ", ".join(f'"cfg/{n}.toml"' for n in range(7))
        text = (
            p.read_text()
            .replace('"kind": "guard"', '"kind": "setup"')
            .replace("(TC-4)\n\n**Acceptance:** the fee", "\n\n**Acceptance:** the fee")
        )
        text = text.replace('"tests/test_fee_guard.py"', files).replace(
            "_Requirements: 1.2, 1.3, 2.1_", "_Requirements: 1.2_"
        )
        p.write_text(text)
        found = spec_lint.lint(folder)
        self.assertNotIn("TASK_SIZE", [f.rule for f in found])
        self.assertTrue([f for f in found if f.rule == "CRIT_UNCOVERED" and "2.1" in f.message])

    def test_each_suite_and_the_start_command(self):
        folder = self.copy(F)
        suite = "PYTHONPATH=src python3 -m unittest discover -s tests"
        start = "docker compose up -d --wait db"
        (folder / ".flow" / "state.json").write_text(
            json.dumps({"test_commands": [suite, "npx vitest run"], "start_command": start})
        )
        p = folder / "tasks.md"
        p.write_text(
            p.read_text().replace(
                '"verify": "PYTHONPATH=src python3 -m unittest tests.test_renew"',
                f'"verify": "{start} && PYTHONPATH=src python3 -m unittest tests.test_renew"',
                1,
            )
        )
        found = spec_lint.lint(folder)
        self.assertTrue([f for f in found if f.rule == "VERIFY_START" and f.severity == "warning"])
        self.assertTrue(
            [f for f in found if f.rule == "LAST_TASK" and "npx vitest run" in f.message and suite not in f.message]
        )
        (folder / ".flow" / "state.json").write_text(json.dumps({"test_command": "npx vitest run"}))  # an older state
        self.assertTrue([f for f in spec_lint.lint(folder) if f.rule == "LAST_TASK"])

    def test_end_to_end_tests_are_an_optional_task_before_the_final_task(self):
        folder = self.copy(F)
        add_e2e(folder)
        self.assertEqual([str(f) for f in spec_lint.lint(folder) if f.severity != "info"], [])
        folder = self.copy(F)
        add_e2e(folder, required=True)
        self.assertTrue(
            [f for f in spec_lint.lint(folder) if f.rule == "TASK_FORMAT" and "e2e task is required" in f.message]
        )
        folder = self.copy(F)
        add_e2e(folder, group="Integration Tests")
        self.assertTrue(
            [f for f in spec_lint.lint(folder) if f.rule == "LAYOUT" and "goes in End-to-End Tests" in f.message]
        )

    def test_a_verify_skill_makes_the_verify_task_necessary(self):
        skills = {"workflow": "requirements-first", "verify_skills": [".claude/skills/verify-lending/SKILL.md"]}
        folder = self.copy(F)
        (folder / ".flow" / "state.json").write_text(json.dumps(skills))
        self.assertEqual(
            [(f.rule, f.file) for f in spec_lint.lint(folder) if f.severity == "error"],
            [("VERIFY_MISSING", "design.md"), ("VERIFY_MISSING", "tasks.md")],
        )

    def new_project(self, **project):
        """The good design-first spec as the spec of a new project that wants a verify skill."""
        folder = self.copy(D)
        add_skill_task(folder)
        p = folder / ".flow" / "state.json"
        plan = {"folders": ["src", "tests"], "verify": VERIFY_FOLDER, "tool": "the shell"} | project
        p.write_text(json.dumps(json.loads(p.read_text()) | {"project": plan}))
        return folder

    def test_the_task_that_creates_the_verify_skill(self):
        folder = self.new_project()
        self.assertEqual([str(f) for f in spec_lint.lint(folder) if f.severity != "info"], [])
        waves = '{ "id": 3, "tasks": ["5"] },\n    { "id": 4, "tasks": ["6"] }'
        for rule, message, old, new in (
            ("VERIFY_MISSING", "no task creates it", '"kind": "verify-skill"', '"kind": "guard"'),
            ("LAST_TASK", "between the final task", waves, '{ "id": 3, "tasks": ["5", "6"] }'),
            ("TASK_FIELD", "must name only files in", f"{VERIFY_FOLDER}/SKILL.md", "src/lending/loans.py"),
            (
                "TASK_FIELD",
                "Remove the command",
                '"kind": "verify-skill",',
                '"kind": "verify-skill", "verify": "true",',
            ),
            ("TASK_FIELD", "does not have", f'"files": ["{VERIFY_FOLDER}/SKILL.md"]', '"design": []'),
        ):
            with self.subTest(message=message):
                folder = self.new_project()
                p = folder / "tasks.md"
                self.assertEqual(p.read_text().count(old), 1)
                p.write_text(p.read_text().replace(old, new))
                found = [f for f in spec_lint.lint(folder) if f.rule == rule and f.severity == "error"]
                self.assertTrue([f for f in found if message in f.message], [str(f) for f in spec_lint.lint(folder)])
        found = spec_lint.lint(self.new_project(verify=None))
        self.assertTrue([f for f in found if f.rule == "TASK_FIELD" and "did not ask" in f.message])

    def test_the_top_folders_are_the_selected_ones(self):
        found = [f for f in spec_lint.lint(self.new_project(folders=["src"])) if f.rule == "FOLDER_NEW"]
        self.assertEqual([(f.severity, f.file, f.subject) for f in found], [("error", "design.md", "tests")])
        self.assertIn("They selected: src/", found[0].message)

    def test_a_new_file_is_in_a_folder_of_the_selected_tree(self):
        tree = ["server", "server/app", "server/app/features", "server/app/features/<feature>", "server/app/models"]
        tree += ["src", "src/<App>.Core", "web", "web/[id]"]
        for path, folder in (
            ("server/app/main.py", None),
            ("server/app/models/loans/loan.py", None),  # the design divides a folder with nothing below it
            ("server/app/features/renew_loan/router.py", None),
            ("server/app/services/loans.py", "server/app/services"),
            ("server/tests/test_x.py", "server/tests"),
            ("src/Lending.Core/Loan.cs", None),
            ("src/LendingXCore/Loan.cs", "src/LendingXCore"),
            ("web/[id]/page.tsx", None),
            ("web/i/page.tsx", "web/i"),
            ("lib/x.py", "lib"),
            ("docs/x.md", None),
            (".github/x.yml", None),
            ("README.md", None),
        ):
            with self.subTest(path=path):
                self.assertEqual(spec_lint.not_selected(path, tree), folder)

    def test_the_paths_of_a_tree(self):
        lines = lambda text: list(enumerate(text.splitlines()))
        diff = " src/x/\n!├── loans.py\n+├── fees/\n │   └── fee.py\n-└── old.py\n+tests/test_fee.py"
        self.assertEqual(
            [(sign, path) for _, sign, path in spec_lint.tree_paths(lines(diff))],
            [
                ("", "src/x/"),
                ("!", "src/x/loans.py"),
                ("+", "src/x/fees/"),
                ("+", "src/x/fees/fee.py"),
                ("-", "src/x/old.py"),
                ("+", "tests/test_fee.py"),
            ],
        )
        tree = "app/  # the server\n├── features/\n│   └── <feature>/  # one feature\n└── main.py\ntests/"
        self.assertEqual(
            spec_lint.folder_paths(lines(tree)), ["app", "app/features", "app/features/<feature>", "tests"]
        )

    def test_a_move_of_code_shows_the_old_folders(self):
        """In a repository with code, an old folder is not in the new tree. Only a new file must be in the tree."""
        plan = {"approaches": {"app": "Vertical slice"}, "folders": ["app"], "tree": ["app", "app/features"]}
        for files, wanted in (
            ("-src/lending/loans.py\n+app/features/loans.py", []),
            ("!src/lending/loans.py\n+src/lending/renew.py\n+src/lending/fee.py", ["src"]),
        ):
            with self.subTest(files=files):
                folder = self.copy(F)
                p = folder / ".flow/state.json"
                p.write_text(json.dumps(json.loads(p.read_text()) | {"restructure": {**plan, "move": "all"}}))
                p = folder / "design.md"
                p.write_text(
                    re.sub(r"(### Files\n\n```diff\n).*?(\n```)", rf"\g<1>{files}\g<2>", p.read_text(), flags=re.DOTALL)
                )
                self.assertEqual([f.subject for f in spec_lint.lint(folder) if f.rule == "FOLDER_NEW"], wanted)

    def test_the_root_of_a_tree(self):
        for tree, names in (
            ("server/\n├── app/\n│   └── main.py\nweb/", ["server", "web"]),
            (".\n├── server/\n│   └── app/\n├── web/\n└── README.md", ["server", "web"]),
            ("+server/app/\n+└── main.py\n+docs/", ["server", "docs"]),
            (" src/lending/\n!└── loans.py\n tests/\n+└── test_renew.py", ["src", "tests"]),
        ):
            with self.subTest(tree=tree):
                found = spec_lint.top_folders(list(enumerate(tree.splitlines())))
                self.assertEqual([name for _, name in found], names)

    def test_a_complete_spec_with_a_verify_task_needs_no_state(self):
        """The approval of the review deletes .flow/, so the lint does not know the skills."""
        folder = self.copy(D)
        shutil.rmtree(folder / ".flow")
        self.assertEqual(
            [str(f) for f in spec_lint.lint(folder) if "VERIFY" in f.rule or f.rule in ("LAST_TASK", "TASK_FIELD")], []
        )

    def test_the_verify_task_can_change_feature_files(self):
        folder = self.copy(D)
        p = folder / "tasks.md"
        p.write_text(
            p.read_text().replace(
                '"kind": "verify-app"',
                '"kind": "verify-app",\n      "files": [".claude/skills/verify-lending/features/renew.md"]',
            )
        )
        self.assertEqual([str(f) for f in spec_lint.lint(folder) if f.severity != "info"], [])

    def test_a_version_in_another_task_is_not_a_verify_case(self):
        folder = self.copy(F)
        p = folder / "tasks.md"
        p.write_text(
            p.read_text().replace(
                "- [ ] 3.2 Add the smallest code that passes", "- [ ] 3.2 Add the smallest code to the V2 route"
            )
        )
        self.assertEqual([str(f) for f in spec_lint.lint(folder) if f.severity != "info"], [])

    def test_details_are_fields_of_the_task(self):
        t = spec_lint.Spec(SPECS / F).tasks[2]
        self.assertEqual(
            (t.files, t.verify),
            (["src/lending/loans.py", "tests/test_renew.py"], "PYTHONPATH=src python3 -m unittest tests.test_renew"),
        )
        self.assertEqual(t.fields["design"], "Library.renew; TC-2; TC-3; TC-5")
        folder = self.copy(F)  # a task with no "design" key gets the case IDs of its steps
        p = folder / "tasks.md"
        p.write_text(p.read_text().replace('"design": ["Library.renew"],\n', ""))
        self.assertEqual(spec_lint.Spec(folder).tasks[2].fields["design"], "TC-2; TC-3; TC-5")

    def test_checkbox_states(self):
        folder = self.copy(F)
        p = folder / "tasks.md"
        for mark in "x-~":
            p.write_text(re.sub(r"- \[.\]", f"- [{mark}]", p.read_text()))
            self.assertEqual([t.state for t in spec_lint.Spec(folder).tasks], [mark] * 4)

    def test_missing_later_artifacts_are_not_an_error(self):
        folder = self.copy(F)
        (folder / "design.md").unlink()
        (folder / "tasks.md").unlink()
        self.assertEqual(spec_lint.lint(folder), [])


class CommandTests(LintCase):
    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, check=False
        )

    def test_the_level_checks_need_a_level(self):
        """A complete spec has no state, so it has no level and gets no finding."""
        folder = self.copy(U)
        shutil.rmtree(folder / ".flow")
        p = folder / "design.md"
        p.write_text(p.read_text().replace("\n### User Interface", "\n### Screens\n\n1. Open\n2. Close\n\n### More"))
        self.assertFalse([f for f in spec_lint.lint(folder) if f.rule in ("CODE_FIRST", "UI_PART")])
        folder = self.copy(H)
        shutil.rmtree(folder / ".flow")
        (folder / "design.md").write_text((folder / "design.md").read_text().replace("```mermaid", "```text"))
        self.assertFalse([f for f in spec_lint.lint(folder) if f.rule == "LEVEL_PART"])

    def test_a_view_that_does_not_change_needs_no_interface_part(self):
        folder = self.copy(U)
        p = folder / "design.md"
        text = p.read_text().replace("\n### User Interface", "\n### Screens")
        text = re.sub(r"^[!+](.*(?:Screen|Row|Dialog)\.tsx)", r" \1", text, flags=re.MULTILINE)
        for line in ("", "-    ├── OldDialog.tsx\n", " web/src/App.tsx   # RenewDialog.tsx\n"):
            p.write_text(text.replace("!├── api.ts", line + "!├── api.ts"))
            self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule in ("UI_PART", "FILE_CHANGES")])

    def test_a_design_with_only_new_files_has_a_folder_structure(self):
        folder = self.copy(O)
        p = folder / "design.md"
        good = p.read_text()

        def findings(heading, block):
            tree = f"### {heading}\n\n{block}\n```\n"
            text = re.sub(r"### File Changes\n.*?```\n(?=\n###)", lambda _: tree, good, flags=re.DOTALL)
            p.write_text(text)
            return [f.message for f in spec_lint.lint(folder) if f.severity != "info"]

        new = "src/lending/\n├── loans.py   # Library\n└── api/\n    └── routes.py"
        self.assertEqual(findings("Folder Structure", "```text\n" + new), [])
        for bad in ("```diff\n" + new, "```text\n+src/loans.py", "No tree\n\n```text"):
            self.assertIn("has only new files", "".join(findings("Folder Structure", bad)), bad)
        # iteration-5: only the top lines had a sign. An old folder shows only the place of a new file
        for tree in (
            "+src/\n├── loans.py\n└── api/\n    └── routes.py\n+start.sh",
            " src/\n+├── loans.py\n+└── fees.py",
        ):
            self.assertIn("each file is new", "".join(findings("File Changes", "```diff\n" + tree)), tree)
        for tree in (
            " src/\n ├── loans.py\n+└── fees.py",
            "+src/\n+└── loans.py\n-old.py",
            "+src/\n├── loans.py\n!README.md",
        ):
            self.assertEqual(findings("File Changes", "```diff\n" + tree), [], tree)

    def test_a_component_tree_with_only_new_components_has_no_signs(self):
        folder = self.copy(U)
        p = folder / "design.md"
        good = p.read_text()
        part = re.search(r"### User Interface\n\n```diff\n(.*?)```", good, re.DOTALL)
        assert part
        signs = "".join("+" + l[1:] for l in part[1].splitlines(keepends=True))
        for block, bad in (("```diff\n" + signs, True), ("```text\n" + part[1].replace("+", " "), False)):
            p.write_text(good.replace(part[0], f"### User Interface\n\n{block}```"))
            found = [f.message for f in spec_lint.lint(folder) if "each component is new" in f.message]
            self.assertEqual(bool(found), bad)

    def test_a_design_from_before_file_changes_passes(self):
        folder = self.copy(O)
        p = folder / "design.md"
        table = "### Systems Touched\n\n| System | File | Change |\n|---|---|---|\n| Loans | `loans.py:25` | New |\n"
        text = re.sub(r"### File Changes\n.*?```\n(?=\n###)", table, p.read_text(), flags=re.DOTALL)
        self.assertNotIn("File Changes", text)
        p.write_text(text)
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.severity != "info"])

    def test_a_design_of_systems_and_a_complete_spec_need_no_file_changes(self):
        self.assertNotIn("File Changes", (SPECS / H / "design.md").read_text())
        folder = self.copy(O)
        shutil.rmtree(folder / ".flow")
        p = folder / "design.md"
        p.write_text(p.read_text().replace("### File Changes", "### Files"))
        self.assertFalse([f for f in spec_lint.lint(folder) if f.rule == "SECTION_MISSING"])

    def test_the_files_of_a_flow_with_only_new_files_have_no_signs(self):
        folder = self.copy(F)
        p = folder / "design.md"
        good = p.read_text()
        part = re.search(r"### Files\n\n```diff\n(.*?)```", good, re.DOTALL)
        assert part
        for block, bad in (
            ("```text\nsrc/lending/\n└── loans.py   # Library\n", False),
            ("```diff\n+src/lending/\n+└── loans.py\n", True),
        ):
            p.write_text(good.replace(part[0], f"### Files\n\n{block}```"))
            found = [f.message for f in spec_lint.lint(folder) if f.severity != "info"]
            self.assertEqual(bool(found), bad, found)

    def test_two_flows_share_a_function(self):
        """The first flow has the code. The second one has a link in its call tree."""
        folder = self.copy(F)
        p = folder / "design.md"
        good = p.read_text()
        row = "| Renew a loan | The desk calls `Library.renew` | Loan ID, today | The loan with its new due date |\n"
        part = """## Renew all loans

### Files

```diff
!src/lending/loans.py  # Library.renew_all
```

### Call Tree

```diff
+Library.renew_all(member_id, today)
+└── Library.renew(loan_id, today) → Renew a loan
```

### Implementation

#### `Library.renew_all(member_id: str, today: date) -> None`

%s### Test Cases

#### Edge Cases

Through `Library` (small):

- **TC-9**: a member with 2 loans → 2 loans are due 2026-03-29 (1.1)

---

## Correctness Properties"""
        text = good.replace(row, row + row.replace("Renew a loan", "Renew all loans"))
        p.write_text(text.replace("## Correctness Properties", part % ""))
        found = lambda: [f.message for f in spec_lint.lint(folder, "design") if f.severity != "info"]
        self.assertEqual(found(), [])
        again = "#### `Library.renew(loan_id: int, today: date) -> Loan`\n\nThe same.\n\n"
        p.write_text(text.replace("## Correctness Properties", part % again))
        self.assertIn("Renew a loan has the code of renew", "".join(found()))

    def test_a_bugfix_with_flows_keeps_its_seams(self):
        """Only the flows are a finding. S1 of Testing Strategy still has its size and its cases."""
        folder = self.copy(B)
        p = folder / "design.md"
        flows = "## Architecture\n\n### Flows\n\n| Flow | Trigger | Data in | Data out |\n|---|---|---|---|\n| Return a book | The desk | Loan ID | The fee |\n\n---\n\n"
        p.write_text(p.read_text().replace("## Fix Implementation", flows + "## Fix Implementation"))
        self.assertEqual([f.rule for f in spec_lint.lint(folder) if f.severity != "info"], ["FLOW_PART"])

    def test_the_name_of_a_function(self):
        for title, name in (
            ("`POST /loans/{id}/renewals`", "/loans/{id}/renewals"),
            ("`api.renew(id: number): Promise<R>`", "renew"),
            ("`UploadResult`", ""),
            ("`<RenewDialog>` and the state `renewal`", ""),
        ):
            self.assertEqual(spec_lint.function_name(title), name)

    def test_a_link_goes_to_a_flow_or_to_a_block_of_the_call_tree(self):
        folder = self.copy(U)
        p = folder / "design.md"
        good, line = p.read_text(), "├── api.renew(loanId) -> RenewAnswer\n"
        self.assertIn(line, good)
        linked = good.replace(line, "├── api.renew(loanId)  # → Server\n")
        for text, bad in (
            (linked, True),
            (linked.replace("→ Server", "→ Renew a loan"), False),
            (
                linked.replace("### Implementation", "**Server:** the route.\n\n```text\nx\n```\n\n### Implementation"),
                False,
            ),
        ):
            p.write_text(text)
            self.assertEqual(bool([f for f in spec_lint.lint(folder) if "names no flow" in f.message]), bad)

    def test_a_design_of_systems_needs_no_flows(self):
        text = (SPECS / H / "design.md").read_text()
        self.assertNotIn("### Flows", text)
        folder = self.copy(H)
        (folder / "design.md").write_text(text.replace("## Components and Interfaces", "## Parts"))
        found = [f.message for f in spec_lint.lint(folder) if f.rule == "SECTION_MISSING"]
        self.assertIn('no "Components and Interfaces" section', "".join(found))

    def test_the_text_of_a_flow_has_no_test_cases(self):
        doc = spec_lint.Spec(SPECS / F).docs["design"]
        text = spec_lint.flow_body(doc, spec_lint.match_sections(doc, "renew a loan")[0])
        self.assertIn("### Implementation", text)
        self.assertIn("### Blast Radius", text)
        self.assertNotRegex(text, r"Test Cases|\*\*TC-\d|---\Z")

    def test_a_behavior_of_another_platform(self):
        folder = self.copy(U)
        p = folder / "design.md"
        text = p.read_text().replace("+<RenewButton>\n", "+RenewButton\n").replace("on(press)", "onPressed()")
        p.write_text(text)
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule == "UI_BEHAVIOR"])

    def test_the_interface_of_level_high(self):
        """A design of systems has its interface in parts of its own."""
        folder = self.copy(H)
        p = folder / "design.md"
        ui = "## User Interface\n\n" + "".join(
            f"### {name}\n\n```text\n<MailList>\n```\n\n" for name in ("User Flow", "Component Tree", "State")
        )
        errors = (
            "### User Interface Errors\n\n| Failure | Shown as | The user sees | The user can |\n|---|---|---|---|\n"
            '| No answer | Toast | "No mails" | Wait |\n\n---\n\n## Testing Strategy'
        )
        tests = '### User Interface Tests\n\nTest the list (S1):\n\n- **TC-5**: no answer → the list shows "No mails" (pending)\n\n### Blast Radius'
        text = p.read_text().replace("## Data Models", ui + "---\n\n## Data Models")
        text = text.replace("---\n\n## Testing Strategy", errors).replace("### Blast Radius", tests)
        found = lambda: [f"{f.rule} {f.message}" for f in spec_lint.lint(folder) if f.rule.startswith("UI_")]
        p.write_text(text)
        self.assertEqual(found(), [])
        for old, new, message in (
            ("### State\n", "### Data\n", 'UI_PART User Interface: "### State" is not there'),
            ("### User Interface Errors", "### Errors", 'UI_PART the design has no "User Interface Errors"'),
            ("### User Interface Tests", "### Unit Tests", 'UI_PART the design has no "User Interface Tests"'),
            ("| Shown as |", "| Look |", 'UI_ERROR User Interface Errors has no column "Shown as"'),
            ("| Toast |", "| A text |", 'UI_ERROR User Interface Errors: "Shown as" of "No answer" names no form'),
            ('the list shows "No mails"', "the list is empty", "UI_CASE User Interface Errors: no case"),
        ):
            with self.subTest(message=message):
                self.assertIn(old, text)
                p.write_text(text.replace(old, new))
                self.assertIn(message, "\n".join(found()))

    def test_the_parts_that_the_flows_replace(self):
        """A design with flows needs no Error Handling, Testing Strategy and Data Models. Another design does."""
        text = (SPECS / F / "design.md").read_text()
        self.assertNotRegex(text, r"## (Error Handling|Testing Strategy)")
        folder = self.copy(F)
        p = folder / "design.md"
        p.write_text(re.sub(r"## Data Models\n.*?\n---\n\n", "", text, flags=re.DOTALL))
        self.assertEqual([str(f) for f in spec_lint.lint(folder) if f.severity != "info"], [])
        for part in ("Error Handling", "Testing Strategy", "Data Models"):
            folder = self.copy(O)
            p = folder / "design.md"
            p.write_text(p.read_text().replace(f"## {part}", "## More"))
            found = [f.message for f in spec_lint.lint(folder) if f.rule == "SECTION_MISSING"]
            self.assertIn(f'no "{part}" section', "".join(found))

    def test_a_flow_with_no_safety_fact(self):
        """One flow has the fact of the change. Another flow can have only its readers."""
        folder = self.copy(F)
        p = folder / "design.md"
        second = "### Blast Radius\n\n| Code | What can break |\n|---|---|\n| `src/a.py:1` | A total |\n\n---\n\n## Correctness"
        p.write_text(p.read_text().replace("---\n\n## Correctness", second))
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule == "BLAST_FACT"])
        p.write_text(p.read_text().replace("**Safety fact:** the fee", "The fee").replace("**Proof:** TC-4\n", ""))
        self.assertEqual(len([f for f in spec_lint.lint(folder) if f.rule == "BLAST_FACT"]), 1)

    def test_a_view_with_no_change_needs_no_row(self):
        folder = self.copy(U)
        p = folder / "design.md"
        p.write_text(
            p.read_text().replace(
                '| The answer waits | "Renewing…" on the button |', "| The answer waits | The old rows |"
            )
        )
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule.startswith("UI_")])

    def test_a_look_with_a_reason_and_a_state_with_a_case(self):
        folder = self.copy(U)
        p = folder / "design.md"
        look = DECISION % ("Quiet, dense", "The desk uses it all day")
        text = p.read_text().replace("## Architecture", look.replace("| Shape |", "| Look |"), 1)
        theme = "### Theme\n\n```css\n:root { --primary: #123456; }\n```\n\n"
        text = text.replace("### Alternatives Considered", theme + "### Alternatives Considered")
        text = text.replace('"Renewing…" on the button', '"Renewing <title>…" on the button')
        p.write_text(text.replace('shows "Renewing…"', 'shows "Renewing Dune…"'))
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule in ("UI_PART", "UI_CASE")])

    def test_the_templates_obey_the_lint(self):
        """An author copies the examples, so each finding comes only from a <placeholder>."""
        example = lambda name: (
            (ROOT / f"skills/spec/templates/{name}.md").read_text().split("````markdown\n")[1].split("\n````")[0]
        )
        design, ui = example("design"), example("user-interface")
        folder = self.copy(U)
        (folder / ".flow/state.json").write_text('{"workflow": "requirements-first", "design_level": "low"}')
        (folder / "design.md").write_text(design)
        rules = {f.rule for f in spec_lint.lint(folder) if f.severity != "info"}
        self.assertFalse(
            rules & {"FLOW_MISSING", "FLOW_PART", "FILE_CHANGES", "SECTION_MISSING", "LAYOUT", "SEAM_NONE"}
        )
        self.assertFalse(rules & {"SEAM_SIZE", "SEAM_TOOL", "CASE_FIELD", "CASE_REF", "BLAST_FACT", "LEVEL_PART"})
        self.assertNotIn("DESIGN_APPROACH", rules)
        head = design[: design.index("## Renew a loan\n")]
        (folder / "design.md").write_text(re.sub(r"\| End an expired.*\n", "", head) + ui)
        rules = {f.rule for f in spec_lint.lint(folder) if f.severity != "info"}
        self.assertFalse(rules & {"UI_PART", "UI_BEHAVIOR", "UI_ERROR", "UI_CASE", "FLOW_PART", "LAYOUT", "SEAM_SIZE"})

    def test_an_arrow_of_mermaid_is_not_a_comment(self):
        folder = self.copy(H)
        p = folder / "design.md"
        old = "    Job[Daily Job] -->"
        self.assertIn(old, p.read_text())
        p.write_text(p.read_text().replace(old, "    Job -- " + "word " * 20 + "--> Library\n" + old))
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule == "LONG"])

    def test_one_message_can_name_more_receivers(self):
        folder = self.copy(H)
        p = folder / "design.md"
        p.write_text(
            p.read_text().replace(
                "| Mail Worker | Library | Loan ID, result", "| Mail Worker | `Library`, Daily Job | Loan ID, result"
            )
        )
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule == "MESSAGE_LOST"])

    def test_a_low_design_with_no_new_data_needs_no_type(self):
        folder = self.copy(D)
        p = folder / "design.md"
        p.write_text(
            p.read_text().replace("`Loan.renewals: int = 0`. `Library` is the only writer.", "No stored data changes.")
        )
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule == "LEVEL_PART"])

    def test_exit_codes(self):
        self.assertEqual(self.run_script(SPECS / F).returncode, 0)
        folder = self.copy(F)
        (folder / "tasks.md").write_text("# Plan\n")
        self.assertEqual(self.run_script(folder).returncode, 1)
        self.assertEqual(self.run_script(folder, "--only", "design").returncode, 0)
        self.assertEqual(self.run_script(Path(self.tmp.name)).returncode, 2)

    def test_output_format(self):
        folder = self.copy(F)
        (folder / "design.md").write_text((folder / "design.md").read_text().replace("(1.2)", "(9.9)"))
        for line in self.run_script(folder).stdout.splitlines():
            self.assertRegex(line, r"^[a-z]+\.md:\d+ (error|warning|info) [A-Z_]+ \S")


SAMPLES = ROOT.parent


@unittest.skipUnless((SAMPLES / "book-holds/tasks.md").is_file(), "the sample specs are not next to the plugin")
class SampleTests(unittest.TestCase):
    def found(self, name, rule):
        return [f for f in spec_lint.lint(SAMPLES / name) if f.rule == rule]

    def test_book_holds(self):
        ids = self.found("book-holds", "GRAPH_ID")
        self.assertEqual(len(ids), 5)
        self.assertIn('wave 13 entry "11.1* Write test for…" is not a task ID. Use "11.1".', ids[0].message)
        late = [f.subject for f in self.found("book-holds", "TEST_SLICE") if "after all the code" in f.message]
        self.assertEqual(late, ["9", "10", "11"])

    def test_catalog_search(self):
        self.assertEqual([f.subject for f in self.found("catalog-search", "CRIT_UNCOVERED")], ["5.1", "5.2"])

    def test_fix_due_date_late_fee(self):
        self.assertEqual([f.subject for f in self.found("fix-due-date-late-fee", "CRIT_UNCOVERED")], ["1.1", "3.5"])
        self.assertEqual(len(self.found("fix-due-date-late-fee", "GRAPH_MISSING")), 1)

    def test_export_loan_history(self):
        self.assertEqual(self.found("export-loan-history-csv", "CRIT_UNCOVERED"), [])


if __name__ == "__main__":
    unittest.main()
