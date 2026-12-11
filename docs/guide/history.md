# AV-MV Following Behavior Study

This repository studies whether human-driven vehicles (HVs) show different freeway car-following behavior when following an autonomous-vehicle proxy leader.

The analysis uses the Waymo Open Motion Dataset and compares:

| Group | Definition |
| --- | --- |
| `HV-following-AV-proxy` | A surrounding HV follows the Waymo self-driving car / ego vehicle. |
| `HV-following-HV` | A surrounding HV follows another non-ego vehicle. |

The Waymo ego vehicle is used as an **AV proxy** because the dataset does not provide a general label for every autonomous vehicle in the scene. Results should therefore be interpreted as AV-proxy following behavior, not as a complete measure of all AV-following interactions.

## Main Finding

In the current 120-shard freeway-only analysis:

- Mean time headway is not robustly higher behind AV-proxy leaders.
- Mean spacing is not robustly higher behind AV-proxy leaders.
- Acceleration and deceleration effects are not stable.
- The most consistent signal is **higher spacing variability** behind AV-proxy leaders.

Primary scenario-clustered result:

| Outcome | AV-proxy relative change | Clustered 95% CI | p-value |
| --- | ---: | ---: | ---: |
| Mean time headway | +7.02% | [-2.90%, +16.94%] | 0.164 |
| Mean spacing | +5.05% | [-6.06%, +16.15%] | 0.370 |
| Spacing variability (`std_spacing`) | +27.25% | [+6.78%, +47.72%] | 0.009 |

Short interpretation:

> The current Waymo freeway sample does not directly replicate a robust increase in average following distance behind AVs. Instead, the strongest evidence is that HVs following AV-proxy leaders show more variable spacing.

## Repository Structure

```text
AV_MV_following_study/
  docs/
    paper_outline.md
    research_questions_and_hypotheses.md
  scripts/
    extract_following_events.py
    analyze_following_events.py
    scenario_clustered_analysis.py
    apply_audit_quality_filter.py
    create_event_audit_plots.py
    create_expanded_manual_audit.py
  outputs/
    paper_ready_results_methods.md
    paper_ready_main_results_table.csv
    paper_ready_paired_scenario_table.csv
    scenario_aware_modeling_summary.md
  data/
    raw/          # Local Waymo TFRecord files. Not tracked by git.
    processed*/   # Local extracted tables. Large files are not tracked by git.
  generated/
    waymo_open_dataset/protos/  # Locally generated protobuf parsers.
```

## Data

This project requires Waymo Open Motion Dataset scenario TFRecord files.

Download the data from Waymo after accepting the license:

[Waymo Open Dataset download page](https://waymo.com/open/download/)

Place TFRecord files locally under:

```text
data/raw/
```

Raw Waymo files are not included in this repository and should not be uploaded to GitHub.

## Environment

Create the conda environment:

```powershell
conda env create -f environment.yml
conda activate av-mv-following
```

Or install the required packages manually:

```powershell
pip install -r requirements.txt
```

The extraction pipeline uses locally generated Waymo protobuf parsers in `generated/`, so TensorFlow and the official `waymo-open-dataset` Python wheel are not required for this repository's core scripts.

## Reproduce the Pipeline

The commands below assume PowerShell on Windows and Waymo Motion TFRecord files in `data/raw/`.

### 1. Verify TFRecord Files

```powershell
python scripts/check_waymo_tfrecord.py --input "data/raw/*.tfrecord*"
```

### 2. Extract Lane-Based Following Events

For a small smoke test:

```powershell
python scripts/extract_following_events.py `
  --input "data/raw/*.tfrecord*" `
  --output-dir "data/processed_test" `
  --max-scenarios 20 `
  --matching-method lane
```

For the current 120-shard analysis, the project used lane-based matching, freeway filtering, and event-level aggregation. The main extracted event file is:

```text
data/processed_freeway_lane_120shards/following_events_lane_type_1.csv
```

### 3. Run Event-Level Statistical Analysis

```powershell
python scripts/analyze_following_events.py `
  --events "data/processed_freeway_lane_120shards/following_events_lane_type_1.csv" `
  --output-dir "outputs/analysis_freeway_lane_type_1_120shards" `
  --n-bootstrap 2000 `
  --seed 42
```

### 4. Run Scenario-Aware Analysis

```powershell
python scripts/scenario_clustered_analysis.py `
  --events "data/processed_freeway_lane_120shards/following_events_lane_type_1.csv" `
  --output-dir "outputs/scenario_aware_primary_120shards" `
  --label "primary_all_121" `
  --n-bootstrap 2000 `
  --seed 42
```

This step estimates event-level OLS models with standard errors clustered by `scenario_id`, and also runs paired within-scenario comparisons.

### 5. Manual Audit and Sensitivity Checks

Create audit plots for AV-proxy events:

```powershell
python scripts/create_expanded_manual_audit.py `
  --events "data/processed_freeway_lane_120shards/following_events_lane_type_1.csv" `
  --observations "data/processed_freeway_lane_120shards/following_observations.parquet" `
  --existing-labels "outputs/audit_freeway_av_proxy_120shards/manual_labels.csv" `
  --output-dir "outputs/audit_freeway_av_proxy_120shards_50" `
  --n 50 `
  --seed 20260618
```

Apply audit-informed quality flags:

```powershell
python scripts/apply_audit_quality_filter.py `
  --events "data/processed_freeway_lane_120shards/following_events_lane_type_1.csv" `
  --observations "data/processed_freeway_lane_120shards/following_observations.parquet" `
  --output-dir "outputs/audit_quality_filter_120shards"
```

## Current Analysis Sample

| Analysis tier | Total events | HV-HV events | AV-proxy events | Scenarios |
| --- | ---: | ---: | ---: | ---: |
| Primary freeway-only | 1,851 | 1,730 | 121 | 137 |
| Manual-audit sensitivity | 1,829 | 1,730 | 99 | 137 |
| Automated stress test | 1,790 | 1,730 | 60 | 135 |

Manual audit summary:

| Label | Count |
| --- | ---: |
| accept | 28 |
| uncertain | 22 |
| reject | 0 |

No confirmed false positives were found in the 50-event expanded audit, but many AV-proxy events were behaviorally ambiguous.

## Paper-Ready Documents

The main writing artifacts are:

- `docs/research_questions_and_hypotheses.md`
- `docs/paper_outline.md`
- `outputs/paper_ready_results_methods.md`
- `outputs/scenario_aware_modeling_summary.md`

Paper-ready result tables:

- `outputs/paper_ready_main_results_table.csv`
- `outputs/paper_ready_paired_scenario_table.csv`

## Limitations

- The Waymo SDC/ego vehicle is an AV proxy, not a complete label for all AVs.
- The analysis is observational and cannot prove that a human driver perceived the leader as an AV.
- The freeway-only filter improves comparability with prior freeway-focused work but reduces sample size.
- Some following events are behaviorally ambiguous even when they are not extraction errors.
- The current results are based on 120 Waymo Motion shards; expanding the sample may change estimates.

## License and Data Note

This repository does not redistribute Waymo data. Users must download Waymo Open Dataset files directly and comply with Waymo's license terms.
