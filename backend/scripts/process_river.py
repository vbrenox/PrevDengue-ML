#!/usr/bin/env python
"""Parse an ANA/HidroWeb 'Cotas' export into weekly Rio Negro river level.

Optional extra signal (flood-pulse proxy). Point it at a raw HidroWeb CSV placed
under backend/data/raw/.

Usage:
    python backend/scripts/process_river.py backend/data/raw/14990000_Cotas.csv
"""

from __future__ import annotations

import argparse

from prevdengue import config, data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", help="path to a raw HidroWeb 'Cotas' CSV export")
    args = parser.parse_args()

    out_path = config.PROCESSED_DIR / "rio_manaus_weekly.csv"
    weekly = data.prepare_river_levels(args.csv_path, save_to=out_path)
    print(f"Saved {len(weekly)} weeks of river level -> {out_path}")
    print(weekly.head())


if __name__ == "__main__":
    main()
