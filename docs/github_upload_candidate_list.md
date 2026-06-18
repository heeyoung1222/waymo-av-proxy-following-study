# GitHub Upload Candidate List

This checklist separates files that are safe to upload from local data products that should stay off GitHub. The project uses Waymo Open Motion data, so raw TFRecords and large derived trajectory tables should not be committed.

## Upload: Core Repository Files

| Path | Size | Why include |
| --- | ---: | --- |
| `.gitignore` | 703 B | Project metadata, setup, or documentation. |
| `README.md` | 6.9 KB | Project metadata, setup, or documentation. |
| `requirements.txt` | 47 B | Project metadata, setup, or documentation. |
| `environment.yml` | 170 B | Project metadata, setup, or documentation. |
| `download_waymo_sample_guide.md` | 4.3 KB | Project metadata, setup, or documentation. |
| `research_execution_plan.md` | 5.1 KB | Project metadata, setup, or documentation. |
| `docs/` | 14.7 KB | Source documentation or reproducible analysis scripts. |
| `scripts/` | 106.5 KB | Source documentation or reproducible analysis scripts. |

## Upload: Curated Paper-Ready Outputs

These are small summary artifacts suitable for a public GitHub repository.

| Path | Size | Why include |
| --- | ---: | --- |
| `outputs/paper_ready_results_methods.md` | 8.9 KB | Paper-ready summary/result artifact. |
| `outputs/paper_ready_main_results_table.csv` | 1.4 KB | Paper-ready summary/result artifact. |
| `outputs/paper_ready_paired_scenario_table.csv` | 842 B | Paper-ready summary/result artifact. |
| `outputs/scenario_aware_modeling_summary.md` | 4.0 KB | Paper-ready summary/result artifact. |
| `outputs/current_research_direction.md` | 4.7 KB | Paper-ready summary/result artifact. |
| `outputs/audit_quality_filter_120shards/audit_quality_filter_results_summary.md` | 2.9 KB | Paper-ready summary/result artifact. |
| `outputs/audit_freeway_av_proxy_120shards_50/expanded_manual_precision_summary.md` | 1.9 KB | Paper-ready summary/result artifact. |
| `outputs/scenario_aware_primary_120shards/scenario_aware_summary.md` | 3.8 KB | Paper-ready summary/result artifact. |
| `outputs/scenario_aware_manual_uncertain_excluded_120shards/scenario_aware_summary.md` | 3.9 KB | Paper-ready summary/result artifact. |
| `outputs/scenario_aware_auto_quality_filtered_120shards/scenario_aware_summary.md` | 3.8 KB | Paper-ready summary/result artifact. |

## Optional Upload

Include these only if you want the repository to be maximally reproducible without extra proto-generation steps. If you prefer a cleaner repo, document how to regenerate them instead.

| Path | Size | Note |
| --- | ---: | --- |
| `protos` | 46.5 KB | Waymo proto/parser support; verify licensing and attribution before public release. |
| `generated` | 61.8 KB | Waymo proto/parser support; verify licensing and attribution before public release. |
| `outputs/audit_freeway_av_proxy_120shards/manual_labeling_criteria.md` | 1.7 KB | Small audit metadata; does not include plot images. |
| `outputs/audit_freeway_av_proxy_120shards/manual_labeling_summary.md` | 1.1 KB | Small audit metadata; does not include plot images. |
| `outputs/audit_freeway_av_proxy_120shards_50/expanded_manual_labels.csv` | 29.6 KB | Small audit metadata; does not include plot images. |

## Do Not Upload

| Pattern/Path | Reason |
| --- | --- |
| `data/raw/` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `data/processed*/` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `*.tfrecord*` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `*.parquet` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `outputs/**/event_*.png` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `outputs/**/audit_contact_sheet*.png` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `outputs/**/figures/` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `outputs/**/following_events*.csv` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `outputs/**/following_observations*.csv` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `outputs/**/timestep_observations*.csv` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |
| `scripts/__pycache__/` | Raw Waymo data, large derived trajectory data, generated images, or local cache. |

## Recommended `git add` Command

Use explicit paths rather than `git add .` for the first commit:

```powershell
git add README.md .gitignore requirements.txt environment.yml download_waymo_sample_guide.md research_execution_plan.md docs scripts
git add outputs/paper_ready_results_methods.md outputs/paper_ready_main_results_table.csv outputs/paper_ready_paired_scenario_table.csv outputs/scenario_aware_modeling_summary.md outputs/current_research_direction.md
git add outputs/audit_quality_filter_120shards/audit_quality_filter_results_summary.md outputs/audit_freeway_av_proxy_120shards_50/expanded_manual_precision_summary.md
git add outputs/scenario_aware_primary_120shards/scenario_aware_summary.md outputs/scenario_aware_manual_uncertain_excluded_120shards/scenario_aware_summary.md outputs/scenario_aware_auto_quality_filtered_120shards/scenario_aware_summary.md
```

If including proto support:

```powershell
git add protos generated
```

## Pre-Commit Safety Check

Before committing, run:

```powershell
git status --short
git check-ignore -v data/raw/* data/processed_freeway_lane_120shards/following_observations.parquet
```

Confirm that no `data/raw`, `.tfrecord`, `.parquet`, event-level large CSV, or audit image files are staged.
