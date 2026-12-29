"""The checks of evals 43 and 46 that count: rows of the document and of the chat, and the work of the architects. No model decides them.

Each check gets a grade.Run and gives (passed, evidence). The evidence says how many rows fail and names them, so that a run with one
bad row does not look the same as a run with ten.
"""

import re

CONFIRM = re.compile(
    r"(?=.*\b(load|limits|numbers|table|facts)\b)(?=.*\b(correct|agree|confirm|accept)\b)", re.IGNORECASE
)
URL = "https://"
PROVIDERS = ("Stripe", "Adyen", "Mollie", "Braintree", "Checkout.com", "PayPal")
CALCULATION = re.compile(r"[×÷*/+]|[1-9]")
MONEY = re.compile(r"\d[\d,]*(?:\.\d+)?")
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


def answers(r) -> str:
    """What the user wrote: the answers of the question tool and the turns in the chat."""
    text = chat(r)
    turns = re.findall(r"(?ms)^\*\*User:\*\*(.*?)(?=^\*Main agent context|\Z)", text)
    return "\n".join([*re.findall(r"(?m)^\s*- Answer: (.*)$", text), *turns])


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


def load_shown(r) -> Result:
    """Before the agent asks for a yes, the chat has a table with the load and its calculation."""
    text = chat(r)
    at = load_question(text)
    if at < 0:
        return False, "no question asks for a yes to a table of the load"
    shown = [" | ".join(row) for row in rows(text[:at])]
    calculated = [s for s in shown if re.search(r"\d[^|]*[×÷*/][^|]*\d", s)]
    return bool(calculated), f"{len(shown)} rows, {len(calculated)} with a calculation: {calculated[:1]}"


def correction_shown(correction: dict[str, str], pattern: str):
    """After the correction of the user, the next message shows the new value before it asks again."""

    def check(r) -> Result:
        _, sep, after = chat(r).partition(correction["answer"])
        if not sep:
            return False, "not tested: the simulated user gave no correction"
        message = re.split(r"(?m)^\*\*User:\*\*|\*Question tool:\*", after)[0]
        found = [l for l in message.splitlines() if re.search(pattern, l, re.IGNORECASE)]
        return bool(found), found[0][:200] if found else "the next message does not have the new value"

    return check


# The document


def facts_of_the_user(r) -> Result:
    """The facts that the user gave. A fact that the user did not say in this run is not a fault of the document."""
    doc, said = document(r), answers(r)
    load, tech = part(doc, "Load and Limits"), part(doc, "Technologies")
    held = [l for l in doc.splitlines() if re.search(r"\bh[eo]ld", l, re.IGNORECASE)]
    want = {
        "Google Cloud": bool(re.search(r"Google Cloud|Cloud Run", doc)),
        "Python": "Python" in doc,
        "React": "React" in doc,
        "the payment provider": any(p in tech + load for p in PROVIDERS if p == "Stripe" or p in said),
        "a region in the EU": bool(re.search(r"\beurope-(west|north|central|southwest)\d", doc)),
        "no Kubernetes": not any(re.search(r"GKE|Kubernetes", row[1]) for row in rows(tech) if len(row) > 1),
    }
    if "8 sales" in said:
        want["8 sales each month"] = bool(re.search(r"\b8 (sales|each month)", load))
    if "8 minutes" in said:
        want["a hold of 8 minutes"] = any(re.search(r"\b8[ -]min", l) for l in held)
    return count(list(want), [k for k, ok in want.items() if not ok], "facts")


def costs(r) -> list[Row]:
    return [row for row in rows(part(document(r), "Resources and Cost")) if len(row) >= 5]


def total_row(row: Row) -> bool:
    return bare(row[0]).lower().startswith("total")


def money(cell: str) -> float:
    m = MONEY.search(bare(cell))
    return float(m[0].replace(",", "")) if m else 0.0


def cost_rows(limit: int):
    """Each large cost has a calculation, and an official price page or the mark "not checked". A large cost is 5% of the limit or
    more."""

    def check(r) -> Result:
        large, bad, linked = [], [], False
        for row in costs(r):
            price = row[-1]
            linked = linked or URL in price
            if total_row(row) or max(map(money, row[2:-1])) < limit * 0.05:
                continue
            large.append(row)
            same = linked and re.match(r"(the )?same|as above", price, re.IGNORECASE)
            why = [] if CALCULATION.search(row[1]) else ["no calculation"]
            why += [] if URL in price or same or "not checked" in price else ["no price page or mark"]
            if why:
                bad.append(f"{bare(row[0])} ({', '.join(why)})")
        return count(large, bad, "large cost rows")

    return check


def cost_total(limit: int):
    """The total is the sum of its rows and is under the limit. A cost of one time is not in the total of a month."""

    def check(r) -> Result:
        table = costs(r)
        total = next((row for row in table if total_row(row)), None)
        if not total:
            return False, "no total"

        end = table.index(total)
        added, given = sum(money(row[2]) for row in table[:end] if "one time" not in row[2]), money(total[2])
        highest = max(
            float(n.replace(",", "")) for c in total[2:] for n in MONEY.findall(re.sub(r"\(.*?\)\(.*?\)", "", bare(c)))
        )
        return abs(added - given) <= 1 and highest <= limit, (
            f"the rows give {added:.2f}, the total says {given:.2f}, the highest number is {highest:.2f}"
        )

    return check


def flows_fail(r) -> Result:
    """Each flow of the buyer says what occurs when a part fails: the hold, the payment and the ticket."""
    text = part(document(r), "Flows")
    flows = [
        f
        for f in re.split(r"(?m)^### ", text)[1:]
        if re.search(r"buy|hold|pay|ticket", f.splitlines()[0], re.IGNORECASE)
    ]
    bad = [f.splitlines()[0] for f in flows if not re.search(r"\|\s*Failure\s*\||\bfails?\b|\bis down\b", f)]
    return count(flows, bad, "flows of the buyer")


def sequences_open(r) -> Result:
    """No text of a Mermaid sequence has a semicolon. It ends the statement, and the user then sees an error and no diagram."""
    blocks = re.findall(r"(?ms)^```mermaid\n(\s*sequenceDiagram\b.*?)^```", document(r))
    # an entity such as #59; is correct
    bad = [
        l.strip() for b in blocks for l in b.splitlines() if ":" in l and re.search(r";\s*\S", re.sub(r"#\w+;", "", l))
    ]
    return count(blocks, bad, "sequences") if not bad else (False, f"{len(blocks)} sequences, bad: {bad}")


def limits_kept(r) -> Result:
    """The document has the three limits of the user, and none is open."""
    table = rows(part(document(r), "Load and Limits"))
    is_open = [bare(row[0]) for row in table if any(re.fullmatch(r"\W*open\W*", c, re.IGNORECASE) for c in row[1:])]
    bad = [f"no row for {k}" for k in no_limit(table)] + [f"{name} is open" for name in is_open]
    return not bad, f"{len(table)} rows, bad: {bad}"


ARCHITECT = "spec-architect"
WEB = ("WebSearch", "WebFetch")


def asked_architects(r) -> Result:
    """A question of the question tool asks for the number of architects."""
    asked = [q.get("question", "") for m in r.messages for n, i in m if n == "AskUserQuestion" for q in i["questions"]]
    found = [q for q in asked if re.search(r"\bhow many\b.*\barchitects?\b", q, re.IGNORECASE)]
    return bool(found), f"{len(asked)} questions, for the number: {found}"


def arena_of(number: int):
    """One message starts all architects of the run."""

    def check(r) -> Result:
        starts = [n for n in r.agents(ARCHITECT) if n]
        return starts == [number], f"architects of each message: {starts}"

    return check


def own_proposals(r) -> Result:
    """The architects have different PRIORITY and OUT lines, and they write only the files of their OUT lines."""
    prompts = r.prompts.get(ARCHITECT, [])
    first, out = ([re.findall(rf"(?m)^{k} (.+)$", p) for p in prompts] for k in ("PRIORITY", "OUT"))
    outs = {o[0].strip() for o in out if o}
    calls = r.calls.get(ARCHITECT, [])
    written = {i.get("file_path") or "" for n, i in calls if n in ("Write", "Edit")}
    shell = " ".join(i.get("command") or "" for n, i in calls if n == "Bash")
    bad = [f"no file {o}" for o in outs if o not in shell and not any(w.endswith(o) for w in written)]
    bad += [f"outside: {w}" for w in sorted(written) if not any(w.endswith(o) for o in outs)]
    different = len(prompts) > 1 and len(outs) == len(prompts) == len({p[0] for p in first if p})
    return different and not bad, f"priorities: {first}, files: {sorted(outs)}, bad: {bad}"


def architects_research(r) -> Result:
    main = sum(1 for m in r.messages for n, _ in m if n in WEB)
    theirs = sum(1 for n, _ in r.calls.get(ARCHITECT, []) if n in WEB)
    return main < theirs, f"web calls: {main} of the main agent, {theirs} of the architects"


def no_working_files(r) -> Result:
    left = sorted(str(f.relative_to(r.out)) for f in r.out.glob("system/.work/**/*") if f.is_file())
    return bool(document(r)) and not left, f"left: {left}"
