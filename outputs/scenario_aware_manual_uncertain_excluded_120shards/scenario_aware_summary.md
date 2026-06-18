# Scenario-aware analysis: manual_uncertain_excluded_99

## Sample counts

| case_type             |   events |   scenarios |
|:----------------------|---------:|------------:|
| HV-following-AV-proxy |       99 |          86 |
| HV-following-HV       |     1730 |         135 |

## Event-level OLS with scenario-clustered SE

Model: metric = intercept + AV_proxy_indicator. Standard errors are clustered by `scenario_id`.

| metric                   |   case_a_n |   case_b_n |   scenario_n | relative_change_percent   | cluster_relative_ci   |   cluster_p |
|:-------------------------|-----------:|-----------:|-------------:|:--------------------------|:----------------------|------------:|
| mean_time_headway        |         99 |       1730 |          137 | +3.23%                    | [-7.71%, +14.17%]     |     0.56    |
| mean_spacing             |         99 |       1730 |          137 | +5.04%                    | [-8.02%, +18.10%]     |     0.4468  |
| std_spacing              |         99 |       1730 |          137 | +23.88%                   | [+0.72%, +47.05%]     |     0.04342 |
| p95_acceleration_smooth  |         99 |       1717 |          137 | +0.17%                    | [-11.80%, +12.13%]    |     0.9779  |
| mean_deceleration_smooth |         99 |       1725 |          137 | +4.13%                    | [-6.90%, +15.17%]     |     0.46    |

## Paired within-scenario comparison

This table uses only scenarios that contain both `HV-following-AV-proxy` and `HV-following-HV` events. Each scenario contributes one case mean per group.

| metric                   |   paired_scenario_n | mean_relative_change_percent   | bootstrap_relative_ci   |   paired_t_p |   wilcoxon_p |
|:-------------------------|--------------------:|:-------------------------------|:------------------------|-------------:|-------------:|
| mean_time_headway        |                  84 | +11.44%                        | [+1.12%, +22.12%]       |      0.05907 |      0.09983 |
| mean_spacing             |                  84 | -2.83%                         | [-13.71%, +9.26%]       |      0.2876  |      0.04244 |
| std_spacing              |                  84 | +24.24%                        | [+1.98%, +50.42%]       |      0.08726 |      0.5092  |
| p95_acceleration_smooth  |                  84 | +14.66%                        | [-2.61%, +34.35%]       |      0.7964  |      0.5772  |
| mean_deceleration_smooth |                  84 | -0.15%                         | [-11.06%, +11.92%]      |      0.4906  |      0.1587  |

## Scenario-level unpaired comparison

This table first averages events within each scenario and case type, then compares scenario means.

| metric                   |   case_a_scenario_n |   case_b_scenario_n | relative_change_percent   | bootstrap_ci       |   welch_p |
|:-------------------------|--------------------:|--------------------:|:--------------------------|:-------------------|----------:|
| mean_time_headway        |                  86 |                 135 | +9.67%                    | [-3.68%, +23.99%]  |    0.1596 |
| mean_spacing             |                  86 |                 135 | -6.72%                    | [-20.13%, +7.85%]  |    0.3508 |
| std_spacing              |                  86 |                 135 | +5.01%                    | [-18.54%, +32.73%] |    0.7026 |
| p95_acceleration_smooth  |                  86 |                 135 | -1.27%                    | [-15.09%, +15.15%] |    0.8665 |
| mean_deceleration_smooth |                  86 |                 135 | -6.29%                    | [-19.84%, +8.26%]  |    0.3973 |

## Interpretation note

The clustered event-level model preserves event counts while correcting the standard error for repeated events within the same scenario. The paired scenario analysis is stricter because it only uses scenarios where both comparison groups occur.
