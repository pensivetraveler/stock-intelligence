# 핸드오프 — Codex가 날짜별 오늘의 후보 읽기 (`scripts/siw-candidates`)

- **기준 결정:** [ADR 0067](../decisions/0067-candidates-command-for-local-tools.md)
- **작성:** 2026-12-09, 담당 세션 "SIW 오늘의 후보"
- **대상:** 이 저장소에서 일하는 Codex(그 밖의 로컬 도구도 같다)

## 0. 한 줄 요약

저장소 루트에서 `scripts/siw-candidates days`로 기록 있는 날짜를, `scripts/siw-candidates day --date YYYY-MM-DD`로 그날 후보를 JSON으로 받는다. 읽기 전용이다.

## 1. 지켜야 할 것

- 이 명령은 상주 SIW API(`127.0.0.1:8765`)에 **GET만** 보낸다. 검사 실행·종목 추가·주문·계좌 경로는 없다. Codex는 같은 API에 POST를 보내거나 다른 엔드포인트로 후보를 고치지 않는다.
- 후보는 조건검색으로 찾은 종목이다. 매수 신호나 투자 권유가 아니다. 결과를 요약할 때도 그렇게 적는다.
- 오늘 목록은 세션 중 계속 늘어난다. 고정된 목록이 필요하면 지난 날짜를 쓰거나 `--as-of`로 자른다.
- 값을 모르면 `null`이다. `null`을 0으로 바꿔 세지 않는다.
- 시세 값(가격·거래량)은 이 명령에 거의 없다. 필요하면 `scripts/siw-quote`(ADR 0050)를 따로 쓴다. 출처가 다른 값을 한 표에서 섞을 때는 출처를 밝힌다.
- 출력은 이 Mac 안에서만 쓴다. 외부에 올리거나 공유하지 않는다(시세 약관 미확인, ADR 0050).

## 2. 명령

```bash
scripts/siw-candidates days --limit 10
```

```bash
scripts/siw-candidates day --date 2026-12-04
```

```bash
scripts/siw-candidates day --date 2026-12-04 --as-of 2026-12-04T17:00:00Z
```

```bash
scripts/siw-candidates day --date 2026-12-04 --full
```

| 명령               | 내는 것                                                                                                                                                                                              |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `days [--limit N]` | 기록 있는 세션(최신순)과 그날 `candidate_count`(후보 수)·`stage2_pass_count`(2단계 통과 수, 뉴스 검사가 없던 날은 `null`)·`gap_count`(2분 넘는 기록 빈틈 수). `latest_session_date`는 오늘 세션이다. |
| `day [--date D]`   | 그날 후보(압축). 날짜를 빼면 오늘. 지난 날짜는 그 세션 애프터마켓 종료(뉴욕 20:00)에서 자른 목록이다.                                                                                                |
| `day --as-of T`    | 기록을 T에서 자른다. 시간대가 꼭 있어야 한다(`Z` 또는 `+09:00`). 정오 선정 시점은 압축 출력의 `selection_noon_utc`에 있다.                                                                           |
| `day --full`       | API 문서 전체(`document`). 뉴스 기사·희석 증권·장외 수치 같은 검사 결과가 들어 있다. 크다.                                                                                                           |

환경변수 `SIW_API_URL`로 API 주소를 바꿀 수 있다(기본 `http://127.0.0.1:8765`). 파이썬 표준 라이브러리만 쓰므로 `uv`나 가상환경이 없어도 된다.

## 3. 출력 (`schema: siw_candidates/0.1`)

`day` 압축 출력:

```json
{
  "schema": "siw_candidates/0.1",
  "kind": "day",
  "session_date": "2026-12-04",
  "cutoff_utc": "2026-12-05T01:00:00.000Z",
  "selection_noon_utc": "2026-12-04T17:00:00.000Z",
  "recorded": true,
  "record_source": {
    "origin": "pulled",
    "device": "mini-pc",
    "age_seconds": 280.7
  },
  "watch_coverage": {
    "watches": 30,
    "interrupted": 0,
    "open_now": false,
    "gaps": ["… 3개 생략"]
  },
  "candidate_count": 71,
  "stage2_pass_count": 71,
  "candidates": [
    {
      "symbol": "EVRL",
      "sources": ["condition"],
      "first_seen_utc": "2026-12-04T09:01:00.601Z",
      "first_seen_how": "first_list",
      "in_list": true,
      "enter_count": 0,
      "seconds_in_list": 52925.2,
      "kiwoom_exchange": "ND",
      "instrument_id": "us:evrl:xnas:2026",
      "stage2": {
        "outcome": "passed",
        "material": "rationale",
        "strategy": "normal",
        "reason": "rally_rationale"
      },
      "stage4_state": "done",
      "checks": {
        "dilution": "incomplete",
        "news": "material",
        "off_exchange": "ok"
      }
    }
  ]
}
```

- `sources`: `condition`(키움 조건검색 기록), `manual`(사용자가 직접 추가).
- `first_seen_utc`: 목록에 처음 보인 시각(UTC). `first_seen_how`는 그 방법이다(`enter_event`=편입 이벤트, `first_list`=구독 첫 목록, `manual`=직접 추가). `first_list`로 본 종목의 실제 편입 시각은 그 전일 수 있다(`entered_after_utc`는 `--full`).
- `in_list`: 자른 시각에 조건 목록에 남아 있었는지(직접 추가는 `null`).
- `stage2.outcome`: `passed`(통과) 또는 `excluded_today`(오늘 제외).
- `watch_coverage.gaps`: 기록 빈틈 전부(짧은 재연결 포함). `days`의 `gap_count`는 2분 넘는 것만 센다.
- `record_source.origin`이 `pulled`이면 미니PC 기록의 사본이고, `age_seconds`가 그 사본의 나이다.

## 4. 종료 코드

| 코드 | 뜻                                                         | 할 일                                                                                  |
| ---- | ---------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| 0    | 답함                                                       | stdout JSON을 쓴다.                                                                    |
| 2    | 사용법 오류, 또는 그날 미국 세션 없음(주말·휴장일·오늘 뒤) | 날짜를 고친다. 주말·휴장일은 건너뛴다.                                                 |
| 5    | API를 못 읽음(꺼짐·시간 초과·서버 오류)                    | 다시 시도하지 말고 사용자에게 알린다. 상주 API 재시작은 "SIW 운영 인프라" 세션 몫이다. |

이유는 stderr에 한 줄로 나온다.

## 5. 예: 지난 5거래일 후보 모으기

```bash
for d in $(scripts/siw-candidates days --limit 5 | python3 -c 'import json,sys; print(" ".join(x["session_date"] for x in json.load(sys.stdin)["days"]))'); do
  scripts/siw-candidates day --date "$d" > "/tmp/siw-candidates-$d.json"
done
```

지난 날짜 하나를 읽는 데 몇 초가 걸릴 수 있다(제한 시간 120초).

## 6. 문의

명령·출력 형식 변경은 "SIW 오늘의 후보" 세션에 `[요청 #<약칭>-<번호>]`로 요청한다. 후보가 비거나 이상하면(조건검색 기록 문제) 조건검색 담당 세션(sel-condition) 몫이다. 어느 세션인지는 ai-collab `docs/session-messaging.md` §1 표에서 찾는다.
