"""Run descriptive statistics, tests, effect sizes, and plots for events."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


DEFAULT_METRICS = [
    "mean_time_headway",
    "mean_spacing",
    "std_spacing",
    "std_speed_f_smooth",
    "p95_acceleration_smooth",
    "mean_deceleration_smooth",
    "min_ttc",
]


def cohen_d(a: np.ndarray, b: np.ndarray) -> float:
    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]
    if len(a) < 2 or len(b) < 2:
        return np.nan
    pooled = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
    return float((a.mean() - b.mean()) / pooled) if pooled > 0 else np.nan


def cliffs_delta(a: np.ndarray, b: np.ndarray) -> float:
    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]
    if len(a) == 0 or len(b) == 0:
        return np.nan
    greater = 0
    less = 0
    for value in a:
        greater += np.sum(value > b)
        less += np.sum(value < b)
    return float((greater - less) / (len(a) * len(b)))


def bootstrap_relative_change(a: np.ndarray, b: np.ndarray, n_boot: int, seed: int):
    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]
    if len(a) == 0 or len(b) == 0 or b.mean() == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(n_boot):
        sample_a = rng.choice(a, size=len(a), replace=True)
        sample_b = rng.choice(b, size=len(b), replace=True)
        base = sample_b.mean()
        values.append((sample_a.mean() - base) / base * 100 if base != 0 else np.nan)
    values = np.asarray(values)
    return (
        float(np.nanmean(values)),
        float(np.nanpercentile(values, 2.5)),
        float(np.nanpercentile(values, 97.5)),
    )


def descriptive_stats(events: pd.DataFrame, metrics: list[str]) -> pd.DataFrame:
    rows = []
    for case_type, frame in events.groupby("case_type"):
        for metric in metrics:
            values = frame[metric].dropna()
            rows.append(
                {
                    "case_type": case_type,
                    "metric": metric,
                    "n": int(len(values)),
                    "mean": float(values.mean()) if len(values) else np.nan,
                    "std": float(values.std(ddof=1)) if len(values) > 1 else np.nan,
                    "median": float(values.median()) if len(values) else np.nan,
                    "q25": float(values.quantile(0.25)) if len(values) else np.nan,
                    "q75": float(values.quantile(0.75)) if len(values) else np.nan,
                }
            )
    return pd.DataFrame(rows)


def run_tests(events: pd.DataFrame, metrics: list[str], n_boot: int, seed: int) -> pd.DataFrame:
    rows = []
    case_a_label = "HV-following-AV-proxy"
    case_b_label = "HV-following-HV"
    for metric in metrics:
        case_a = events.loc[events["case_type"] == case_a_label, metric].dropna().to_numpy(float)
        case_b = events.loc[events["case_type"] == case_b_label, metric].dropna().to_numpy(float)
        if len(case_a) == 0 or len(case_b) == 0:
            continue
        welch = stats.ttest_ind(case_a, case_b, equal_var=False, nan_policy="omit")
        mann = stats.mannwhitneyu(case_a, case_b, alternative="two-sided")
        rv = (case_a.mean() - case_b.mean()) / case_b.mean() * 100 if case_b.mean() != 0 else np.nan
        boot_mean, boot_low, boot_high = bootstrap_relative_change(case_a, case_b, n_boot=n_boot, seed=seed)
        rows.append(
            {
                "metric": metric,
                "case_a_n": int(len(case_a)),
                "case_b_n": int(len(case_b)),
                "case_a_mean": float(case_a.mean()),
                "case_b_mean": float(case_b.mean()),
                "relative_change_percent": float(rv),
                "bootstrap_relative_change_mean": boot_mean,
                "bootstrap_ci_low": boot_low,
                "bootstrap_ci_high": boot_high,
                "welch_t": float(welch.statistic),
                "welch_p": float(welch.pvalue),
                "mannwhitney_u": float(mann.statistic),
                "mannwhitney_p": float(mann.pvalue),
                "cohen_d": cohen_d(case_a, case_b),
                "cliffs_delta": cliffs_delta(case_a, case_b),
            }
        )
    return pd.DataFrame(rows)


def plot_metric_distributions(events: pd.DataFrame, metrics: list[str], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for metric in metrics:
        data = [
            events.loc[events["case_type"] == "HV-following-HV", metric].dropna(),
            events.loc[events["case_type"] == "HV-following-AV-proxy", metric].dropna(),
        ]
        fig, ax = plt.subplots(figsize=(7, 4.5))
        ax.boxplot(data, tick_labels=["HV-HV", "HV-AV proxy"], showfliers=False)
        ax.set_title(metric)
        ax.set_ylabel(metric)
        fig.tight_layout()
        fig.savefig(output_dir / f"{metric}_boxplot.png", dpi=160)
        plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--n-bootstrap", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--metrics", nargs="*", default=DEFAULT_METRICS)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    events = pd.read_csv(args.events)
    metrics = [metric for metric in args.metrics if metric in events.columns]

    descriptive = descriptive_stats(events, metrics)
    tests = run_tests(events, metrics, n_boot=args.n_bootstrap, seed=args.seed)

    descriptive.to_csv(output_dir / "descriptive_stats.csv", index=False, encoding="utf-8-sig")
    tests.to_csv(output_dir / "statistical_tests.csv", index=False, encoding="utf-8-sig")
    plot_metric_distributions(events, metrics, output_dir / "figures")

    print(f"Saved descriptive stats: {output_dir / 'descriptive_stats.csv'}")
    print(f"Saved statistical tests: {output_dir / 'statistical_tests.csv'}")
    print(f"Saved figures: {output_dir / 'figures'}")


if __name__ == "__main__":
    main()
