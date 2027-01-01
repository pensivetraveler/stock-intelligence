# ADR 0059 — 장중 수집기를 미니PC로 옮김

- **Status:** accepted (방향). 2026-11-23 사용자가 "지금 미니PC로 이전 착수"를 골랐다. 아래 구현 단계는 단계마다 사용자 승인을 받은 뒤에 구현한다. 1단계 완료(2026-11-30 첫 장 세션), 2단계 구현(2026-12-01, 5분마다 받기), 3단계 미착수.
- **Date:** 2026-11-23
- **Related:** [ADR 0045](0045-agent-on-linux.md)(Linux 실행, systemd 사용자 서비스, 로그인해야 열리는 키링), [ADR 0051](0051-kiwoom-realtime-condition-watch.md)(`watch-condition`), [ADR 0057](0057-selection-flow-seven-stages.md)(`watch-halts`, 7단계 흐름), [ADR 0036](0036-desktop-app-roles.md)(키는 기기마다 등록), [런북](../runbooks/agent-mini-pc.md)

## Context

### 장중 기록 공백 (대시보드 항목 261)

- 미국 정규장은 KST 23:30–06:00이다(11월 기준). `watch-condition`은 뉴욕 04:00–20:00, 즉 KST 18:00–다음 날 10:00에 기록한다.
- 이 Mac(iMac)은 밤에 꺼져 있었다. `pmset -g log`와 `last`를 보면 11-17·11-18·11-19에 소프트웨어 종료가 있었고, 11-19 17:01에 꺼진 뒤 11-20 10:29에 켜졌다. 11-18·11-19 장 기록은 없고, 11-17 기록은 00:57 KST에 끊겼다.
- Mac 설정: `autorestart 0`, `sleep 1`. 잠자기를 막는 것은 열려 있는 앱(Claude 등)뿐이다.

### 지금의 수집기

- `com.siw.collector.watch-condition`(키움 실시간 조건검색)과 `com.siw.collector.watch-halts`(Alpaca SIP 상태)는 macOS LaunchAgent다. `~/.local/share/siw/collector-app`의 배포본을 `KeepAlive`로 돌리고, `--data-dir`은 Mac 저장소의 `data/`다.
- 둘 다 키를 키체인에서 읽는다(`CredentialStore` + `KeyringSecretBackend`). `watch-condition`은 키움 키를, `watch-halts`는 Alpaca 키를 쓴다.
- 기록은 `SIW_DATA_DIR/screeners/kiwoom_condition_watch.sqlite3`와 `sip_status_watch.sqlite3`에 덧붙인다. Mac의 Research와 API(`services/screening/`)가 이 파일을 읽는다.
- Linux용 서비스 파일은 없다. ADR 0045가 미니PC로 옮긴 것은 SIW Agent와 실행기뿐이다.
- 키움은 계좌 하나에 WebSocket 연결을 하나만 허용한다. 다른 연결이 열리면 먼저 열린 연결이 닫힌다(ADR 0051, 2026-11-05 실측).

### 사용자 결정 (2026-11-23)

선택지는 (1) 당분간 Mac을 장중에 켜 두고 이전은 나중에, (2) 지금 미니PC로 이전 착수, (3) 장중 공백 감수였다. 사용자는 (2)를 골랐다.

## Decision

### 1. 장중 수집기는 미니PC에서 돈다

- `watch-condition`과 `watch-halts`를 미니PC(Ubuntu 24.04)의 **systemd 사용자 서비스**로 돌린다. ADR 0045의 실행기와 같은 규칙을 따른다.
  - 설치는 사용자가 실행했을 때만 한다.
  - 유닛 파일에는 경로와 명령만 넣고 키는 넣지 않는다.
  - linger와 자동 로그인은 쓰지 않는다. 재부팅하면 로그인할 때까지 수집이 멈추고, 그 구간은 기존 규칙대로 `interrupted`·빈틈으로 남는다.
- 키는 미니PC의 SIW Agent "키" 탭(PR #209)에서 다시 등록한다. Mac 키체인에서 옮기지 않는다.
- **두 기기에서 동시에 돌리지 않는다.** 같은 키움 계좌로 두 연결이 열리면 서로를 끊는다. 미니PC에서 첫 세션을 정상으로 기록한 것을 확인한 뒤에 Mac LaunchAgent를 내린다. 내리기 전까지는 미니PC 쪽을 시험할 때만 Mac 쪽을 멈춘다.

### 2. 기록은 Mac이 미니PC에서 가져온다

- 미니PC가 원본이다. Mac은 읽기 전용 사본을 둔다.
- 방식 초안: Mac이 SSH로 미니PC에서 SQLite 백업 사본(`sqlite3 .backup`)을 만들게 한 뒤 받아 온다. 네트워크 파일시스템으로 SQLite를 공유하지 않고(ADR 0045와 같은 이유), 미니PC API를 LAN에 열지 않는다.
- 사본에는 받아 온 시각과 원본 기기를 남긴다. 사본이 오래됐으면 화면에서 알 수 있어야 한다.
- 언제 받아 올지(Mac이 켜질 때, 화면을 열 때, 주기적으로)는 2단계에서 정한다.

### 3. 구현 단계 (단계마다 사용자 승인)

1. **Linux 수집기 서비스:** systemd 사용자 유닛 설치·정지 명령, 미니PC 배포본 위치, `SIW_DATA_DIR`. 미니PC에 키움·Alpaca 키를 등록하고, 키움 호출이 미니PC 공인 IP에서 되는지 확인한다. 첫 장 세션을 미니PC에서 기록한 뒤 Mac LaunchAgent를 내린다.
   - 2026-11-23 사용자 승인("ADR 0059 1단계 착수해줘")으로 구현했다. `python -m services.collector.systemd install|start|stop|uninstall|status|print`가 유닛 두 개(`com.pensivetraveler.siw.collector.watch-condition`·`watch-halts`)를 쓴다.
   - 배포본은 미니PC의 저장소 복제본(`~/stock-intelligence`)이다. Mac처럼 별도 배포본을 두지 않는다. 그 기기는 개발에 쓰지 않기 때문이다.
   - 데이터 폴더는 `--data-dir`, 없으면 `.env`의 `SIW_DATA_DIR`(저장소 기준)이다. 키 탭이 쓰는 API와 같은 키 목록을 읽어야 하기 때문이다.
   - `Restart=always`, 60초 간격으로, Mac LaunchAgent의 `KeepAlive`·`ThrottleInterval 60`과 같다. 로그인 직후 키링보다 먼저 떠서 실패해도 다시 시작한다.
   - `watch-condition`은 **키움 실계좌 키**로 구독한다(조회만 한다). 미니PC에 실계좌 키를 등록해야 한다.
   - 순서와 되돌리기는 [런북](../runbooks/agent-mini-pc.md) 4a절에 있다.
2. **Mac으로 가져오기:** 2절 방식을 구현하고, 사본의 신선도를 표시한다.
   - 2026-12-01 사용자 승인("시작해", SIW 운영 인프라 세션)으로 구현했다. `python -m services.collector.pull_records --host <미니PC>`가 SSH로 미니PC의 시스템 `python3`를 불러 두 기록을 읽기 전용으로 열고 SQLite 백업 API로 임시 사본을 만든다(`sqlite3` CLI는 미니PC에 없다). 사본은 `journal_mode=DELETE`로 바꿔 한 파일로 만들고, Mac으로 받아 sha256과 `integrity_check`가 맞을 때만 바꿔 넣는다. 미니PC의 임시 파일은 지운다. 수집기는 멈추지 않는다.
   - 사본 자리: `SIW_DATA_DIR/screeners/pulled/mini-pc/`(`kiwoom_condition_watch.sqlite3`·`sip_status_watch.sqlite3`·`pull.json`). `pull.json`에 원본 기기·호스트, 파일마다 백업한 시각(`snapshot_at_utc`, 미니PC 시계)·sha256·원본 경로, 받은 시각(`pulled_at_utc`)을 적는다. **Mac의 원래 파일(`screeners/*.sqlite3`, ~2026-11-27 기록)은 덮어쓰지 않는다.**
   - 읽기(`services/screening/record_copies.py`): 세션마다 **파일 하나**만 읽고 섞지 않는다. 그 세션 창에 기록이 있는 파일을 고르고(끝나지 않은 구독은 창 시작 32분 전 이후에 시작한 것만 센다), 둘 다 있으면 가장 새 사본을 읽고 다른 쪽을 `also_recorded_in`에 적는다. 사본은 `snapshot_at_utc`까지만 읽고, 그 뒤 컷오프까지는 빈틈 `not_pulled`로 보인다. `pull.json`이 없는 사본은 읽지 않는다.
   - 신선도: `/v1/screening/candidates`에 `record_source`(`origin` local/pulled, `device`, `snapshot_at_utc`, `pulled_at_utc`, `age_seconds`, `recording_at_snapshot`, `also_recorded_in`)가 붙고, 후보 패널이 "기록: mini-pc 사본, HH:MM(뉴욕) 기준, N분 전"을 보인다. 사본으로 읽으면 `open_now`는 늘 거짓이라(이 Mac은 지금을 모른다), 사본을 만들 때 구독이 열려 있었는지를 `recording_at_snapshot`으로 따로 주고 패널이 "사본을 만들 때 mini-pc에서 기록 중"으로 보인다(2026-12-02). 흐름 감시의 거래정지 메모에도 사본과 만든 시각이 붙는다. 사본 시각 이전에 끝나지 않은 세션은 장 전 다시 불러오기(prefetch)가 다음 받기 뒤에 다시 본다.
   - 언제 받을지: 2026-12-01 사용자 결정("설치해")으로 Mac LaunchAgent `com.siw.collector.pull-records`가 로그인 때와 5분마다 받는다(`python -m services.collector.launchd install`). Mac이 꺼져 있는 동안은 받지 않으므로, 켜진 직후 첫 실행 전까지 화면은 마지막 사본 시각까지만 보인다.
   - 회차 기록(2027-01-01, LA 요청·mondash 705): 받을 때마다 회차 ID(`run_id`), 파일별 시도 ID(`attempt_id`), 단계 시각(요청·수신·임시 저장·검증·교체), 원격 백업 시작·끝 시각, 두 기기의 시계차 범위, 실패를 `pulled/<기기>/attempts/YYYY-MM.jsonl`(UTC 달)에 남긴다(`services/collector/pull_receipts.py`). 시작 줄과 끝 줄을 따로 쓰므로, 끝 줄이 없는 회차는 결과를 모르는 회차다.
     - **시계차는 범위로만 적는다**(원격 UTC − Mac UTC). 복사 앞뒤로 SSH 연결을 하나씩 더 열어 시각을 세 번씩 묻고, `R2 − L3 ≤ 시계차 ≤ R1 − L0`으로 계산한다. 왕복 지연이 양쪽으로 똑같이 나뉜다고 가정하지 않는다. 앞뒤 중 한쪽이라도 없거나, 회차 안에서 UTC가 단조시계와 50ms 넘게 어긋나거나(시계 보정·절전), 미니PC가 다시 켜졌으면 범위와 지연을 미확인(`unknown`)으로 두고 이유를 적는다. 50ms는 실제 장비로 맞춘 값이 아니다.
     - **기록이 실패해도 복사는 계속한다**(SIW 총괄 권고, 사용자 확정 전). 기록 때문에 후보 화면의 사본이 늦어지지 않게 하기 위해서다.
     - `pull.json`은 0.2가 됐다. 있던 항목은 그대로이고, `run_id`·`clock`·`receipts`와 파일별 `run_id`·`attempt_id`·`received_at_utc`·`verified_at_utc`·`replaced_at_utc`(Mac 시계)가 늘었다.
     - 미니PC에 설치하거나 바꾸는 것은 없다. 시각은 SSH로 보낸 짧은 `python3` 명령이 답하고 끝난다. 과거 회차는 소급하지 않는다.
3. **흐름과 실행:** 선정 흐름 3~7단계(ADR 0057)와 Agent 실행을 장중에 미니PC에서 돌릴지는 따로 정한다. Research에서 승인한 전략을 미니PC로 옮기는 경로(ADR 0045의 남은 일)와 묶여 있다.

## 고려한 대안

- **Mac을 장중에 켜 둠:** 개발이 필요 없고 바로 공백을 막는다. 대신 전력을 쓰고, 사용자가 끄면 다시 공백이 생긴다. 사용자가 고르지 않았다.
- **장중 공백 감수:** 실시간 조건검색과 거래정지 감시가 빠져 ADR 0057의 1·3단계가 비게 된다.
- **미니PC가 Mac에 기록을 밀어 넣음:** Mac은 밤에 꺼져 있어 밀어 넣을 곳이 없다. Mac 쪽에 받는 서비스도 열어야 한다.

## Consequences

- 이전을 마칠 때까지 Mac이 꺼져 있는 장은 계속 비어 있다.
- 미니PC가 꺼지거나 로그인 전이면 기록이 없다. 정전 뒤 자동 켜짐은 런북 1절에 있다. 재부팅 뒤 로그인은 원격 로그인으로 할 수 있다(런북 2a절, PR #217).
- Mac의 Research는 사본을 읽으므로, 가져오기 전에는 지난밤 장이 보이지 않는다.
- 키움 계좌의 연결 하나를 미니PC 수집기가 장중 내내 쓴다. Mac에서 1회 조건검색(ADR 0048)을 돌리면 미니PC 구독이 끊기고, 수집기가 다시 연결한다. 이 동작은 지금 Mac 한 대에서도 같다.

## 다시 볼 조건

- 미니PC가 장중에 자주 꺼지거나 로그인이 늦어 빈틈이 커지는 경우
- 키움이 미니PC의 IP를 받아들이지 않는 경우
- 공용 데이터 공간(ADR 0046)이 기기 사이 공유를 다루게 되는 경우
