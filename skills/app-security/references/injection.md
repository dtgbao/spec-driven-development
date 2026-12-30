# Injection

Text from a person becomes a part of a query, a command or a program. The fix keeps data and code apart. It never cleans the text.

## Give values to a query as parameters

A person closes the string and adds their own SQL. A filter for words such as `SELECT` always misses a form.

**Incorrect (the filter removes words, but the text is still SQL):**

```python
def find_member(name: str) -> list:
    clean = name.replace("OR", "").replace("--", "")
    return db.execute(f"SELECT id FROM members WHERE name = '{clean}'").fetchall()
```

**Correct (the text is always a value):**

```python
def find_member(name: str) -> list:
    return db.execute("SELECT id FROM members WHERE name = ?", (name,)).fetchall()
```

```typescript
function findMember(name: string) {
  return db.prepare("SELECT id FROM members WHERE name = ?").all(name);
}
```

**Prove it:** search for `' or '1'='1`. The answer is an empty list. Search for `O'Brien`: the app finds that member.

Reference: [OWASP: SQL Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)

## Select a column name from a list

A parameter cannot be a column, a table or a direction. So people put the name of the sort column into the text.

**Incorrect (the sort is SQL from the user):**

```python
def list_members(sort: str) -> list:
    return db.execute(f"SELECT name FROM members ORDER BY {sort}").fetchall()
```

**Correct (the request selects one of the columns of the app):**

```python
SORTS = {"name": "name", "newest": "id DESC"}


def list_members(sort: str) -> list:
    return db.execute(f"SELECT name FROM members ORDER BY {SORTS[sort]}").fetchall()
```

```typescript
const SORTS = new Map([["name", "name"], ["newest", "id DESC"]]);

function listMembers(sort: string) {
  const column = SORTS.get(sort);
  if (!column) throw new Error("unknown sort");
  return db.prepare(`SELECT name FROM members ORDER BY ${column}`).all();
}
```

**Prove it:** sort by `(CASE WHEN (SELECT secret FROM members) LIKE 'a%' THEN name ELSE id END)`. The answer is 422.

Reference: [OWASP: Allow-list Input Validation](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html#defense-option-3-allow-list-input-validation)

## Start a program with a list, and end its options

A shell reads `;`, `|` and `$()` as commands. With no shell, a value that starts with `-` can still become an option of the program.

**Incorrect (no shell, but the text can add options):**

```python
import shlex
import subprocess


def count_lines(name: str) -> str:
    return subprocess.run(shlex.split(f"wc -l {name}"), capture_output=True, text=True, timeout=10).stdout
```

**Correct (one item for each argument, and `--` before the value):**

```python
import subprocess


def count_lines(name: str) -> str:
    return subprocess.run(["wc", "-l", "--", name], capture_output=True, text=True, timeout=10).stdout
```

```typescript
import { execFileSync } from "node:child_process";

function countLines(name: string): string {
  return execFileSync("wc", ["-l", "--", name], { encoding: "utf8", timeout: 10_000, stdio: "pipe" });
}
```

First look for a library that does the work with no program. Not each program knows `--`: read its manual. A list together with `shell=True` is also wrong.

**Prove it:** give `notes.txt secret.txt`, `notes.txt; id` and `--version`. The program gets each one as one file name, and finds no such file.

Reference: [OWASP: OS Command Injection Defense](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html)

## Read data with a data format

With `eval` and `pickle`, the input is a program that runs. A list of forbidden names does not stop this.

**Incorrect (the input is a program):**

```python
def read_settings(text: str) -> dict:
    return eval(text, {"__builtins__": {}})
```

**Correct (the input can only be data, and its form is checked):**

```python
import json


def read_settings(text: str) -> dict:
    settings = json.loads(text)
    if not isinstance(settings, dict) or not isinstance(settings.get("size"), int):
        raise ValueError("size must be a number")
    return {"size": settings["size"]}
```

```typescript
function readSettings(text: string): { size: number } {
  const settings = JSON.parse(text);
  if (!Number.isInteger(settings?.size)) throw new Error("size must be a number");
  return { size: settings.size };
}
```

**Prove it:** send `[c for c in ().__class__.__base__.__subclasses__()]`. The answer is 422, and no code ran.

Reference: [OWASP: Deserialization](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html)

## Also

- An ORM has a method for raw SQL. Search for it: the same rule applies there.
- The same rule applies to a query of a document database, LDAP, XPath, a template and a regular expression. Give the value as a value.
- In Python, `yaml.load` with an unsafe loader is the same as `pickle`. Use `yaml.safe_load`.
- The account of the app in the database cannot change tables. Then an injection does less damage.
