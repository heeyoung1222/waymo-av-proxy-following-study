# Waymo Motion TFRecord 샘플 확보 가이드

## 현재 상태

공식 Waymo 다운로드 페이지는 Google 로그인 및 라이선스 동의가 필요하다. Codex가 사용자 계정으로 로그인하거나 라이선스에 대신 동의할 수 없기 때문에, 로컬에서 직접 다운로드는 완료하지 못했다.

확인된 사항:

- Waymo Motion Dataset은 sharded TFRecord 형식으로 제공된다.
- 데이터는 `Scenario` protocol buffer와 `tf.Example` 두 형식이 있다.
- 본 연구에는 지도와 track 구조를 그대로 쓰기 쉬운 `Scenario` proto 형식이 적합하다.
- 공식 다운로드 페이지는 Google 계정 로그인을 요구한다.
- 공개 GCS URL 직접 접근은 403 Forbidden으로 차단된다.

## 받아야 할 파일

처음에는 작은 training shard 1개만 받으면 된다.

추천 파일명:

```text
training_20s.tfrecord-00000-of-01000
```

또는 validation shard 1개:

```text
validation.tfrecord-00000-of-00150
```

training shard 0번은 약 78 MiB로, validation shard 0번 약 261 MiB보다 작아서 파일럿 분석에 쓰기 좋다.

## 방법 1. Waymo 웹사이트에서 직접 다운로드

1. https://waymo.com/open/download/ 접속
2. Google 계정으로 로그인
3. Non-commercial license에 동의
4. Motion Dataset 선택
5. Scenario proto 형식 선택
6. validation split에서 아래 파일 1개 다운로드

`validation.tfrecord-00000-of-00150`

7. 파일을 아래 폴더로 이동

```text
C:\Users\jungheeyoung\Desktop\AV_MV_following_study\data\raw
```

## 방법 2. Google Cloud SDK 사용

Google Cloud SDK와 `gsutil`이 설치되어 있고, Waymo 라이선스 동의가 완료된 계정으로 인증되어 있다면 아래 명령을 사용할 수 있다.

```powershell
gcloud auth login
gsutil cp gs://waymo_open_dataset_motion_v_1_0_0/uncompressed/scenario/validation/uncompressed_scenario_validation_validation.tfrecord-00000-of-00150 C:\Users\jungheeyoung\Desktop\AV_MV_following_study\data\raw\
```

403 Forbidden이 나오면 아직 Waymo 다운로드 권한이 계정에 연결되지 않은 것이다. 이 경우 웹사이트에서 로그인 및 라이선스 동의를 먼저 완료해야 한다.

Motion v1.2 기준 권장 명령은 다음과 같다.

```powershell
gsutil cp gs://waymo_open_dataset_motion_v_1_2_0/uncompressed/scenario/validation/validation.tfrecord-00000-of-00150 C:\Users\jungheeyoung\Desktop\AV_MV_following_study\data\raw\
```

프로젝트에 포함된 PowerShell helper를 사용할 수도 있다.

```powershell
cd C:\Users\jungheeyoung\Desktop\AV_MV_following_study
powershell -ExecutionPolicy Bypass -File scripts\download_waymo_sample.ps1
```

Google Cloud SDK가 없다면 먼저 설치한다.

```powershell
winget install --id Google.CloudSDK -e
```

## 방법 3. Google Colab 사용

Windows에서 Waymo 패키지 설치가 어려우면 Colab에서 다운로드와 전처리를 먼저 수행할 수 있다.

Colab에서:

```python
from google.colab import auth
auth.authenticate_user()
```

그 다음:

```python
!gsutil cp gs://waymo_open_dataset_motion_v_1_0_0/uncompressed/scenario/validation/uncompressed_scenario_validation_validation.tfrecord-00000-of-00150 /content/
```

다운로드가 성공하면 파일을 Google Drive 또는 로컬 PC로 내려받아 `data/raw/`에 넣는다.

## 다운로드 후 검증

파일을 `data/raw/`에 넣은 뒤:

```powershell
cd C:\Users\jungheeyoung\Desktop\AV_MV_following_study
python scripts\check_waymo_tfrecord.py --input "data/raw/*.tfrecord*"
```

정상 파일이면 파일 크기와 TFRecord record count가 출력된다.

## 그 다음 분석 실행

```powershell
python scripts\extract_following_events.py --input "data/raw/*.tfrecord*" --output-dir "data/processed" --max-scenarios 20
```

정상 실행 후 아래 파일들이 생성된다.

```text
data/processed/timestep_observations.parquet
data/processed/following_observations.parquet
data/processed/following_events.csv
data/processed/idm_relative_change_summary.csv
```

## 참고 링크

- Waymo Open Dataset download: https://waymo.com/open/download/
- Motion Dataset documentation: https://waymo.com/open/data/motion/
- Scenario proto definition: https://github.com/waymo-research/waymo-open-dataset/blob/master/src/waymo_open_dataset/protos/scenario.proto
- Waymo Open Dataset GitHub: https://github.com/waymo-research/waymo-open-dataset
