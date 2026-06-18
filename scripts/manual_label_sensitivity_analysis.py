"""Run sensitivity checks using manual false-positive audit labels."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from analyze_following_events import DEFAULT_METRICS, descriptive_stats, run_tests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True, help="Event-level CSV from the freeway-only extraction.")
    parser.add_argument("--manual-labels", required=True, help="Manual audit labels CSV.")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--n-bootstrap", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--metrics", nargs="*", default=DEFAULT_METRICS)
    return parser.parse_args()


def make_scenarios(events: pd.DataFrame, labels: pd.DataFrame) -> dict[str, pd.DataFrame]:
    labels = labels[["event_id", "manual_label", "manual_decision", "false_positive_flag"]].copy()
    labels["event_id"] = labels["event_id"].astype(int)
    labels["false_positive_flag"] = labels["false_positive_flag"].astype(str).str.lower().isin(["true", "1", "yes"])

    reject_ids = set(labels.loc[labels["false_positive_flag"], "event_id"])
    uncertain_ids = set(labels.loc[labels["manual_label"].isin(["uncertain", "reject"]), "event_id"])
    accepted_ids = set(labels.loc[labels["manual_label"] == "accept", "event_id"])

    hv = events[events["case_type"] == "HV-following-HV"]
    av = events[events["case_type"] == "HV-following-AV-proxy"]

    return {
        "all_freeway_events": events.copy(),
        "exclude_confirmed_false_positives": events[~events["event_id"].isin(reject_ids)].copy(),
        "exclude_uncertain_manual_audit": events[~events["event_id"].isin(uncertain_ids)].copy(),
        "manual_accept_only_sanity_check": pd.concat(
            [hv, av[av["event_id"].isin(accepted_ids)]],
            ignore_index=True,
        ),
    }


def write_summary(output_dir: Path, comparison: pd.DataFrame, scenario_counts: pd.DataFrame) -> None:
    key_metrics = [
        "mean_time_headway",
        "mean_spacing",
        "std_spacing",
        "p95_acceleration_smooth",
        "mean_deceleration_smooth",
    ]
    rows = comparison[comparison["metric"].isin(key_metrics)].copy()
    rows["relative_change_percent"] = rows["relative_change_percent"].map(lambda value: f"{value:+.2f}%")
    rows["bootstrap_ci"] = rows.apply(
        lambda row: f"[{row['bootstrap_ci_low']:+.2f}%, {row['bootstrap_ci_high']:+.2f}%]",
        axis=1,
    )
    rows["welch_p"] = rows["welch_p"].map(lambda value: f"{value:.4g}")

    table = rows[
        [
            "scenario",
            "metric",
            "case_a_n",
            "case_b_n",
            "relative_change_percent",
            "bootstrap_ci",
            "welch_p",
        ]
    ].to_markdown(index=False)

    counts_table = scenario_counts.to_markdown(index=False)

    summary = f"""# Manual-label sensitivity analysis

This analysis checks whether the freeway-only AV-proxy findings change after applying the manual false-positive audit labels.

## Scenario counts

{counts_table}

## Key metric comparison

{table}

## Interpretation

The confirmed-false-positive scenario is identical to the full freeway-only result because the 12-event manual audit found no confirmed rejects. Excluding the 4 uncertain audited AV-proxy events is the current conservative sensitivity check. The manual-accept-only scenario is a sanity check, not a final inferential model, because it uses only 8 audited AV-proxy events.
"""
    (output_dir / "manual_label_sensitivity_summary.md").write_text(summary, encoding="utf-8")


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    events = pd.read_csv(args.events)
    labels = pd.read_csv(args.manual_labels)
    metrics = [metric for metric in args.metrics if metric in events.columns]

    scenarios = make_scenarios(events, labels)
    comparison_frames = []
    descriptive_frames = []
    count_rows = []

    for scenario_name, scenario_events in scenarios.items():
        tests = run_tests(scenario_events, metrics, n_boot=args.n_bootstrap, seed=args.seed)
        tests.insert(0, "scenario", scenario_name)
        comparison_frames.append(tests)

        desc = descriptive_stats(scenario_events, metrics)
        desc.insert(0, "scenario", scenario_name)
        descriptive_frames.append(desc)

        count_rows.append(
            {
                "scenario": scenario_name,
                "total_events": len(scenario_events),
                "hv_hv_events": int((scenario_events["case_type"] == "HV-following-HV").sum()),
                "av_proxy_events": int((scenario_events["case_type"] == "HV-following-AV-proxy").sum()),
            }
        )

    comparison = pd.concat(comparison_frames, ignore_index=True)
    descriptive = pd.concat(descriptive_frames, ignore_index=True)
    scenario_counts = pd.DataFrame(count_rows)

    comparison.to_csv(output_dir / "manual_label_sensitivity_tests.csv", index=False, encoding="utf-8-sig")
    descriptive.to_csv(output_dir / "manual_label_sensitivity_descriptive.csv", index=False, encoding="utf-8-sig")
    scenario_counts.to_csv(output_dir / "manual_label_sensitivity_counts.csv", index=False, encoding="utf-8-sig")
    write_summary(output_dir, comparison, scenario_counts)

    print(f"Saved sensitivity tests: {output_dir / 'manual_label_sensitivity_tests.csv'}")
    print(f"Saved sensitivity descriptive stats: {output_dir / 'manual_label_sensitivity_descriptive.csv'}")
    print(f"Saved sensitivity summary: {output_dir / 'manual_label_sensitivity_summary.md'}")


if __name__ == "__main__":
    main()
