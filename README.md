# Stock Intelligence Workstation — Codex Starter v1.5

미국 주식 차트·매매 복기·백테스팅·전문 Agent 연구 환경을 위한 **로컬 개발 착수 패키지**.

**현재 상태:** Phase 0 기반, Phase 1A~1C·1E 시장 데이터 기반, Phase 2A·2B 차트 workspace(차트 2개, 이름 붙인 workspace·레이아웃 템플릿), Phase 3A 수동·가상 거래 원장, Phase 3B 증권사 거래내역 CSV 가져오기 구현 완료. Phase 1D의 Alpaca 시세 adapter 프로토타입(선택 사항)을 추가했고, 실계정에서 짧은 확인 요청이 성공했다. FastAPI API, React/TypeScript 차트 workspace, 독립 Collector 진단 경로, 합성 Provider, SQLite/Parquet cache, XNAS/XNYS 거래 캘린더, 공개 API의 session-aligned 5m/15m/30m/60m 집계, 재개 가능한 합성 데이터 backfill이 구성되어 있다. 실제 공급업체는 아직 연결하지 않았으며, 현재 머신에는 Rust/Cargo가 없어 Tauri 2 네이티브 실행만 미검증이다.

## 시작 순서

1. Git 원격 저장소가 있으면 `git clone`으로 받는다. ZIP 배포물이라면 빈 디렉터리에 **전체 압축 해제**한 뒤 저장소 루트(`AGENTS.md`가 있는 위치)에서 `git init`을 실행한다. 원격·초기 커밋·CI 연결은 사용자가 사용할 호스팅을 정한 뒤 명시적으로 구성한다.
2. `git status`가 정상 동작하고 기존 파일이 모두 보이는지 확인한다. 기존 원격이나 사용자 변경이 있으면 덮어쓰지 않는다.
3. Codex를 **그 로컬 폴더에서** 시작한다. 필요한 문서와 현재 환경을 먼저 읽도록 한다.
4. 현재 체크아웃에서는 [docs/README.md](docs/README.md), `PROJECT_STATE.md`, `IMPLEMENTATION_HISTORY.md`를 읽어 완료 범위와 남은 작업을 확인한다.
5. `docs/EXECUTION_PROCESS.md`에서 다음 범위를 정하고 작업한다. `CODEX_PHASE_0_TASK.md`와 `PHASE_0_IMPLEMENTATION_SPEC.md`는 최초 구축 기록·수락 기준이며 완료한 Phase 0을 다시 구현하는 지시가 아니다.

## 참조 문서

- [docs/README.md](docs/README.md): 문서 탐색 시작점
- [docs/IMPLEMENTATION_HISTORY.md](docs/IMPLEMENTATION_HISTORY.md): 현재까지 작업·커밋·검증·남은 제약

- `AGENTS.md`: Codex가 따라야 할 루트 지침 (원본 협업 지침의 핵심 행동 규칙 포함)
- `docs/PROJECT_INSTRUCTIONS.md`: 지속적인 개발 협업·안전 지침
- `docs/SYSTEM_SPEC.md`: 전체 시스템 요구사항
- `docs/IMPLEMENTATION_ROADMAP.md`: 전 단계 개발 순서
- `docs/EXECUTION_PROCESS.md`: 현재 작업 단계와 사용자 승인 Gate
- `docs/DATA_PROVIDER_EVALUATION_v1.5.md`: 공식 문서 조사 (계정/라이선스 미검증)
- `docs/REPOSITORY_STRUCTURE.md`: 디렉터리 구조와 경계
- `docs/PHASE_0_IMPLEMENTATION_SPEC.md`: 완료한 Phase 0의 작업 범위와 검증 기준
- `docs/CODEX_PHASE_0_TASK.md`: Codex 최초 실행 메시지
- `docs/PROJECT_STATE.md`: 실행·결정·차단사항 갱신 위치

## 실행 명령

### 전제조건

- Python 3.10.x, uv 0.12.x
- Node.js 22.x, pnpm 11.x (`pnpm`이 PATH에 없으면 `scripts/verify.sh`가 Node에 포함된 corepack으로 실행한다)
- Tauri 네이티브 실행에는 별도로 Rust/Cargo와 Tauri 2의 macOS 전제조건이 필요하다. 웹 개발 셸은 Rust 없이 실행 가능하다.

### 설치

```bash
uv sync --all-groups
pnpm install --frozen-lockfile
```

### API

```bash
uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8765
curl http://127.0.0.1:8765/health
curl http://127.0.0.1:8765/version
```

합성 AAPL 1분봉과 Coverage 계약은 다음처럼 확인한다. 이 경로는 로컬 fixture만 읽고 외부 네트워크를 호출하지 않는다.

```bash
curl --get http://127.0.0.1:8765/v1/market/bars \
  --data-urlencode 'instrument_id=us:aapl:xnas:2026' \
  --data-urlencode 'start_utc=2026-10-09T13:30:00Z' \
  --data-urlencode 'end_utc=2026-10-09T13:34:00Z' \
  --data-urlencode 'timeframe=1m'
```

영속 cache를 사용하려면 쓰기 가능한 로컬 디렉터리를 명시한다. 설정하지 않으면 API는 파일을 생성하지 않고 합성 Provider를 직접 사용한다.

```bash
SIW_DATA_DIR=data uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8765
```

`data/metadata.sqlite3`에는 migration·Coverage·수집 작업·revision pin·복구 journal이 저장되고, bar는 `data/bars/` 아래 source/instrument/timeframe/거래소 세션 날짜(`session_date`, America/New_York 기준)/revision별 Parquet part로 저장된다. 여러 프로세스가 같은 디렉터리를 열 수 있으며 `data/owners/`의 프로세스별 잠금으로 살아 있는 프로세스의 작업은 복구 대상에서 제외한다([ADR 0004](docs/decisions/0004-multi-process-store-and-point-in-time-contract.md)). 이 디렉터리는 Git에서 제외되며 네트워크 파일 공유용이 아니다.

### 거래 세션과 집계

- 정규장·휴장·반장은 `exchange-calendars`의 XNAS→XNYS 일정으로 계산한다. 지원 범위는 2000-01-03~2030-12-31로 고정되어 있고, 범위 밖 요청은 `422 invalid_market_data_query`로 거부한다.
- pre/regular/post는 `America/New_York` 기준의 버전된 정책이며 공급업체 entitlement를 의미하지 않는다.
- 5m/15m/30m/60m는 세션 시작에 맞춰 집계하고 세션을 넘겨 합치지 않는다.
- 파생 bar의 `quality`와 `lineage`에는 결측·미확정 상태, source revision, 기대/관측 1분봉 수와 calendar version이 남는다. calendar version은 라이브러리 버전이 아니라 고정 범위 일정의 SHA-256 fingerprint다([ADR 0005](docs/decisions/0005-calendar-fingerprint-query-boundary-and-job-lifecycle.md)).

`GET /v1/market/bars`는 `timeframe=1m|5m|15m|30m|60m`을 지원한다. 큰 timeframe은 같은 cache·cutoff의 1분봉을 요청마다 세션 기준으로 집계한다. 요청 범위는 세션 bucket 경계에 맞아야 하며, 맞지 않으면 422를 반환한다. 일부 1분봉만 있는 bucket은 `quality: partial`로 표시된다([ADR 0007](docs/decisions/0007-aggregated-api-cache-composition-and-backfill.md)).

```bash
curl --get http://127.0.0.1:8765/v1/market/bars \
  --data-urlencode 'instrument_id=us:aapl:xnas:2026' \
  --data-urlencode 'start_utc=2026-10-09T13:30:00Z' \
  --data-urlencode 'end_utc=2026-10-09T13:45:00Z' \
  --data-urlencode 'timeframe=15m'
```

#### 상시 실행(이 개발 컴퓨터, LaunchAgent)

2026-11-14부터 이 컴퓨터에서는 API를 사용자 LaunchAgent `com.siw.api.serve`가 늘 띄운다(수집기 `com.siw.collector.watch-condition`·`watch-halts`와 같은 방식). 세션이 미리보기 서버로 띄운 API는 세션이 끝나면 꺼졌기 때문이다.

- **코드:** 배포본 `~/.local/share/siw/collector-app`(이 저장소의 git worktree, `origin/main`에 detached)과 그 `.venv`. 원래 체크아웃은 작업 브랜치에 있을 수 있어 쓰지 않는다.
- **설정:** `--env-file`은 원래 체크아웃의 `.env`. `.env`의 상대 경로 `SIW_DATA_DIR=data`가 배포본 기준으로 풀리지 않도록 plist의 `EnvironmentVariables`에서 `SIW_DATA_DIR`을 원래 체크아웃의 `data` 절대 경로로 준다(uvicorn `--env-file`은 이미 있는 환경 변수를 덮어쓰지 않는다).
- **로그:** `~/Library/Logs/siw/api.log`, `api.err.log`. `KeepAlive`라 꺼지면 다시 뜬다.
- **우선순위:** plist의 `ProcessType`은 `Standard`다. `Background`로 두면 macOS가 CPU·디스크를 제한해 시작이 45초~3분으로 늘었다(보통 4~7초, 2026-11-15 측정). 요청 처리도 같은 제한을 받는다.
- **새 판 반영:** main에 병합된 뒤 배포본을 갱신하고 다시 띄운다. 의존성이 바뀌었으면 배포본에서 `uv sync`도 한다. 수집기는 각자 다시 띄워야 새 코드를 쓴다.

```bash
git -C ~/.local/share/siw/collector-app fetch origin && git -C ~/.local/share/siw/collector-app checkout --detach origin/main
launchctl kickstart -k gui/$UID/com.siw.api.serve
```

- **다시 띄우는 동안:** API가 내려갔다 뜨는 몇 초(보통 4~7초, 시작 중에 또 다시 띄우면 1분 가까이) 동안 차트·시세 요청은 실패하거나 시간 초과된다. 2026-11-23 오후 PR을 병합할 때마다 다시 띄워(15:30~16:48 7번, 22:52·23:03) 그 사이 차트가 시간 초과됐다(mondash 323). 여러 PR을 연달아 병합할 때는 마지막에 한 번만 다시 띄우고, 다시 띄운 뒤 `curl -s http://127.0.0.1:8765/health`로 응답을 확인한 다음에 또 띄운다.

- 데스크톱 앱(Tauri)은 8765가 응답하면 API를 새로 띄우지 않고 그대로 쓴다. 다른 판으로 확인하려면 아래처럼 대체 포트를 쓴다.

포트 `8765`이 사용 중이면 API와 데스크톱을 같은 대체 포트로 맞춘다.

```bash
uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8123
VITE_API_BASE_URL=http://127.0.0.1:8123 pnpm dev
```

### Desktop 개발 셸

```bash
pnpm dev
```

기본 주소는 `http://127.0.0.1:5173`이다. API(`uv run uvicorn services.api.main:app --port 8765`)에 연결되면 차트 2개가 있는 workspace가 열린다([ADR 0008](docs/decisions/0008-chart-workspace-slice.md)).

- 각 차트는 종목(합성 `SYNTH`, AAPL 표본), timeframe(1m~60m), 세션 날짜, 정규장/연장장을 따로 설정한다.
- 시간 축과 결측 구간은 미국 동부시간(ET)으로 표시한다. 세션 경계는 API의 `GET /v1/market/sessions/{date}`에서 받는다.
- 일부만 관측된 bar와 미확정(provisional) bar는 회색으로 그린다. 각 차트 아래에 Coverage, 품질, 세션, source·revision lineage, 결측 구간이 표시된다.
- `Sync visible time range`를 켜면 두 차트의 보이는 시간 범위가 함께 움직인다.
- workspace는 이름을 붙여 저장·전환·이름 변경·삭제할 수 있다. 이 기기의 브라우저 저장소에 저장되고 새로고침 후 복원된다.
- `Trading Terminal`, `Trade Review` 템플릿은 `Apply to both charts`를 눌러야만 적용된다. 각 차트의 종목·날짜는 유지한 채 설정을 복사하고, `Undo`로 되돌릴 수 있다([ADR 0010](docs/decisions/0010-named-workspaces-and-layout-templates.md)).
- 종목 목록은 `GET /v1/market/instruments`에서 받는다. `SYNTH`는 `uv run python -m services.market_data.synthetic && pnpm format`으로 다시 생성하는, 실존하지 않는 합성 데이터다.

Tauri 2 전제조건을 설치한 환경에서는 `pnpm desktop:tauri`를 사용한다. SIW Agent를 Linux(Ubuntu 24.04)에서 돌리는 방법은 [ADR 0045](docs/decisions/0045-agent-on-linux.md)에 있다.

### 거래 기록(수동·가상)

API를 `SIW_DATA_DIR=data`로 실행하면 차트의 캔들을 클릭해 두 종류의 기록을 남길 수 있다([ADR 0009](docs/decisions/0009-manual-and-hypothetical-trade-ledgers.md)). 이 기록은 `data/journal.sqlite3`에 시장 데이터와 분리해 저장된다. `SIW_DATA_DIR` 없이 실행하면 기록 API가 503을 반환하고, 화면에도 기록 기능이 꺼져 있다고 표시된다.

- **Actual execution(수동, 미검증)**
  - 사용자가 실제로 체결했다고 주장하는 기록이다. 매수·매도, 수량, 체결가, 수수료, 시간 정밀도, ET 체결 시각을 입력한다.
  - 클릭한 캔들은 참고 정보로만 표시되며, 가격이나 시각을 미리 채우지 않는다. 서머타임 전환 때 존재하지 않거나 모호한 ET 시각은 거부한다.
- **Hypothetical scenario(가상)**
  - 롱/숏 방향, 진입·청산가, 수량, 총수수료, 주당 슬리피지를 입력한다. 진입 시점은 클릭한 캔들이고, 청산 시점은 ET로 입력한다.
- **표시와 P&L**
  - 두 원장은 별도 표와 별도 P&L로 표시하며 합산하지 않는다. 수동 원장은 FIFO 실현손익을 계산하고, 시각을 모르는 체결은 계산에서 뺀다.
  - 차트 마커는 수동 기록이 파란 화살표, 가상 기록이 보라색 원(진입)·사각형(청산)이다.
- **API:** `POST/GET /v1/trades/manual`, `POST/GET /v1/scenarios`. 같은 ID로 같은 요청을 다시 보내면 저장된 기록을 돌려주고, 다른 내용이면 409로 거부한다.
- **계좌:** 계좌 정보는 받지 않는다. 메모에도 계좌번호나 인증 정보를 쓰지 않는다.

### Alpaca 시세 연결(프로토타입)

기본 데이터는 합성 데이터다. `SIW_MARKET_DATA_PROVIDER=alpaca`를 설정했을 때만 Alpaca Market Data API v2에서 읽기 전용으로 1분봉을 받는다([ADR 0012](docs/decisions/0012-alpaca-prototype-provider.md)). 주문 API는 호출하지 않는다.

1. Alpaca 대시보드에서 API 키를 발급한다. 시세 조회에는 paper 계정 키로 충분하다.
2. 저장소 루트에서 `.env.example`을 `.env`로 복사하고 설정을 채운다. 키는 `.env`에 넣지 않고 화면에서 등록한다(아래 [시세 키 관리](#시세-키-관리)). `.env`는 Git에서 제외되어 있다.

```bash
cp .env.example .env
```

| 변수                          | 의미                                                                                                                                                                                           |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `SIW_MARKET_DATA_PROVIDER`    | `alpaca`로 설정하면 사용한다. 기본값은 `fake`                                                                                                                                                  |
| `SIW_ALPACA_FEED`             | `sip`(기본, 통합 시세. 무료 요금제는 최근 15분 제외) 또는 `iex`(IEX 단독, 실시간이지만 거래량의 일부)                                                                                          |
| `SIW_ALPACA_SYMBOLS`          | `SYMBOL:MIC` 목록. 기본 `SPY:ARCX,AAPL:XNAS,MSFT:XNAS`                                                                                                                                         |
| `SIW_ALPACA_DELAY_MINUTES`    | bar가 이 계정에 공개되기까지의 지연(분). 기본은 sip 15, iex 0                                                                                                                                  |
| `SIW_ALPACA_FINALITY_MINUTES` | bar를 확정으로 볼 때까지의 시간(분). 기본 15                                                                                                                                                   |
| `SIW_DATA_DIR`                | 로컬 cache와 등록한 키의 이름표를 저장할 디렉터리. 키를 쓰는 공급업체는 이 값이 필수다. NAS 공유 폴더는 아직 지원하지 않는다                                                                   |
| `SIW_MARKET_DATA_DIR`         | 시세 저장소(`metadata.sqlite3`·`bars`·`ticks`)만 다른 폴더에 둘 때(ADR 0046 3단계, 보통 `$STOCK_SHARED_DATA/market`). 없으면 `SIW_DATA_DIR`. 저장소가 `SIW_DATA_DIR`에 남아 있으면 열지 않는다 |

3. API를 실행하고 화면의 `Market data keys`에서 Alpaca 키를 등록한다.
4. 키 확인: 최근 거래일 정규장 첫 30분을 한 번만 요청하고 결과 요약을 출력한다. 키는 출력하지 않는다. `--label`로 특정 키만 쓸 수 있다.

```bash
set -a; source .env; set +a; uv run python -m services.market_data.alpaca check --symbol SPY
```

API 실행: `.env`를 읽어 실행한다. 화면에서 종목을 `SPY` 등으로 바꾼다.

```bash
uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8765 --env-file .env
```

Alpaca 데이터에서 체결이 없는 분은 bar가 오지 않는다. 이 분은 결측이 아니라 `provider_no_bar`(체결 없음)로 표시하며, 가격을 만들어 넣지 않는다. 최근 15분(sip 무료 요금제)은 `outside_entitlement`, 아직 확정 전인 분은 `not_yet_final`로 표시한다. 오류 응답 코드는 다음과 같다: 키나 요금제가 거부되면 502 `provider_auth_failed`, 호출 한도에 걸리면 503 `provider_rate_limited`, 일시 장애는 503 `provider_unavailable`이다.

### 증권사 시세 연결(한국투자·토스·키움·메리츠, 확인 대기)

`SIW_MARKET_DATA_PROVIDER`를 `kis`, `toss`, `kiwoom`, `meritz` 중 하나로 설정하면 해당 증권사의 미국주식 1분봉을 읽기 전용으로 받는다([ADR 0013](docs/decisions/0013-broker-market-data-adapters.md)). 미래에셋은 미국주식 시세용 공식 API가 없어 연결하지 않았다.

- **주문 차단:** 증권사 API는 주문 기능이 같은 토큰에 묶여 있다. 그래서 adapter는 토큰 경로와 차트 경로 외의 호출을 구조적으로 차단한다.
- **키 관리:** 키는 화면의 `Market data keys`에서 계좌별로 등록한다([시세 키 관리](#시세-키-관리)). 토큰은 메모리에만 보관한다.
- **보수적 기본값:** 장전·장후 제공 여부를 확인하기 전까지 정규장만 다룬다. 범위 밖의 분은 `session_not_covered`로 표시한다.

| 증권사   | 화면 등록 키 / `.env` 필수 설정                | 주의                                                                                                                                                                                                                             |
| -------- | ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 한국투자 | App key, App secret                            | 토큰을 발급할 때마다 카카오톡 알림이 온다(1분당 1회). 분봉 이력은 약 1개월                                                                                                                                                       |
| 토스     | Client ID, Client secret                       | 설정 > Open API에서 이 컴퓨터의 IP를 허용 목록에 등록해야 한다. 새 토큰을 발급하면 이전 토큰이 무효가 된다. 일부 거래소 데이터이며, 본인 매매 용도로만 쓰고 제3자에게 제공하면 안 된다                                           |
| 키움     | App key, Secret key                            | 실계정 확인(2026-10-19): `cntr_tm`은 뉴욕 시각의 bar 시작이다(기본값, `SIW_KIWOOM_TIME_ZONE`으로 바꿀 수 있음). NYSE Arca ETF(SPY)는 거래소 코드 `NY`로 조회한다                                                                 |
| 메리츠   | App key, App secret / `SIW_MERITZ_MAC_ADDRESS` | 2026-10-12 공개 베타, 10-26 정식 출시 예정이다. 모든 호출에 이 컴퓨터의 MAC 주소(12자리)를 보내야 한다(API 요구사항). 분봉은 최근 40개만 제공해 더 오래된 분은 `beyond_source_history`로 표시한다. 본인 투자 용도로만 쓸 수 있다 |

확인 명령: 최근 거래일 정규장 첫 30분을 한 번 요청한다. 증권사가 보낸 첫 원본 레코드와 변환된 UTC bar 시작을 나란히 출력하며, 키는 출력하지 않는다.

```bash
set -a; source .env; set +a; uv run python -m services.market_data.broker_check --provider kis --symbol SPY
```

### 화면 언어

사이드 메뉴 아래 `언어/Language`에서 영어와 한국어 중 고른다. 선택은 이 기기에 저장되고, 처음에는 브라우저 언어를 따른다. API 서버가 보내는 오류 메시지는 영어로 표시된다.

### 시세 키 관리

시세 공급업체의 키는 화면 아래쪽 `Market data keys`에서 등록한다([ADR 0014](docs/decisions/0014-provider-key-registry.md)). `.env`의 키 변수는 읽지 않는다.

- **저장:** secret 값은 OS 키체인(macOS 키체인, Windows 자격 증명 관리자)에 저장한다. `SIW_DATA_DIR/credentials.sqlite3`에는 이름표·계좌번호 끝 4자리·순서만 남는다. 등록한 secret은 화면에 다시 보여 주지 않으며, 교체하거나 삭제만 할 수 있다.
- **여러 키:** 증권사 API는 계좌마다 키가 따로 나오므로 한 증권사에 여러 키를 등록할 수 있다. 위에서부터 차례로 쓰고, 한 키가 호출 한도 오류를 받으면 약 1분 동안 건너뛰고 다음 키로 요청한다. 처리량을 늘리려고 키를 번갈아 쓰지는 않는다. 다른 오류(인증 실패 등)는 다른 키로 넘기지 않고 그대로 보여 준다.
- **사용할 공급업체:** 여전히 `.env`의 `SIW_MARKET_DATA_PROVIDER`로 고른다. 그 공급업체의 키에만 동작 상태(사용 중, 한도 대기, 오류)가 표시된다.
- **접근 제한:** 키 API는 이 컴퓨터(127.0.0.1)에서 앱 출처로 온 요청만 받는다. 다른 웹페이지나 다른 호스트 이름으로 온 요청은 403으로 거부한다.
- **API:** `GET/POST /v1/credentials`, `PATCH/DELETE /v1/credentials/{id}`, `PUT /v1/credentials/{id}/secrets`, `POST /v1/credentials/{id}/move`

### 증권사 거래내역 CSV·엑셀 가져오기

화면 아래쪽 `Import broker statement (CSV or Excel)`에서 CSV 또는 엑셀(.xlsx) 파일을 고르고 증권사 이름을 입력한 뒤 `Preview`를 누른다. 가져온 행은 수동 기록·가상 기록과 별도인 세 번째 원장(statement import)이 된다([ADR 0011](docs/decisions/0011-broker-statement-csv-import.md)).

- **열 매핑**
  - 헤더 이름으로 열을 자동 추천하고, 화면에서 바꿀 수 있다.
  - 매핑한 열만 읽는다. 원본 파일과 매핑하지 않은 열(계좌번호 등)은 저장하지 않으며, 파일 SHA-256·이름·행 번호만 출처로 남긴다.
- **행 분류:** 새 행 / 이미 가져온 행 / 중복 가능 / 오류로 분류해 보여 준다.
  - 같은 증권사 체결 ID는 자동으로 건너뛴다. 같은 ID인데 내용이 다르면 오류로 표시한다.
  - ID 없이 같은 체결로 보이는 행은 "중복 가능"으로 표시한다. 행마다 가져오기·건너뛰기를 직접 정해야 커밋할 수 있으며, 동일한 정상 체결이면 둘 다 남길 수 있다.
  - 같은 파일은 한 번만 가져온다.
- **시간대:** offset이 없는 시각은 ET 또는 UTC 중 선택한 시간대로 읽는다. ET에서 서머타임 전환으로 존재하지 않거나 모호한 시각은 거부한다.
- **엑셀(.xlsx)**([ADR 0064](docs/decisions/0064-trade-history-to-strategy.md) §3.1, LLM 없음): 시트와 머리글 행(기본 1)을 고른다. 이름 없는 머리글 아래 칸은 읽지 않는다. 날짜·시각 서식 칸은 ISO 문자열로 바꾸고, 초는 서식에 보일 때만 쓴다(분까지만 보이면 분 정밀도). 병합 셀은 왼쪽 위 값을 범위 전체에 채우고, 머리글에서 데이터로 이어지는 병합은 거부한다. 숫자는 엑셀의 유효숫자 15자리로 맞춘다. 옛 .xls·암호 걸린 파일은 받지 않는다. 한국어 `매수`/`매도`와 `2026/12/04 09:31` 같은 연도 먼저 날짜도 읽는다(CSV 포함).
- **제한:** 파일당 1 MB·5,000행. 증권사 이름에 6자리 이상 숫자(계좌번호로 보이는 값)는 넣을 수 없다.
- **API:** `POST /v1/imports/trades/preview`, `POST /v1/imports/trades/commit`, `GET /v1/trades/imported`

### Collector

```bash
uv run python -m services.collector doctor
uv run python -m services.collector run
uv run python -m services.collector backfill --data-dir data \
  --instrument-id us:aapl:xnas:2026 \
  --start-utc 2026-10-09T13:30:00Z --end-utc 2026-10-09T13:40:00Z \
  --chunk-minutes 5
```

`doctor`는 외부 API를 호출하지 않으며 성공 시 JSON과 exit code `0`을 반환한다. `run`은 SIGINT/SIGTERM으로 정상 종료한다.

`backfill`은 합성 Provider만 사용하며, 범위 하나를 재개 가능한 수집 job 하나로 실행한다.

- **chunk 처리:** chunk마다 cache를 먼저 확인하고 checkpoint를 남긴다. 결측이 있는 chunk는 다시 조회한다.
- **재실행:** 이미 성공한 범위는 아무 작업도 하지 않는다. 중단되거나 실패한 job은 checkpoint부터 이어서 실행한다.
- **재시도와 간격:** 일시적 upstream 오류만 지수 backoff로 재시도한다(`--max-attempts`). upstream 호출 간격은 `--min-request-interval-seconds`로 둔다.
- **데이터 경로:** `--data-dir`가 없으면 `SIW_DATA_DIR`를 쓴다. API를 같은 디렉터리로 띄우면, 여러 chunk에 걸친 요청 범위도 upstream 호출 없이 cache에서 조합해 응답한다.
- **종료 코드:** `0` 성공·이미 성공·중단, `1` 실패, `2` 잘못된 인자·설정, `3` 다른 프로세스가 같은 job을 실행 중.

### 전체 검증

```bash
./scripts/verify.sh
```

이 명령은 Python 포맷·린트·타입·테스트, JSON Schema/semantic contract tests, TypeScript 포맷·린트·타입·테스트·빌드와 생성 타입 drift를 검사한다.

## 변하지 않는 기본 방향

- v1.5 확정 요구사항인 Alpaca/Massive **동등 미선정** 정책 유지.
- 증권사·유료 API는 권한/라이선스 별도 검증, 자동 결제·주문 기능은 없음.
- 백테스팅과 Agent는 후속 단계이며 Phase 0에서는 계약 정의까지만.
- 모든 거래 기록의 종류·출처·시간/세션/데이터 리비전 구분.
