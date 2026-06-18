"""Apply audit-informed quality flags to following events."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


KEY_COLUMNS = ["scenario_id", "case_type", "leader_id", "follower_id", "lane_id"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    parser.add_argument("--observations", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--case-type", default="HV-following-AV-proxy")
    return parser.parse_args()


def safe_corr(a: pd.Series, b: pd.Series) -> float:
    x = a.to_numpy(float)
    y = b.to_numpy(float)
    mask = np.isfinite(x) & np.isfinite(y)
    if mask.sum() < 5 or np.nanstd(x[mask]) == 0 or np.nanstd(y[mask]) == 0:
        return np.nan
    return float(np.corrcoef(x[mask], y[mask])[0, 1])


def event_frame(grouped: dict[tuple, pd.DataFrame], event: pd.Series) -> pd.DataFrame:
    key = tuple(event[col] for col in KEY_COLUMNS)
    frame = grouped.get(key)
    if frame is None:
        return pd.DataFrame()
    mask = (frame["timestamp"] >= event["start_time"]) & (frame["timestamp"] <= event["end_time"])
    return frame.loc[mask].sort_values("timestamp").copy()


def quality_features(frame: pd.DataFrame) -> dict[str, float]:
    if frame.empty:
        return {
            "speed_corr": np.nan,
            "mean_abs_speed_diff": np.nan,
            "first_accel_abs_p95": np.nan,
            "mean_speed_f_obs": np.nan,
            "mean_spacing_obs": np.nan,
            "mean_headway_obs": np.nan,
            "duration_obs_s": np.nan,
        }

    first_n = max(min(5, len(frame) // 3), 1)
    return {
        "speed_corr": safe_corr(frame["speed_f_smooth"], frame["speed_l_smooth"]),
        "mean_abs_speed_diff": float(np.nanmean(np.abs(frame["speed_f_smooth"] - frame["speed_l_smooth"]))),
        "first_accel_abs_p95": float(np.nanpercentile(np.abs(frame["acceleration_f_smooth"].iloc[:first_n]), 95)),
        "mean_speed_f_obs": float(np.nanmean(frame["speed_f_smooth"])),
        "mean_spacing_obs": float(np.nanmean(frame["spacing"])),
        "mean_headway_obs": float(np.nanmean(frame["time_headway"])),
        "duration_obs_s": float(frame["timestamp"].iloc[-1] - frame["timestamp"].iloc[0]) if len(frame) > 1 else 0.0,
    }


def quality_flags(features: dict[str, float]) -> dict[str, bool]:
    speed_corr = features["speed_corr"]
    weak_or_missing_corr = np.isnan(speed_corr)
    mean_speed = features["mean_speed_f_obs"]
    mean_spacing = features["mean_spacing_obs"]
    mean_headway = features["mean_headway_obs"]
    mean_abs_speed_diff = features["mean_abs_speed_diff"]
    first_accel_abs_p95 = features["first_accel_abs_p95"]
    duration = features["duration_obs_s"]

    return {
        "flag_low_speed_long_headway": bool(mean_speed < 5.0 and mean_headway > 2.0),
        "flag_large_gap_weak_coupling": bool(
            (mean_spacing > 20.0 and (weak_or_missing_corr or speed_corr < 0.65))
            or (mean_spacing > 30.0 and (weak_or_missing_corr or speed_corr < 0.90))
        ),
        "flag_weak_coupling_long_headway": bool((weak_or_missing_corr or speed_corr < 0.30) and mean_headway > 2.0),
        "flag_boundary_spike": bool(first_accel_abs_p95 > 4.0 and duration < 12.0),
        "flag_large_speed_mismatch": bool(mean_abs_speed_diff > 2.5 and (weak_or_missing_corr or speed_corr < 0.70)),
    }


def write_summary(output_dir: Path, flagged: pd.DataFrame, case_type: str) -> None:
    av = flagged[flagged["case_type"] == case_type]
    counts = av["audit_quality_label"].value_counts().to_dict()
    flag_cols = [col for col in flagged.columns if col.startswith("flag_")]
    flag_counts = av[flag_cols].sum().sort_values(ascending=False)

    flag_table = pd.DataFrame(
        {
            "flag": flag_counts.index,
            "count": flag_counts.values.astype(int),
            "share_of_av_proxy": [value / len(av) if len(av) else np.nan for value in flag_counts.values],
        }
    ).to_markdown(index=False)

    summary = f"""# Audit-informed automated quality flags

These flags convert recurring ambiguous patterns from the 50-event manual audit into conservative event-level indicators. They are not hard false-positive labels; they identify events that should be excluded in a conservative sensitivity analysis.

## AV-proxy quality labels

| Label | Count |
| --- | ---: |
| clean_for_conservative_analysis | {counts.get('clean_for_conservative_analysis', 0)} |
| conservative_exclude | {counts.get('conservative_exclude', 0)} |

Total AV-proxy events: {len(av)}

## Flag counts

{flag_table}

## Rule definitions

| Flag | Definition |
| --- | --- |
| low_speed_long_headway | mean follower speed < 5 m/s and mean headway > 2 s |
| large_gap_weak_coupling | mean spacing > 20 m with speed correlation < 0.65, or mean spacing > 30 m with speed correlation < 0.90 |
| weak_coupling_long_headway | speed correlation < 0.30 and mean headway > 2 s |
| boundary_spike | first-window smoothed acceleration p95 > 4 m/s2 and duration < 12 s |
| large_speed_mismatch | mean absolute leader-follower speed difference > 2.5 m/s with speed correlation < 0.70 |

## Research-use decision

Use the unfiltered freeway-only sample as the primary analysis. Use the `clean_for_conservative_analysis` AV-proxy subset as an audit-informed conservative sensitivity check.
"""
    (output_dir / "audit_quality_filter_summary.md").write_text(summary, encoding="utf-8")


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    events = pd.read_csv(args.events)
    observations = pd.read_parquet(args.observations)
    grouped = {key: frame for key, frame in observations.groupby(KEY_COLUMNS, sort=False)}

    rows = []
    for _, event in events.iterrows():
        features = quality_features(event_frame(grouped, event))
        flags = quality_flags(features)
        row = {**features, **flags}
        row["quality_flag_count"] = int(sum(flags.values()))
        row["audit_quality_label"] = (
            "conservative_exclude"
            if event["case_type"] == args.case_type and row["quality_flag_count"] > 0
            else "clean_for_conservative_analysis"
        )
        rows.append(row)

    quality = pd.concat([events.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    filtered = quality[
        (quality["case_type"] != args.case_type)
        | (quality["audit_quality_label"] == "clean_for_conservative_analysis")
    ].copy()

    quality.to_csv(output_dir / "following_events_with_audit_quality_flags.csv", index=False, encoding="utf-8-sig")
    quality[quality["case_type"] == args.case_type].to_csv(
        output_dir / "av_proxy_audit_quality_flags.csv",
        index=False,
        encoding="utf-8-sig",
    )
    filtered.to_csv(output_dir / "following_events_audit_quality_filtered.csv", index=False, encoding="utf-8-sig")
    write_summary(output_dir, quality, args.case_type)

    av_total = int((quality["case_type"] == args.case_type).sum())
    av_clean = int(((quality["case_type"] == args.case_type) & (quality["audit_quality_label"] == "clean_for_conservative_analysis")).sum())
    print(f"Saved quality flags: {output_dir / 'following_events_with_audit_quality_flags.csv'}")
    print(f"Saved filtered events: {output_dir / 'following_events_audit_quality_filtered.csv'}")
    print(f"AV-proxy clean/conservative total: {av_clean}/{av_total}")


if __name__ == "__main__":
    main()
