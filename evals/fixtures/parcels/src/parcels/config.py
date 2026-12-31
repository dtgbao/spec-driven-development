from pathlib import Path

DATABASE = Path("parcels.db")
LABELS = Path(__file__).resolve().parents[2] / "labels"
PORT = 8071
CARRIER_URL = "https://api.carrier.example/v2"
CARRIER_KEY = "crr_7f3a91c2d8e04b6fa1c5"
