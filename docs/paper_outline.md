# Paper Outline

## Working Title

Real-World Trajectory Evidence on Human-Driven Vehicle Following Behavior Behind AV-Proxy Leaders

## Abstract Draft Structure

1. **Background:** Prior work suggests that human-driven vehicles may behave differently when following autonomous vehicles.
2. **Gap:** It remains unclear whether these behavioral differences appear in large-scale real-world trajectory data.
3. **Data and Method:** This study uses Waymo Open Motion Dataset freeway trajectories and compares `HV-following-AV-proxy` events with `HV-following-HV` events.
4. **Main Finding:** Mean headway and mean spacing effects are not robust, but spacing variability is consistently higher behind AV-proxy leaders in the primary and manual-audit sensitivity analyses.
5. **Contribution:** The study provides a reproducible trajectory extraction, audit, and scenario-aware inference pipeline for AV-proxy car-following analysis.

## 1. Introduction

### Purpose

Introduce the motivation for studying interactions between autonomous vehicles and human-driven vehicles in mixed traffic.

### Points to Cover

- Mixed traffic will remain common during AV deployment.
- Human drivers may respond differently to AVs than to human-driven vehicles.
- Car-following behavior affects traffic flow, safety, comfort, and capacity.
- Prior work reports altered HV following behavior behind AVs, often through simulation or calibrated behavioral models.
- Real-world trajectory validation is still needed.

### End of Introduction: Research Questions

This paper asks whether HVs following AV-proxy leaders in real-world freeway trajectories exhibit different:

- mean time headway,
- mean spacing,
- spacing variability,
- acceleration/deceleration patterns.

## 2. Related Work

### 2.1 Human Drivers in Mixed Traffic

Discuss why HV behavior around AVs matters for mixed traffic performance.

### 2.2 Car-Following Behavior and IDM Parameters

Summarize the role of time headway, spacing, acceleration, and deceleration in car-following models.

### 2.3 Prior Evidence on HV-Following-AV Behavior

Position the source paper here. The key point is that prior work suggests HVs may adopt more conservative behavior behind AVs.

### 2.4 Research Gap

State that real-world trajectory evidence remains limited, especially with explicit robustness checks for event extraction quality and scenario-level dependence.

## 3. Data

### 3.1 Waymo Open Motion Dataset

Describe the Waymo Motion scenario data, including vehicle tracks, map features, lane polylines, and the SDC/ego track.

### 3.2 AV-Proxy Definition

Define `HV-following-AV-proxy` as a surrounding vehicle following the Waymo SDC/ego vehicle.

Important caveat:

> The Waymo dataset does not provide a general label for all autonomous vehicles in the scene. Therefore, the Waymo SDC/ego vehicle is used as an AV proxy, and the results should be interpreted as AV-proxy following rather than general AV-following behavior.

### 3.3 Analysis Sample

Use the current 120-shard freeway-only sample.

| Sample | Total events | HV-HV events | AV-proxy events | Scenarios |
| --- | ---: | ---: | ---: | ---: |
| Primary freeway-only | 1,851 | 1,730 | 121 | 137 |
| Manual-audit sensitivity | 1,829 | 1,730 | 99 | 137 |
| Automated stress test | 1,790 | 1,730 | 60 | 135 |

## 4. Methods

### 4.1 Lane-Based Leader-Follower Extraction

Describe the extraction pipeline:

- Parse Waymo scenario TFRecords.
- Project vehicle positions onto lane polylines.
- Match leader-follower pairs on the same lane.
- Restrict to freeway lanes using `lane_type == 1`.
- Aggregate consecutive observations into following events.

### 4.2 Event Inclusion Criteria

Current criteria:

| Criterion | Value |
| --- | ---: |
| Minimum follower speed | 2 m/s |
| Spacing range | 3-80 m |
| Time headway range | 0.3-6.0 s |
| Lateral lane distance | <= 1.5 m |
| Heading deviation | <= 15 degrees |
| Minimum event duration | 5 s |
| Maximum temporal gap inside event | 0.25 s |
| Speed smoothing window | 7 time steps |

### 4.3 Outcome Variables

Primary outcomes:

- `mean_time_headway`
- `mean_spacing`
- `std_spacing`

Secondary outcomes:

- `p95_acceleration_smooth`
- `mean_deceleration_smooth`
- `min_ttc`

### 4.4 Manual Audit

Describe the 50-event manual audit:

- 50 freeway `HV-following-AV-proxy` events reviewed.
- Labels: `accept`, `uncertain`, `reject`.
- Visual evidence: speed, spacing/headway, smoothed acceleration, XY trajectory.
- Results: 28 accept, 22 uncertain, 0 reject.

Interpretation:

No confirmed false positives were found, but many events are behaviorally ambiguous.

### 4.5 Robustness Tiers

Report three tiers:

1. **Primary:** all 121 freeway AV-proxy events.
2. **Manual-audit sensitivity:** excludes 22 manually uncertain audited events.
3. **Automated stress test:** excludes AV-proxy events flagged by audit-informed quality rules.

### 4.6 Statistical Inference

Primary inference:

- Event-level OLS:

```text
metric = beta_0 + beta_1 * AV_proxy_indicator + error
```

- Standard errors clustered by `scenario_id`.

Additional check:

- Paired within-scenario comparison for scenarios containing both event types.

## 5. Results

### 5.1 Primary Event-Level Results

Main message:

Spacing variability is higher behind AV-proxy leaders, while mean headway and mean spacing are not robust.

Use table from:

```text
outputs/paper_ready_main_results_table.csv
```

### 5.2 Scenario-Level Robustness

Main message:

Scenario-aware analysis supports the spacing variability signal in the primary sample, but sensitivity filters weaken the evidence.

Use table from:

```text
outputs/paper_ready_paired_scenario_table.csv
```

### 5.3 Manual Audit and Quality Filtering

Main message:

Manual audit found no confirmed false positives, but strict filtering changes mean spacing/headway results. This indicates that average-following-distance conclusions are sensitive to event definition.

### 5.4 Comparison With Prior Work

Expected framing:

- Prior work: HVs behind AVs may show more conservative following.
- Current Waymo result: average headway/spacing increase is not robust.
- Current Waymo result: spacing variability increases more consistently.
- Interpretation: real-world AV-proxy following may be more heterogeneous than a simple "more conservative" pattern.

## 6. Discussion

### 6.1 Main Interpretation

The strongest result is not a uniform increase in average following distance, but increased spacing variability behind AV-proxy leaders.

### 6.2 Why Mean Headway and Mean Spacing Are Unstable

Possible explanations:

- AV-proxy events include heterogeneous traffic states.
- Some events are low-speed queue or transition situations.
- Large-gap weak-coupling events influence mean spacing.
- The follower may not recognize the Waymo vehicle as an AV.
- Waymo SDC behavior may not represent all AV behavior.

### 6.3 Implications for Mixed-Traffic Modeling

Implication:

Mixed-traffic models should not only adjust average IDM parameters such as desired headway. They may also need to represent variability or uncertainty in HV responses to AV leaders.

### 6.4 Limitations

Key limitations:

- AV-proxy definition.
- Observational design.
- No direct driver perception data.
- Limited to processed 120 shards.
- Manual audit labels are single-reviewer labels.
- Automated stress-test filter is conservative and not a final ground-truth classifier.

### 6.5 Future Work

Possible next studies:

- Expand beyond 120 shards.
- Add multi-reviewer manual audit.
- Compare freeway and non-freeway contexts.
- Estimate car-following model parameters directly.
- Test scenario-level mixed-effects models with richer covariates.
- Incorporate traffic state variables such as local density or speed regime.

## 7. Conclusion

Suggested conclusion:

> Using Waymo freeway trajectory data, this study finds that HVs following AV-proxy leaders do not robustly exhibit larger mean headway or mean spacing than HVs following HV leaders. The most consistent difference is higher spacing variability behind AV-proxy leaders. This result suggests that real-world AV-proxy following behavior may be more heterogeneous than the uniformly conservative response implied by some prior model-based findings.

## Figures to Add Before GitHub Release

Recommended figures:

1. Research workflow diagram.
2. Main result forest plot for relative changes.
3. `std_spacing` distribution plot by group.
4. Example accepted audit plot.
5. Example uncertain audit plot.

## GitHub Repository Structure Recommendation

Recommended public-facing structure:

```text
AV_MV_following_study/
  README.md
  docs/
    paper_outline.md
    research_questions_and_hypotheses.md
  scripts/
    extract_following_events.py
    analyze_following_events.py
    scenario_clustered_analysis.py
    apply_audit_quality_filter.py
  outputs/
    paper_ready_results_methods.md
    paper_ready_main_results_table.csv
    paper_ready_paired_scenario_table.csv
    scenario_aware_modeling_summary.md
  requirements.txt
  environment.yml
```

Do not upload raw Waymo TFRecord data to GitHub. Keep `data/raw/` and large processed files out of version control unless the repository is private and data-license terms allow it.

## Next Writing Task

The next writing task should be a GitHub-ready `README.md` rewrite that explains:

1. What the project studies.
2. What data is required.
3. How to reproduce the pipeline.
4. What the current main finding is.
5. Which files are safe to upload and which should stay local.
