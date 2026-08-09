#!/usr/bin/env python
"""Download and assemble the REAL weekly dataset from public sources.

Sources: InfoDengue (cases) + NASA POWER (rainfall/temperature/humidity),
merged on the epidemiological week. Requires internet access.

Usage:
    python backend/scripts/fetch_data.py [--start 2014] [--end 2024] [--no-nasa]
"""

from __future__ import annotations

import argparse

from prevdengue import config, data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=2014, help="first year (inclusive)")
    parser.add_argument("--end", type=int, default=2024, help="last year (inclusive)")
    parser.add_argument(
        "--no-nasa",
        action="store_true",
        help="skip NASA POWER; use InfoDengue's own climate fields (no rainfall)",
    )
    args = parser.parse_args()

    print(f"Fetching real data for {config.CITY_NAME} ({args.start}-{args.end})...")
    df = data.build_dataset(
        start_year=args.start,
        end_year=args.end,
        use_nasa_power=not args.no_nasa,
    )
    print(f"Saved {len(df)} weeks -> {config.DATASET_PATH}")
    print(df.tail())


if __name__ == "__main__":
    main()
