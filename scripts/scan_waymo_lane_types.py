"""Scan Waymo scenario TFRecords for lane type composition."""

from __future__ import annotations

import argparse
import glob
import struct
import sys
from pathlib import Path

import pandas as pd


def load_scenario_pb2():
    generated_dir = Path(__file__).resolve().parents[1] / "generated"
    if str(generated_dir) not in sys.path:
        sys.path.insert(0, str(generated_dir))
    from waymo_open_dataset.protos import scenario_pb2

    return scenario_pb2


def iter_tfrecord_records(path: str):
    with open(path, "rb") as f:
        while True:
            header = f.read(8)
            if not header:
                return
            (length,) = struct.unpack("<Q", header)
            f.read(4)
            payload = f.read(length)
            f.read(4)
            yield payload


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-scenarios", type=int, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    scenario_pb2 = load_scenario_pb2()
    rows = []
    seen = 0
    for path in sorted(glob.glob(args.input)):
        for payload in iter_tfrecord_records(path):
            scenario = scenario_pb2.Scenario()
            scenario.ParseFromString(payload)
            lane_type_counts = {0: 0, 1: 0, 2: 0, 3: 0}
            speed_limits = []
            for feature in scenario.map_features:
                if not feature.HasField("lane"):
                    continue
                lane_type_counts[int(feature.lane.type)] = lane_type_counts.get(int(feature.lane.type), 0) + 1
                if feature.lane.HasField("speed_limit_mph"):
                    speed_limits.append(float(feature.lane.speed_limit_mph))
            rows.append(
                {
                    "source_file": Path(path).name,
                    "scenario_id": scenario.scenario_id,
                    "n_tracks": len(scenario.tracks),
                    "n_lanes": sum(lane_type_counts.values()),
                    "n_freeway_lanes": lane_type_counts.get(1, 0),
                    "n_surface_lanes": lane_type_counts.get(2, 0),
                    "n_bike_lanes": lane_type_counts.get(3, 0),
                    "max_speed_limit_mph": max(speed_limits) if speed_limits else None,
                    "mean_speed_limit_mph": sum(speed_limits) / len(speed_limits) if speed_limits else None,
                }
            )
            seen += 1
            if args.max_scenarios is not None and seen >= args.max_scenarios:
                break
        if args.max_scenarios is not None and seen >= args.max_scenarios:
            break

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output, index=False, encoding="utf-8-sig")
    print(f"Saved {len(rows)} rows to {output}")


if __name__ == "__main__":
    main()
