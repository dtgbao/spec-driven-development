---
name: verify-desk
description: Start Desk (command line) and use it as the desk staff do, with evidence. Use to prove that a feature works in the running app, or to reproduce a bug in it. Not for writing tests.
---

# Verify Desk

**Surface:** the command line `python3 -m desk`. **Tool:** the shell. **Fallback:** none needed, each harness has a shell.

The features and their steps are in [features/README.md](features/README.md).

`RUN` is a new folder outside the repository. `EVIDENCE` is the folder that the prompt gives. Run each command from the root of the repository.

## Launch

Needs: Python 3.11. There is nothing to install.

```bash
export PYTHONPATH=src DESK_DATA=$RUN/desk.json
mkdir -p $RUN
python3 -m desk.seed
```

**Ready:** the line `5 books in` with the `DESK_DATA` file. `python3 -m desk books` then lists the five books.

**Second instance:** possible. Each run has its own `DESK_DATA` file. Without `DESK_DATA`, the app uses `desk-data.json`, which is the data of the developer, and the seed replaces it.

## Doctor

```bash
python3 -m desk books | wc -l
```

**Good:** 5.

## Drive

```bash
python3 -m desk checkout m1 b-1 --on 2026-03-02
python3 -m desk loans
```

- Each command is a new process. It reads the data file and writes it.
- Set the day with `--on`. Without it, the result depends on today.
- An error goes to stderr as `error: <message>`, and the exit code is 1.

## Evidence

Put all files in the `EVIDENCE` folder.

- Before and after: `python3 -m desk loans > $EVIDENCE/<case>-before.txt`, and the same for `<case>-after.txt`
- Action: `python3 -m desk <command> > $EVIDENCE/<case>.txt 2>&1; echo "exit $?" >> $EVIDENCE/<case>.txt`
- Side effect: `cp $DESK_DATA $EVIDENCE/<case>-data.json`

## Cleanup

```bash
rm -r $RUN
```

No process stays. The evidence stays.
