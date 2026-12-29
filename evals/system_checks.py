"""The checks of eval 43 that count: rows of the document and of the chat. No model decides them.

Each check gets a grade.Run and gives (passed, evidence). The evidence says how many rows fail and names them, so that a run with one
bad row does not look the same as a run with ten.
"""

import re

CONFIRM = re.compile(
    r"(?=.*\b(load|limits|numbers|table|facts)\b)(?=.*\b(correct|agree|confirm|accept)\b)", re.IGNORECASE
)
URL = "https://"
CALCULATION = re.compile(r"[×÷*/+]|[1-9]")
MONEY = re.compile(r"\d[\d,]*(?:\.\d+)?")
WEAK = re.compile(
    r"\bmost (used|popular|common)\b|\bleast work\b|\bteam choice\b|\bdefault\b|\bthe docs\b|\btech-stack\b",
    re.IGNORECASE,
)

LIMITS = {"the cost": r"\b600\b", "the cloud": r"Google Cloud", "the place of the data": r"\bEU\b|European Union"}

Row = list[str]
Result = tuple[bool, str]


def rows(text: str) -> list[Row]:
    """The rows of each Markdown table in TEXT, without the headings and the lines below them."""
    found: list[Row] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        if re.fullmatch(r"[|\s:-]+", line):
            if found:
                found.pop()  # the row above the line is the heading
            continue
        found.append([c.strip() for c in line.strip().strip("|").split("|")])
    return found


def part(text: str, title: str) -> str:
    """The text below a heading, up to the next heading of the same level or a higher one."""
    m = re.search(rf"(?m)^(#+) {re.escape(title)}\s*$", text)
    if not m:
        return ""
    end = re.search(rf"(?m)^#{{1,{len(m[1])}}} ", text[m.end() :])
    return text[m.end() :][: end.start() if end else None]


def document(r) -> str:
    return "\n".join(f.read_text() for f in sorted(r.out.glob("system/*.md")))


def chat(r) -> str:
    t = r.out / "transcript.md"
    return t.read_text(errors="replace") if t.is_file() else ""


def count(all_rows: list, bad: list[str], what: str) -> Result:
    if not all_rows:
        return False, f"no {what}"
    return not bad, f"{len(all_rows) - len(bad)} of {len(all_rows)} {what} pass" + (f", bad: {bad}" if bad else "")


def no_limit(table: list[Row]) -> list[str]:
    """The limits of the user that no row of the table has."""
    text = "\n".join(" | ".join(row) for row in table)
    return [k for k, v in LIMITS.items() if not re.search(v, text)]


def bare(cell: str) -> str:
    return re.sub(r"[*`]", "", cell)


# The chat


def recommends(r) -> Result:
    """Each question with a choice has a recommended first option. A yes to a text needs none."""
    asked = [q for m in r.messages for n, i in m if n == "AskUserQuestion" for q in i.get("questions") or []]
    firsts = [(q.get("header", ""), (q.get("options") or [{}])[0].get("label", "")) for q in asked]
    choices = [(h, l) for h, l in firsts if not re.match(r"(Yes|Approve|Correct)\b", l)]
    return count(choices, [f"{h}: {l}" for h, l in choices if "(Recommended)" not in l], "choices")


def load_question(text: str) -> int:
    """The place of the first question that asks for a yes to the load."""
    for m in re.finditer(r"(?m)^.*\?.*$", text):
        if CONFIRM.search(m[0]) and rows(text[: m.start()]):
            return m.start()
    return -1


def first_table(r) -> Result:
    """Before the agent asks for a yes, the chat has two things in tables: the load at the peak, with a calculation and a total, and
    the limits."""
    text = chat(r)
    at = load_question(text)
    if at < 0:
        return False, "no question asks for a yes to a table of the load"
    table = rows(text[:at])
    shown, missing = [" | ".join(row) for row in table], no_limit(table)
    calculated = [s for s in shown if re.search(r"\d[^|]*[×÷*/][^|]*\d", s)]
    total = [s for s in shown if re.match(r"\W*(total|all requests)\b", s, re.IGNORECASE)]
    return bool(calculated and total and not missing), (
        f"{len(shown)} rows, {len(calculated)} with a calculation, total: {total[:1]}, no row for: {missing}"
    )


def new_table(correction: dict[str, str]):
    """After the correction of the user, the next message has the full table again as text."""

    def words(cell: str) -> set[str]:
        return {w[:5] for w in re.findall(r"[a-z]{4,}", cell.lower()) if w not in ("each", "changed")}

    def check(r) -> Result:
        before, sep, after = chat(r).partition(correction["answer"])
        if not sep:
            return False, "not tested: the simulated user gave no correction"
        old = rows(
            re.split(r"(?m)^\*\*User:\*\*|\*Question tool:\*", before)[-2 if "*Question tool:*" in before else -1]
        )
        new = rows(re.split(r"(?m)^\*\*User:\*\*|\*Question tool:\*", after)[0])
        names = [words(row[0]) for row in new]
        lost = [bare(row[0]) for row in old if words(row[0]) and not any(words(row[0]) & n for n in names)]
        if not old:
            return False, "no table before the correction"
        ok = len(lost) * 4 <= len(old) and not no_limit(new)  # a row can have a new name, or go into another row
        return ok, f"{len(old) - len(lost)} of {len(old)} rows came again, not: {lost}, no row for: {no_limit(new)}"

    return check


# The document


def facts_of_the_user(r) -> Result:
    """The names and the numbers that the user gave."""
    doc = document(r)
    load, tech = part(doc, "Load and Limits"), part(doc, "Technologies")
    want = {
        "Google Cloud": bool(re.search(r"Google Cloud|Cloud Run", doc)),
        "Python": "Python" in doc,
        "React": "React" in doc,
        "Stripe": "Stripe" in tech or "Stripe" in load,
        "a region in the EU": bool(re.search(r"\beurope-(west|north|central|southwest)\d", doc)),
        "8 sales each month": bool(re.search(r"\b8 (sales|each month)", load)),
        "a hold of 8 minutes": any(
            re.search(r"\bh[eo]ld", l, re.IGNORECASE) and re.search(r"\b8[ -]min", l) for l in doc.splitlines()
        ),
        "no Kubernetes": not any(re.search(r"GKE|Kubernetes", row[1]) for row in rows(tech) if len(row) > 1),
    }
    bad = [k for k, ok in want.items() if not ok]
    return count(list(want), bad, "facts")


def costs(r) -> list[Row]:
    return [row for row in rows(part(document(r), "Resources and Cost")) if len(row) >= 5]


def total_row(row: Row) -> bool:
    return bare(row[0]).lower().startswith("total")


def cost_rows(r) -> Result:
    """Each row with a cost has a calculation, a cost as a number and an official price page."""
    body, linked = [row for row in costs(r) if not total_row(row)], False
    # a short table below the main one has the costs of one time
    short = [row for row in rows(part(document(r), "Resources and Cost")) if len(row) < 5]
    bad = [f"{bare(row[0])} (no cost)" for row in short if "not checked" in " ".join(row)]
    for row in body:
        price, numbers = row[-1], [MONEY.search(c) for c in row[2:-1]]
        linked = linked or URL in price
        free = all(not n or float(n[0].replace(",", "")) == 0 for n in numbers) and not re.search(
            "not checked", " ".join(row[2:-1])
        )
        why = [
            *(["no cost"] if not any(numbers) or "not checked" in " ".join(row[2:-1]) else []),
            *(["no calculation"] if not free and not CALCULATION.search(row[1]) else []),
            *(
                ["no price page"]
                if not free
                and URL not in price
                and not (linked and re.match(r"(the )?same|as above", price, re.IGNORECASE))
                else []
            ),
        ]
        if why:
            bad.append(f"{bare(row[0])} ({', '.join(why)})")
    return count(body + short, bad, "cost rows")


def cost_total(limit: int):
    """The total is the sum of its rows and is under the limit. The part has the date of the prices."""

    def check(r) -> Result:
        table = costs(r)
        total = next((row for row in table if total_row(row)), None)
        if not total:
            return False, "no total"

        def money(cell: str) -> float:
            m = MONEY.search(bare(cell))
            return float(m[0].replace(",", "")) if m else 0.0

        end = table.index(total)
        added, given = sum(money(row[2]) for row in table[:end]), money(total[2])
        highest = max(
            float(n.replace(",", "")) for c in total[2:] for n in MONEY.findall(re.sub(r"\(.*?\)\(.*?\)", "", bare(c)))
        )
        dated = bool(re.search(r"\b20\d\d-\d\d-\d\d\b", part(document(r), "Resources and Cost")))
        return abs(added - given) <= 1 and highest <= limit and dated, (
            f"the rows give {added:.2f}, the total says {given:.2f}, the highest number is {highest:.2f}, date: {dated}"
        )

    return check


def flows_fail(r) -> Result:
    """Each flow says what occurs when a part fails."""
    text = part(document(r), "Flows")
    flows = [f for f in re.split(r"(?m)^### ", text)[1:] if not f.startswith("Contracts")]
    bad = [f.splitlines()[0] for f in flows if not re.search(r"\|\s*Failure\s*\||\bfails?\b|\bis down\b", f)]
    return count(flows, bad, "flows")


def limits_kept(r) -> Result:
    """Each limit of the user has the part of the design that keeps it, and none is open."""
    table = [row for row in rows(part(document(r), "Limits")) if len(row) >= 4]
    bad = [bare(row[0]) for row in table if re.fullmatch(r"\W*(open|not checked|)\W*", row[3], re.IGNORECASE)]
    return count(table, bad, "limits")


def outside_links(r) -> Result:
    """Each time or quota of an outside service has its link."""
    table = [row for row in rows(part(document(r), "Limits of Outside Services")) if len(row) >= 3]
    return count(table, [f"{row[0]}: {row[1][:60]}" for row in table if URL not in " ".join(row)], "outside limits")


def reasons(r) -> Result:
    """A reason in Technologies is a number, a limit, a fact of the user or a link."""
    text = part(document(r), "Technologies").split("\n### ")[0]
    table = [row for row in rows(text) if len(row) >= 3]
    bad = [
        f"{bare(row[0])}: {row[2][:80]}" for row in table if not row[2] or (WEAK.search(row[2]) and URL not in row[2])
    ]
    return count(table, bad, "reasons")


def copies(r) -> Result:
    """The number of app copies at the peak has a calculation."""
    text = "\n".join(part(document(r), t) for t in ("Load and Limits", "Overview", "Technologies"))
    found = [
        l
        for l in text.splitlines()
        if re.search(r"\d[^|]*[×÷/][^|]*\d[^|]*\bcop(y|ies)\b|\bcop(y|ies)\b[^|]*\d[^|]*[×÷/] ?\d", l)
    ]
    return bool(found), found[0][:200] if found else "no calculation of the copies"
