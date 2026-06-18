# Scenario-aware analysis: primary_all_121

## Sample counts

| case_type             |   events |   scenarios |
|:----------------------|---------:|------------:|
| HV-following-AV-proxy |      121 |          99 |
| HV-following-HV       |     1730 |         135 |

## Event-level OLS with scenario-clustered SE

Model: metric = intercept + AV_proxy_indicator. Standard errors are clustered by `scenario_id`.

| metric                   |   case_a_n |   case_b_n |   scenario_n | relative_change_percent   | cluster_relative_ci   |   cluster_p |
|:-------------------------|-----------:|-----------:|-------------:|:--------------------------|:----------------------|------------:|
| mean_time_headway        |        121 |       1730 |          137 | +7.02%                    | [-2.90%, +16.94%]     |    0.1637   |
| mean_spacing             |        121 |       1730 |          137 | +5.05%                    | [-6.06%, +16.15%]     |    0.3704   |
| std_spacing              |        121 |       1730 |          137 | +27.25%                   | [+6.78%, +47.72%]     |    0.009452 |
| p95_acceleration_smooth  |        121 |       1717 |          137 | +1.99%                    | [-9.44%, +13.41%]     |    0.7313   |
| mean_deceleration_smooth |        120 |       1725 |          137 | -1.00%                    | [-10.65%, +8.66%]     |    0.8386   |

## Paired within-scenario comparison

This table uses only scenarios that contain both `HV-following-AV-proxy` and `HV-following-HV` events. Each scenario contributes one case mean per group.

| metric                   |   paired_scenario_n | mean_relative_change_percent   | bootstrap_relative_ci   |   paired_t_p |   wilcoxon_p |
|:-------------------------|--------------------:|:-------------------------------|:------------------------|-------------:|-------------:|
| mean_time_headway        |                  97 | +14.33%                        | [+4.94%, +23.99%]       |     0.005328 |      0.01284 |
| mean_spacing             |                  97 | -4.34%                         | [-14.08%, +6.52%]       |     0.1884   |      0.01747 |
| std_spacing              |                  97 | +25.89%                        | [+5.70%, +48.63%]       |     0.0222   |      0.1676  |
| p95_acceleration_smooth  |                  97 | +15.08%                        | [-0.63%, +32.66%]       |     0.6864   |      0.6361  |
| mean_deceleration_smooth |                  97 | -3.22%                         | [-12.73%, +7.69%]       |     0.171    |      0.02804 |

## Scenario-level unpaired comparison

This table first averages events within each scenario and case type, then compares scenario means.

| metric                   |   case_a_scenario_n |   case_b_scenario_n | relative_change_percent   | bootstrap_ci       |   welch_p |
|:-------------------------|--------------------:|--------------------:|:--------------------------|:-------------------|----------:|
| mean_time_headway        |                  99 |                 135 | +14.78%                   | [+1.66%, +28.45%]  |   0.02628 |
| mean_spacing             |                  99 |                 135 | -7.36%                    | [-19.12%, +5.77%]  |   0.2675  |
| std_spacing              |                  99 |                 135 | +7.81%                    | [-15.51%, +36.01%] |   0.5322  |
| p95_acceleration_smooth  |                  99 |                 135 | +1.38%                    | [-12.89%, +18.54%] |   0.855   |
| mean_deceleration_smooth |                  99 |                 135 | -10.66%                   | [-23.12%, +3.13%]  |   0.1266  |

## Interpretation note

The clustered event-level model preserves event counts while correcting the standard error for repeated events within the same scenario. The paired scenario analysis is stricter because it only uses scenarios where both comparison groups occur.
