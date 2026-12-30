# Browser output

Text from a person becomes HTML or a script on the page of another person. The script then acts as that person.

## Encode the text where the page shows it

A filter that removes `<script>` misses other tags, other cases and nested text. Encoding at the output also protects old rows of the database.

**Incorrect (a filter, then raw HTML):**

```python
def comment_html(text: str) -> str:
    clean = text.replace("<script>", "").replace("</script>", "")
    return f"<p>{clean}</p>"
```

**Correct (the template engine encodes each value):**

```python
from jinja2 import Environment

pages = Environment(autoescape=True)


def comment_html(text: str) -> str:
    return pages.from_string("<p>{{ text }}</p>").render(text=text)
```

```typescript
const CODES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

function commentHtml(text: string): string {
  return `<p>${text.replace(/[&<>"']/g, (char) => CODES[char])}</p>`;
}
```

React, Vue, Angular and most template engines encode by default. Then search for the call that turns it off: `| safe`, `Markup(`, `dangerouslySetInnerHTML`, `v-html`, `innerHTML`.

**Prove it:** save the comment `<img src=x onerror=alert(1)>` and `<scr<script>ipt>`. The page shows the text, and the HTML has `&lt;img`.

Reference: [OWASP: Cross Site Scripting Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)

## Permit only web addresses in a link

Encoding does not change `javascript:alert(1)`. A click on that link runs the script.

**Incorrect (any scheme):**

```python
def link_target(url: str) -> str:
    return url.replace("javascript:", "")
```

**Correct (two schemes, else no link):**

```python
from urllib.parse import urlsplit


def link_target(url: str) -> str | None:
    return url if urlsplit(url).scheme in ("http", "https") else None
```

```typescript
function linkTarget(url: string): string | null {
  const parsed = URL.parse(url);
  return parsed && ["http:", "https:"].includes(parsed.protocol) ? parsed.href : null;
}
```

**Prove it:** save the links `JavaScript:alert(1)`, `java\nscript:alert(1)` and `data:text/html,x`. The page has no link for them.

Reference: [OWASP: Output Encoding for URL Contexts](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html#output-encoding-for-url-contexts)

## Redirect only inside the app

A link to the login of the app has `?next=//evil.example`. After the login, the person is on a copy of the page that asks for the password again.

**Incorrect (`//evil.example` also starts with a slash):**

```python
def after_login(target: str) -> str:
    return target if target.startswith("/") else "/"
```

**Correct (the request selects a page of the app by its name):**

```python
PAGES = {"loans": "/loans", "profile": "/profile"}


def after_login(target: str) -> str:
    return PAGES.get(target, "/")
```

```typescript
const PAGES = new Map([["loans", "/loans"], ["profile", "/profile"]]);

function afterLogin(target: string): string {
  return PAGES.get(target) ?? "/";
}
```

If each path must be possible, build the full address with the origin of the app. Then compare the origin of the result with the origin of the app.

**Prove it:** log in with `next` as `//evil.example`, `/\evil.example` and `https://evil.example`. The app goes to its start page.

Reference: [OWASP: Unvalidated Redirects and Forwards](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)

## Also

- If users write rich text, use a sanitizer with a list of permitted tags, such as DOMPurify in the browser or nh3 in Python.
- For data in a `<script>` block, use the JSON filter of the template engine, not `JSON.stringify` alone.
- Add a Content Security Policy with a nonce as a second layer: `script-src 'nonce-<random>' 'strict-dynamic'; object-src 'none'; base-uri 'none'`.
- A page with private actions sends `frame-ancestors 'none'`, so no other site can put it into a frame.
- CORS names each permitted origin. Do not copy the origin of the request into the answer together with cookies.
