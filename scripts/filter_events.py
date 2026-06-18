"""Filter event CSVs by simple research subsets."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--lane-type", type=float, default=None)
    parser.add_argument("--min-speed-limit-mph", type=float, default=None)
    parser.add_argument("--max-speed-limit-mph", type=float, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    events = pd.read_csv(args.events)
    filtered = events.copy()
    if args.lane_type is not None:
        filtered = filtered[filtered["lane_type"] == args.lane_type]
    if args.min_speed_limit_mph is not None:
        filtered = filtered[filtered["speed_limit_mph"] >= args.min_speed_limit_mph]
    if args.max_speed_limit_mph is not None:
        filtered = filtered[filtered["speed_limit_mph"] <= args.max_speed_limit_mph]

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    filtered.to_csv(output, index=False, encoding="utf-8-sig")
    print(f"Saved {len(filtered)} events to {output}")
    if not filtered.empty:
        print(filtered["case_type"].value_counts().to_string())


if __name__ == "__main__":
    main()
