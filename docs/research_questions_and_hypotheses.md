# Research Questions and Hypotheses

## Working Title

Real-World Trajectory Evidence on Human-Driven Vehicle Following Behavior Behind AV-Proxy Leaders

## Research Motivation

Previous work suggests that human-driven vehicles may adjust their car-following behavior when following autonomous vehicles, for example by adopting larger time headways or smoother acceleration patterns. However, much of this evidence is based on calibrated simulation or controlled assumptions. This study uses real-world trajectory data from the Waymo Open Motion Dataset to examine whether similar behavioral differences can be observed in freeway car-following events.

Because the Waymo Motion Dataset does not label every autonomous vehicle in the surrounding scene, this study uses the Waymo self-driving car/ego vehicle as an `AV-proxy` leader. The comparison is therefore between:

| Group | Definition |
| --- | --- |
| `HV-following-AV-proxy` | A surrounding human-driven vehicle follows the Waymo SDC/ego vehicle. |
| `HV-following-HV` | A surrounding human-driven vehicle follows another surrounding non-SDC vehicle. |

## Primary Research Question

**RQ1.** Do human-driven vehicles exhibit different freeway car-following behavior when following an AV-proxy leader compared with following a human-driven vehicle leader?

## Secondary Research Questions

**RQ2.** Is the mean following distance or time headway larger in `HV-following-AV-proxy` events than in `HV-following-HV` events?

**RQ3.** Is spacing variability different in `HV-following-AV-proxy` events than in `HV-following-HV` events?

**RQ4.** Are acceleration and deceleration patterns different when HVs follow AV-proxy leaders?

**RQ5.** Are observed effects robust to manual audit decisions, automated quality filtering, and scenario-level dependence?

## Hypotheses

### H1: Mean Headway Hypothesis

HVs following AV-proxy leaders will have a larger mean time headway than HVs following HV leaders.

Expected direction:

```text
mean_time_headway(HV-following-AV-proxy) > mean_time_headway(HV-following-HV)
```

Current evidence:

The primary analysis shows a positive but statistically weak direction. The effect is not robust under conservative filtering. Therefore, H1 is not strongly supported by the current 120-shard Waymo sample.

### H2: Mean Spacing Hypothesis

HVs following AV-proxy leaders will maintain larger mean spacing than HVs following HV leaders.

Expected direction:

```text
mean_spacing(HV-following-AV-proxy) > mean_spacing(HV-following-HV)
```

Current evidence:

The primary result is directionally positive but not statistically robust. The effect reverses under the strict automated quality-filter stress test. Therefore, H2 is not supported robustly.

### H3: Spacing Variability Hypothesis

HVs following AV-proxy leaders will show different spacing variability than HVs following HV leaders.

Expected direction based on current evidence:

```text
std_spacing(HV-following-AV-proxy) > std_spacing(HV-following-HV)
```

Current evidence:

This is the strongest and most consistent result. In the primary freeway-only sample, AV-proxy following is associated with approximately 27% higher spacing variability, and the result remains significant with scenario-clustered standard errors. The effect remains positive after manual uncertainty exclusion, although it weakens under the strict automated stress test.

### H4: Acceleration Smoothness Hypothesis

HVs following AV-proxy leaders will show smoother acceleration and deceleration patterns than HVs following HV leaders.

Expected direction:

```text
p95_acceleration_smooth(HV-following-AV-proxy) < p95_acceleration_smooth(HV-following-HV)
mean_deceleration_smooth(HV-following-AV-proxy) < mean_deceleration_smooth(HV-following-HV)
```

Current evidence:

Acceleration and deceleration metrics do not show stable differences across analysis tiers. H4 is not supported by the current analysis.

## Refined Working Claim

The study should not claim a direct replication of prior findings that HVs uniformly increase average following distance behind AVs. The more defensible claim is:

> In Waymo freeway-only trajectory data, HVs following AV-proxy leaders show a tendency toward higher spacing variability than HVs following HV leaders. This signal is visible after scenario-level dependence is considered, but it is sensitive to conservative filtering of behaviorally ambiguous AV-proxy events. Mean headway, mean spacing, acceleration, and deceleration effects are not robust enough to claim a direct replication of prior average-following-distance findings.

## Contribution Statement

This study contributes a reproducible real-world trajectory analysis pipeline for testing AV-proxy car-following behavior using Waymo Motion data. It also shows that conclusions about AV-following behavior are sensitive to event definition, manual audit decisions, and scenario-level dependence.

## Key Limitations to State Up Front

1. The Waymo SDC/ego vehicle is an AV proxy, not a complete label for all AVs in the scene.
2. The analysis is observational and cannot prove that the follower recognized the leader as an AV.
3. Freeway-only filtering improves comparability with prior work but reduces sample size.
4. Some extracted following events are behaviorally ambiguous even when they are not clear false positives.
5. Results may change when more Waymo shards are processed or when a stricter leader-follower definition is used.
