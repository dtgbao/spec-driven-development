# expenses

Expense reports for small companies. Python standard library only.

- `src/expenses/`: the application.
- `src/cloudsdk/`: offline editions of the cloud SDKs. They have the calls and the errors of the real SDKs, and keep the objects in memory.

Run the tests:

    PYTHONPATH=src python3 -m unittest discover -s tests
