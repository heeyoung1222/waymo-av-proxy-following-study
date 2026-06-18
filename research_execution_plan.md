# 연구 진행 방법

## 1. 연구 질문 확정

본 연구의 핵심 질문은 다음과 같다.

> 실제 AV 주행자료에서도 AV를 선행차량으로 둔 후행 수동차량은 일반 수동차량을 따를 때보다 더 긴 차두시간과 더 완만한 가감속 특성을 보이는가?

원논문에서 검증할 기준값은 다음과 같다.

| 지표 | 원논문 결과 |
|---|---:|
| 평균 차두시간 | +13.90% |
| 최대가속도 | -44.45% |
| 평균감속도 | -4.89% |
| 수정 IDM T | 1.8 s |
| 수정 IDM a | 0.41 m/s2 |
| 수정 IDM b | 1.59 m/s2 |

## 2. 데이터 확보

1순위 데이터는 Waymo Open Motion Dataset이다. 먼저 전체 데이터를 받기보다 validation 또는 training shard 중 일부만 받아서 파이프라인을 검증한다.

초기 목표는 다음과 같다.

| 단계 | 목표 |
|---|---|
| 샘플 단계 | 10-50개 scenario에서 이벤트 추출 가능 여부 확인 |
| 파일럿 단계 | 500-1,000개 scenario에서 Case A/B 이벤트 수와 분포 확인 |
| 본 분석 | 가능한 범위 내에서 충분한 scenario로 통계 검정 수행 |

주의할 점은 Waymo의 `sdc_track_index`를 AV proxy로 사용하지만, 데이터가 수동/자율 operation을 명확히 구분하지 않는다는 것이다. 따라서 논문에서는 "Waymo SDC/ego vehicle" 또는 "AV proxy"라고 표현하는 것이 안전하다.

## 3. 이벤트 추출

분석 단위는 차량추종 이벤트이다. 한 이벤트는 동일 leader-follower pair가 같은 차로에서 5초 이상 유지되는 구간으로 정의한다.

추출 흐름은 다음과 같다.

1. Waymo scenario proto를 읽는다.
2. vehicle track만 추출한다.
3. 각 차량 위치를 lane centerline에 투영한다.
4. 동일 lane에서 앞뒤 차량을 찾는다.
5. 가장 가까운 전방 차량을 leader로 지정한다.
6. spacing, time headway, relative speed, acceleration을 계산한다.
7. 동일 leader-follower pair가 연속 유지되는 구간을 event로 묶는다.
8. Case A와 Case B를 구분한다.

Case 정의:

| Case | 정의 |
|---|---|
| Case A | leader가 Waymo SDC이고 follower가 주변 차량 |
| Case B | leader와 follower가 모두 주변 차량 |

## 4. 품질 확인

이벤트를 뽑은 직후에는 통계 분석으로 바로 가지 말고, 반드시 품질 확인을 먼저 한다.

확인할 항목:

| 확인 항목 | 이유 |
|---|---|
| Case A/B 이벤트 수 | 비교 가능한 표본인지 확인 |
| event duration 분포 | 너무 짧은 이벤트가 많은지 확인 |
| spacing 분포 | 비현실적인 거리값 제거 |
| time headway 분포 | 저속/정지로 인한 이상값 확인 |
| speed/acceleration plot | 차분 가속도의 노이즈 확인 |
| lane projection 시각화 | leader-follower 매칭 오류 확인 |

## 5. 기술통계 및 통계검정

이벤트 단위 집계값을 사용하여 Case A와 Case B를 비교한다.

주요 비교 변수:

| 변수 | 해석 |
|---|---|
| mean_time_headway | 평균 차두시간 |
| max_acceleration | 최대가속도 |
| mean_deceleration | 평균감속도 |
| std_speed_f | 속도 변동성 |
| std_spacing | spacing 변동성 |
| min_ttc | 최소 TTC |

분석 순서:

1. 평균, 표준편차, 중앙값, IQR 계산
2. boxplot/histogram으로 분포 확인
3. 정규성이 약하면 Mann-Whitney U test 사용
4. Welch t-test도 함께 보고해 원논문과 비교 가능성 확보
5. 효과크기 Cohen's d 또는 Cliff's delta 계산
6. scenario 단위 반복 관측을 고려해 mixed-effects model을 후속 분석으로 적용

## 6. IDM 파라미터 검증

원논문 방식과 동일하게 상대변화율을 계산한다.

```text
RV_x = (CaseA_x - CaseB_x) / CaseB_x * 100
```

여기서 `x`는 평균 차두시간, 최대가속도, 평균감속도이다.

그 다음 기존 IDM typical parameter에 상대변화율을 적용한다.

```text
T_modified = T_typical * (1 + RV_T / 100)
a_modified = a_typical * (1 + RV_a / 100)
b_modified = b_typical * (1 + RV_b / 100)
```

결과 표는 다음 형태로 작성한다.

| 지표 | 원논문 RV | 실제 데이터 RV | 방향 일치 여부 |
|---|---:|---:|---|
| 평균 차두시간 | +13.90% | TBD | TBD |
| 최대가속도 | -44.45% | TBD | TBD |
| 평균감속도 | -4.89% | TBD | TBD |

## 7. 논문/보고서 구성

최종 보고서는 다음 구조가 좋다.

1. 서론: AV-MV 혼합교통과 실제 데이터 검증 필요성
2. 선행연구: 원논문, Waymo 기반 driving behavior 연구, IDM calibration 연구
3. 데이터: Waymo Motion Dataset, SDC proxy 가정, 한계
4. 방법론: 이벤트 추출, 변수 정의, Case A/B 비교
5. 결과: 주행행태 비교, 통계검정, IDM 파라미터 검증
6. 논의: 원논문 결과와 일치/불일치 이유
7. 결론: 실제 데이터 기반 시뮬레이션 파라미터 보정의 필요성

## 8. 지금 당장 해야 할 일

1. Waymo Open Motion Dataset에서 작은 TFRecord 샘플을 확보한다.
2. `data/raw/`에 파일을 넣는다.
3. `extract_following_events.py`를 10-20개 scenario에 대해 실행한다.
4. Case A 이벤트가 충분히 추출되는지 확인한다.
5. 이벤트 시각화로 leader-follower 매칭이 맞는지 검수한다.
