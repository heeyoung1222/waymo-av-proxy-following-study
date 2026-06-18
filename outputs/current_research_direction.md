# Current Research Direction

## Research question

Waymo Motion 데이터에서 `HV-following-AV-proxy` 상황을 추출하여, 사람이 운전하는 후행차가 AV로 추정되는 선행차를 따를 때 일반 `HV-following-HV` 추종 상황과 다른 주행 행태를 보이는지 검증한다.

## Why this direction

원본 논문은 AV 뒤를 따르는 수동차량이 더 보수적인 추종 특성을 보인다고 보고했다. 우리의 연구는 같은 질문을 시뮬레이션이 아니라 실제 궤적 데이터인 Waymo Motion에서 재현 가능한 방식으로 확인하는 데 초점을 둔다.

## Current analysis design

1. Waymo Motion TFRecord에서 차량 궤적과 차선 정보를 파싱한다.
2. lane projection 기반으로 같은 차선의 leader-follower 이벤트를 추출한다.
3. freeway-only 조건(`lane_type == 1`)으로 제한해 원 논문의 고속도로 조건과 최대한 맞춘다.
4. `HV-following-HV`와 `HV-following-AV-proxy`를 비교한다.
5. 수동 audit plot으로 AV-proxy 이벤트의 명백한 오탐 여부를 확인한다.
6. 수동 라벨을 이용해 uncertain 이벤트 제외 민감도 분석을 수행한다.

## Current evidence

120개 shard 기준 freeway-only 이벤트는 총 1,851개이며, 이 중 `HV-following-AV-proxy`는 121개다.

주요 결과는 다음과 같다.

| Finding | Current interpretation |
| --- | --- |
| mean time headway | AV-proxy 조건에서 더 긴 방향이지만 아직 통계적으로 강하지 않다. |
| mean spacing | AV-proxy 조건에서 더 큰 방향이지만 아직 통계적으로 강하지 않다. |
| std spacing | AV-proxy 조건에서 일관되게 더 크고 통계적으로 유의하다. |
| acceleration/deceleration | 원 논문처럼 명확한 완화 패턴은 아직 관찰되지 않는다. |

수동 라벨링 샘플 50개에서는 명백한 오탐이 없었다. 다만 strict accept는 28/50으로, 나머지 22개는 같은 차선 추종으로 볼 여지는 있으나 저속 queue, 약한 속도 결합, 큰 gap, segment-boundary artifact 때문에 uncertain으로 분류했다.

50개 audit 라벨을 반영해 uncertain 22개를 제외하면 AV-proxy 표본은 121개에서 99개로 줄어든다. 이때 `std_spacing` 증가는 +23.88%로 유지되지만 Welch p-value는 0.055로 약해진다. 따라서 spacing variability 증가는 주요 발견으로 유지하되, 최종 논문에서는 수동 audit 및 conservative sensitivity 결과를 함께 보고하는 것이 적절하다.

추가로 수동 audit에서 반복된 애매한 패턴을 자동 품질 플래그로 전환했다. 이 자동 필터는 AV-proxy 121개 중 61개를 제외하고 60개만 남기는 매우 보수적인 stress test다. 이 경우 `std_spacing` 방향은 여전히 +24.98%로 남지만 p-value는 0.171로 약해지고, `mean_spacing`은 오히려 -16.91%로 바뀐다. 따라서 평균 headway/spacing 증가를 원 논문처럼 강하게 주장하기는 어렵고, spacing variability 증가도 보수 필터에서는 민감하다는 점을 함께 보고해야 한다.

scenario-aware 분석도 추가했다. event-level OLS에 `scenario_id` cluster-robust standard error를 적용하면, primary 121개 표본에서 `std_spacing` 증가는 +27.25%, clustered p=0.009로 유지된다. 수동 uncertain 제외 99개 표본에서도 +23.88%, clustered p=0.043으로 남는다. 다만 자동 stress-test 60개 표본에서는 +24.98%, p=0.139로 통계적으로 약해진다.

같은 scenario 안에서 AV-proxy와 HV-HV 평균을 비교하는 paired scenario 분석에서는 primary 표본에서 `mean_time_headway`와 `std_spacing`이 증가하지만, 보수 필터를 적용할수록 약해진다. 따라서 최종 해석은 `std_spacing` 증가를 가장 중심에 두고, 평균 headway/spacing 효과는 robust하지 않다고 정리하는 것이 적절하다.

## Current working hypothesis

Waymo freeway-only 데이터에서는 AV-proxy를 따르는 HV가 평균적으로 훨씬 더 긴 headway나 spacing을 둔다고 강하게 말하기는 어렵다. 다만 AV-proxy 후행 상황에서 spacing variability가 커지는 패턴은 scenario-level dependence를 고려해도 가장 일관적으로 관찰된다. 이는 원 논문의 “더 보수적이고 안정적인 추종”과 완전히 같은 결론이라기보다는, 실제 데이터에서는 AV-proxy 주변 추종이 더 불균질하거나 전이적인 형태로 나타날 수 있음을 시사한다.

## Next step

다음 단계는 두 갈래다.

1. 원 논문과의 비교 문장을 세 단계 결과(primary, manual-audit sensitivity, automated stress test)로 재작성한다.
2. 현재 120-shard 결과를 논문용 results table과 methods paragraph 형식으로 정리한다.
