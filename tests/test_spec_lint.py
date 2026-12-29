"""One good case and one bad case for each lint rule that stays (DESIGN.md §9).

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
DUP = "2. IF the loan has one renewal"
# rule, severity, good spec, file, text to replace, new text, subject text in the message
BAD = [
    ("SECTION_MISSING", "error", F, "design.md", "### Flows", "### Paths", 'no "Flows" section'),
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
    (
        "TASK_REF",
        "error",
        F,
        "tasks.md",
        '"design": ["Renew a loan"]',
        '"design": ["Call Tree"]',
        "each flow has that part",
    ),
    ("SECTION_MISSING", "error", F, "requirements.md", "## Glossary", "## Words", "Glossary"),
    ("SECTION_MISSING", "error", F, "design.md", "### Blast Radius", "### Danger", "Blast Radius"),
    ("SECTION_MISSING", "error", B, "design.md", "## Root Cause", "## Reason", "Root Cause"),
    ("SECTION_MISSING", "error", B, "design.md", "## Testing Strategy", "## Tests", "Testing Strategy"),
    ("SECTION_MISSING", "error", D, "design.md", "## Introduction", "## Start", "Introduction"),
    (
        "SECTION_EMPTY",
        "error",
        F,
        "design.md",
        "`Library.renew` moves the due date of a loan and counts the renewal on the loan.",
        "",
        "Overview",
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
    ("REQ_READY", "error", F, "requirements.md", "### Success Criteria", "### Later", 'no "- **Flow:**'),
    ("REQ_READY", "error", F, "requirements.md", "## Out of Scope", "## Later", 'no "## Out of Scope"'),
    ("REQ_READY", "error", F, "requirements.md", "- **Flow:** A", "- A", 'no "- **Flow:**'),
    ("REQ_READY", "error", F, "requirements.md", "- **Typical input:** One", "- One", 'no "- **Typical input:**'),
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
    ("CASE_NONE", "error", B, "design.md", "- **TC-", "- **Case ", "no test case"),
    ("CASE_FIELD", "error", F, "design.md", "→ due is 2026-03-29", "", "TC-1"),
    ("CASE_REF", "error", F, "design.md", "(1.2)", "(9.9)", "9.9"),
    (
        "CASE_REF",
        "error",
        H,
        "design.md",
        "Test the flow from the job to the mail server (S1)",
        "Test the flow from the job to the mail server (S7)",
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
    ("TASK_FIELD", "error", F, "tasks.md", '"kind": "guard"', '"kind": "setup"', "is a setup task"),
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
    ("TASK_FORMAT", "error", F, "design.md", "`Library` (small):", "`Library` (large):", "which use a large seam"),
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

    def test_the_script_has_each_rule_of_the_table(self):
        """The script still has the rules that DESIGN.md §9 removes. They have no case."""
        rules = set(re.findall(r'"(?:error|warning|info)",\s+"([A-Z_]+)"', SCRIPT.read_text()))
        self.assertLessEqual({b[0] for b in BAD}, rules)


class FormatTests(LintCase):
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

    def test_code_fences_are_not_structure(self):
        folder = self.copy(F)
        p = folder / "design.md"
        p.write_text(p.read_text().replace("#### Shape A", "```\n## Not a section\n```\n\n#### Shape A"))
        self.assertFalse([f for f in spec_lint.lint(folder) if f.severity == "error"])

    def test_broken_json_gives_one_error(self):
        folder = self.copy(F)
        p = folder / "tasks.md"
        p.write_text(p.read_text().replace('"waves": [', '"waves": [,'))
        self.assertEqual([f.rule for f in spec_lint.lint(folder) if f.severity == "error"], ["GRAPH_JSON"])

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

    def test_the_name_of_a_function(self):
        for title, name in (
            ("`POST /loans/{id}/renewals`", "/loans/{id}/renewals"),
            ("`api.renew(id: number): Promise<R>`", "renew"),
            ("`UploadResult`", ""),
            ("`<RenewDialog>` and the state `renewal`", ""),
        ):
            self.assertEqual(spec_lint.function_name(title), name)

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

    def test_the_parts_that_the_flows_replace(self):
        """A design with flows needs no Error Handling, Testing Strategy and Data Models."""
        text = (SPECS / F / "design.md").read_text()
        self.assertNotRegex(text, r"## (Error Handling|Testing Strategy)")
        folder = self.copy(F)
        p = folder / "design.md"
        p.write_text(re.sub(r"## Data Models\n.*?\n---\n\n", "", text, flags=re.DOTALL))
        self.assertEqual([str(f) for f in spec_lint.lint(folder) if f.severity != "info"], [])

    def test_a_flow_with_no_safety_fact(self):
        """One flow has the fact of the change. Another flow can have only its readers."""
        folder = self.copy(F)
        p = folder / "design.md"
        second = "### Blast Radius\n\n| Code | What can break |\n|---|---|\n| `src/a.py:1` | A total |\n\n---\n\n## Correctness"
        p.write_text(p.read_text().replace("---\n\n## Correctness", second))
        self.assertFalse([str(f) for f in spec_lint.lint(folder) if f.rule == "BLAST_FACT"])
        p.write_text(p.read_text().replace("**Safety fact:** the fee", "The fee").replace("**Proof:** TC-4\n", ""))
        self.assertEqual(len([f for f in spec_lint.lint(folder) if f.rule == "BLAST_FACT"]), 1)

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
