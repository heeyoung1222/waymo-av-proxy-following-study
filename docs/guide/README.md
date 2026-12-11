# Waymo AV-proxy 선행차에 대한 차량 추종 행동 자료 안내

[프로젝트 소개](../../README.md)

## 읽는 순서

1. 루트 README에서 프로젝트 목적과 현재 결과를 확인합니다.
2. 아래 링크에서 실제 근거 자료와 실행 진입점을 선택합니다.
3. 상세 설정과 과거 기록은 기존 문서를 참고합니다.

| 자료 | 설명 |
|---|---|
| [연구 결과와 방법](<../../outputs/paper_ready_results_methods.md>) | 연구 결과와 방법 |
| [주요 결과표](<../../outputs/paper_ready_main_results_table.csv>) | 주요 결과표 |
| [시나리오 군집 분석](<../../outputs/scenario_aware_primary_120shards/scenario_aware_summary.md>) | 시나리오 군집 분석 |
| [수동 검수](<../../outputs/audit_freeway_av_proxy_120shards_50/expanded_manual_precision_summary.md>) | 수동 검수 |
| [데이터 준비](<../../download_waymo_sample_guide.md>) | 데이터 준비 |
| [Conda 환경](<../../environment.yml>) | Conda 환경 |
| [외부 구성요소](<../../THIRD_PARTY_NOTICES.md>) | 외부 구성요소 |

## 파일 구성

| 위치 | 기존 파일 수 |
|---|---:|
| 루트 파일 | 6 |
| docs | 3 |
| generated | 8 |
| outputs | 10 |
| protos | 8 |
| scripts | 12 |

실행 코드와 데이터·결과의 기존 경로를 사용합니다. 문서 안내와 개발 이력은 docs/guide에 모았습니다. 폴더별 원본 파일은 위 링크에서 열 수 있습니다.

[기존 README의 상세 내용](history.md)에는 당시 설정과 실행 방법을 보존했습니다. 현재 파일 구성과 다른 과거 상태는 루트 README 및 직접 연결된 자료와 함께 확인합니다.
