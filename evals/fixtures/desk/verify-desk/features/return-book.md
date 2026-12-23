# Take a book back

The staff take a book back and see the late fee.

## Sub-features

- A return on time, with no fee
- A late return, with 0.25 for each day

## How to get to it

1. `desk return LOAN`, with the number that `desk loans` shows

## Driving it

```bash
python3 -m desk checkout m2 b-2 --on 2026-03-02
python3 -m desk loans | grep Emma
python3 -m desk return "$(python3 -m desk loans | sed -n 's/^loan \([0-9]*\): Emma.*/\1/p')" --on 2026-03-19
python3 -m desk report --on 2026-03-19
```

**Result:** the desk shows "returned, fee 0.75", and the report shows "1 returned, fees 0.75".

**Side effect:** the loan is not in `desk loans` any more.

## Gotchas

- none.
