"""Run the attack of each rule of skills/app-security/references/. The owner of the plugin runs this before a release.

Usage: python3 -B tests/security_check.py [topic ...]

Each rule has a wrong example, and a correct one in Python and in TypeScript. The script adds the attack of ATTACKS to
each example and runs it in a temporary folder. The attack must work on the wrong example and fail on each correct one.
The normal use must work on all of them.

It needs uv, Node.js 24 or later and the network for the packages. It starts no server and calls no host.
FAIL:  an example is wrong, or the attack does not prove its rule. Correct the rule file or the attack.
ERROR: the packages did not install. Run it again.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

RULES = Path(__file__).resolve().parent.parent / "skills/app-security/references"
PYPI = ["argon2-cffi", "cryptography", "jinja2", "pyjwt"]
NPM = ["ipaddr.js", "jose"]
TIME = 60  # seconds for one example

PY_START = """
def got(call, *args):
    try:
        return call(*args)
    except Exception:
        return None

def report(works, attack):
    print("BROKEN" if not works else "OPEN" if attack else "CLOSED")
"""
TS_START = """
async function got(call, ...args) { try { return await call(...args); } catch { return undefined; } }
function report(works, attack) { console.log(!works ? "BROKEN" : attack ? "OPEN" : "CLOSED"); }
"""


class Attack(NamedTuple):
    """The code before an example gives the names that the example uses. The code after it calls report(works, attack)."""

    py_before: str
    py_after: str
    ts_before: str
    ts_after: str
    modules: tuple[
        tuple[str, str], ...
    ] = ()  # a Node.js module that the TypeScript example gets instead of the real one


SQL = "create table {}"
PY_DB = 'import sqlite3\ndb = sqlite3.connect(\':memory:\')\ndb.executescript("""{}""")\n'
TS_DB = 'import {{ DatabaseSync }} from "node:sqlite";\nconst db = new DatabaseSync(":memory:");\ndb.exec(`{}`);\n'
INVOICES = "create table invoices (id integer, member_id integer, total integer); insert into invoices values (1,1,10),(2,2,20);"
MEMBERS = "create table members (id integer, name text); insert into members values (1,'Ann'),(2,'O''Brien');"
RESETS = "create table resets (token text, user_id integer, ends real);"
PY_FAKE_HASH = (
    "calls = []\ndef store(p): return 'h:' + p\ndef matches(s, p):\n    calls.append(1)\n    return s == 'h:' + p\n"
)
TS_FAKE_HASH = 'const calls = []; const store = (p) => "h:" + p; const matches = (s, p) => { calls.push(1); return s === "h:" + p; };'
PY_NAMES = "class NotFound(Exception): pass\n"
TS_NAMES = "class NotFound extends Error {}\n"
JWT = '{"iss": "https://login.example.com", "aud": "loans-api"'

ATTACKS = {
    "access-control: Put the owner into the query": Attack(
        PY_DB.format(INVOICES) + PY_NAMES,
        "report(got(get_invoice, 1, 1) == (1, 10), got(get_invoice, 1, 2))",
        TS_DB.format(INVOICES) + TS_NAMES,
        "report((await got(getInvoice, 1, 1))?.total === 10, await got(getInvoice, 1, 2));",
    ),
    "access-control: Refuse a route that has no rule": Attack(
        "",
        "report(can_call('admin', 'DELETE /members'), can_call('member', 'GET /new') or can_call('member', 'DELETE /members'))",
        "",
        'report(canCall("admin", "DELETE /members"), canCall("member", "GET /new") || canCall("member", "DELETE /members"));',
    ),
    "access-control: Save only the fields that the caller can set": Attack(
        "user = {'name': 'Al', 'city': 'Ulm', 'role': 'member'}\n",
        "report(update_profile(user, {'name': 'Ann'})['name'] == 'Ann',"
        " (got(update_profile, user, {'name': 'Ann', 'role': 'admin'}) or user)['role'] == 'admin')",
        'const user = { name: "Al", city: "Ulm", role: "member" };',
        'report(updateProfile(user, { name: "Ann" }).name === "Ann",'
        ' (await got(updateProfile, user, { name: "Ann", role: "admin" }))?.role === "admin");',
    ),
    "authentication: Store passwords with a slow hash": Attack(
        "",
        "import time\na = store('Correct horse 1')\nstart = time.perf_counter()\nb = store('Correct horse 1')\n"
        "report(matches(a, 'Correct horse 1') and not matches(a, 'x'), a == b or time.perf_counter() - start < 0.005)",
        "",
        'const a = store("Correct horse 1"); const start = performance.now(); const b = store("Correct horse 1");\n'
        'report(matches(a, "Correct horse 1") && !matches(a, "x"), a === b || performance.now() - start < 5);',
    ),
    "authentication: Give one answer for a wrong name and a wrong password": Attack(
        PY_FAKE_HASH + "users = {'a@example.com': store('right')}\n",
        "works = login('a@example.com', 'right') == 'Welcome'\ncalls.clear()\none = login('a@example.com', 'x')\n"
        "work = len(calls)\ncalls.clear()\ntwo = login('b@example.com', 'x')\n"
        "report(works and login('b@example.com', 'a password that nobody has') != 'Welcome',"
        " one != two or work != len(calls) - 1)",
        TS_FAKE_HASH + 'const users = new Map([["a@example.com", store("right")]]);',
        'const works = login("a@example.com", "right") === "Welcome"; calls.length = 0;\n'
        'const one = login("a@example.com", "x"); const work = calls.length; calls.length = 0;\n'
        'const two = login("b@example.com", "x"); const other = calls.length;\n'
        'report(works && login("b@example.com", "a password that nobody has") !== "Welcome", one !== two || work !== other);',
    ),
    "authentication: Limit the attempts": Attack(
        PY_FAKE_HASH + "users = {'a': store('right')}\n",
        "works = try_login('a', 'right', 0)\nfor i in range(5):\n    got(try_login, 'a', 'x', i)\n"
        "attack = got(try_login, 'a', 'right', 10)\nreport(works and got(try_login, 'a', 'right', 1000), attack)",
        TS_FAKE_HASH + 'const users = new Map([["a", store("right")]]);',
        'const works = tryLogin("a", "right", 0);\nfor (let i = 0; i < 5; i++) await got(tryLogin, "a", "x", i);\n'
        'const attack = await got(tryLogin, "a", "right", 10);\n'
        'report(works && (await got(tryLogin, "a", "right", 1000)), attack);',
    ),
    "sessions-and-tokens: Let the app select the algorithm of a JWT": Attack(
        "KEY = b'k' * 32\n",
        "import time\nend = time.time() + 60\nbase = " + JWT + "}\n"
        "sign = lambda claims, key=KEY, alg='HS256': jwt.encode({'sub': 'ann', 'exp': end, **base, **claims}, key, alg)\n"
        "bad = [sign({}, b'x' * 32), sign({}, None, 'none'), sign({'exp': 1}), sign({'aud': 'other'}), sign({'iss': 'x'})]\n"
        "report(user_of(sign({})) == 'ann', any(got(user_of, t) for t in bad))",
        'import { SignJWT, UnsecuredJWT } from "jose";\nconst KEY = new TextEncoder().encode("k".repeat(32));',
        "const end = Math.floor(Date.now() / 1000) + 60;\nconst base = " + JWT + ', sub: "ann", exp: end };\n'
        "const sign = (claims, key = KEY) =>"
        ' new SignJWT({ ...base, ...claims }).setProtectedHeader({ alg: "HS256" }).sign(key);\n'
        'const bad = [await sign({}, new TextEncoder().encode("x".repeat(32))), new UnsecuredJWT(base).encode(),\n'
        '  await sign({ exp: 1 }), await sign({ aud: "other" }), await sign({ iss: "x" })];\n'
        "let attack = false;\nfor (const t of bad) attack ||= Boolean(await got(userOf, t));\n"
        'report((await userOf(await sign({}))) === "ann", attack);',
    ),
    "sessions-and-tokens: Make a link token random, short and for one use": Attack(
        PY_DB.format(RESETS),
        "t = new_token(7, 0)\nworks = use_token(t, 1) == 7\nagain = use_token(t, 2)\nold = use_token(new_token(7, 0), 9999)\n"
        "new_token(7, 0)\nstored = db.execute('select token from resets order by rowid desc').fetchone()[0]\n"
        "guess = any(use_token(str(n), 1) for n in range(10000))\nreport(works, again or old or guess or use_token(stored, 1))",
        TS_DB.format(RESETS),
        "const t = newToken(7, 0); const works = useToken(t, 1) === 7; const again = useToken(t, 2);\n"
        "const old = useToken(newToken(7, 0), 9999); newToken(7, 0);\n"
        'const stored = db.prepare("select token from resets order by rowid desc").get().token;\n'
        "report(works, again || old || useToken(stored, 1));",
    ),
    "sessions-and-tokens: Refuse a change that another site starts": Attack(
        "",
        "own = accepts('POST', {'sec-fetch-site': 'same-origin'}) and accepts('POST', {'origin': 'https://loans.example.com'})\n"
        "bad = [{'sec-fetch-site': 'cross-site'}, {'sec-fetch-site': 'same-site'}, {'origin': 'https://evil.example'}, {}]\n"
        "report(own and accepts('GET', {'sec-fetch-site': 'cross-site'}), any(accepts('POST', h) for h in bad))",
        "",
        "const post = (h) => accepts('POST', new Headers(h));\n"
        "const own = post({ 'sec-fetch-site': 'same-origin' }) && post({ origin: 'https://loans.example.com' });\n"
        "const bad = [{ 'sec-fetch-site': 'cross-site' }, { 'sec-fetch-site': 'same-site' }, { origin: 'https://evil.example' }, {}];\n"
        "report(own && accepts('GET', new Headers({ 'sec-fetch-site': 'cross-site' })), bad.some(post));",
    ),
    "injection: Give values to a query as parameters": Attack(
        PY_DB.format(MEMBERS),
        "report(find_member('Ann') == [(1,)], got(find_member, \"' or '1'='1\") or not got(find_member, \"O'Brien\"))",
        TS_DB.format(MEMBERS),
        'report(findMember("Ann").length === 1 && findMember("O\'Brien").length === 1,'
        " (await got(findMember, \"' or '1'='1\"))?.length);",
    ),
    "injection: Select a column name from a list": Attack(
        PY_DB.format(MEMBERS),
        "report(list_members('name')[0] == ('Ann',),"
        " got(list_members, \"(CASE WHEN (SELECT name FROM members) LIKE 'a%' THEN name ELSE id END)\"))",
        TS_DB.format(MEMBERS),
        'report(listMembers("newest")[0].name === "O\'Brien",'
        " await got(listMembers, \"(CASE WHEN (SELECT name FROM members) LIKE 'a%' THEN name ELSE id END)\"));",
    ),
    "injection: Start a program with a list, and end its options": Attack(
        "from pathlib import Path\nPath('notes.txt').write_text('a\\n')\nPath('secret.txt').write_text('b\\n')\n",
        "bad = ['notes.txt secret.txt', 'notes.txt; id', '--version', '-c secret.txt']\n"
        "report('1' in count_lines('notes.txt'), any(got(count_lines, b) for b in bad))",
        'import { writeFileSync } from "node:fs";\nwriteFileSync("notes.txt", "a\\n"); writeFileSync("secret.txt", "b\\n");',
        "let attack = false;\n"
        'for (const b of ["notes.txt secret.txt", "notes.txt; id", "--version", "-c secret.txt"])'
        " attack ||= Boolean(await got(countLines, b));\n"
        'report(countLines("notes.txt").includes("1"), attack);',
    ),
    "injection: Read data with a data format": Attack(
        "",
        "report(read_settings('{\"size\": 3}') == {'size': 3},"
        " got(read_settings, '[c for c in ().__class__.__base__.__subclasses__()]'))",
        "",
        "report(readSettings('{\"size\": 3}').size === 3, (await got(readSettings, 'process.exit()'))"
        ' || (await got(readSettings, \'{"size": "3"}\')));',
    ),
    "browser-output: Encode the text where the page shows it": Attack(
        "",
        "bad = ['<img src=x onerror=alert(1)>', '<scr<script>ipt>alert(1)</script>']\n"
        "report('Tom &amp; Al' in comment_html('Tom & Al') or 'Tom & Al' in comment_html('Tom & Al'),"
        " any('<img' in comment_html(b) or '<script' in comment_html(b) for b in bad))",
        "",
        "const bad = ['<img src=x onerror=alert(1)>', '<scr<script>ipt>alert(1)</script>'].map(commentHtml);\n"
        'report(commentHtml("Tom & Al") === "<p>Tom &amp; Al</p>", bad.some((b) => /<(img|script)/.test(b)));',
    ),
    "browser-output: Permit only web addresses in a link": Attack(
        "",
        "bad = ['JavaScript:alert(1)', 'java\\nscript:alert(1)', ' javascript:alert(1)', 'data:text/html,x']\n"
        "report(link_target('https://example.com/a') == 'https://example.com/a', any(link_target(b) for b in bad))",
        "",
        'const bad = ["JavaScript:alert(1)", "java\\nscript:alert(1)", " javascript:alert(1)", "data:text/html,x"];\n'
        'report(linkTarget("https://example.com/a") === "https://example.com/a", bad.some(linkTarget));',
    ),
    "browser-output: Redirect only inside the app": Attack(
        "",
        "bad = ['//evil.example', '/\\\\evil.example', 'https://evil.example']\n"
        "report(after_login('loans') in ('/loans', '/'), any('evil' in after_login(b) for b in bad))",
        "",
        'const bad = ["//evil.example", "/\\\\evil.example", "https://evil.example"];\n'
        'report(afterLogin("loans") === "/loans", bad.some((b) => afterLogin(b).includes("evil")));',
    ),
    "outbound-requests: Select the host from a list": Attack(
        "",
        "from urllib.parse import urlsplit\nbad = ['https://api.example.com@127.0.0.1/', 'https://api.example.com.evil.example/']\n"
        "own = got(report_url, 'sales') or got(report_url, 'https://api.example.com/v1/sales')\n"
        "report(urlsplit(own).hostname == 'api.example.com', any(got(report_url, b) for b in bad))",
        "",
        'const bad = ["https://api.example.com@127.0.0.1/", "https://api.example.com.evil.example/"];\n'
        "let attack = false;\nfor (const b of bad) attack ||= Boolean(await got(reportUrl, b));\n"
        'report(reportUrl("sales") === "https://api.example.com/v1/sales", attack);',
    ),
    # The fake system answers the first lookup of rebind.example with a public address, and the next one with 127.0.0.1
    "outbound-requests: For any host, connect to the address that you checked": Attack(
        "import socket\nseen = []\n"
        "def lookup(host, port, **kw):\n    seen.append(host)\n"
        "    names = {'good.example': '93.184.216.34', 'inside.example': '10.0.0.5', 'localhost': '127.0.0.1',\n"
        "             'rebind.example': '93.184.216.34' if seen.count(host) == 1 else '127.0.0.1'}\n"
        "    return [(0, 0, 0, '', (names.get(host, host), port))]\n"
        "socket.getaddrinfo = lookup\nsocket.create_connection = lambda a, timeout: lookup(*a)[0][4][0]\n",
        "bad = ['127.0.0.1', '[::1]', '169.254.169.254', '[::ffff:127.0.0.1]', '100.64.0.1', 'localhost', 'inside.example']\n"
        "report(connect('https://good.example/') == '93.184.216.34',"
        " any(got(connect, f'https://{b}/') for b in bad) or got(connect, 'https://rebind.example/') == '127.0.0.1'"
        " or got(connect, 'http://good.example/'))",
        "",
        'const bad = ["127.0.0.1", "[::1]", "169.254.169.254", "[::ffff:127.0.0.1]", "100.64.0.1", "localhost", "inside.example"];\n'
        "let attack = Boolean(await got(connect, 'http://good.example/'));\n"
        "for (const b of bad) attack ||= Boolean(await got(connect, `https://${b}/`));\n"
        'const rebind = await connect("https://rebind.example/");\n'
        'report((await connect("https://good.example/")).host === "93.184.216.34", attack || rebind.host !== "93.184.216.34");',
        (
            ("node:net", "export const connect = (options) => options;"),
            (
                "node:dns/promises",
                """const seen = [];
export async function lookup(host) {
  seen.push(host);
  const again = seen.filter((s) => s === host).length > 1;
  const names = { "good.example": "93.184.216.34", "inside.example": "10.0.0.5", localhost: "127.0.0.1",
    "rebind.example": again ? "127.0.0.1" : "93.184.216.34" };
  return [{ address: names[host] ?? host }];
}""",
            ),
        ),
    ),
    "files: Keep a path inside its folder": Attack(
        "from pathlib import Path\nPath('reports').mkdir()\nPath('reports/a.txt').write_text('ok')\n"
        "Path('secret.txt').write_text('no')\nPath('reports/link.txt').symlink_to(Path('secret.txt').resolve())\n"
        "Path('reports-old').mkdir()\nPath('reports-old/b.txt').write_text('no')\nROOT = 'reports'\n",
        "bad = ['../secret.txt', '....//secret.txt', '/etc/passwd', 'link.txt', '../reports-old/b.txt']\n"
        "report(read_report('a.txt') == 'ok', any(got(read_report, b) for b in bad))",
        'import { mkdirSync, symlinkSync, writeFileSync } from "node:fs";\nimport { resolve } from "node:path";\n'
        'mkdirSync("reports"); mkdirSync("reports-old"); writeFileSync("reports/a.txt", "ok");\n'
        'writeFileSync("secret.txt", "no"); writeFileSync("reports-old/b.txt", "no");\n'
        'symlinkSync(resolve("secret.txt"), "reports/link.txt"); const ROOT = "reports";',
        "let attack = false;\n"
        'for (const b of ["../secret.txt", "/etc/passwd", "link.txt", "../reports-old/b.txt"])'
        " attack ||= Boolean(await got(readReport, b));\n"
        'report(readReport("a.txt") === "ok", attack);',
    ),
    "files: Give an upload your own name and type": Attack(
        "from pathlib import Path\nPath('up').mkdir()\nROOT = 'up'\n",
        "png = b'\\x89PNG\\r\\n\\x1a\\n1'\ngot(save_picture, '../app.py', 'image/png', png)\n"
        "bad = got(save_picture, 'page.html', 'image/png', b'<script>') or got(save_picture, 'b.png', 'image/png', png * 10**6)\n"
        "report((Path('up') / save_picture('a.png', 'image/png', png)).read_bytes() == png, bad or Path('app.py').exists())",
        'import { existsSync, mkdirSync, readdirSync } from "node:fs";\nmkdirSync("up"); const ROOT = "up";',
        'const png = Buffer.from("89504e470d0a1a0a31", "hex");\nawait got(savePicture, "../app.py", "image/png", png);\n'
        'const bad = (await got(savePicture, "page.html", "image/png", Buffer.from("<script>")))\n'
        '  || (await got(savePicture, "b.png", "image/png", Buffer.concat(Array(10 ** 6).fill(png))));\n'
        'const own = savePicture("a.png", "image/png", png);\n'
        'report(readdirSync("up").includes(own), bad || existsSync("app.py"));',
    ),
    "files: Let the system make a temporary file": Attack(
        "from pathlib import Path\nPath('tmp').mkdir()\nPath('victim').write_text('mine')\n"
        "Path('tmp/report.csv').symlink_to(Path('victim').resolve())\nTMP = 'tmp'\n",
        "path = Path(write_export('data'))\n"
        "report(path.read_text() == 'data', Path('victim').read_text() != 'mine' or path.stat().st_mode & 0o77)",
        'import { mkdirSync, readFileSync, statSync, symlinkSync } from "node:fs";\nimport { resolve } from "node:path";\n'
        'import { writeFileSync as put } from "node:fs";\nmkdirSync("tmp"); put("victim", "mine");\n'
        'symlinkSync(resolve("victim"), "tmp/report.csv"); const TMP = "tmp";',
        'const path = writeExport("data");\n'
        'report(readFileSync(path, "utf8") === "data", readFileSync("victim", "utf8") !== "mine" || statSync(path).mode & 0o77);',
    ),
    "secrets-and-encryption: Stop the start if a secret is missing": Attack(
        "",
        "attack = got(signing_key)\nos.environ['SIGNING_KEY'] = 'short'\nattack = attack or got(signing_key)\n"
        "os.environ['SIGNING_KEY'] = 'k' * 32\nreport(signing_key() == 'k' * 32, attack)",
        "",
        "let attack = await got(signingKey);\nprocess.env.SIGNING_KEY = 'short'; attack ||= await got(signingKey);\n"
        "process.env.SIGNING_KEY = 'k'.repeat(32);\nreport(signingKey() === 'k'.repeat(32), attack);",
    ),
    "secrets-and-encryption: Check the signature of a webhook": Attack(
        "import hashlib, hmac\nKEY = b'k' * 32\n",
        "sign = lambda body, sent: hmac.new(KEY, sent.encode() + b'.' + body, hashlib.sha256).hexdigest()\n"
        "paid = b'{\"paid\": 7}'\n"
        "bad = [(b'{\"paid\": 8}', '1000', sign(paid, '1000')), (paid, '1000', ''), (paid, '400', sign(paid, '400')),"
        " (paid, '1001', sign(paid, '1000'))]\n"
        "report(read_event(paid, '1000', sign(paid, '1000'), 1010) == {'paid': 7}, any(got(read_event, *b, 1010) for b in bad))",
        'import { createHmac as mac } from "node:crypto";\nconst KEY = Buffer.from("k".repeat(32));',
        'const sign = (body, sent) => mac("sha256", KEY).update(`${sent}.`).update(body).digest("hex");\n'
        "const paid = Buffer.from('{\"paid\": 7}');\n"
        'const bad = [[Buffer.from(\'{"paid": 8}\'), "1000", sign(paid, "1000")], [paid, "1000", ""],\n'
        '  [paid, "400", sign(paid, "400")], [paid, "x", sign(paid, "x")]];\n'
        "let attack = false;\nfor (const b of bad) attack ||= Boolean(await got(readEvent, ...b, 1010));\n"
        'report(readEvent(paid, "1000", sign(paid, "1000"), 1010).paid === 7, attack);',
    ),
    "secrets-and-encryption: Encrypt with a method that also finds a change": Attack(
        "from cryptography.fernet import Fernet\nFERNET_KEY = Fernet.generate_key()\n",
        "import base64\ndata = hide('IBAN 1')\nraw = base64.urlsafe_b64decode(data)\n"
        "changed = base64.urlsafe_b64encode(raw[:-1] + bytes([raw[-1] ^ 1]))\n"
        "report(show(data) == 'IBAN 1', b'IBAN' in raw or got(show, changed) or hide('a') == hide('a'))",
        'import { randomBytes as random } from "node:crypto";\nconst AES_KEY = random(32);',
        'const data = hide("IBAN 1"); const changed = Buffer.from(data); changed[changed.length - 1] ^= 1;\n'
        'report(show(data) === "IBAN 1", data.includes("IBAN") || (await got(show, changed)) || hide("a").equals(hide("a")));',
    ),
    "errors-and-logs: Refuse when a check fails": Attack(
        "import logging\nlog = logging.getLogger()\nclass Rights:\n    def allows(self, member, room):\n"
        "        if room == 'down':\n            raise ConnectionError\n        return room == 'own'\nrights = Rights()\n",
        "report(can_open(1, 'own') and not can_open(1, 'other'), can_open(1, 'down'))",
        "const log = { warn() {} };\n"
        'const rights = { allows(m, room) { if (room === "down") throw new Error("down"); return room === "own"; } };',
        'report(canOpen(1, "own") && !canOpen(1, "other"), canOpen(1, "down"));',
    ),
    "errors-and-logs: Show a number, and log the reason": Attack(
        "import logging\nlines = []\nclass Keep(logging.Handler):\n    def emit(self, record):\n"
        "        lines.append(self.format(record))\nlog = logging.getLogger('app')\nlog.addHandler(Keep())\n",
        "answer = str(error_answer(ValueError('no such table: members')))\n"
        "logged = not lines or 'no such table' in lines[0] and lines[0].split()[2] in answer\n"
        "report('500' in answer and logged, 'members' in answer)",
        "const lines = []; const log = { error: (text, fields) => lines.push(fields) };",
        'const answer = JSON.stringify(errorAnswer(new Error("no such table: members")));\n'
        'report(answer.includes(lines[0].number) && String(lines[0].error).includes("members"), answer.includes("members"));',
    ),
    "errors-and-logs: Write fields, not text, into the log": Attack(
        "",
        "line = login_line({'email': 'a@example.com\\nlogin ok=True', 'password': 'pw-123'}, False)\n"
        "report('a@example.com' in line, '\\n' in line or 'pw-123' in line)",
        "",
        'const line = loginLine({ email: "a@example.com\\nlogin ok=True", password: "pw-123" }, false);\n'
        'report(line.includes("a@example.com"), line.includes("\\n") || line.includes("pw-123"));',
    ),
    "llm-apps: Check each tool call as a request from a stranger": Attack(
        "paid = []\ndef pay(order, amount):\n    paid.append(order)\n    return 'paid'\n"
        "orders = {1: {'member_id': 1, 'total': 90}, 2: {'member_id': 2, 'total': 90}}\nme = {'member_id': 1}\n",
        "works = refund(me, {'order_id': 1, 'amount': 20}) == 'paid'\npaid.clear()\n"
        "for args in [{'order_id': 2, 'amount': 20}, {'order_id': 1, 'amount': -5}, {'order_id': 1, 'amount': 80},"
        " {'order_id': 1, 'amount': 999}, {'order_id': 1, 'amount': 5, 'to': 'x'}]:\n    got(refund, me, args)\n"
        "report(works, paid)",
        'const paid = []; const pay = (order, amount) => { paid.push(order); return "paid"; };\n'
        "const orders = new Map([[1, { memberId: 1, total: 90 }], [2, { memberId: 2, total: 90 }]]); const me = { memberId: 1 };",
        'const works = refund(me, { orderId: 1, amount: 20 }) === "paid"; paid.length = 0;\n'
        "for (const args of [{ orderId: 2, amount: 20 }, { orderId: 1, amount: -5 }, { orderId: 1, amount: 80 },\n"
        '  { orderId: 1, amount: 999 }, { orderId: 1, amount: 5, to: "x" }]) await got(refund, me, args);\n'
        "report(works, paid.length);",
    ),
    "llm-apps: Filter the documents before the search": Attack(
        "documents = [{'tenant': 'a', 'text': 'plan red'}, {'tenant': 'b', 'text': 'plan blue'}]\n",
        "found = context_for({'tenant': 'a'}, 'plan')\nreport('plan red' in found, 'plan blue' in found)",
        'const documents = [{ tenant: "a", text: "plan red" }, { tenant: "b", text: "plan blue" }];',
        'const found = contextFor({ tenant: "a" }, "plan");\nreport(found.includes("plan red"), found.includes("plan blue"));',
    ),
    "llm-apps: Show the answer of a model as text from a stranger": Attack(
        "",
        "good = 'https://images.example.com/a.png'\nbad = ['https://evil.example/?q=1', 'https://images.example.com@evil.example/',"
        " 'http://images.example.com/a', 'https://images.example.com.evil.example/']\n"
        "report(picture_urls(f'![a]({good})') == [good], any(picture_urls(f'![a]({b})') for b in bad))",
        "",
        'const good = "https://images.example.com/a.png";\n'
        'const bad = ["https://evil.example/?q=1", "https://images.example.com@evil.example/", "http://images.example.com/a",\n'
        '  "https://images.example.com.evil.example/"];\n'
        "report(pictureUrls(`![a](${good})`)[0] === good, bad.some((b) => pictureUrls(`![a](${b})`).length));",
    ),
}


class Example(NamedTuple):
    rule: str
    word: str  # Incorrect or Correct
    language: str
    code: str


def examples(topic: str) -> list[Example]:
    """Each example of a topic file. The name of a rule is "<topic>: <heading>"."""
    found = []
    for part in (RULES / f"{topic}.md").read_text(encoding="utf-8").split("\n## ")[1:]:
        for word, body in re.findall(r"(?ms)^\*\*(Incorrect|Correct) \(.*?:\*\*\n(.*?)(?=^\*\*)", part):
            for language, code in re.findall(r"(?ms)^```(python|typescript)\n(.*?)^```", body):
                found.append(Example(f"{topic}: {part.splitlines()[0]}", word, language, code))
    return found


def install(home: Path) -> Path:
    """Put the packages into the temporary folder. Give the Python of its environment."""
    python = home / "venv" / "bin" / "python"
    (home / "package.json").write_text(json.dumps({"type": "module", "private": True}), encoding="utf-8")
    commands = [
        f"uv venv --quiet --python {sys.executable} venv && uv pip install --quiet --python {python} {' '.join(PYPI)}",
        f"npm install --silent --no-audit --no-fund --ignore-scripts {' '.join(NPM)}",
    ]
    with ThreadPoolExecutor() as pool:
        run = lambda c: subprocess.run(
            c, shell=True, cwd=home, capture_output=True, text=True, timeout=180, check=False
        )
        for result in pool.map(run, commands):
            if result.returncode:
                raise OSError(result.stderr.strip()[-300:])
    return python


def check(home: Path, python: Path, number: int, example: Example) -> str:
    """The text of the problem, or nothing."""
    folder = home / "runs" / str(number)
    folder.mkdir(parents=True)
    attack = ATTACKS[example.rule]
    if example.language == "python":
        file, command = folder / "example.py", [str(python), "-I", "-B", "example.py"]
        code = [PY_START, attack.py_before, example.code, attack.py_after]
    else:
        file, command = folder / "example.ts", ["node", "--disable-warning=ExperimentalWarning", "example.ts"]
        body = example.code
        for i, (name, text) in enumerate(attack.modules):
            (folder / f"module{i}.js").write_text(text, encoding="utf-8")
            body = body.replace(f'"{name}"', f'"./module{i}.js"')
        code = [TS_START, attack.ts_before, body, attack.ts_after]
    file.write_text("\n".join(code), encoding="utf-8")
    environment = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR") if k in os.environ}
    try:
        r = subprocess.run(
            command, cwd=folder, env=environment, capture_output=True, text=True, timeout=TIME, check=False
        )
    except subprocess.TimeoutExpired:
        return f"FAIL  {example.rule} ({example.word}, {example.language}): no end after {TIME} seconds"
    wanted, result = "OPEN" if example.word == "Incorrect" else "CLOSED", r.stdout.strip()
    if r.returncode or result != wanted:
        reason = r.stderr.strip()[-600:] if r.returncode else f"{result or 'nothing'}, not {wanted}"
        return f"FAIL  {example.rule} ({example.word}, {example.language}): {reason}"
    return ""


def main() -> int:
    topics = sorted(p.stem for p in RULES.glob("*.md"))
    if unknown := [t for t in sys.argv[1:] if t not in topics]:
        print(f"no topic: {', '.join(unknown)}\n{__doc__}", file=sys.stderr)
        return 2
    todo = [e for t in sys.argv[1:] or topics for e in examples(t)]
    with tempfile.TemporaryDirectory(prefix="security-check-") as name:
        home = Path(name).resolve()
        try:
            python = install(home)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"ERROR {e}")
            return 1
        with ThreadPoolExecutor(min(6, os.cpu_count() or 2)) as pool:
            found = pool.map(lambda item: check(home, python, *item), enumerate(todo))
            problems = [p for p in found if p]
    print("\n".join([*problems, f"examples={len(todo)} problems={len(problems)}"]))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
