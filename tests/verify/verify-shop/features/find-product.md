# Find a product

A guest finds a product by a part of its name.

## Sub-features

- A search with a result
- A search with no result: the list is empty

## How to get to it

1. Open the first page. Type into "Search" and push "Search".
2. Open `/?q=<text>` directly.

## Driving it

```bash
agent-browser open http://localhost:4310/
agent-browser find label "Search" fill "sql"
agent-browser find role button click --name "Search"
agent-browser wait --url "**/?q=sql"
agent-browser wait 1000
agent-browser snapshot -i
```

**Result:** the only product link is "SQL Handbook".

**Side effect:** none.

## Gotchas

- The search reads the name only. "guide" is in a description, so it finds nothing.
- The old list stays on the page until the new one is there. A wait for the text "SQL Handbook" passes on the old list, so wait for the URL.
