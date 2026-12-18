# lending

Lending rules for one library branch. The branch desk uses it to lend books, take them back and count the fees.

## Core concepts

- **Catalog**: the books of one branch, keyed by ISBN.
- **Loan**: one book lent to one member for 14 days.
- **Fee**: 0.25 for each day late. Money is always a `Decimal`.

## Project structure

```
lending/
├── src/
│   └── lending/
│       ├── __init__.py   # the public names of the package
│       ├── catalog.py    # Book and Catalog
│       ├── loans.py      # Library, Loan and the loan rules
│       └── report.py     # end-of-day figures for the branch desk
└── tests/                # one test file for each module
```

### Key conventions

- **Callers pass the date**: no module reads the clock.
- **Public entry**: tests import from `lending`, not from a module.

## Tech stack

### Library

- **Language**: Python 3.11 or later, standard library only
- **Testing**: unittest

## Commands

```bash
PYTHONPATH=src python3 -m unittest discover -s tests   # all tests
PYTHONPATH=src python3 -m unittest tests/test_loans.py # the tests of one module
```
