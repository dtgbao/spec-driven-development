import csv
from pathlib import Path

DATA = Path(__file__).with_name("prices.csv")


def load_prices() -> dict[str, int]:
    """Code -> price in cents. The file has cents, never a decimal point."""
    with DATA.open() as f:
        return {row["code"]: int(row["cents"]) for row in csv.DictReader(f)}
