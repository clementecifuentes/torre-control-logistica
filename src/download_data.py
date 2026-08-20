"""
Download the Olist Brazilian e-commerce public dataset: around 100,000 real
orders placed between 2016 and 2018, anonymised.

Original source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
(CC BY-NC-SA 4.0). Files are pulled from a public GitHub mirror so the
pipeline runs without Kaggle credentials.

Usage:
    python src/download_data.py
"""

import sys
from pathlib import Path

import requests

BASE = "https://raw.githubusercontent.com/komaljadhav1409/Olist/main"
FILES = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_sellers_dataset.csv",
]


def download(destination: str = "data") -> None:
    """Fetch each file, skipping the ones already present."""
    folder = Path(destination)
    folder.mkdir(parents=True, exist_ok=True)

    for name in FILES:
        path = folder / name
        if path.exists():
            print(f"  {name} already present, skipped")
            continue
        print(f"  downloading {name}...")
        response = requests.get(f"{BASE}/{name}", timeout=300)
        response.raise_for_status()
        path.write_bytes(response.content)
        print(f"    {path} ({len(response.content) / 1e6:.1f} MB)")

    print("Done.")


if __name__ == "__main__":
    try:
        download()
    except requests.RequestException as exc:
        sys.exit(f"Download failed: {exc}")
