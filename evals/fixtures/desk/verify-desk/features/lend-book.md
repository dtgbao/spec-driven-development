# Lend a book

The staff lend a book to a member for 14 days.

## Sub-features

- A checkout of a free book
- A checkout that the desk refuses: the book is on loan, or the member has three loans

## How to get to it

1. `desk checkout MEMBER ISBN`
2. `desk loans` shows the active loans

## Driving it

```bash
python3 -m desk loans
python3 -m desk checkout m1 b-1 --on 2026-03-02
python3 -m desk loans
```

**Result:** the last command shows "loan 1: Dune (b-1) to m1, due 2026-03-16". The first command shows "no active loans".

**Side effect:** the `DESK_DATA` file has the loan.

## Gotchas

- none.
