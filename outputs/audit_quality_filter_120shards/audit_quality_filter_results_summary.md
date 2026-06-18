# Audit-informed quality filter results

## Purpose

The 50-event manual audit found no confirmed false positives, but many AV-proxy events were behaviorally ambiguous. This step converts recurring ambiguous patterns into automated quality flags and reruns the freeway-only comparison after excluding flagged AV-proxy events.

## Automated flags

The automated filter is conservative. It is designed for sensitivity analysis, not as the main sample definition.

| Flag | Interpretation |
| --- | --- |
| `flag_low_speed_long_headway` | low-speed queue or transition case |
| `flag_large_gap_weak_coupling` | large spacing with weak leader-follower speed coupling |
| `flag_weak_coupling_long_headway` | weak speed coupling and long headway |
| `flag_boundary_spike` | possible segment-boundary artifact |
| `flag_large_speed_mismatch` | large speed mismatch with weak coupling |

## Sample impact

| Sample | HV-HV events | AV-proxy events |
| --- | ---: | ---: |
| Primary freeway-only sample | 1,730 | 121 |
| Audit-quality conservative sample | 1,730 | 60 |

The filter excludes 61 of 121 AV-proxy events. This is intentionally strict and should be interpreted as a stress test.

## Key result comparison

| Metric | Primary AV-proxy change | Conservative AV-proxy change | Interpretation |
| --- | ---: | ---: | --- |
| `mean_time_headway` | +7.02%, p=0.197 | -9.43%, p=0.137 | Mean headway increase is not robust. |
| `mean_spacing` | +5.05%, p=0.401 | -16.91%, p=0.020 | Mean spacing is sensitive to large-gap/weak-coupling events. |
| `std_spacing` | +27.25%, p=0.015 | +24.98%, p=0.171 | Direction remains positive, but significance does not survive the strict filter. |
| `p95_acceleration_smooth` | +1.99%, p=0.722 | -7.50%, p=0.222 | No stable acceleration effect. |
| `mean_deceleration_smooth` | -1.00%, p=0.861 | +8.12%, p=0.356 | No stable deceleration effect. |

## Interpretation

The primary finding that AV-proxy following is associated with higher spacing variability remains directionally visible after strict quality filtering, but it is no longer statistically strong. Mean spacing and mean headway are especially sensitive to which ambiguous AV-proxy events are included.

This means the current evidence should be framed carefully:

1. There is no strong evidence of confirmed extraction false positives in the manual audit.
2. The average headway/spacing increase reported in the source paper is not robust in the current Waymo proxy sample.
3. The most consistent signal is higher spacing variability behind AV-proxy leaders, but even this weakens under a strict audit-informed filter.

## Research decision

Use three result tiers in the eventual paper draft:

1. Primary: all 121 freeway-only AV-proxy events.
2. Manual-audit sensitivity: exclude the 22 manually uncertain audited examples.
3. Automated stress test: exclude all AV-proxy events flagged by audit-informed quality rules.

The third tier should be described as a stress test, not as the preferred estimate.
