# Waymo AV-proxy 선행차에 대한 차량 추종 행동

Waymo 자율주행 수집 차량을 앞차로 따라가는 경우와 일반 주변 차량을 따라가는 경우의 고속도로 추종 행동을 비교하는 관찰 연구입니다.

[자료 안내](docs/guide/README.md) · [기존 상세 문서와 개발 이력](docs/guide/history.md)

## 프로젝트 요약

| 항목 | 내용 |
|---|---|
| 데이터 | Waymo Open Motion Dataset, 현재 분석 120개 shard |
| 집단 | HV-following-AV-proxy와 HV-following-HV |
| 핵심 결과 | 평균 간격·시간차의 증가보다 간격 변동성 증가가 더 일관된 신호 |
| 해석 | Waymo ego를 AV 대리 지표로 사용하며 인과 효과로 단정하지 않음 |

## 주요 결과

| 결과 변수 | AV-proxy 상대 변화 | 군집 95% 구간 | p-value |
|---|---:|---|---:|
| 평균 시간차 | +7.02% | −2.90%~+16.94% | 0.164 |
| 평균 간격 | +5.05% | −6.06%~+16.15% | 0.370 |
| 간격 변동성 | +27.25% | +6.78%~+47.72% | 0.009 |

시나리오 단위 의존성을 고려한 기존 분석의 요약입니다. 평균 간격 증가를 확정하는 결과로 읽을 수는 없습니다.

## 분석 흐름

1. TFRecord에서 차선 기반 추종 이벤트를 추출합니다.
2. 고속도로 조건을 적용하고 이벤트별 지표를 계산합니다.
3. 시나리오 군집 및 같은 시나리오 안의 비교를 수행합니다.
4. 수동 검수와 품질 조건을 바꿔 결과의 민감도를 확인합니다.

## 재현과 한계

Waymo 이용 조건을 수락하고 원본 TFRecord를 별도로 내려받습니다. 환경 설치와 기존 재현 명령은 문서 폴더에서 확인합니다. Waymo ego는 모든 자율주행차를 나타내는 레이블이 아니며, 뒤차 운전자가 앞차를 자율주행차로 인식했는지는 알 수 없습니다.

## 자료와 코드

| 바로가기 | 용도 |
|---|---|
| [outputs/paper_ready_results_methods.md](<outputs/paper_ready_results_methods.md>) | 연구 결과와 방법 |
| [outputs/paper_ready_main_results_table.csv](<outputs/paper_ready_main_results_table.csv>) | 주요 결과표 |
| [outputs/scenario_aware_primary_120shards/scenario_aware_summary.md](<outputs/scenario_aware_primary_120shards/scenario_aware_summary.md>) | 시나리오 군집 분석 |
| [outputs/audit_freeway_av_proxy_120shards_50/expanded_manual_precision_summary.md](<outputs/audit_freeway_av_proxy_120shards_50/expanded_manual_precision_summary.md>) | 수동 검수 |
| [download_waymo_sample_guide.md](<download_waymo_sample_guide.md>) | 데이터 준비 |
| [environment.yml](<environment.yml>) | Conda 환경 |
| [THIRD_PARTY_NOTICES.md](<THIRD_PARTY_NOTICES.md>) | 외부 구성요소 |
