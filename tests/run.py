#!/usr/bin/env python3
"""Run the unit tests in parallel. Each test makes its own temporary folder, so the order does not matter.

python3 -B tests/run.py                              all tests
python3 -B tests/run.py tests.test_spec -k extract   the selected tests, as with unittest
"""

import argparse
import multiprocessing
import os
import sys
import time
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def flat(suite) -> list[str]:
    if isinstance(suite, unittest.TestSuite):
        return [i for t in suite for i in flat(t)]
    return [suite.id()]


def run_one(name: str) -> tuple[str, float, list[str], int]:
    """The name, the seconds, the text of each failure, and the number of skips."""
    result, start = unittest.TestResult(), time.perf_counter()
    unittest.defaultTestLoader.loadTestsFromName(name).run(result)
    failed = [f"{test}\n{text}" for test, text in result.failures + result.errors]
    failed += [f"{test}\nunexpected success" for test in result.unexpectedSuccesses]
    if not result.testsRun and not result.skipped and not failed:
        failed = [f"{name}\nthe test did not run"]
    return name, time.perf_counter() - start, failed, len(result.skipped)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run the unit tests in parallel.")
    ap.add_argument("tests", nargs="*", help="modules, classes or tests. Default: each tests/test_*.py")
    ap.add_argument("-k", action="append", metavar="WORD", help="only the tests whose name has the word")
    # Two processors stay free, because a test starts processes of its own
    ap.add_argument("-j", type=int, default=max(1, (os.cpu_count() or 1) - 2), help="tests at the same time")
    args = ap.parse_args()

    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    names = args.tests or [f"tests.{p.stem}" for p in sorted((ROOT / "tests").glob("test_*.py"))]
    loader = unittest.TestLoader()
    if args.k:
        loader.testNamePatterns = [k if "*" in k else f"*{k}*" for k in args.k]
    ids = list(dict.fromkeys(flat(loader.loadTestsFromNames(names))))
    if loader.errors or not ids:
        print("\n".join(map(str, loader.errors)) or "no test has this name")
        return 1

    start, failed, skipped, times = time.perf_counter(), [], 0, []
    with ProcessPoolExecutor(args.j, multiprocessing.get_context("spawn")) as pool:
        for name, seconds, texts, skips in pool.map(run_one, ids):
            times.append((seconds, name))
            skipped += skips
            for text in texts:
                failed.append(name)
                print(f"FAIL {text}\n", flush=True)
    print("slowest: " + ", ".join(f"{n.rsplit('.', 1)[1]} {s:.1f}s" for s, n in sorted(times, reverse=True)[:3]))
    print(f"{len(ids)} tests in {time.perf_counter() - start:.1f}s, {skipped} skipped")
    print(f"FAILED: {len(set(failed))}" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
