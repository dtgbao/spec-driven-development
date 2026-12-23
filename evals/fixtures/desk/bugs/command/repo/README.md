# desk

The loan desk of a library branch. The staff use it in a terminal. Python 3.11, standard library only.

    PYTHONPATH=src python3 -m desk.seed     # a new data file with sample books. It replaces the present one
    ./desk.sh books
    ./desk.sh checkout m1 b-1 --on 2026-03-02
    ./desk.sh loans
    ./desk.sh return 1 --on 2026-03-19
    ./desk.sh report --on 2026-03-19

The data is in `desk-data.json` of the current folder. `DESK_DATA` names another file.

There are no tests yet. The staff check each version by hand.
