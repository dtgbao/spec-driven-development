# Files

A file name is user input, and so is each byte of an upload.

## Keep a path inside its folder

The name `../../etc/passwd` leaves the folder. An absolute name replaces it.

**Incorrect (removes one form of the text):**

```python
from pathlib import Path


def read_report(name: str) -> str:
    return (Path(ROOT) / name.replace("../", "")).read_text()
```

**Correct (looks at the result, also after links):**

```python
from pathlib import Path


def read_report(name: str) -> str:
    root = Path(ROOT).resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError("outside the folder")
    return path.read_text()
```

```typescript
import { readFileSync, realpathSync } from "node:fs";
import { join, sep } from "node:path";

function readReport(name: string): string {
  const root = realpathSync(ROOT);
  const path = realpathSync(join(root, name));
  if (!path.startsWith(root + sep)) throw new Error("outside the folder");
  return readFileSync(path, "utf8");
}
```

It is safer to use no name from the user: the request has an ID, and the table has the path.

**Prove it:** ask for `../secret.txt`, `....//secret.txt`, `/etc/passwd` and a link that points outside. Each one gives 404.

Reference: [OWASP: Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)

## Give an upload your own name and type

A person uploads `page.html` as a picture. The browser of another person opens it as a page of the app.

**Incorrect (trusts the name and the type of the request):**

```python
from pathlib import Path


def save_picture(name: str, content_type: str, data: bytes) -> str:
    if not content_type.startswith("image/"):
        raise ValueError("not a picture")
    (Path(ROOT) / name).write_bytes(data)
    return name
```

**Correct (reads the first bytes, sets a limit, and makes the name):**

```python
import uuid
from pathlib import Path

LIMIT = 5 * 1024 * 1024
KINDS = {b"\x89PNG\r\n\x1a\n": ".png", b"\xff\xd8\xff": ".jpg"}


def save_picture(name: str, content_type: str, data: bytes) -> str:
    kind = next((end for start, end in KINDS.items() if data.startswith(start)), None)
    if kind is None or len(data) > LIMIT:
        raise ValueError("not a picture of 5 MB or less")
    own = f"{uuid.uuid4()}{kind}"
    (Path(ROOT) / own).write_bytes(data)
    return own
```

```typescript
import { randomUUID } from "node:crypto";
import { writeFileSync } from "node:fs";
import { join } from "node:path";

const LIMIT = 5 * 1024 * 1024;
const KINDS: [string, string][] = [["89504e470d0a1a0a", ".png"], ["ffd8ff", ".jpg"]];

function savePicture(name: string, contentType: string, data: Buffer): string {
  const kind = KINDS.find(([start]) => data.toString("hex", 0, 8).startsWith(start))?.[1];
  if (!kind || data.length > LIMIT) throw new Error("not a picture of 5 MB or less");
  const own = `${randomUUID()}${kind}`;
  writeFileSync(join(ROOT, own), data);
  return own;
}
```

The first bytes prove little. Make a new picture from the upload with an image library if other people see it. Stop the request at the limit, before all bytes are in memory. Send the file with `X-Content-Type-Options: nosniff`, and from another domain if possible.

**Prove it:** upload HTML with the type `image/png`, a file with the name `../../app.py`, and a file above the limit. Each one gives 422, and no new file exists outside the folder.

Reference: [OWASP: File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)

## Let the system make a temporary file

Another program of the computer knows the name `/tmp/report.csv`. It reads the file, or puts a link there before the app writes.

**Incorrect (a known name that all can read):**

```python
def write_export(text: str) -> str:
    path = f"{TMP}/report.csv"
    with open(path, "w") as file:
        file.write(text)
    return path
```

**Correct (a random name that only this user can read):**

```python
import tempfile


def write_export(text: str) -> str:
    with tempfile.NamedTemporaryFile("w", dir=TMP, suffix=".csv", delete=False) as file:
        file.write(text)
    return file.name
```

```typescript
import { mkdtempSync, writeFileSync } from "node:fs";
import { join } from "node:path";

function writeExport(text: string): string {
  const path = join(mkdtempSync(join(TMP, "export-")), "report.csv");
  writeFileSync(path, text, { mode: 0o600, flag: "wx" });
  return path;
}
```

The code that uses the file also deletes it, in a `finally` block.

**Prove it:** put a link with the old name to another file. The export does not change that file. The rights of the new file are `600`.

Reference: [Python: tempfile](https://docs.python.org/3/library/tempfile.html)

## Also

- An archive has names too. Unpack it with the safe option of the library, such as `filter="data"` of `tarfile`, and count the unpacked bytes.
- A download checks the owner, as each other item does. A long random name is not sufficient for private data.
- For a file in a cloud bucket, give a signed link that ends after minutes.
- Send a file that users only download with `Content-Disposition: attachment`.
