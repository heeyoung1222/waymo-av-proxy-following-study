# Scenario-aware modeling summary

## Purpose

The earlier analyses treated each extracted following event as an independent observation. Because multiple events can come from the same Waymo scenario, this step adds scenario-aware inference.

Two checks were added:

1. Event-level OLS with standard errors clustered by `scenario_id`.
2. Paired within-scenario comparison, using only scenarios that contain both `HV-following-AV-proxy` and `HV-following-HV` events.

## Samples

| Sample | AV-proxy events | Purpose |
| --- | ---: | --- |
| Primary freeway-only | 121 | Main estimate |
| Manual-audit uncertain excluded | 99 | Manual conservative sensitivity |
| Automated quality-filter clean | 60 | Strict stress test |

## Event-level OLS with scenario-clustered SE

| Sample | Metric | AV-proxy relative change | Clustered 95% CI | p-value |
| --- | --- | ---: | ---: | ---: |
| Primary 121 | `mean_time_headway` | +7.02% | [-2.90%, +16.94%] | 0.164 |
| Primary 121 | `mean_spacing` | +5.05% | [-6.06%, +16.15%] | 0.370 |
| Primary 121 | `std_spacing` | +27.25% | [+6.78%, +47.72%] | 0.009 |
| Manual 99 | `mean_time_headway` | +3.23% | [-7.71%, +14.17%] | 0.560 |
| Manual 99 | `mean_spacing` | +5.04% | [-8.02%, +18.10%] | 0.447 |
| Manual 99 | `std_spacing` | +23.88% | [+0.72%, +47.05%] | 0.043 |
| Auto-filter 60 | `mean_time_headway` | -9.43% | [-20.80%, +1.94%] | 0.103 |
| Auto-filter 60 | `mean_spacing` | -16.91% | [-29.85%, -3.97%] | 0.011 |
| Auto-filter 60 | `std_spacing` | +24.98% | [-8.22%, +58.18%] | 0.139 |

## Paired within-scenario comparison

| Sample | Metric | Mean within-scenario relative change | Bootstrap 95% CI | p-value |
| --- | --- | ---: | ---: | ---: |
| Primary 121 | `mean_time_headway` | +14.33% | [+4.94%, +23.99%] | 0.005 |
| Primary 121 | `mean_spacing` | -4.34% | [-14.08%, +6.52%] | 0.188 |
| Primary 121 | `std_spacing` | +25.89% | [+5.70%, +48.63%] | 0.022 |
| Manual 99 | `mean_time_headway` | +11.44% | [+1.12%, +22.12%] | 0.059 |
| Manual 99 | `mean_spacing` | -2.83% | [-13.71%, +9.26%] | 0.288 |
| Manual 99 | `std_spacing` | +24.24% | [+1.98%, +50.42%] | 0.087 |
| Auto-filter 60 | `mean_time_headway` | -3.82% | [-14.86%, +8.62%] | 0.371 |
| Auto-filter 60 | `mean_spacing` | -18.95% | [-30.10%, -6.46%] | 0.003 |
| Auto-filter 60 | `std_spacing` | +10.49% | [-10.99%, +34.50%] | 0.273 |

## Interpretation

Scenario-aware modeling strengthens the main-event result for `std_spacing`: in the primary sample, AV-proxy following has about 27% higher spacing variability, and this remains significant with scenario-clustered standard errors.

The manual-audit sensitivity sample still shows a positive `std_spacing` effect, but the evidence becomes borderline depending on the scenario-aware method. The automated quality-filter sample is intentionally strict and removes many large-gap or weak-coupling events; under that stress test, the positive `std_spacing` direction remains in event-level OLS but is not statistically strong.

Mean headway is mixed. The paired within-scenario primary analysis shows higher headway behind AV-proxy leaders, but the effect weakens after manual uncertainty exclusion and reverses under the strict automated stress test. Mean spacing is not robust and becomes smaller under strict filtering.

## Current conclusion

The most defensible current claim is:

> In Waymo freeway-only trajectory data, HVs following AV-proxy leaders show a tendency toward higher spacing variability than HVs following HV leaders. This signal is visible after scenario-level dependence is considered, but it is sensitive to conservative filtering of behaviorally ambiguous AV-proxy events. Mean headway and mean spacing effects are not robust enough to claim a direct replication of the source paper's average-following-distance result.

## Next recommended analysis

The next step is to convert these findings into a paper-ready results table and methods paragraph, then decide whether to expand the Waymo sample beyond 120 shards or keep the current dataset and focus on stronger robustness reporting.
