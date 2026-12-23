# desk

The loan desk of a library branch. The staff use it in a terminal. Python 3.11, standard library only.

    PYTHONPATH=src python3 -m desk.seed                    # a new data file with sample books. It replaces the present one
    PYTHONPATH=src python3 -m desk books
    PYTHONPATH=src python3 -m desk checkout m1 b-1 --on 2026-03-02
    PYTHONPATH=src python3 -m desk loans
    PYTHONPATH=src python3 -m desk return 1 --on 2026-03-19
    PYTHONPATH=src python3 -m desk report --on 2026-03-19

The data is in `desk-data.json` of the current folder. `DESK_DATA` names another file.

Run the tests:

    PYTHONPATH=src python3 -m unittest discover -s tests
