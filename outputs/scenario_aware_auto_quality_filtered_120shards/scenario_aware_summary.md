# Scenario-aware analysis: auto_quality_clean_60

## Sample counts

| case_type             |   events |   scenarios |
|:----------------------|---------:|------------:|
| HV-following-AV-proxy |       60 |          52 |
| HV-following-HV       |     1730 |         135 |

## Event-level OLS with scenario-clustered SE

Model: metric = intercept + AV_proxy_indicator. Standard errors are clustered by `scenario_id`.

| metric                   |   case_a_n |   case_b_n |   scenario_n | relative_change_percent   | cluster_relative_ci   |   cluster_p |
|:-------------------------|-----------:|-----------:|-------------:|:--------------------------|:----------------------|------------:|
| mean_time_headway        |         60 |       1730 |          135 | -9.43%                    | [-20.80%, +1.94%]     |     0.1034  |
| mean_spacing             |         60 |       1730 |          135 | -16.91%                   | [-29.85%, -3.97%]     |     0.01081 |
| std_spacing              |         60 |       1730 |          135 | +24.98%                   | [-8.22%, +58.18%]     |     0.1391  |
| p95_acceleration_smooth  |         60 |       1717 |          135 | -7.50%                    | [-19.32%, +4.33%]     |     0.212   |
| mean_deceleration_smooth |         60 |       1725 |          135 | +8.12%                    | [-6.92%, +23.17%]     |     0.2874  |

## Paired within-scenario comparison

This table uses only scenarios that contain both `HV-following-AV-proxy` and `HV-following-HV` events. Each scenario contributes one case mean per group.

| metric                   |   paired_scenario_n | mean_relative_change_percent   | bootstrap_relative_ci   |   paired_t_p |   wilcoxon_p |
|:-------------------------|--------------------:|:-------------------------------|:------------------------|-------------:|-------------:|
| mean_time_headway        |                  52 | -3.82%                         | [-14.86%, +8.62%]       |     0.3706   |    0.2023    |
| mean_spacing             |                  52 | -18.95%                        | [-30.10%, -6.46%]       |     0.003083 |    0.0001572 |
| std_spacing              |                  52 | +10.49%                        | [-10.99%, +34.50%]      |     0.2725   |    0.9637    |
| p95_acceleration_smooth  |                  52 | -3.48%                         | [-16.76%, +12.08%]      |     0.1015   |    0.08688   |
| mean_deceleration_smooth |                  52 | -9.11%                         | [-18.71%, +1.11%]       |     0.07171  |    0.04136   |

## Scenario-level unpaired comparison

This table first averages events within each scenario and case type, then compares scenario means.

| metric                   |   case_a_scenario_n |   case_b_scenario_n | relative_change_percent   | bootstrap_ci       |   welch_p |
|:-------------------------|--------------------:|--------------------:|:--------------------------|:-------------------|----------:|
| mean_time_headway        |                  52 |                 135 | -2.17%                    | [-15.26%, +11.41%] | 0.7568    |
| mean_spacing             |                  52 |                 135 | -26.24%                   | [-38.73%, -11.79%] | 0.0006452 |
| std_spacing              |                  52 |                 135 | +4.87%                    | [-27.33%, +42.88%] | 0.785     |
| p95_acceleration_smooth  |                  52 |                 135 | -9.09%                    | [-21.91%, +5.73%]  | 0.2269    |
| mean_deceleration_smooth |                  52 |                 135 | -3.97%                    | [-19.51%, +14.68%] | 0.663     |

## Interpretation note

The clustered event-level model preserves event counts while correcting the standard error for repeated events within the same scenario. The paired scenario analysis is stricter because it only uses scenarios where both comparison groups occur.
