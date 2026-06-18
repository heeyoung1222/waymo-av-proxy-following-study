"""Create audit plots for sampled following events."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    parser.add_argument("--observations", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--case-type", default="HV-following-AV-proxy")
    parser.add_argument("--lane-type", type=float, default=1)
    parser.add_argument("--n", type=int, default=12)
    return parser.parse_args()


def event_observations(observations: pd.DataFrame, event: pd.Series) -> pd.DataFrame:
    mask = (
        (observations["scenario_id"] == event["scenario_id"])
        & (observations["case_type"] == event["case_type"])
        & (observations["leader_id"] == event["leader_id"])
        & (observations["follower_id"] == event["follower_id"])
        & (observations["lane_id"] == event["lane_id"])
        & (observations["timestamp"] >= event["start_time"])
        & (observations["timestamp"] <= event["end_time"])
    )
    return observations.loc[mask].sort_values("timestamp").copy()


def plot_event(frame: pd.DataFrame, event: pd.Series, output: Path) -> None:
    frame["time_from_start"] = frame["timestamp"] - frame["timestamp"].iloc[0]
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))

    axes[0, 0].plot(frame["time_from_start"], frame["speed_f"], label="Follower")
    axes[0, 0].plot(frame["time_from_start"], frame["speed_l"], label="Leader")
    axes[0, 0].set_title("Speed")
    axes[0, 0].set_xlabel("Time (s)")
    axes[0, 0].set_ylabel("m/s")
    axes[0, 0].legend()

    axes[0, 1].plot(frame["time_from_start"], frame["spacing"], label="Spacing")
    axes[0, 1].plot(frame["time_from_start"], frame["time_headway"], label="Headway")
    axes[0, 1].set_title("Spacing / Headway")
    axes[0, 1].set_xlabel("Time (s)")
    axes[0, 1].legend()

    axes[1, 0].plot(frame["time_from_start"], frame["acceleration_f_smooth"], color="tab:red")
    axes[1, 0].axhline(0, color="black", linewidth=0.8)
    axes[1, 0].set_title("Smoothed Follower Acceleration")
    axes[1, 0].set_xlabel("Time (s)")
    axes[1, 0].set_ylabel("m/s2")

    axes[1, 1].plot(frame["x_l"], frame["y_l"], label="Leader")
    axes[1, 1].plot(frame["x_f"], frame["y_f"], label="Follower")
    axes[1, 1].scatter(frame["x_l"].iloc[0], frame["y_l"].iloc[0], marker="o", s=24)
    axes[1, 1].scatter(frame["x_f"].iloc[0], frame["y_f"].iloc[0], marker="o", s=24)
    axes[1, 1].set_title("XY Trajectory")
    axes[1, 1].set_aspect("equal", adjustable="box")
    axes[1, 1].legend()

    fig.suptitle(
        f"event={int(event['event_id'])} | scenario={event['scenario_id']} | "
        f"leader={int(event['leader_id'])}, follower={int(event['follower_id'])}",
        fontsize=11,
    )
    fig.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160)
    plt.close(fig)


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    events = pd.read_csv(args.events)
    observations = pd.read_parquet(args.observations)

    candidates = events[events["case_type"] == args.case_type].copy()
    if "lane_type" in candidates.columns and args.lane_type is not None:
        candidates = candidates[candidates["lane_type"] == args.lane_type]
    candidates = candidates.sort_values(["duration_s", "mean_time_headway"], ascending=[False, False])
    if len(candidates) > args.n:
        step = max(len(candidates) // args.n, 1)
        sample = candidates.iloc[::step].head(args.n).copy()
    else:
        sample = candidates.copy()

    rows = []
    for _, event in sample.iterrows():
        frame = event_observations(observations, event)
        if frame.empty:
            continue
        output = output_dir / f"event_{int(event['event_id']):04d}.png"
        plot_event(frame, event, output)
        row = event.to_dict()
        row["audit_plot"] = str(output)
        rows.append(row)

    pd.DataFrame(rows).to_csv(output_dir / "audit_sample_events.csv", index=False, encoding="utf-8-sig")
    print(f"Saved {len(rows)} audit plots to {output_dir}")


if __name__ == "__main__":
    main()
