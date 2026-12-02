# ADR 0063 — Alpaca SIP 스트림으로 차트 마지막 캔들 실시간 갱신

- **Status:** accepted (2026-12-02 사용자 설계 승인 "승인, 구현")
- **Date:** 2026-12-02 (뉴욕 기준)
- **Related:** [ADR 0012](0012-alpaca-prototype-provider.md)(Alpaca 어댑터, finality·출처 규칙), [ADR 0035](0035-alpaca-default-us-provider.md)(Alpaca SIP 기본, 지연 0분), [ADR 0019](0019-toss-realtime-relay-and-tick-store.md)(`/v1/realtime` 중계), [ADR 0043](0043-meritz-open-api.md)(출처별 연결 분리), [ADR 0057](0057-selection-flow-seven-stages.md)·[ADR 0059](0059-market-hours-collectors-on-mini-pc.md)(`watch-halts`가 같은 SIP 스트림을 씀)
- **요청:** SIW 총괄 세션 요청 #siw-mgmt-2, 대시보드 stock-intelligence-475

## 맥락

차트(`ChartPanel.tsx`)는 처음 열 때와 종목·봉 단위를 바꿀 때만 REST 봉을 가져온다. 사용자는 캔들이 실시간으로 갱신되기를 원했다. 2026-12-03(서울) 세 방식 — REST 다시 조회, Alpaca SIP 스트림, 토스·메리츠 체결로 만든 임시 봉 — 가운데 Alpaca SIP 스트림을 골랐다. 토스·메리츠 체결은 다른 출처라 Alpaca SIP 봉과 섞으면 ADR 0012의 "출처가 다른 봉을 조용히 섞지 않는다"를 어긴다.

### 권한 확인 (2026-12-02 10:15 ET, 장중)

사용자 승인 뒤 Keys 화면의 Alpaca 키(라벨 "Alpaca", 키체인에서 읽고 출력하지 않음)로 `wss://stream.data.alpaca.markets/v2/sip`에 한 번 연결했다.

- **이 계정에서 확인됨:** `connected` → `authenticated` → `subscription {trades:[SPY], bars:[SPY], updatedBars:[SPY]}`. 8초 동안 SPY 체결(`t`) 150건.
- **확인 못 함:** 분봉 `b`·수정봉 `u` 실제 수신(8초 안에 분 경계를 지나지 않음), 계정당 동시 연결 한도의 실제 값, 데이마켓(BOATS) 스트림.
- **문서상 사실(계정 확인 아님):** 유료 플랜의 SIP 실시간 스트림, 계정당 스트림 연결 수 제한(초과 시 406 `connection limit exceeded`).

## 결정

### 1. 서버: 앱 전체에 연결 하나

- `services/market_data/alpaca_stream.py`의 `AlpacaRealtimeHub`. 토스·메리츠 hub와 같은 클라이언트 인터페이스.
- 위로 가는 연결은 앱 전체에 하나뿐이고, 어떤 클라이언트든 종목을 원할 때만 연다. 종목이 없으면 연결하지 않는다.
- 키는 Keys 화면의 첫 번째 사용 중 Alpaca 키다. 인증 메시지로만 Alpaca에 보내고, 헤더·URL·로그·이벤트·오류 문구에 넣지 않는다.
- 앱으로는 `WS /v1/realtime?source=alpaca`. 한 연결에 한 출처만 흐른다(ADR 0043 규칙).

### 2. 이벤트 `live_bar`

계약 `RealtimeEvent`에 `event: "live_bar"`를 더했다(`source_id: alpaca-sip-stream`, `feed: sip`, `timeframe: 1m`, OHLCV는 Decimal 문자열, `trade_count`, `state`, `origin`, `stream_since_utc`, `received_at_utc`).

- `forming`(`origin: trades`): 그 분의 체결로 서버가 만든 봉. 모든 체결을 넣으므로(공식 분봉의 체결 조건 규칙을 재현하지 않음) 고가·저가는 **근사값**이다. 0.5초마다 바뀐 종목만 보낸다.
- 구독이 그 분의 첫 초부터 본 분만 체결로 만든다. 구독이 확인된 시각(`stream_since_utc`)보다 먼저 시작한 분, 다시 연결로 끊긴 분은 만들지 않는다.
- `closed`(`origin: bar | updated_bar`): Alpaca가 분 마감 뒤 보내는 분봉 `b`, 늦은 체결로 오는 `u`. 공식 분봉이라 구독 전에 시작한 분이어도 보낸다. REST 기준으로는 여전히 `provisional`(ADR 0012 finality 15분)이라 화면에서는 미확정이다.
- 체결 자체는 이 경로로 보내지 않는다(SPY만 초당 약 20건). 시세 패널은 지금처럼 토스·메리츠 중계를 쓴다.

### 3. 구독 범위

- 화면에 보이는 차트 가운데 실시간 봉을 그릴 수 있는 차트의 종목만. 차트가 Workspace에 알리고(`onLiveWant`), Workspace가 합집합으로 구독한다.
- 그릴 수 있는 차트: 오늘(뉴욕) 날짜, 분 단위 봉(1m·Nm), 미국 종목, REST 출처가 `alpaca-sip`, 리플레이 아님.
- 상한 `MAX_SYMBOLS = 10`. 넘는 종목과 Alpaca가 받지 않은 종목은 status `rejected`로 알린다.

### 4. 다시 연결

- 서버: 끊기거나 프로토콜 오류면 지수 백오프(최대 60초, 지터).
- 401·402·409(인증·구독 권한)는 재시도하지 않고 10분 동안 다시 열지 않는다. 화면이 종목을 다시 보내도 Alpaca를 두드리지 않는다.
- 406(연결 한도)은 앱이 물러나 60초 간격으로 다시 시도하고 "다른 프로그램이 이 계정의 스트림을 쓰는 중"으로 알린다. `watch-halts`의 halt 기록을 앞세운다.
- 연결이 끝나면 형성 중이던 봉과 `stream_since`를 버린다. 앱도 끊김(status `connected: false`)을 받으면 형성 중 봉을 지운다.
- 앱 소켓은 기존 `openRealtime` 재연결(최대 30초)을 쓴다. 다시 연결되면 차트가 REST 봉을 한 번 다시 가져와 빈 분을 메운다.

### 5. 확정·미확정 표시

- 실시간 봉은 REST 봉(`bars`)에 넣지 않고 별도 시리즈(`PriceChart`의 live 캔들·거래량)로 위에 그린다. 지표·마커·캔들 클릭·리플레이·백테스트·Agent는 REST 봉만 본다.
- 형성 중: 반투명 몸통. 마감했지만 REST 봉이 아직 없거나 미확정: 테두리만.
- **final REST 봉이 이긴다.** provisional REST 봉은 같은 시각의 실시간 캔들이 화면에서 대신한다(같은 SIP 출처이고 더 새것이다). 숨기는 것은 REST 캔들의 그림뿐이고 계산에는 그대로 쓴다.
  - 설계안의 "REST 봉이 있는 분은 REST가 이긴다"를 구현하며 다듬었다. 5분봉 같은 N분봉은 REST가 매분 갱신되며 미완성 버킷을 provisional로 돌려주므로, provisional까지 REST가 이기면 진행 중 버킷이 실시간으로 바뀌지 않는다.
- 실시간인 동안 60초마다 REST로 오늘 구간을 다시 가져와 기준 봉을 앞으로 당긴다.
- N분봉: 1분 실시간 봉을 세션 부분(장전·정규·장후)마다 그 시작에 맞춘 버킷(API 집계와 같은 규칙)에 접는다. 버킷은 구독이 그 버킷 시작부터 본 경우에만 그린다(늦게 합류했거나 다시 연결로 끊긴 버킷은 REST가 메울 때까지 안 그림).
- 범례에 "실시간 · alpaca-sip-stream · 미확정" 또는 "실시간 끊김".

### 6. 리플레이 중에는 끔

- 리플레이가 켜지면 Workspace가 구독을 비우고 차트가 실시간 시리즈를 그리지 않는다. 오늘이 아닌 날짜도 마찬가지다.

### 7. 저장하지 않음

- `forming`·`closed` 모두 bar cache·tick store 어디에도 쓰지 않는다. 1분봉 확정값은 지금처럼 REST(`/v2/stocks/bars`)로만 저장한다(시험으로 확인).

### 8. 토스·메리츠 체결과 섞지 않음

- 차트의 실시간 봉은 `source=alpaca` 연결의 `live_bar`만 쓴다. 토스·메리츠 중계는 다른 소켓이고 그 `trade`는 차트에 들어가지 않는다.
- `source_id`를 `alpaca-sip-stream`으로 REST(`alpaca-sip`)와도 구분한다.

## 범위 밖

- 데이마켓(BOATS, 20:00–04:00 ET) 실시간: 스트림 권한 미확인.
- 일·주봉 마지막 캔들 갱신.
- 형성 봉을 체결 조건 코드로 공식 분봉과 맞추기: 실측 비교 뒤 다시 본다.

## 대안

- **REST 다시 조회만:** 단순하지만 분 안의 움직임이 안 보이고 매 요청이 위로 간다.
- **토스·메리츠 체결로 임시 봉:** 이미 연결이 있지만 출처가 달라 SIP 봉과 섞는 일이 되고, 증권사 체결은 누락될 수 있다.
- **서버가 N분 버킷까지 만들어 보내기:** 세션 정렬 규칙을 서버에 한 번 더 두게 되고, 차트마다 봉 단위가 달라 구독이 차트 단위가 된다. 1분만 보내고 앱이 접는다.

## 트레이드오프

- 형성 봉 고가·저가는 근사값이고, 마감 봉으로 바뀔 때 튈 수 있다. 미확정 표시와 테두리로 구분한다.
- 앱 소켓 하나에 모든 차트 종목이 모인다. 상한 10종목.
- `watch-halts`와 같은 계정이다. 12-02 실측으로 두 연결이 함께 열렸지만 한도 값은 모른다. 한도에 닿으면 앱이 물러난다.

## 위험·확인 못 한 것

- **연결 한도(12-03 확인):** 12-02 10:15 ET에 미니PC `watch-halts`가 끊김 없이 연결 중이었다(운영 인프라 `[회신 #siw-live-candle-2]`: listen 4 08:58Z부터 열림, 15:11~15:19Z 매분 기록, 재연결 없음). 사용자가 미니PC 키와 Mac 키가 같은 Alpaca 계정이라고 확인했다(2026-12-03). 따라서 이 계정은 SIP 스트림 연결을 **동시에 2개 이상** 허용한다(앱 확인 연결은 약 10초). 정확한 한도 값은 미확인이라 406 처리는 그대로 둔다.
- `b`·`u` 실제 수신과 형성 봉 대 공식 분봉의 차이는 장중 실측 전까지 unverified.
- 실제 앱(데스크톱)에서 장중 표시 확인은 병합·배포 뒤에 한다.

## 다시 볼 때

- 연결 한도 충돌(406)이 실제로 생길 때: 한 프로세스가 연결 하나를 열어 앱과 `watch-halts`에 나눠 주는 방식을 검토한다.
- 형성 봉과 공식 분봉의 차이가 눈에 띄게 클 때(체결 조건 필터 도입).
- 데이마켓·일봉 실시간을 원할 때.
- Alpaca 플랜·스트림 규칙이 바뀔 때.

## 증거

- `tests/market_data/test_alpaca_stream.py`(6개): 인증·구독 메시지(키는 인증 메시지에만), 형성→마감→수정 순서와 값, 구독 전 분 제외, 상한·`rejected`, 402 재시도 안 함, 406 60초 대기, 다시 연결 때 형성 분 버림·`stream_since` 갱신, `/v1/realtime?source=alpaca` 중계와 저장 없음, 모든 이벤트 계약 검증.
- `apps/desktop/src/live-bars.test.ts`(8개): 분당 하나·마감 우선·수정 반영·보관 상한·끊김 때 형성 분 제거, 1분·5분 오버레이, final REST 우선·provisional 대신하기, 늦은 합류 버킷 생략, 차트 시간대 밖 제외.
- `Workspace.test.tsx`(2개): 오늘 Alpaca 차트만 구독하고 범례 표시·끊김 표시, 지난 날짜는 구독 없음.
