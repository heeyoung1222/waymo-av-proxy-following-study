# Expanded manual audit precision summary

Audit target: freeway-only `HV-following-AV-proxy` events from the 120-shard extraction.

## Sample design

The expanded audit set contains 50 events: 12 previously reviewed events plus 38 additional random draws from the remaining AV-proxy freeway-only candidates. Because 12 events are carried over from the earlier systematic audit, the full 50-event set should be treated as a practical precision audit rather than a perfectly random survey sample. The 38 newly drawn events provide the more representative expansion component.

## Label counts

| Label | Count | Share |
| --- | ---: | ---: |
| accept | 28 | 56.0% |
| uncertain | 22 | 44.0% |
| reject | 0 | 0.0% |

New random-draw subset only: accept 20, uncertain 18, reject 0, total 38.

## Precision estimates

| Estimate | Value | Wilson 95% CI | Interpretation |
| --- | ---: | ---: | --- |
| Strict acceptance rate | 56.0% | [42.3%, 68.8%] | Events clean enough to include without caveat. |
| Plausible-not-rejected rate | 100.0% | [92.9%, 100.0%] | Events with no confirmed false-positive evidence. |
| Confirmed false-positive rate | 0.0% | [0.0%, 7.1%] | Events manually judged as definite extraction errors. |

## Research-use decision

No confirmed false positives were found in the 50-event expanded audit. This supports keeping the full 121-event freeway-only AV-proxy sample for the primary analysis. However, the strict acceptance rate is only 56.0%, because many cases are same-lane plausible but behaviorally ambiguous, usually due to low-speed queueing, weak speed coupling, large gaps, or segment-boundary artifacts.

For final claims, report two analysis tracks:

1. Primary analysis: all 121 freeway-only AV-proxy events.
2. Conservative sensitivity analysis: exclude manually uncertain examples and later add automated filters for low-speed/weak-coupling cases.
