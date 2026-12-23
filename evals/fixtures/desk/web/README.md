# desk

The loan desk of a library branch. The staff use it in a browser. Python 3.11, standard library only.

    PYTHONPATH=src python3 -m desk.seed    # a new data file with sample books. It replaces the present one
    PYTHONPATH=src python3 -m desk         # http://localhost:8765. PORT selects another port

The data is in `desk-data.json` of the current folder. `DESK_DATA` names another file.

Run the tests:

    PYTHONPATH=src python3 -m unittest discover -s tests
