"""Plot speed, spacing, headway, and acceleration for one following event."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timesteps", required=True, help="following_observations.parquet")
    parser.add_argument("--events", required=True, help="following_events.csv")
    parser.add_argument("--event-index", type=int, default=0)
    parser.add_argument("--output", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    observations = pd.read_parquet(args.timesteps)
    events = pd.read_csv(args.events)
    if events.empty:
        raise SystemExit("No events available.")

    event = events.iloc[args.event_index]
    mask = (
        (observations["scenario_id"] == event["scenario_id"])
        & (observations["case_type"] == event["case_type"])
        & (observations["leader_id"] == event["leader_id"])
        & (observations["follower_id"] == event["follower_id"])
        & (observations["lane_id"] == event["lane_id"])
        & (observations["timestamp"] >= event["start_time"])
        & (observations["timestamp"] <= event["end_time"])
    )
    frame = observations.loc[mask].sort_values("timestamp").copy()
    if frame.empty:
        raise SystemExit("Selected event has no matching timestep observations.")

    frame["time_from_start"] = frame["timestamp"] - frame["timestamp"].iloc[0]

    fig, axes = plt.subplots(4, 1, figsize=(10, 9), sharex=True)
    axes[0].plot(frame["time_from_start"], frame["speed_f"], label="Follower")
    axes[0].plot(frame["time_from_start"], frame["speed_l"], label="Leader")
    axes[0].set_ylabel("Speed (m/s)")
    axes[0].legend()

    axes[1].plot(frame["time_from_start"], frame["spacing"], color="tab:green")
    axes[1].set_ylabel("Spacing (m)")

    axes[2].plot(frame["time_from_start"], frame["time_headway"], color="tab:orange")
    axes[2].set_ylabel("Headway (s)")

    axes[3].plot(frame["time_from_start"], frame["acceleration_f"], color="tab:red")
    axes[3].axhline(0, color="black", linewidth=0.8)
    axes[3].set_ylabel("Accel. (m/s2)")
    axes[3].set_xlabel("Time from event start (s)")

    title = (
        f"Event {args.event_index}: {event['case_type']} | "
        f"scenario={event['scenario_id']} | "
        f"leader={int(event['leader_id'])}, follower={int(event['follower_id'])}"
    )
    fig.suptitle(title, fontsize=11)
    fig.tight_layout()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160)
    print(f"Saved figure: {output}")


if __name__ == "__main__":
    main()
