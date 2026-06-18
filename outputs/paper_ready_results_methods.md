# Paper-Ready Methods and Results Draft

## Methods Paragraph

We analyzed 120 TFRecord shards from the Waymo Open Motion Dataset to compare freeway car-following behavior in two conditions: human-driven vehicles following the Waymo self-driving car/ego vehicle (`HV-following-AV-proxy`) and human-driven vehicles following other human-driven vehicles (`HV-following-HV`). Because the dataset does not provide a general label for all autonomous vehicles in the scene, the Waymo SDC/ego track was used as an AV proxy; all interpretations therefore refer to AV-proxy following rather than directly observed interactions with arbitrary AVs. Vehicle states were parsed from the Waymo scenario protocol buffers, projected onto map lane polylines, and matched into leader-follower pairs on the same lane. The analysis was restricted to freeway lanes (`lane_type == 1`). Following observations were retained when follower speed was at least 2 m/s, spacing was between 3 and 80 m, time headway was between 0.3 and 6.0 s, lateral distance from the lane was within 1.5 m, and heading deviation from the lane direction was within 15 degrees. Consecutive observations with the same scenario, leader, follower, and lane were aggregated into events when the segment duration was at least 5 s and temporal gaps did not exceed 0.25 s. Event-level outcomes included mean time headway, mean spacing, spacing standard deviation, smoothed follower acceleration, smoothed follower deceleration, and minimum time-to-collision. Speed was smoothed using a centered rolling window of seven time steps before deriving smoothed acceleration metrics.

To assess extraction precision, we manually audited 50 freeway `HV-following-AV-proxy` events using speed profiles, spacing/headway traces, smoothed acceleration, and XY trajectories. Events were labeled as `accept`, `uncertain`, or `reject`. No confirmed false positives were observed in the 50-event audit, although 22 events were classified as behaviorally uncertain due to low-speed queueing, weak leader-follower speed coupling, large gaps, or segment-boundary artifacts. We therefore report three analysis tiers: the primary freeway-only sample, a manual-audit sensitivity sample excluding the manually uncertain audited events, and an automated stress-test sample excluding AV-proxy events flagged by audit-informed quality rules. Primary inference used event-level OLS models with `scenario_id`-clustered standard errors to account for repeated events within the same Waymo scenario. As an additional scenario-level check, we compared within-scenario mean outcomes for scenarios containing both `HV-following-AV-proxy` and `HV-following-HV` events.

## Sample Summary

| Analysis tier | Total events | HV-HV events | AV-proxy events | Scenario count | Purpose |
| --- | ---: | ---: | ---: | ---: | --- |
| Primary freeway-only | 1,851 | 1,730 | 121 | 137 | Main estimate |
| Manual-audit sensitivity | 1,829 | 1,730 | 99 | 137 | Excludes 22 manually uncertain audited AV-proxy events |
| Automated stress test | 1,790 | 1,730 | 60 | 135 | Strict audit-informed conservative filter |

## Main Results Table

Event-level OLS estimates compare `HV-following-AV-proxy` against `HV-following-HV`. Standard errors are clustered by `scenario_id`.

| Analysis tier | Outcome | AV-proxy relative change | Clustered 95% CI | Clustered p-value | Interpretation |
| --- | --- | ---: | ---: | ---: | --- |
| Primary freeway-only | Mean time headway | +7.02% | [-2.90%, +16.94%] | 0.164 | Directionally higher, not statistically robust |
| Primary freeway-only | Mean spacing | +5.05% | [-6.06%, +16.15%] | 0.370 | Not statistically robust |
| Primary freeway-only | Spacing variability (`std_spacing`) | +27.25% | [+6.78%, +47.72%] | 0.009 | Main robust signal |
| Primary freeway-only | 95th-percentile smoothed acceleration | +1.99% | [-9.44%, +13.41%] | 0.731 | No stable effect |
| Primary freeway-only | Mean smoothed deceleration | -1.00% | [-10.65%, +8.66%] | 0.839 | No stable effect |
| Manual-audit sensitivity | Mean time headway | +3.23% | [-7.71%, +14.17%] | 0.560 | Effect weakens after manual uncertainty exclusion |
| Manual-audit sensitivity | Mean spacing | +5.04% | [-8.02%, +18.10%] | 0.447 | Not statistically robust |
| Manual-audit sensitivity | Spacing variability (`std_spacing`) | +23.88% | [+0.72%, +47.05%] | 0.043 | Positive signal remains, but weaker |
| Automated stress test | Mean time headway | -9.43% | [-20.80%, +1.94%] | 0.103 | Reverses under strict filtering |
| Automated stress test | Mean spacing | -16.91% | [-29.85%, -3.97%] | 0.011 | Sensitive to large-gap/weak-coupling events |
| Automated stress test | Spacing variability (`std_spacing`) | +24.98% | [-8.22%, +58.18%] | 0.139 | Direction remains positive, but not significant |

## Scenario-Level Robustness Table

Paired scenario estimates use only scenarios containing both `HV-following-AV-proxy` and `HV-following-HV` events. Each scenario contributes one mean value per condition.

| Analysis tier | Outcome | Paired scenario count | Mean within-scenario relative change | Bootstrap 95% CI | Paired t-test p-value |
| --- | --- | ---: | ---: | ---: | ---: |
| Primary freeway-only | Mean time headway | 97 | +14.33% | [+4.94%, +23.99%] | 0.005 |
| Primary freeway-only | Mean spacing | 97 | -4.34% | [-14.08%, +6.52%] | 0.188 |
| Primary freeway-only | Spacing variability (`std_spacing`) | 97 | +25.89% | [+5.70%, +48.63%] | 0.022 |
| Manual-audit sensitivity | Mean time headway | 84 | +11.44% | [+1.12%, +22.12%] | 0.059 |
| Manual-audit sensitivity | Mean spacing | 84 | -2.83% | [-13.71%, +9.26%] | 0.288 |
| Manual-audit sensitivity | Spacing variability (`std_spacing`) | 84 | +24.24% | [+1.98%, +50.42%] | 0.087 |
| Automated stress test | Mean time headway | 52 | -3.82% | [-14.86%, +8.62%] | 0.371 |
| Automated stress test | Mean spacing | 52 | -18.95% | [-30.10%, -6.46%] | 0.003 |
| Automated stress test | Spacing variability (`std_spacing`) | 52 | +10.49% | [-10.99%, +34.50%] | 0.273 |

## Results Paragraph

In the primary freeway-only sample, `HV-following-AV-proxy` events showed higher spacing variability than `HV-following-HV` events. In the event-level model with scenario-clustered standard errors, the AV-proxy coefficient for spacing standard deviation corresponded to a +27.25% relative increase (95% CI: +6.78% to +47.72%, p = 0.009). This result remained directionally consistent and statistically significant after excluding manually uncertain audited AV-proxy events (+23.88%, 95% CI: +0.72% to +47.05%, p = 0.043), although it weakened under the stricter automated quality-filter stress test (+24.98%, 95% CI: -8.22% to +58.18%, p = 0.139). The paired within-scenario analysis produced a similar pattern in the primary sample, with AV-proxy following associated with +25.89% higher spacing variability (95% CI: +5.70% to +48.63%, p = 0.022).

Mean time headway and mean spacing were less robust. Mean time headway was directionally higher in the primary event-level model (+7.02%) but was not statistically significant after clustering by scenario (p = 0.164), and the effect weakened after manual uncertainty exclusion. Mean spacing was also not robust in the primary or manual-audit sensitivity analyses and reversed under the automated stress-test filter. Acceleration and deceleration metrics did not show stable differences across analysis tiers. Overall, the Waymo freeway-only AV-proxy sample does not provide strong evidence for a direct replication of the source paper's average headway or average spacing increase. The most consistent finding is instead that HVs following AV-proxy leaders exhibit greater spacing variability, although this signal is sensitive to conservative filtering of behaviorally ambiguous events.

## Concise Conclusion for Manuscript

The results suggest that AV-proxy following in the Waymo freeway sample is associated less with a robust increase in average following distance and more with increased variability in spacing. This distinction is important because it differs from a simple interpretation that human drivers uniformly adopt more conservative car-following behavior behind AVs. Instead, the observed AV-proxy following behavior appears more heterogeneous and sensitive to event-definition choices.

## Korean Interpretation

논문식으로 가장 안전한 결론은 다음과 같다.

> Waymo freeway-only 데이터에서 AV-proxy 선행차를 따르는 HV는 HV 선행차를 따르는 경우보다 평균 headway나 평균 spacing이 일관되게 증가한다고 보기 어렵다. 그러나 spacing variability는 primary 분석과 scenario-clustered 분석에서 가장 일관적으로 증가한다. 이 효과는 수동 audit 기반 보수 분석에서도 방향과 유의성이 대체로 유지되지만, 매우 강한 자동 stress-test 필터에서는 약해진다.

따라서 원 논문과의 관계는 “완전 재현”이 아니라 “평균 추종거리 증가는 재현되지 않았지만, AV-proxy 주변에서 더 불균질한 추종 패턴이 관찰된다”로 정리하는 것이 적절하다.
