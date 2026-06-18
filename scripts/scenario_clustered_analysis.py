"""Scenario-aware inference for following-event metrics."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from analyze_following_events import DEFAULT_METRICS, bootstrap_relative_change


CASE_A = "HV-following-AV-proxy"
CASE_B = "HV-following-HV"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--label", default="analysis")
    parser.add_argument("--n-bootstrap", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--metrics", nargs="*", default=DEFAULT_METRICS)
    return parser.parse_args()


def cluster_robust_ols(events: pd.DataFrame, metrics: list[str]) -> pd.DataFrame:
    rows = []
    for metric in metrics:
        frame = events[["scenario_id", "case_type", metric]].dropna().copy()
        frame = frame[frame["case_type"].isin([CASE_A, CASE_B])]
        if frame["case_type"].nunique() < 2:
            continue

        y = frame[metric].to_numpy(float)
        av = (frame["case_type"] == CASE_A).astype(float).to_numpy()
        x = np.column_stack([np.ones(len(frame)), av])
        n, k = x.shape
        groups = frame["scenario_id"].to_numpy()
        unique_groups = np.unique(groups)
        g_count = len(unique_groups)
        if n <= k or g_count <= 1:
            continue

        xtx_inv = np.linalg.pinv(x.T @ x)
        beta = xtx_inv @ x.T @ y
        residual = y - x @ beta

        meat = np.zeros((k, k))
        for group in unique_groups:
            idx = groups == group
            score = x[idx].T @ residual[idx]
            meat += np.outer(score, score)
        finite = (g_count / (g_count - 1)) * ((n - 1) / (n - k))
        vcov = finite * xtx_inv @ meat @ xtx_inv
        se = np.sqrt(np.diag(vcov))

        diff = float(beta[1])
        diff_se = float(se[1])
        t_value = diff / diff_se if diff_se > 0 else np.nan
        p_value = float(2 * stats.t.sf(abs(t_value), df=g_count - 1)) if np.isfinite(t_value) else np.nan
        ci_low = diff - stats.t.ppf(0.975, df=g_count - 1) * diff_se if np.isfinite(diff_se) else np.nan
        ci_high = diff + stats.t.ppf(0.975, df=g_count - 1) * diff_se if np.isfinite(diff_se) else np.nan

        mean_a = frame.loc[frame["case_type"] == CASE_A, metric].mean()
        mean_b = frame.loc[frame["case_type"] == CASE_B, metric].mean()
        rows.append(
            {
                "metric": metric,
                "case_a_n": int((frame["case_type"] == CASE_A).sum()),
                "case_b_n": int((frame["case_type"] == CASE_B).sum()),
                "scenario_n": int(g_count),
                "case_a_mean": float(mean_a),
                "case_b_mean": float(mean_b),
                "mean_difference": diff,
                "relative_change_percent": float(diff / mean_b * 100) if mean_b != 0 else np.nan,
                "cluster_se": diff_se,
                "cluster_t": float(t_value),
                "cluster_df": int(g_count - 1),
                "cluster_p": p_value,
                "cluster_ci_low": float(ci_low),
                "cluster_ci_high": float(ci_high),
                "cluster_relative_ci_low": float(ci_low / mean_b * 100) if mean_b != 0 else np.nan,
                "cluster_relative_ci_high": float(ci_high / mean_b * 100) if mean_b != 0 else np.nan,
            }
        )
    return pd.DataFrame(rows)


def paired_scenario_analysis(events: pd.DataFrame, metrics: list[str], n_boot: int, seed: int) -> pd.DataFrame:
    rows = []
    rng = np.random.default_rng(seed)
    for metric in metrics:
        frame = events[["scenario_id", "case_type", metric]].dropna().copy()
        grouped = frame.groupby(["scenario_id", "case_type"], as_index=False)[metric].mean()
        wide = grouped.pivot(index="scenario_id", columns="case_type", values=metric)
        if CASE_A not in wide.columns or CASE_B not in wide.columns:
            continue
        paired = wide[[CASE_A, CASE_B]].dropna()
        if len(paired) < 2:
            continue

        diff = paired[CASE_A] - paired[CASE_B]
        rel = diff / paired[CASE_B] * 100
        ttest = stats.ttest_1samp(diff, popmean=0.0, nan_policy="omit")
        try:
            wilcoxon_p = float(stats.wilcoxon(diff).pvalue)
        except ValueError:
            wilcoxon_p = np.nan

        boot_diff = []
        boot_rel = []
        diff_values = diff.to_numpy(float)
        rel_values = rel.to_numpy(float)
        for _ in range(n_boot):
            idx = rng.integers(0, len(paired), len(paired))
            boot_diff.append(float(np.nanmean(diff_values[idx])))
            boot_rel.append(float(np.nanmean(rel_values[idx])))

        rows.append(
            {
                "metric": metric,
                "paired_scenario_n": int(len(paired)),
                "case_a_scenario_mean": float(paired[CASE_A].mean()),
                "case_b_scenario_mean": float(paired[CASE_B].mean()),
                "mean_difference": float(diff.mean()),
                "mean_relative_change_percent": float(rel.mean()),
                "bootstrap_diff_ci_low": float(np.nanpercentile(boot_diff, 2.5)),
                "bootstrap_diff_ci_high": float(np.nanpercentile(boot_diff, 97.5)),
                "bootstrap_relative_ci_low": float(np.nanpercentile(boot_rel, 2.5)),
                "bootstrap_relative_ci_high": float(np.nanpercentile(boot_rel, 97.5)),
                "paired_t": float(ttest.statistic),
                "paired_t_p": float(ttest.pvalue),
                "wilcoxon_p": wilcoxon_p,
            }
        )
    return pd.DataFrame(rows)


def scenario_level_unpaired(events: pd.DataFrame, metrics: list[str], n_boot: int, seed: int) -> pd.DataFrame:
    rows = []
    for metric in metrics:
        frame = events[["scenario_id", "case_type", metric]].dropna().copy()
        scenario_means = frame.groupby(["scenario_id", "case_type"], as_index=False)[metric].mean()
        a = scenario_means.loc[scenario_means["case_type"] == CASE_A, metric].to_numpy(float)
        b = scenario_means.loc[scenario_means["case_type"] == CASE_B, metric].to_numpy(float)
        if len(a) == 0 or len(b) == 0:
            continue
        welch = stats.ttest_ind(a, b, equal_var=False, nan_policy="omit")
        boot_mean, boot_low, boot_high = bootstrap_relative_change(a, b, n_boot=n_boot, seed=seed)
        rows.append(
            {
                "metric": metric,
                "case_a_scenario_n": int(len(a)),
                "case_b_scenario_n": int(len(b)),
                "case_a_scenario_mean": float(np.nanmean(a)),
                "case_b_scenario_mean": float(np.nanmean(b)),
                "relative_change_percent": float((np.nanmean(a) - np.nanmean(b)) / np.nanmean(b) * 100)
                if np.nanmean(b) != 0
                else np.nan,
                "bootstrap_relative_change_mean": boot_mean,
                "bootstrap_ci_low": boot_low,
                "bootstrap_ci_high": boot_high,
                "welch_t": float(welch.statistic),
                "welch_p": float(welch.pvalue),
            }
        )
    return pd.DataFrame(rows)


def write_summary(
    output_dir: Path,
    label: str,
    cluster: pd.DataFrame,
    paired: pd.DataFrame,
    unpaired: pd.DataFrame,
    events: pd.DataFrame,
) -> None:
    key_metrics = [
        "mean_time_headway",
        "mean_spacing",
        "std_spacing",
        "p95_acceleration_smooth",
        "mean_deceleration_smooth",
    ]
    counts = events.groupby("case_type").agg(events=("event_id", "count"), scenarios=("scenario_id", "nunique"))

    cluster_rows = cluster[cluster["metric"].isin(key_metrics)].copy()
    if not cluster_rows.empty:
        cluster_rows["relative_change_percent"] = cluster_rows["relative_change_percent"].map(lambda x: f"{x:+.2f}%")
        cluster_rows["cluster_relative_ci"] = cluster_rows.apply(
            lambda r: f"[{r['cluster_relative_ci_low']:+.2f}%, {r['cluster_relative_ci_high']:+.2f}%]",
            axis=1,
        )
        cluster_rows["cluster_p"] = cluster_rows["cluster_p"].map(lambda x: f"{x:.4g}")
    cluster_table = cluster_rows[
        ["metric", "case_a_n", "case_b_n", "scenario_n", "relative_change_percent", "cluster_relative_ci", "cluster_p"]
    ].to_markdown(index=False)

    paired_rows = paired[paired["metric"].isin(key_metrics)].copy()
    if not paired_rows.empty:
        paired_rows["mean_relative_change_percent"] = paired_rows["mean_relative_change_percent"].map(lambda x: f"{x:+.2f}%")
        paired_rows["bootstrap_relative_ci"] = paired_rows.apply(
            lambda r: f"[{r['bootstrap_relative_ci_low']:+.2f}%, {r['bootstrap_relative_ci_high']:+.2f}%]",
            axis=1,
        )
        paired_rows["paired_t_p"] = paired_rows["paired_t_p"].map(lambda x: f"{x:.4g}")
        paired_rows["wilcoxon_p"] = paired_rows["wilcoxon_p"].map(lambda x: f"{x:.4g}")
    paired_table = paired_rows[
        ["metric", "paired_scenario_n", "mean_relative_change_percent", "bootstrap_relative_ci", "paired_t_p", "wilcoxon_p"]
    ].to_markdown(index=False)

    unpaired_rows = unpaired[unpaired["metric"].isin(key_metrics)].copy()
    if not unpaired_rows.empty:
        unpaired_rows["relative_change_percent"] = unpaired_rows["relative_change_percent"].map(lambda x: f"{x:+.2f}%")
        unpaired_rows["bootstrap_ci"] = unpaired_rows.apply(
            lambda r: f"[{r['bootstrap_ci_low']:+.2f}%, {r['bootstrap_ci_high']:+.2f}%]",
            axis=1,
        )
        unpaired_rows["welch_p"] = unpaired_rows["welch_p"].map(lambda x: f"{x:.4g}")
    unpaired_table = unpaired_rows[
        ["metric", "case_a_scenario_n", "case_b_scenario_n", "relative_change_percent", "bootstrap_ci", "welch_p"]
    ].to_markdown(index=False)

    summary = f"""# Scenario-aware analysis: {label}

## Sample counts

{counts.to_markdown()}

## Event-level OLS with scenario-clustered SE

Model: metric = intercept + AV_proxy_indicator. Standard errors are clustered by `scenario_id`.

{cluster_table}

## Paired within-scenario comparison

This table uses only scenarios that contain both `HV-following-AV-proxy` and `HV-following-HV` events. Each scenario contributes one case mean per group.

{paired_table}

## Scenario-level unpaired comparison

This table first averages events within each scenario and case type, then compares scenario means.

{unpaired_table}

## Interpretation note

The clustered event-level model preserves event counts while correcting the standard error for repeated events within the same scenario. The paired scenario analysis is stricter because it only uses scenarios where both comparison groups occur.
"""
    (output_dir / "scenario_aware_summary.md").write_text(summary, encoding="utf-8")


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    events = pd.read_csv(args.events)
    metrics = [metric for metric in args.metrics if metric in events.columns]

    cluster = cluster_robust_ols(events, metrics)
    paired = paired_scenario_analysis(events, metrics, args.n_bootstrap, args.seed)
    unpaired = scenario_level_unpaired(events, metrics, args.n_bootstrap, args.seed)

    cluster.to_csv(output_dir / "cluster_robust_event_ols.csv", index=False, encoding="utf-8-sig")
    paired.to_csv(output_dir / "paired_scenario_tests.csv", index=False, encoding="utf-8-sig")
    unpaired.to_csv(output_dir / "scenario_level_unpaired_tests.csv", index=False, encoding="utf-8-sig")
    write_summary(output_dir, args.label, cluster, paired, unpaired, events)

    print(f"Saved clustered event OLS: {output_dir / 'cluster_robust_event_ols.csv'}")
    print(f"Saved paired scenario tests: {output_dir / 'paired_scenario_tests.csv'}")
    print(f"Saved scenario summary: {output_dir / 'scenario_aware_summary.md'}")


if __name__ == "__main__":
    main()
