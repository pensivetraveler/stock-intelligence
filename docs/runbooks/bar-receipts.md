# 1분봉 수신 원장 읽기 (ADR 0070)

파일은 시세 저장소 폴더의 `bar_receipts.sqlite3`이다(`SIW_MARKET_DATA_DIR`, 없으면 `SIW_DATA_DIR`). 읽기 전용으로 연다.

```python
sqlite3.connect(f"file:{path}?mode=ro", uri=True)
```

`PRAGMA user_version`이 1이 아니면 읽기를 중단한다.

## 표

| 이름           | 한 행           | 주요 열                                                                                                             |
| -------------- | --------------- | ------------------------------------------------------------------------------------------------------------------- |
| `ledger`       | 원장            | `created_utc_ns`: 이 시각 이전 수신은 기록이 없다                                                                   |
| `requests`     | 공급원 요청 1회 | `request_id`, `previous_request_id`(같은 구간의 앞 요청), `origin`, `process_run_id`, 요청 구간, `requested_*_ns`   |
| `responses`    | HTTP 응답 1개   | `sent_*_ns`, `received_*_ns`(본문을 다 받은 시각), `http_status`, `body_sha256`, `body_bytes`, `error_type`         |
| `outcomes`     | 단계 완료       | `verified`, `stored`, `failed`와 시각, `unchanged_runs`, `mode_counts`                                              |
| `bars`         | 분봉의 새 판본  | `version_id`, `version_no`, `previous_version_id`, `change`, `mode`, `mode_reason`, OHLCV, `is_final`, `bar_sha256` |
| `bar_arrivals` | 위를 합친 뷰    | `received_utc_ns`, `verified_utc_ns`, `stored_utc_ns`, `usable`                                                     |

- `origin`: `api`, `fill-candidates`, `backfill`, `unspecified`(이름을 대지 않은 호출, 지금은 모의투자).
- `bar_arrivals.received_*_ns`는 그 요청의 **마지막 성공 페이지 본문을 다 받은 시각**이며, 각 봉 수신 시각의 상한이다. 페이지가 여럿이면 앞 페이지의 봉은 더 일찍 왔을 수 있다. 페이지별 시각은 `responses`에 있고, 어느 봉이 어느 페이지에 있었는지는 기록하지 않는다.
- `body_sha256`은 압축을 푼 HTTP 본문의 해시다. 본문은 보관하지 않는다.
- `bar_sha256`은 `source_id`, `instrument_id`, `interval_start_utc`, `open`, `high`, `low`, `close`, `volume`을 키 정렬·공백 없는 JSON으로 만든 SHA-256이다. 숫자는 끝의 0을 뗀 문자열이다(`450.10` → `450.1`).
- `unchanged_runs`는 `[[요청 시작부터의 분, 연속 개수], …]`이다. 앞 판본과 같아 `bars`에 새 행이 없는 분이다.
- `*_mono_ns`는 같은 `process_run_id` 안에서만 비교한다.

## 구분

| `mode`     | 뜻                                                                            | `mode_reason`                                                                                                                                                                     |
| ---------- | ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `live`     | `origin`이 `api`인 첫 수신이고, 추정 공개 시각 뒤 120초 안                    | `within_live_limit`                                                                                                                                                               |
| `backfill` | 첫 수신이지만 늦음. `backfill`·`fill-candidates` 작업은 120초 안이어도 여기다 | `late_in_session`, `after_session`(장후 보강), `backfill_origin`(120초 안의 보강 작업)                                                                                            |
| `refetch`  | 같은 분을 전에 받은 기록이 있음                                               | `earlier_receipt`                                                                                                                                                                 |
| `unknown`  | 첫 수신인지, 언제인지 증명할 수 없음                                          | `stored_without_receipt`, `earlier_body_not_listed`, `no_response_recorded`, `clock_step_or_sleep`, `received_before_bar_end`, `origin_not_known`(120초 안이지만 모르는 `origin`) |

`live`는 REST로 받은 봉이다. SIP 공개 지연(기본 15분) 뒤에 오므로 봉이 끝난 직후라는 뜻이 아니다.

## LA 규칙

1. 시각 T에 쓸 수 있는 판본은 `usable = 1`이고 `stored_utc_ns <= T`인 것 중 `version_no`가 가장 큰 행이다.
2. 그 행의 `change`가 `withdrawn`이면 T에는 봉이 없는 것으로 본다.
3. 실시간 도착 근거로는 `mode = 'live'`만 쓴다. `unknown`을 다른 값으로 바꾸지 않는다.
4. 행이 없으면 도착 시각은 `UNKNOWN`이다. 복사 시각, 파일 시각, `available_at_utc`, `filled_at_utc`로 채우지 않는다.
5. `stored`도 `failed`도 없는 요청은 중단된 것이며 결과를 모른다.
6. 시각은 이 Mac의 시계다. 실제 UTC와의 차이는 기록하지 않는다.

```sql
SELECT * FROM bar_arrivals
WHERE source_id = 'alpaca-sip' AND instrument_id = :id AND interval_start_utc = :start
  AND usable = 1 AND stored_utc_ns <= :t
ORDER BY version_no DESC LIMIT 1;
```

## 배포와 확인

병합과 배포는 사용자 승인 뒤에 한다.

1. 병합한 커밋을 상주 API와 수집기가 쓰는 체크아웃에 반영한다.
2. 상주 API(`com.siw.api.serve`)를 다시 시작한다. `fill-candidates`는 다음 실행부터 새 코드를 쓴다.
3. 첫 요청 뒤 원장이 생겼는지, `PRAGMA user_version`이 1인지 본다.
4. `bar_arrivals`에서 받은·검증·저장 시각의 순서가 맞는지 본다. 가격은 볼 필요가 없다.
5. 다음 `fill-candidates` 실행 뒤 그 `origin`에 `live`가 0건인지 본다.
6. API 로그에 `bar receipt … not recorded`가 없는지 본다.

되돌리기는 이전 커밋으로 배포하면 된다. 원장은 지우지 않고 둔다. 되돌린 동안 저장된 봉은 다시 켠 뒤 `unknown`으로 읽힌다.
