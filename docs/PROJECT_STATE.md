# Project State — 실행 상태 및 미확정 결정

> 이 파일은 **진행 상황을 기록하는 동적 상태 파일**이다. AGENTS.md와 영구적 제품 명세에 임시 상태를 누적하지 않는다.

## 현재 상태 (2026-10-15 문서 대조 기준)

문서 탐색은 [문서 안내](README.md), 커밋별 누적 작업은 [구현 이력](IMPLEMENTATION_HISTORY.md)을 참고한다. 아래 기능 검증 기록은 별도 표시가 없으면 2026-10-12 실행 결과이며, 이번 문서 정리에서 재실행한 결과는 아니다.

- **Confirmed:** 미국 주식 중심 로컬 우선 워크스테이션. 차트별 독립 지표 및 선택 차트 프리셋 일괄 적용. 실제/수동/가상/백테스트 체결 분리. 1분봉 기본 저장과 소스 출처 무결성.
- **Decision:** 2026-10-22 사용자 결정으로 Alpaca를 미국 기본 공급업체로 선정했다([ADR 0035](decisions/0035-alpaca-default-us-provider.md)). Massive는 미검증 대체 후보이며, 증권사 API/공개 정보 수집원은 별도 출처로 병행한다. (이전: Alpaca와 Massive는 동등한 미선정 후보였다.)
- **Candidate register (2026-10-19):** 사용자가 지정한 13곳(Webull, Massive, Databento, Alpaca, 토스·키움·한국투자·메리츠·DB·LS·KB증권, ChartExchange, Unusual Whales)을 [공급업체 평가 8절](DATA_PROVIDER_EVALUATION_v1.5.md#8-후보-등록부-2026-10-19-사용자-등록)에 후보로 등록했다. 등록은 선정·결제·구현 승인이 아니며, 구현된 채널은 fake·Alpaca·KIS·토스·키움·메리츠뿐이다.
- **Runtime verified (2026-10-12):** macOS 15.7.9 x86_64, Python 3.10.19, uv 0.12.23, Node 22.23.2, pnpm 11.25.0, Tauri CLI 2.12.2. 2026-10-23 사용자 승인으로 rustup(minimal, `~/.cargo`, 셸 설정 파일 수정 없음)을 설치해 rustc·cargo 1.99.1을 쓴다. 이전에는 cargo·rustc가 없었다. 나머지 버전은 이번 정리에서 재검증하지 않았다.
- **Repository:** ZIP 배포 경로를 `git init -b main`으로 초기화하고 Phase 0 local baseline commit을 생성했다. 2026-10-19 원격 `origin`(https://github.com/pensivetraveler/stock-intelligence)을 연결하고 `main`을 푸시해 upstream으로 설정했다. 같은 날 GitHub에서 `main` 보호 규칙을 켰다: PR 필수(승인 0명), `verify` 검사 통과와 최신 상태 필수, 직선 이력, 강제 푸시·삭제 금지. 저장소는 공개 상태다.
- **Phase 0 status:** P0-01~P0-07의 코드·계약·로컬 품질 게이트 완료. Tauri native build는 2026-10-23 처음 성공했다(아래 "Tauri 네이티브 빌드"). `tauri dev`는 미실행이다.
- **Open questions:** 실제 공급업체 계정 권한/저장 라이선스, 향후 예산. Phase 0은 외부 계정 연결을 요구하거나 수행하지 않았다.
- **Phase 1A status:** `FakeMarketDataProvider`가 합성 AAPL 1분봉을 canonical `MarketBarsResponse`와 `CoverageManifest`로 `GET /v1/market/bars`에 반환한다. 동일 요청은 `fake-aapl-20261009-r1`을 결정적으로 반환하며, 누락은 보간하지 않고 `partial/empty`와 명시적 누락 구간으로 노출한다.
- **Phase 1B status:** 명시적 `SIW_DATA_DIR`에서 SQLite migration·Coverage·수집 작업·revision pin·복구 journal과 content-addressed immutable Parquet cache가 동작한다. cache hit는 upstream을 다시 호출하지 않고, 중복 요청은 파일·Coverage를 늘리지 않는다.
- **Phase 1C status:** XNAS/XNYS 정규장 calendar와 `America/New_York` DST, 2026 휴장·반장, 버전된 extended-hours 정책, session-aligned 5m/15m/30m/60m 집계가 동작한다. 모든 bar는 quality와 source/calendar lineage를 보존한다.
- **Public boundary:** API 버전은 `v1`, 앱 버전은 `0.4.0-dev`다. `GET /v1/market/bars`는 `timeframe=1m`만 허용하며 큰 timeframe 집계는 내부 모듈에만 구현되어 있다. 실제 공급업체 사후 정정·재수집은 미구현이다.
- **Next action:** 사용자 승인 후 실제 Provider PoC 준비 또는 Phase 2 차트 수직 슬라이스 중 우선 경로를 정한다. 실제 Provider adapter·백테스트는 아직 시작하지 않는다.
- **Execution gate:** 사용자가 확인 없이 진행하도록 승인한 시간대·집계·품질 범위(Phase 1C)는 완료했다. 이미 승인한 범위 안의 하위 작업은 재승인을 요구하지 않는다. 그 밖의 후속 단계는 `EXECUTION_PROCESS.md`에 따라 다음 경로를 확인한 뒤 진행한다.

## Phase 0 acceptance evidence — 2026-10-12

- **Git/bootstrap:** `git init -b main`, `uv sync --all-groups`, `pnpm install --frozen-lockfile`; `uv.lock`과 `pnpm-lock.yaml` 생성.
- **API:** 실제 Uvicorn을 포트 8123에서 두 번 기동해 `GET /health`, `GET /version`, 구조화 404와 재시작 후 동일 계약을 확인했다. 로컬 포트 8000은 기존 PHP 서비스가 사용 중이어서 검증에 8123을 사용했다.
- **Collector:** `python -m services.collector doctor` exit 0, 없는 config exit 2, `run`의 SIGTERM 정상 종료 exit 0 확인. 외부 호출은 없었다.
- **Contracts:** JSON Schema Draft 2020-12 metaschema, 11 valid/6 invalid fixture, Python/TypeScript semantic validator와 생성 TypeScript 선언 검증.
- **Desktop:** `pnpm dev`가 `http://127.0.0.1:5173`에서 HTTP 200. 연결 성공·non-2xx·거부 후 복구·잘못된 payload 상태 테스트 통과. `pnpm build` 성공.
- **Quality:** `./scripts/verify.sh` 최종 통과 — Ruff format/lint, mypy, pytest 26개, Prettier, ESLint, TypeScript typecheck, Vitest 계약 17개/UI 4개, Vite production build.
- **CI:** `.github/workflows/ci.yml`이 동일 verify 스크립트를 실행하도록 구성했다. 2026-10-19 첫 GitHub Actions 실행(run 39173054570)은 `pnpm-workspace.yaml`의 `allowBuilds.esbuild`가 pnpm 자리표시 값으로 남아 `ERR_PNPM_IGNORED_BUILDS`로 실패했다. 값을 `true`로 고쳤다.
- **Tauri:** `tauri-cli 2.12.2` 확인. 2026-10-23 `tauri build`로 `.app`을 만들고 실행해 API·실시간 연결을 확인했다. `tauri dev`(`pnpm desktop:tauri`)는 미실행이다.
- **Safety:** 시장 데이터·증권사·유료 API·계좌·주문·결제·크롤링 호출 없음. fixture는 합성 데이터이며 실제 키·계좌정보 없음.

## Phase 1A acceptance evidence — 2026-10-12

이 절의 한계는 Phase 1A 종료 당시 상태다. 영속 저장·거래소 시간 계산은 이후 Phase 1B/1C에서 구현했다.

- **Contracts:** `CoverageManifest`와 `MarketBarsResponse`를 JSON Schema 2020-12에 추가하고 Python/TypeScript semantic validator와 공통 valid/invalid fixture를 갱신했다.
- **Provider:** `MarketDataProvider` protocol 및 파일 기반 `FakeMarketDataProvider`를 추가했다. 1분봉·UTC 정렬·단일 pinned revision만 허용하며 중복 canonical identity를 fixture 로딩 시 거부한다.
- **API:** `GET /v1/market/bars`가 종목, UTC 범위, `1m`, 선택적 point-in-time cutoff를 검증한다. 알 수 없는 종목, 역전/비정렬/과도한 범위, 지원하지 않는 timeframe, 미래 cutoff는 구조화 오류로 거부한다.
- **Coverage:** fixture 결측과 cutoff 당시 미입수 bar를 서로 다른 reason으로 기록하며, OHLCV를 발명하거나 다른 source를 혼합하지 않는다.
- **Safety:** 네트워크 호출 차단 상태의 provider 단위 테스트를 통과했다. DB, Parquet, 외부 API, 계정, credential은 사용하지 않았다.
- **Actual API:** `uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8124`로 기동해 합성 범위 요청 HTTP 200/4 bars/complete coverage와 미지원 종목 HTTP 404를 확인하고 정상 종료했다. 샌드박스 내부 최초 포트 bind는 권한 제한으로 실패해 승인된 로컬 실행으로 재검증했다.
- **Quality command:** `UV_CACHE_DIR=/private/tmp/siw-uv-cache ./scripts/verify.sh` 최종 통과 — Ruff/mypy, pytest 44개, Prettier/ESLint/TypeScript typecheck, Vitest 계약 20개/UI 4개, production build, 생성 타입 drift 검사 통과.
- **Remaining limits:** 현재 fixture는 AAPL 4분 합성 표본뿐이고 영속 저장·재시작 복구는 없다. 요청 분 수는 단순 1분 경계로 계산하며 거래소 휴장·DST·반장·세션별 예상 interval 계산은 Phase 1C 범위다. 실제 공급업체 품질·권한·저장권은 계속 `unverified`다.

## Phase 1B acceptance evidence — 2026-10-12

이 절의 시간대·캘린더 미구현 기록은 Phase 1B 종료 당시 상태이며 이후 Phase 1C에서 보완했다.

- **Migration/metadata:** 번호 기반 SQL migration으로 SQLite에 schema history, dataset revision, Coverage, acquisition job/checkpoint, revision pin, write journal을 생성한다. 재적용은 무변경이며 적용된 migration checksum 변경을 거부한다.
- **Parquet/atomicity:** PyArrow 25.0.1로 source/instrument/timeframe/UTC date/revision partition을 생성한다. canonical payload SHA-256 파일명, temp write, file/directory fsync, same-directory rename과 journal commit을 사용한다.
- **Recovery/idempotency:** 동일 요청 재저장은 Parquet·Coverage·journal 수를 늘리지 않는다. 실행 중 job은 재시작 후 checkpoint를 보존한 `interrupted`로 전환되고, rename 후 metadata commit 전 중단은 journal에서 복구된다. disk replace 실패는 temp/visible Coverage를 남기지 않는다.
- **Integrity/pinning:** cache read마다 Parquet payload hash와 canonical 계약을 재검증한다. revision pin은 재시작 후 유지되고 eviction guard를 차단하며, 같은 pin ID를 다른 revision에 재사용할 수 없다.
- **Actual API:** 임시 `SIW_DATA_DIR`로 Uvicorn을 포트 8125에서 기동해 HTTP 200 요청이 SQLite 1개/Parquet 1개/journal 1개를 생성함을 확인했다. 서버 재시작 후 응답 bytes가 동일했고 파일과 metadata 수가 증가하지 않았다.
- **Quality command:** `UV_CACHE_DIR=/private/tmp/siw-uv-cache ./scripts/verify.sh` 최종 통과 — Ruff/mypy, pytest 55개, Prettier/ESLint/TypeScript typecheck, Vitest 계약 20개/UI 4개, production build와 생성 타입 drift 검사 통과.
- **Safety/scope:** 실제 Provider·계정·credential·주문·결제·크롤링 호출 없음. SQLite 파일의 네트워크 공유, 자동 retention/GC, 거래소 캘린더와 세션별 예상 interval은 구현하지 않았다.

## Phase 1C acceptance evidence — 2026-10-12

- **Calendar/DST:** `exchange-calendars` 4.13.2의 XNAS→XNYS schedule과 `America/New_York`를 사용한다. 2026-03-06/03-09 DST 전후 정규장 UTC 이동, 2026-11-26 휴장, 11-27 13:00 ET 반장을 검증했다.
- **Sessions:** 버전된 정책으로 pre 04:00–09:30 ET, regular calendar interval, post full day 20:00 ET/early-close day 17:00 ET를 분리한다. bar가 경계를 넘거나 선언 session과 calendar가 충돌하면 거부한다.
- **Aggregation:** 1m→5m/15m/30m/60m를 각 session 시작에 정렬하고 세션을 섞지 않는다. 60m 마지막 30분 bucket과 반장 경계를 별도로 검증했다.
- **Quality/lineage:** `PriceBar`에 complete/partial/provisional/unknown quality와 source revision, expected/observed source count, calendar ID/version lineage를 추가했다. 결측은 partial, 미확정 source는 provisional이며 mixed revision·adjustment·source·calendar를 거부한다.
- **Coverage:** 기대 interval은 거래 가능한 pre/regular/post 분만 계산한다. 휴장 요청은 예상 0/empty Coverage로 남고 결측 bar를 발명하지 않는다.
- **Actual runtime:** 실제 Python 실행에서 2026-03-09 DST 이후 open `13:30Z`, 2026-11-27 반장 close `18:00Z`, 4/5개 source 분봉의 5m 결과 `partial`/expected 5/observed 4를 확인했다. 제한된 샌드박스에서는 PyArrow의 CPU cache `sysctlbyname` 조회 경고가 stderr에 나타났지만 exit 0과 계산 결과에는 영향이 없었다.
- **Quality command:** `UV_CACHE_DIR=/private/tmp/siw-uv-cache ./scripts/verify.sh` 최종 통과 — Ruff/mypy, pytest 70개, Prettier/ESLint/TypeScript typecheck, Vitest 계약 22개/UI 4개, production build와 생성 타입 drift 검사 통과.
- **Scope:** 실제 공급업체 entitlement와 extended-hours 제공 여부는 계속 미검증이다. 발표된 Nasdaq 23/5 일정은 현재 session 계약에 포함하지 않았으며 적용 시 새 정책·overnight 계약·검증이 필요하다.

## 문서 현행화 — 2026-10-15

- **변경:** `docs/README.md`, `docs/IMPLEMENTATION_HISTORY.md`를 추가하고 상태·진행 절차·로드맵·구조 문서 및 루트 README의 탐색 경로를 정리했다.
- **대조:** `git status --short`, `git log --oneline --decorate -8`, 단계별 `git show --stat`, `git remote -v`, API·calendar·aggregation 코드와 테스트 목록을 확인했다. 기준 커밋은 `1113ec2`, 원격 설정은 없으며 작업 시작 시 변경 파일도 없었다.
- **수정한 불일치:** 로드맵의 “코드 미구현” 문구, Phase 0 재착수 안내, 이미 승인한 Phase 1C 범위의 재승인 규칙, 정정 처리 완료로 오해할 수 있는 체크리스트를 수정했다.
- **검증 명령·결과:** `pnpm exec prettier --check README.md docs/README.md docs/IMPLEMENTATION_HISTORY.md docs/PROJECT_STATE.md docs/EXECUTION_PROCESS.md docs/IMPLEMENTATION_ROADMAP.md docs/REPOSITORY_STRUCTURE.md` 통과, `git diff --check` 통과. Node로 변경 문서 7개의 상대 링크 26개를 검사해 누락 0개를 확인했다.
- **미실행:** 기능 테스트·서버 재기동·Tauri native·원격 CI는 이번 문서 정리에서 **미실행**이다. 과거 테스트 수는 당시 기록으로 보존한다.
- **다음 작업:** Phase 2 합성 데이터 차트 또는 Phase 1D 실제 Provider PoC의 우선 경로 확정. 이번 변경은 문서 정리이며 새 기능 단계 착수를 의미하지 않는다.

## 검토 결함 수정 — 2026-10-16

- **변경 파일:** `services/api/main.py`, `services/market_data/{calendar,fake,storage}.py`, `packages/contracts/validator.py`, `tests/{api,contracts,market_data}/…`
- **500 응답:** `exchange-calendars`의 로드 범위(현재 날짜 기준 약 20년 전~1년 후) 밖 날짜는 `CalendarError`로 변환하고 Fake provider는 `422 invalid_market_data_query`로 반환한다. 저장소 오류는 `500 market_data_storage_error`, 그 밖의 예외는 `500 internal_error`로 내부 메시지 없이 `request_id` 오류 envelope과 `X-Request-ID` 헤더를 남긴다.
- **검증기 성능:** JSON Schema validator를 프로세스당 한 번만 컴파일한다(문서당 약 89ms → 무시할 수준, pytest 41s → 3s).
- **Revision 모호성:** 같은 요청에 여러 revision이 cache에 있으면 `CachedMarketDataProvider`는 임의 선택하지 않고 upstream이 명시한 revision을 가져와 그 revision으로 다시 읽는다. `read_exact`의 fail-closed 동작은 유지한다.
- **Event loop 블로킹:** `GET /v1/market/bars`를 sync endpoint로 바꿔 SQLite·Parquet·calendar 작업을 threadpool에서 실행한다.
- **검증:** 새 회귀 테스트 9개는 수정 전 코드에서 모두 실패하고 수정 후 통과함을 확인했다. `./scripts/verify.sh` 통과(exit 0) — Ruff/mypy, pytest 79개, Prettier/ESLint/typecheck, Vitest 계약 22개/UI 4개, build, 생성 타입 drift 검사. Tauri native·원격 CI는 **미실행**.
- **남은 위험:** 다중 프로세스 복구·미확정 bar 재사용 위험은 아래 항목에서 해소했다. TS 검증기는 가격 비교에 `Number`를 써 Python `Decimal`과 극단값에서 다를 수 있다. 모두 미수정.

## 데이터 안전성 위험 1~3 해소 — 2026-10-16

- **변경 파일:**
  - 코드: `services/market_data/storage.py`, `services/market_data/migrations/0002_store_owners.sql`, `packages/contracts/{validator.py,src/validator.ts}`
  - 테스트: `tests/market_data/test_storage.py`, `tests/fixtures/contracts/invalid/` 4개
  - 문서: `docs/decisions/0004-…`, `README.md`
- **다중 프로세스 복구:**
  - 각 store 인스턴스가 `owners/<owner_id>.lock`을 OS 잠금으로 보유하고, 이 owner를 journal과 job에 기록한다.
  - 복구는 owner가 종료된 작업만 처리하고, migration과 복구는 `maintenance.lock` 아래에서 직렬화한다.
  - 실패한 쓰기는 다른 프로세스가 참조했을 수 있는 content-addressed part를 지우지 않는다.
- **미확정 bar 재사용:** Coverage가 complete이고 모든 bar가 final일 때만 cache를 그대로 쓰고, 그 밖에는 upstream을 다시 조회한다.
- **Point-in-time 계약 (Python·TS 공통):**
  - final bar는 interval 종료 전에 공개될 수 없다.
  - 응답 bar는 요청 범위 안에 있어야 하고 시작 시각 기준으로 엄격히 정렬되어야 한다.
  - bar의 공개 시각이 cutoff 이후이면 거부한다.
- **검증:**
  - 새 테스트(Python 12개, TS 4개)는 이전 코드에서 모두 실패하고 수정 후 통과한다. 자식 프로세스를 실제로 kill하는 교차 프로세스 테스트도 포함한다.
  - `./scripts/verify.sh` 통과(exit 0) — Ruff/mypy, pytest 88개, Prettier/ESLint/typecheck, Vitest 계약 26개/UI 4개, build, 생성 타입 drift 검사.
- **미검증:** Windows 잠금 경로(`msvcrt.locking`), 네트워크 파일시스템(지원하지 않음), Tauri native, 원격 CI.
- **남은 위험:** 아직 job을 `succeeded`/`failed`로 끝내는 메서드가 없어서, Collector가 실제로 연결되면 job 종료 상태 전이를 정해야 한다.

## 남은 데이터 위험 4~8과 job 종료 처리 — 2026-10-16

- **변경 파일:**
  - 코드: `services/market_data/{provider,fake,storage,calendar,aggregation}.py`, `packages/contracts/src/validator.ts`
  - 테스트: `tests/market_data/test_{storage,calendar,aggregation,fake_provider}.py`, `packages/contracts/tests/contracts.test.ts`
  - fixture: calendar version 갱신, invalid fixture 1개 추가
  - 문서: ADR 0005, ADR 0003 상태, `README.md`
- **cache 전 query 검증 (4):** `validate_bars_query`가 cache 조회보다 먼저 UTC offset, 초 단위 정밀도, `end > start`를 검사한다. 소수점 초 `as_of_utc`가 cache key에서 잘려 cutoff 이후에 공개된 bar를 내주던 경로도 막는다.
- **calendar 버전과 범위 (5, 6):**
  - 지원 범위를 2000-01-03~2030-12-31로 고정했다.
  - `calendar_version`은 그 범위 일정의 SHA-256 fingerprint(`xnys-regular-…-sha256-2c7e1ffbb903c8b8`)다. 일정이 바뀌면 fixture guard 테스트가 실패한다.
  - calendar는 프로세스당 한 번만 불러온다.
- **공개 시각 비교 (7):** 집계 bar의 `available_at_utc`를 문자열이 아니라 시각으로 비교해 고른다.
- **TS decimal 비교 (8):** `compareDecimal`로 Python `Decimal`과 같은 정확한 비교를 한다.
- **job 종료:**
  - `complete_job`은 `succeeded`(종료 상태)로, `fail_job`은 짧은 코드와 함께 `failed`로 바꾼다. `failed` job은 `start_job`으로 재시도할 수 있다.
  - checkpoint와 종료는 job을 실행 중인 owner store만 할 수 있다.
- **검증:**
  - 새 동작 테스트(Python 6개, TS 8개)가 이전 코드에서 실패한다. calendar·aggregation 새 테스트는 이전 코드에서 import 단계부터 실패한다. 수정 후에는 모두 통과한다.
  - `./scripts/verify.sh` 통과(exit 0) — Ruff/mypy, pytest 98개, Prettier/ESLint/typecheck, Vitest 계약 34개/UI 4개, build, 생성 타입 drift 검사.
- **영향:** 이 변경 전에 만든 로컬 cache는 lineage에 `exchange-calendars-4.13.2`가 남아 있어 새 bar와 집계되지 않는다. 다시 만들어야 한다.
- **미검증:** Windows 잠금 경로, Tauri native, 원격 CI.

## 남은 운영 위험 9~17 정리 — 2026-10-16

- **변경 파일:**
  - 코드: `services/market_data/{storage,fake}.py`, `services/api/main.py`, `apps/desktop/src/App.tsx`
  - fixture: `services/market_data/fixtures/fake_aapl_1m_r1.json`(이동)
  - 스크립트와 버전 파일: `scripts/verify.sh`, `package.json`, `apps/desktop/package.json`, `tauri.conf.json`, `Cargo.toml`, `pyproject.toml`
  - 테스트: `tests/{api,market_data}/…`, `tests/test_versions.py`, `apps/desktop/src/App.test.tsx`
  - 문서: ADR 0006, ADR 0002 상태, `AGENTS.md`, `README.md`, `IMPLEMENTATION_HISTORY.md`
- **저장소:**
  - Parquet를 `America/New_York` 세션 날짜(`session_date=`)로 나눈다. 기존 `date=` part는 Coverage의 경로로 계속 읽는다.
  - 모든 SQLite 연결을 닫는다.
  - 복구에 실패한 journal은 자기 임시 파일만 지운다.
- **API:**
  - import 시 저장소를 열지 않는다. provider는 첫 사용 시 만들고, lifespan에서 미리 연다.
  - 합성 fixture는 `services/` 아래로 옮겼다.
  - `X-Request-ID`는 `[A-Za-z0-9._:-]{1,128}`일 때만 되돌려 주고, 아니면 새 UUID를 쓴다.
- **데스크톱:** 엔드포인트가 바뀌거나 unmount된 뒤 끝난 이전 health check는 화면이나 polling에 반영하지 않는다. 버전은 `package.json`에서 읽는다.
- **버전:** 제품 버전을 `0.4.0-dev`(PEP 440 `0.4.0.dev0`)로 통일했고, 여러 파일의 버전이 어긋나면 테스트가 실패한다.
- **환경:** `pnpm`이 PATH에 없으면 `verify.sh`가 임시 corepack shim을 쓴다.
- **AGENTS.md:** "Phase 0만 구현" 지시를 현재 상태 문서와 Gate를 따르는 범위 규칙으로 바꿨다.
- **검증:**
  - 새 테스트(Python 12개, 데스크톱 2개)는 이전 코드에서 실패하고 수정 후 통과한다.
  - `pnpm`이 PATH에 없는 셸에서 `./scripts/verify.sh` 통과(exit 0) — Ruff/mypy, pytest 110개, Prettier/ESLint/typecheck, Vitest 계약 34개/UI 6개, build, 생성 타입 drift 검사. `uv lock --check` 일치(버전 줄만 변경).
- **미검증:** Windows 잠금 경로, Tauri native(`0.4.0-dev` prerelease 버전의 Windows MSI 호환 포함), 원격 CI.

## Phase 1 내부 마무리(1E) — 2026-10-16

- **변경 파일:**
  - 코드: `services/market_data/{bars_service,storage,aggregation,calendar,fake}.py`, `services/collector/{backfill,cli}.py`, `services/api/main.py`
  - 계약: `packages/contracts/schemas/contracts.schema.json`, `generated/contracts.d.ts`
  - 테스트: `tests/conftest.py`, `tests/market_data/test_bars_service.py`, `tests/collector/test_backfill.py`, API·storage 테스트, 집계 응답 계약 fixture
  - 문서: ADR 0007, ADR 0002 상태, `README.md`, `EXECUTION_PROCESS.md`, `REPOSITORY_STRUCTURE.md`
- **공개 집계 API:**
  - `timeframe=5m|15m|30m|60m`. 요청마다 같은 cache·cutoff의 1분봉을 집계하고 저장하지 않는다.
  - 범위는 세션 bucket 경계에 맞아야 하며, 맞지 않으면 422다.
  - Coverage는 bar가 있는 bucket을 센다. 일부만 관측된 bucket은 `partial` bar로 표시한다.
  - 계약의 `CoverageManifest.timeframe`을 넓혔다(추가 변경이라 `schema_version` 0.1 유지).
- **cache 조합:** 같은 source·revision·cutoff를 가진, 결측 없는 cache 결과 여러 개가 요청 범위를 덮고 bar가 모두 final이면 upstream 없이 응답한다. 그렇지 않으면 upstream을 조회한다(결측 재수집).
- **Backfill:**
  - 범위 하나가 job 하나이고, chunk마다 checkpoint를 남긴다. 성공한 범위를 다시 실행하면 아무 작업도 하지 않는다.
  - 중단·실패한 job은 이어서 실행한다. 일시적 오류만 backoff로 재시도하고, 호출 간격을 둔다.
  - 종료 코드는 0/1/2/3이다.
- **검증:**
  - `./scripts/verify.sh` 통과(exit 0) — pytest 134개, Vitest 계약 35개·UI 6개, 생성 타입 drift 검사 포함.
  - 조합 테스트는 이전 storage 코드에서 실패한다. 새 모듈 테스트는 이전 코드에서 import 단계부터 실패한다.
  - 실제 런타임:
    - CLI backfill subprocess: 2 chunk 성공, 재실행 `already_succeeded`
    - uvicorn: 1m 200 complete, 5m 200 partial, 정렬 안 된 15m 422, 1990 422, 안전하지 않은 request ID 교체
    - 데이터 디렉터리: `session_date=` Parquet 1개
- **남은 범위:** 실제 Provider adapter·rate limit·entitlement(1D), 일봉(`1d`), manifest가 많을 때의 조합 성능, Windows·Tauri native·원격 CI 미검증.

## Phase 2A 차트 workspace — 2026-10-16

- **변경 파일:**
  - 백엔드: `services/market_data/{synthetic,fake,calendar,aggregation,storage,provider}.py`, `services/api/main.py`, `services/collector/backfill.py`, `services/market_data/fixtures/fake_aapl_1m_r1.json`
  - 계약: `packages/contracts/{schemas,generated,validator.py,src/validator.ts,package.json}`, 계약 fixture 6개
  - 데스크톱: `apps/desktop/{index.html,package.json}`, `src/{App,Workspace,ChartPanel,PriceChart}.tsx`, `src/{market-api,workspace-state,chart-data,chart-sync}.ts`, 테스트 5개, `styles.css`
  - 기타: `pnpm-lock.yaml`, `.claude/launch.json`(로컬 미리보기 서버 정의)
  - 문서: ADR 0008, README, EXECUTION_PROCESS, ROADMAP, REPOSITORY_STRUCTURE
- **기능:**
  - 차트 2개가 종목·timeframe·날짜·정규/연장장을 각자 설정한다.
  - 보이는 시간 범위를 동기화할 수 있고, 레이아웃을 저장·복원한다.
  - 불확실한 bar는 회색으로 그리고, Coverage·품질·세션·lineage·결측을 ET로 표시한다.
- **API:** `GET /v1/market/instruments`, `GET /v1/market/sessions/{date}`(읽기 전용, 공통 계약 `market_instruments_response`·`session_window`).
- **데이터:** 실존하지 않는 합성 `SYNTH`(2026-10-09 08:30–17:00 ET, 결측 3분, provisional 1개)를 결정적 생성기로 만들고, drift를 검사한다.
- **성능:** Python 검증기가 문서 kind별 정의만 검사한다(동치, 약 10배 빠름).
- **브라우저 검증에서 찾아 고친 결함:**
  - 연장장 집계 bucket이 세션 이름순으로 정렬되던 문제(응답 계약이 잡아 500)
  - 예기치 않은 500에 CORS 헤더가 빠져 UI가 "Failed to fetch"만 보이던 문제
  - `index.html`에 viewport·title이 없어 모바일 폭이 980 px이던 문제
  - 앞의 두 결함은 수정을 되돌리면 실패하는 회귀 테스트로 확인했다.
- **검증:** `./scripts/verify.sh` 통과(exit 0) — pytest 153개, Vitest 계약 41개·데스크톱 27개, lint·typecheck·build, 생성 타입 drift 검사. 실제 uvicorn·Vite와 in-app browser로 차트 렌더, 동기화, 종목·날짜 변경, 휴장일 안내, 새로고침 후 복원, 375 px 무가로스크롤을 확인했다.
- **미검증:** Tauri native(CSP에서의 차트·attribution 링크 포함), Windows, 원격 CI.

## Phase 2B·3A — 2026-10-16

- **변경 파일:**
  - 백엔드: `services/journal/{store,ledger,migrations/0001_journal.sql}`, `services/api/{main,journal_routes}.py`, `services/market_data/{storage,aggregation,bars_service,provider}.py`
  - 계약: `packages/contracts/{schemas,generated,validator.py,src/validator.ts}`, 계약 fixture
  - 데스크톱: `apps/desktop/src/{Workspace,ChartPanel,PriceChart,TradeEntry,JournalPanel}.tsx`, `src/{workspace-library,journal-markers,market-api}.ts`와 테스트
  - 문서: ADR 0009·0010, ADR 0008 상태, README, EXECUTION_PROCESS, ROADMAP, REPOSITORY_STRUCTURE, IMPLEMENTATION_HISTORY
- **2B:**
  - 이름 붙인 workspace(저장·전환·이름 변경·삭제, v1 이전)
  - Trading Terminal·Trade Review 템플릿의 명시적 적용과 독립 복사, 되돌리기(최대 20단계)
- **3A:**
  - 캔들 클릭으로 수동(실제, 미검증)·가상 기록을 남긴다. 캔들은 참고 정보이며, 가격·시각은 사용자가 입력한다.
  - 기록은 별도 `journal.sqlite3`에 append-only로 저장한다. 같은 요청의 재시도는 멱등하게 처리하고, 같은 ID에 다른 내용이면 409다.
  - ET 시각을 서버에서 UTC로 바꾸고, DST 공백·중복 시각은 거부한다.
  - 수동 원장은 FIFO P&L, 가상 원장은 시나리오별 P&L을 따로 계산해 따로 표시한다. 마커 모양·색도 원장마다 다르다.
- **성능:**
  - 브라우저에서 bars 요청이 약 4초 걸렸다. Parquet 재검증(내용 hash와 문서 검증이 대신 보장)과 provider가 검증한 집계 입력의 재검증을 없앴다.
  - 계약 `$ref`를 인라인해 서버 측 0.5~0.7초로 줄였다.
  - 계약 위반 cache part는 `CacheIntegrityError`로 거부한다(회귀 테스트 추가).
- **검증:** `./scripts/verify.sh` 통과(exit 0) — pytest 180개, Vitest 계약 45개·데스크톱 39개, lint·typecheck·build, 생성 타입 drift 검사. 실제 API(임시 `SIW_DATA_DIR`)와 in-app browser로 다음을 확인했다:
  - 템플릿 적용
  - 수동 매수 기록과 두 차트의 마커
  - 숏 시나리오(순 2.00 = 3.00 − 1.00)
  - 새로고침 후 유지
  - 12:47 ET → 16:47Z 저장
- **남은 범위:** 기록 정정·무효화, CSV/XLSX 가져오기, broker 확인 체결·대사, 계좌 구분, Tauri native·Windows·원격 CI 미검증.

## Phase 3B 거래내역 CSV 가져오기 — 2026-10-17

- **변경 파일:**
  - 백엔드: `services/journal/{csv_import,store,ledger}.py`, `services/journal/migrations/0002_statement_imports.sql`, `services/api/{journal_routes,main}.py`
  - 계약: `packages/contracts/{schemas,generated,validator.py,src/validator.ts}`, 계약 fixture, `tests/fixtures/statements/*.csv`
  - 데스크톱: `apps/desktop/src/{ImportPanel,JournalPanel,Workspace,ChartPanel}.tsx`, `src/{market-api,journal-markers}.ts`, 테스트, `styles.css`
  - 문서: ADR 0011, README, EXECUTION_PROCESS, ROADMAP, REPOSITORY_STRUCTURE, IMPLEMENTATION_HISTORY
- **계약:** `imported_execution`, `import_preview_response`, `import_batch`, `imported_ledger_response`를 추가했고, 포지션 항목은 공용 `LedgerPosition`으로 묶었다.
- **동작:**
  - 미리보기에서 열 매핑을 추천·편집하고 행을 새 행·이미 가져옴·중복 가능·오류로 분류한다.
  - 커밋할 때 서버가 미리보기를 다시 계산하고, 중복 가능한 행마다 사용자의 결정을 요구한 뒤 원자적으로 저장한다. 같은 파일(SHA-256)은 한 번만 가져온다.
- **원장:** 별도 statement import 원장과 FIFO P&L, 청록색 "I" 마커. 수동·가상 원장과 합산하지 않는다.
- **개인정보:** 원본 파일과 매핑하지 않은 열은 저장하지 않는다. 증권사 이름의 계좌번호형 숫자와 알 수 없는 요청 필드는 거부한다.
- **검증:**
  - `./scripts/verify.sh` 통과(exit 0) — pytest 222개, Vitest 계약 52개·데스크톱 40개, lint·typecheck·build, 생성 타입 drift 검사.
  - 실제 API와 브라우저로 다음을 확인했다:
    - 4행 미리보기: 새 행 2, 이미 가져옴 1, 오류 1
    - 커밋: 2행 가져옴, realized −0.30
    - 같은 파일 재미리보기 시 "already imported"
    - `journal.sqlite3`에 계좌번호가 없음
- **남은 범위:** 증권사별 preset·XLSX, batch 무효화·재가져오기, 수동 기록과의 대사, 계좌 구분, Tauri native·Windows·원격 CI 미검증.

## Phase 1D Alpaca 프로토타입 — 2026-10-17

- **사용자 결정:**
  - Alpaca로 프로토타입을 만들고, 이후 증권사 API 4곳을 대체 수단으로 연결한다.
  - Alpaca 무료 요금제는 최근 15분 제한이 있다. 증권사 API는 제한이 없어 보인다고 하셨으나 **미검증**이다.
  - 데이터는 우선 로컬에 저장하고, NAS·클라우드는 이후 검토한다.
- **변경 파일:**
  - 백엔드: `services/market_data/{alpaca,selection,provider,storage,aggregation,bars_service}.py`, `services/api/main.py`, `services/collector/{cli,backfill}.py`
  - 계약: `packages/contracts/{schemas,generated}`(결측 사유 확장)
  - 의존성: `pyproject.toml`·`uv.lock`(httpx를 런타임 의존성으로)
  - 설정·테스트: `.env.example`, `tests/market_data/test_alpaca.py`
  - 데스크톱: `apps/desktop/src/{ChartPanel,Workspace}.tsx`와 테스트
  - 문서: ADR 0012, AGENTS.md(공급업체 규칙 보완), decisions/README, README, EXECUTION_PROCESS, ROADMAP, REPOSITORY_STRUCTURE, IMPLEMENTATION_HISTORY
- **동작:**
  - `SIW_MARKET_DATA_PROVIDER=alpaca`일 때만 `GET /v2/stocks/bars`를 호출한다(읽기 전용, `adjustment=raw`, feed 명시, 페이지네이션).
  - 가격은 Decimal로 파싱한다. sip feed는 최근 15분을 요청하지 않는다(`outside_entitlement`).
  - 체결 없는 분은 `provider_no_bar`, 최근 분은 `not_yet_final`로 표시한다.
  - 오류는 502·503으로 분류해 반환한다. backfill은 인증·데이터 오류에서 재시도 없이 바로 실패한다.
- **보안:** 키는 `APCA_API_KEY_ID`·`APCA_API_SECRET_KEY` 환경 변수로만 받는다. 요청 헤더 외의 출력, `repr`, 오류 메시지에는 넣지 않는다(테스트로 확인).
- **검증:** `./scripts/verify.sh` 통과(exit 0) — pytest 247개(Alpaca 25개 포함), Vitest 계약 52개·데스크톱 41개, lint·typecheck·build. 키 없이 실행한 `alpaca check`는 설정 오류로 exit 2. Alpaca 테스트는 문서 형식의 응답을 쓰며 네트워크를 쓰지 않는다.
- **실계정 확인(2026-10-17):**
  - 사용자가 `alpaca check --symbol SPY`를 실행했다. 대상은 `alpaca-sip`, 2026-10-16 13:30–14:00Z이다.
  - 30/30분을 받았고 결측 사유는 없다. 가격은 응답 그대로 정확히 보존됐다(`772.5` 등).
  - 출력에 키는 없었다.
  - capabilities를 `integration_tested`로 올렸다. 요금제 권한(entitlement)은 feed·범위에 따라 달라 `unknown`으로 유지한다.
- **장시간 실계정 확인(2026-10-17):**
  - SPY 2026-10-16 04:00–20:00 ET를 sip feed, 페이지 크기 100으로 backfill했다. 3 chunk, HTTP 10회, 모두 200, 6.8초가 걸렸다.
  - 960분 중 921분에 bar가 있었고, 나머지 39분은 장전·장후의 `provider_no_bar`였다.
  - 하루 전체, chunk 경계를 넘는 14–15Z 범위, 정규장 5분봉 78개(일부 관측 0개)가 모두 upstream 요청 없이 cache에서 응답됐다.
  - IEX 거래량은 SIP의 2.40%였다.
  - 이 확인을 위해 cache 범위 조합이 체결 없는 분(settled gap)을 포함할 수 있게 했다(테스트 추가).
- **미검증:**
  - 장중 15분 경계와 호출 한도(주말이라 미실행)
  - 증권사 API의 제한·권리
  - NAS 저장: SQLite와 OS 잠금이 로컬 파일시스템을 전제하므로 별도 설계가 필요하다.

## Phase 1D 증권사 adapter — 2026-10-17

- **조사(공식 자료만 사용):**
  - 한국투자(해외주식분봉조회 HHDFS76950200), 토스(2026-08-13 공개 Open API, `/api/v1/candles`), 키움(REST `usa06011`)은 미국주식 1분봉을 제공한다.
  - 미래에셋은 미국주식 시세용 공식 API가 없다(해외선물 API만 있음). 근거와 미확인 항목은 ADR 0013에 정리했다.
- **변경 파일:**
  - 백엔드: `services/market_data/{broker_common,kis,toss,kiwoom,broker_check,selection,provider}.py`
  - 계약: `packages/contracts`(결측 사유 `session_not_covered`)
  - 설정·테스트: `.env.example`, `tests/market_data/test_brokers.py`
  - 문서: ADR 0013, README, EXECUTION_PROCESS, IMPLEMENTATION_HISTORY
- **안전:**
  - 허용 경로(토큰·차트) 외의 호출은 요청을 보내기 전에 `BlockedEndpointError`로 막는다. 주문 경로를 막는 테스트도 있다.
  - 키는 환경 변수로만 받고, 토큰은 메모리에만 보관한다. 오류 메시지와 `repr`에 비밀값이 없는 것을 확인했다.
- **보수적 기본값:**
  - 정규장만 다루고, 범위 밖은 `session_not_covered`로 표시한다.
  - 키움은 시각대를 명시하지 않으면 시작하지 않는다.
  - 같은 분이 중복되면 오류로 처리한다.
  - 수정주가 여부는 확인된 곳만 `raw`로, 한국투자는 `unknown`으로 표시한다.
- **검증:** `./scripts/verify.sh` 통과(exit 0) — pytest 266개(증권사 18개, Alpaca 26개 포함), Vitest 계약 52개·데스크톱 41개, 생성 타입 drift 검사. 키 없이 실행한 `broker_check`는 세 증권사 모두 설정 오류로 exit 2.
- **미검증:** 세 증권사 모두 실계정 미실행이다. 확인할 것은 시각대·bar 시작 의미, 장전·장후 포함 여부, 한국투자의 KEYB 첫 요청 동작, 키움의 `cntr_tm` 중복 여부다.

## 메리츠증권 채널 추가 — 2026-10-17

- **사용자 요청과 공식 확인:**
  - 공식 페이지에서 공개 베타(10/12–25), 정식 출시(10/26), 해외주식 지원, API 이용료 무료, 본인 투자 용도 한정·제3자 제공 금지를 확인했다.
  - 공식 명세 JSON에서 분봉 API(`/market/v1/overseas/candles/minutes`)를 확인했다. 최근 40개만 제공하고, 시각은 KST이며, 오류는 HTTP 500에 `rsp_cd`로 판정하고, `mac_address` 헤더가 필수다.
- **변경 파일:**
  - 백엔드: `services/market_data/{meritz,broker_common,selection,broker_check,provider}.py`
  - 계약: `packages/contracts`(결측 사유 `beyond_source_history`)
  - 설정·테스트: `.env.example`, `tests/market_data/test_brokers.py`
  - 문서: ADR 0013 보완, README, EXECUTION_PROCESS
- **설계:**
  - 다른 증권사와 같이 허용 경로만 호출하고, 토큰은 메모리에만 보관하며, 정규장만 기본으로 다룬다.
  - MAC 주소는 `SIW_MERITZ_MAC_ADDRESS`로만 받고 출력하지 않는다.
  - 최근 40개 밖의 분은 `beyond_source_history`로 표시한다.
- **검증:** `./scripts/verify.sh` 통과(exit 0) — pytest 272개(증권사 24개), Vitest 계약 52개·데스크톱 41개, 생성 타입 drift 검사.
- **미검증:** 실계정 확인이 필요하다(`broker_check --provider meritz`). 확인할 것은 `korea_hour`의 bar 시작·끝 의미, 장전·장후 포함, 토큰 오류 코드다.

## 시세 키 관리 — 2026-10-19

- **사용자 결정:**
  - 증권사 API는 계좌마다 키가 나오므로 화면에서 키를 관리한다.
  - secret은 OS 키체인에 저장하고, `.env`의 키는 쓰지 않는다.
  - 계좌는 별칭과 끝 4자리만 저장한다.
  - 호출 한도 오류가 나면 다음 키로 전환한다.
- **변경 파일:**
  - 백엔드: `services/credentials/{catalog,store,pool}.py`와 migration, `services/api/{credential_routes,main}.py`, `services/market_data/{selection,broker_check,alpaca}.py`
  - 계약: `credential_summary`, `credential_list_response`(secret 필드 없음, 계좌는 4자리만)와 fixture
  - 데스크톱: `apps/desktop/src/{KeysPanel,credential-api,market-api,App}.tsx`, `styles.css`와 테스트
  - 의존성: `keyring`
  - 문서: ADR 0014(0012·0013 보완), README, `.env.example`
- **동작:**
  - 화면 `Market data keys`에서 키를 추가·순서 변경·사용 여부·secret 교체·삭제(확인 후)할 수 있다. 등록한 secret은 다시 보여 주지 않는다.
  - 공급업체마다 키를 순서대로 쓴다. 한도 오류를 받은 키는 60초 동안 건너뛴다. 인증 실패 등 다른 오류는 다른 키로 넘기지 않는다.
  - 키 API는 루프백 Host와 허용된 Origin에서 온 요청만 받는다(그 외 403).
- **검증:**
  - `./scripts/verify.sh` 통과(exit 0) — pytest 297개(키 관리 22개 포함), Vitest 계약 55개·데스크톱 47개, 생성 타입 drift 검사.
  - 브라우저에서 패널이 표시되고 콘솔 오류가 없음을 확인했다. 실행 중인 API에서 외부 Origin 요청이 403으로 거부됨을 확인했다.
- **미검증:**
  - 실제 macOS 키체인 저장·읽기(테스트는 메모리 backend). 사용자가 화면에서 처음 등록할 때 확인한다.
  - Windows·Linux 키체인.
  - 실제 증권사 한도 오류에서의 전환.
- **이전 방식과의 차이:** 기존 `.env`의 키 변수는 더 이상 읽지 않는다. 화면에서 다시 등록해야 한다.
- **실계정 확인(2026-10-19, 화면에서 등록한 키 사용):**
  - **키체인:** 화면에서 Alpaca·토스·키움 키를 등록했다. 키체인 저장과 읽기가 실제 macOS에서 동작했다.
  - **Alpaca:** SPY 30/30분. 기존 `.env` 방식의 결과와 같다.
  - **토스:** SPY 30/30분. 첫 원본 레코드의 `timestamp`가 23:00 KST(=14:00Z)로 마지막 분의 끝이며, 문서의 bar 끝 의미와 맞는다.
  - **키움:**
    - **시각대:** AAPL 13:30–13:45Z를 뉴욕 시각으로 읽으면 15분 중 14분의 종가가 Alpaca SIP와 같다. 서울 시각으로 읽으면 범위 안에 bar가 없다. 그래서 `cntr_tm`은 뉴욕 시각의 bar 시작으로 확정하고 기본값으로 바꿨다.
    - **거래량:** SIP의 약 81%다.
    - **거래소 코드:** SPY(NYSE Arca)는 거래소 코드 `NA`로는 "종목 정보 없음"(1903) 오류가 나고, `NY`로는 30/30분을 받았다. ARCX를 `NY`로 매핑했다.
  - **capabilities:** 토스와 키움을 `integration_tested`로 올렸다.
  - **미확인:** 한국투자·메리츠(키 미등록). 키움의 정규장 이후 bar(20:28 ET)가 어떤 세션인지.

## 화면 언어 선택(영어·한국어) — 2026-10-19

- **사용자 요청:** 언어를 고를 수 있게 하고 영어와 한국어를 지원한다.
- **변경 파일:** `apps/desktop/src/{i18n.ts,I18nProvider.tsx,App,Workspace,ChartPanel,TradeEntry,JournalPanel,ImportPanel,KeysPanel}.tsx`, `chart-data.ts`, `styles.css`와 테스트
- **동작:**
  - 사이드 메뉴 아래 `언어/Language`에서 고른다.
  - 고른 언어는 이 기기의 localStorage(`siw.language`)에 저장한다. 처음에는 브라우저 언어를 따른다(`ko`로 시작하면 한국어, 그 외 영어).
  - 화면 문구, 결측 사유·세션·품질 표시, 오류 안내를 번역한다. 문구는 표시할 때 만들어서, 언어를 바꿔도 데이터를 다시 요청하지 않는다.
  - 번역하지 않는 것: API 서버가 보내는 오류 메시지, 종목 코드·출처 식별자 같은 데이터 값, 사용자가 붙인 워크스페이스 이름.
- **설계:** 외부 라이브러리 없이 React context와 사전 두 개를 쓴다. 한국어 사전은 TypeScript 타입으로 영어 키를 모두 갖도록 강제하고, 테스트로 두 언어의 `{변수}`가 같은지 확인한다.
- **검증:** `./scripts/verify.sh` 통과. 브라우저에서 한국어·영어 전환, AAPL 하루 차트와 요약 문구 번역을 확인했다.

## 터미널형 차트 화면 1단계 — 2026-10-20

- **사용자 요청:** TradingView와 비슷한 사용감의 화면을 단계적으로 만든다. 1단계는 화면 뼈대다. TradingView의 코드·아이콘·로고는 가져오지 않고 직접 구현했다(아이콘은 자체 SVG).
- **변경 파일:** `apps/desktop/src/{ChartPanel,PriceChart,Watchlist,Workspace}.tsx`, `market-api.ts`(`quote`), `i18n.ts`, `styles.css`와 테스트
- **동작:**
  - **차트 도구줄:** 종목 검색 팝업(입력 후 Enter로 첫 결과 선택, Esc로 닫기), 봉 단위 버튼, 정규장·장전후 버튼, 전날·다음 날 이동과 날짜 입력.
  - **왼쪽 도구 막대:** 자석(십자선을 시가·고가·저가·종가에 붙이기), 로그 눈금, 전체 보기. 그리기 도구는 3단계다. 자석·로그 설정은 아직 저장하지 않는다.
  - **범례:** 십자선 위치의 봉(없으면 마지막 봉)의 시가·고가·저가·종가, 봉 시가 대비 변화, 거래량을 보여 준다. 미확정 봉은 `미확정`으로 표시한다.
  - **관심종목:** 공급업체의 모든 종목을 보여 준다. 활성 차트 거래일의 정규장 60분봉으로 첫 시가와 마지막 종가, 시가 대비 등락률을 표시한다. 전일 종가 대비가 아니다(일봉 미구현). 행을 누르면 활성 차트의 종목이 바뀐다.
  - **활성 차트:** 차트를 누르면 활성 차트가 되고 테두리로 표시된다.
  - **상단 표시줄:** 한 줄로 줄여 차트 공간을 늘렸다.
- **검증:** `./scripts/verify.sh` 통과. 브라우저에서 Alpaca 데이터로 확인했다: 관심종목 SPY·AAPL·MSFT 등락률, 관심종목에서 차트 2로 MSFT 지정, 십자선을 따라 바뀌는 범례, 좁은 화면에서 관심종목이 아래로 내려가는 배치.
- **남은 단계:** 2단계 보조지표, 3단계 그리기 도구, 4단계 분할 레이아웃·리플레이.

## 전체 화면 터미널 레이아웃 — 2026-10-20

- **사용자 요청:** 사용자가 준 트레이딩 터미널 화면과 같은 구성으로 디자인한다. 배치와 밀도는 맞추되 아이콘·로고는 직접 그렸다(`icons.tsx`).
- **구성:**
  - **상단 도구줄:** 종목 검색, 봉 단위, 캔들, 보조지표(2단계 전까지 비활성), 차트 1개/2개 전환, 리플레이(4단계 전까지 비활성), 되돌리기, 워크스페이스 메뉴(저장·이름 바꾸기·삭제·템플릿·동기화)
  - **왼쪽 도구:** 십자선, 그리기 도구(3단계 전까지 비활성), 자석, 로그 눈금, 전체 보기
  - **차트 영역:** 기본은 차트 1개다. 2개 보기 설정은 `siw.chartSplit`에 저장한다. 데이터 정보는 차트 아래 접는 줄에 둔다.
  - **오른쪽 아이콘 줄과 패널:** 관심종목, 매매일지, CSV 가져오기, 시세 키 관리
  - **하단:** 거래일 이동·정규장/장전후, 미 동부 시계. 맨 아래 상태 줄에 연결 상태·버전·API 주소·언어 선택을 둔다. 왼쪽 사이드 메뉴는 없앴다.
- **검증:** 데스크톱 테스트 58개 통과(차트 1개/2개 전환, 비활성 도구, 패널 열고 닫기 추가). 브라우저에서 Alpaca 데이터로 차트 2개 보기와 매매일지 패널을 확인했다.

## 2단계 보조지표 — 2026-10-20

- **사용자 요청:** TradingView에서 제공하는 보조지표를 쓸 수 있게 한다. 표준 기술적 지표를 공개된 공식으로 직접 구현했다(TradingView의 코드는 쓰지 않음). 이번 묶음은 33개이고, 더 필요하면 추가한다.
- **목록:**
  - **추세:** SMA, EMA, WMA, VWMA, HMA, 엔벨로프, 파라볼릭 SAR, 슈퍼트렌드, 일목균형표, 아룬, DMI·ADX
  - **모멘텀:** RSI, MACD, 스토캐스틱, 스토캐스틱 RSI, CCI, 윌리엄스 %R, 모멘텀, ROC, 어썸 오실레이터, TRIX, 얼티밋 오실레이터
  - **변동성:** 볼린저 밴드, 켈트너 채널, 돈치안 채널, ATR, 볼린저 밴드폭, 볼린저 %B, 역사적 변동성
  - **거래량:** VWAP(거래일 기준), OBV, MFI, CMF, 거래량 이동평균
- **변경 파일:** `apps/desktop/src/{indicators.ts,IndicatorDialog.tsx,ChartPanel,PriceChart,Workspace}.tsx`, `workspace-state.ts`, `i18n.ts`, `styles.css`와 테스트
- **동작:**
  - 상단 `보조지표`에서 검색하거나 분류를 골라 누르면 활성 차트에 추가된다.
  - 가격 위 지표는 캔들 위에, 오실레이터는 아래의 별도 창에 그린다. RSI 70/30처럼 기준선이 있는 지표는 점선으로 표시한다.
  - 범례에 지표별 현재 값(십자선 위치 기준)이 나온다. 마우스를 올리면 설정·숨기기·삭제 버튼이 나타난다.
  - 지표 설정은 차트마다 따로 워크스페이스에 저장한다(AGENTS.md의 차트별 독립 규칙). 저장된 항목 중 모르는 지표는 버리고, 범위를 벗어난 값은 기본값으로 바꾼다.
- **데이터 안전성:**
  - 각 값은 그 봉과 이전 봉만으로 계산한다. 테스트에서 이력을 잘라도 이전 값이 바뀌지 않는 것으로 모든 지표의 미래 데이터 미사용을 확인했다.
  - 예외는 일목균형표의 후행스팬(오늘 종가를 과거 위치에 그리는 관례)이다. 리플레이(4단계)에서는 따로 막아야 한다.
  - 지표는 불러온 한 거래일의 캔들로만 계산한다. 그래서 기간이 긴 설정은 앞부분 값이 없다(전 거래일로 워밍업하는 것은 미구현).
  - 계산은 화면 표시용 부동소수점이며 회계 계산에는 쓰지 않는다.
- **검증:** 지표 단위 테스트 11개(교과서 값, 유한값, 미래 데이터 미사용)와 화면 테스트(추가·설정·숨기기·삭제·차트별 독립·분류 필터)를 추가했다. 데스크톱 테스트 73개 통과. 브라우저에서 Alpaca AAPL 5분봉에 볼린저 밴드·RSI·MACD를 그리고, 새로고침 후 유지되는 것을 확인했다.
- **관찰된 위험:** 관심종목 시세 요청(종목마다 거래일·60분봉 요청)과 차트 요청이 동시에 몰리면 API가 순서대로 처리해 차트 요청이 10초 클라이언트 제한을 넘을 수 있다. 관심종목 창을 두 개(패널과 떠 있는 창) 열었을 때 재현됐다. 아래 "관심종목 시세 요청과 차트 요청의 경합 수정"에서 해결했다.

## 관심종목 시세 요청과 차트 요청의 경합 수정 — 2026-10-20

- **증상:** Alpaca 공급업체에서 관심종목을 사이드 패널과 떠 있는 창에 함께 열면 AAPL 5분봉 장전후 차트 요청이 클라이언트 제한 시간 10초를 넘겨 "signal is aborted without reason"으로 실패했다.
- **원인:**
  - **서버:** 잠금은 없었다. bar 요청은 순수 Python CPU 작업이라 threadpool의 요청들이 GIL을 두고 다투며 사실상 하나씩 처리됐다. 캐시된 60분봉 요청 하나가 약 0.45초였고, 그중 절반 이상이 1분마다 `exchange_calendars`(pandas)로 같은 거래일 세션 창을 다시 계산하는 데 쓰였다.
  - **클라이언트:** 관심종목 화면마다 종목별로 세션 요청 1개와 60분봉 요청 1개를 차트 요청과 동시에 보냈다. 새로 고침 뒤 떠 있는 창이 다시 열리면 사이드 패널의 관심종목도 열려 요청이 두 배가 됐다.
- **변경:**
  - `services/market_data/calendar.py`: 세션 창을 (달력, 날짜)별로 프로세스 안에서 한 번만 계산한다. 달력 범위가 고정이라 값이 바뀌지 않는다.
  - `apps/desktop/src/session-quotes.ts`(`useSessionQuotes`): 관심종목 시세를 Workspace에서 한 번 요청해 두 화면이 함께 쓴다. 보이는 차트가 모두 로드된 뒤(성공·휴장·실패)에 요청한다.
  - 떠 있는 관심종목 창이 다시 열리면 사이드 패널은 닫힌 채로 시작한다.
  - 클라이언트 제한 시간 10초는 그대로 둔다. 경합이 없을 때 처음 받는 960분 범위 요청은 약 2.2초였다.
- **검증:**
  - 브라우저(작업 트리 API 8001, UI 5174, Alpaca): 차트 요청이 혼자 나간 뒤 관심종목 요청 3+3개가 이어졌다. 캐시 없는 2026-10-13은 차트 2.2초, 2026-10-19는 2.5초였다.
  - 같은 날의 캐시된 60분봉 요청 6개를 동시에 보냈을 때 가장 느린 응답이 2.59초(수정 전 API)에서 1.01초(수정 후)로 줄었다.
  - 데스크톱 테스트(차트 로드 후 시세 요청, 화면 전환 시 재요청 없음)와 `./scripts/verify.sh`를 실행했다.
- **남은 위험:** 캐시에서 읽은 bar의 JSON Schema 재검증이 캐시 요청 CPU의 대부분을 차지한다. 데이터 무결성 확인이라 이번에는 그대로 두었다. 차트 2개가 모두 처음 받는 긴 범위이면 서로 경합할 수 있다.

## 3단계 그리기 도구 — 2026-10-20

- **도구(왼쪽 도구 막대):**
  - 저장되는 그림: 추세선, 수평선(가격 표시), 피보나치 되돌림(0·0.236·0.382·0.5·0.618·0.786·1), 텍스트 메모
  - 임시 도구(저장하지 않음): 측정(가격 변화·%·캔들 수·시간), 확대(드래그한 시간 범위로)
  - 휴지통: 활성 차트의 현재 종목 그림을 지운다. 상단 되돌리기로 복구할 수 있다.
- **변경 파일:** `apps/desktop/src/{drawings.ts,DrawingLayer.tsx,PriceChart,ChartPanel,Workspace}.tsx`, `workspace-state.ts`, `i18n.ts`, `styles.css`와 테스트
- **동작:**
  - 그림은 (캔들 시각, 가격)에 고정되어 스크롤·확대·눈금 변경에도 같은 캔들에 남는다.
  - 자석을 켜면 클릭이 그 캔들의 시가·고가·저가·종가 중 가까운 값에 붙는다.
  - 도구를 쓰는 동안에는 차트가 끌려 움직이지 않는다. 한 번 그리면 십자선으로 돌아가고, Esc로 취소한다.
  - 십자선 상태에서 그림을 누르면 선택되고, ✕ 버튼이나 Delete 키로 지운다. 그림 위에서 휠을 굴려도 차트가 확대·축소된다.
- **저장:** 그림은 차트별 설정에 저장하며, 각 그림은 그린 종목을 기억해 그 종목을 볼 때만 보인다. 저장된 항목 중 잘못된 것은 불러올 때 버린다.
- **검증:**
  - 그림 계산 테스트 5개, 그리기 레이어 테스트 7개(선형 좌표 변환으로 클릭·생성·측정·확대·선택 삭제), 워크스페이스 테스트 2개(도구 전환·Esc, 지우기와 되돌리기)를 추가했다. 데스크톱 테스트 87개 통과.
  - 브라우저에서 Alpaca AAPL 5분봉에 추세선·수평선·피보나치·측정을 그렸다. 새로고침 후에도 그림이 유지되고, 확대해도 같은 캔들에 남으며, 그림 위 휠로 확대되는 것을 확인했다.

## 4단계 분할 레이아웃·리플레이 — 2026-10-20

- **분할 레이아웃:**
  - 상단 배치 버튼으로 차트 1개 / 2개(나란히) / 4개(2×2)를 고른다.
  - 워크스페이스는 항상 차트 4칸을 저장하고, 배치 모드(`layoutMode`)도 워크스페이스에 저장한다.
  - 이전에 저장한 2칸짜리 레이아웃은 불러올 때 3·4번 칸을 1번 차트의 종목·거래일로 채운다.
  - 예전 `siw.chartSplit` 값은 배치 모드가 저장되지 않은 레이아웃에서만 2분할로 읽는다.
  - 템플릿은 차트 두 개분 설정을 3·4번 칸에도 반복해 적용한다.
- **리플레이:**
  - 상단 `리플레이`를 누른 뒤 활성 차트에서 캔들을 클릭하면 그 캔들이 끝난 시각에서 시작한다.
  - 한 단계 앞·뒤로, 재생·일시정지, 속도 1x·2x·5x·10x를 쓸 수 있다. 한 단계는 활성 차트의 봉 하나이고, 불러온 마지막 캔들에서 멈춘다.
  - 리플레이 시각은 화면의 모든 차트에 같이 적용된다. 그 시각까지 끝난 캔들만 차트·보조지표·범례·매매 마커·캔들 클릭에 쓴다.
  - 하루 전체 기준인 데이터 정보 줄과 관심종목 가격은 리플레이 중 숨긴다.
  - 활성 차트의 거래일이나 종목을 바꾸면 리플레이가 끝난다.
  - 리플레이 시각은 시장 시각(캔들 종료 기준)이다. 공급업체의 공개 지연(예: Alpaca 무료 요금제 15분)은 반영하지 않는다.
  - 하루치 캔들은 이미 불러온 상태에서 화면과 계산에만 쓰지 않는다. 서버의 `as_of_utc` 기준 조회로 바꾸는 것은 후속 과제다.
- **차트 보기:** 캔들은 차트를 처음 불러올 때만 화면에 맞춘다. 보기가 최신 캔들까지 와 있으면 새 캔들을 따라가고, 과거로 옮긴 보기는 그대로 둔다.
- **변경 파일:** `apps/desktop/src/{replay.ts,Workspace,ChartPanel,PriceChart}.tsx`, `workspace-state.ts`, `workspace-library.ts`, `icons.tsx`, `i18n.ts`, `styles.css`와 테스트
- **검증:**
  - 테스트를 추가했다: 리플레이 계산 2개, 리플레이 흐름 2개, 레이아웃 저장 2개, 1·2·4분할 전환 1개. 데스크톱 테스트 94개가 통과했다.
  - 브라우저에서 Alpaca 데이터로 확인했다. 4분할(AAPL 5분·MSFT 1분·SPY 15분·MSFT 60분)에서 11:30 리플레이를 시작하고, 한 단계(12:30), 10배속 재생을 해 보았다. 재생은 마지막 캔들(16:00)에서 멈췄고, 차트가 새 캔들을 따라갔다.

## 보조지표 워밍업 — 2026-10-20

- **문제:** 지표를 그 거래일 캔들로만 계산해서, 기간이 긴 지표(예: RSI 14, MACD 26)는 장 초반 값이 비어 있었다.
- **변경:**
  - 차트에 지표가 있으면 같은 봉 단위·시간대로 이전 거래일 캔들을 필요한 만큼 더 불러온다(최대 10거래일, 달력으로 30일).
  - 필요한 수는 가장 긴 기간의 3배다(지수평균이 시작값 영향을 벗어나는 데 필요한 길이). 상한은 1,000개다.
  - 일목균형표는 선행스팬2 기간과 이동 간격의 합을 쓴다. 역사적 변동성의 연간 봉 수처럼 기간이 아닌 설정은 세지 않는다.
  - 워밍업 캔들은 계산에만 쓰고 그리지 않는다. 화면 거래일보다 앞선 캔들만 쓰므로 미래 데이터가 섞이지 않는다.
  - 지표가 없는 차트는 추가 요청을 하지 않는다. 불러오기에 실패하면 예전처럼 장중부터 값이 나온다.
  - VWAP은 거래일마다 새로 시작하므로 영향이 없다.
- **변경 파일:** `apps/desktop/src/{indicators.ts,ChartPanel.tsx}`와 테스트
- **검증:** 워밍업 길이·그리기 시작 위치 테스트와, 지표가 있을 때만 이전 거래일을 요청하는지 보는 화면 테스트를 추가했다. 데스크톱 테스트 97개 통과. 브라우저에서 Alpaca AAPL 5분봉의 볼린저 밴드·RSI·MACD가 04:00 첫 캔들부터 그려지는 것을 확인했다.

## 리플레이 시점 기준 조회 — 2026-10-20

- **변경:**
  - 리플레이 중에는 차트마다 그날 캔들을 API의 `as_of_utc`(리플레이 시각)로 다시 요청한다.
  - 그 시각에 이 계정이 실제로 받을 수 있었던 캔들만 쓴다. 공급업체 공개 지연(Alpaca 무료 요금제 15분)과 미확정 캔들이 반영된다.
  - 데이터 정보 줄은 하루 전체 요약 대신 그 시점 기준 요약을 보여 준다.
- **겹치는 단계:**
  - 서버 응답이 오기 전에는, 그리고 응답과 함께, 캔들 종료 시각 기준으로 한 번 더 자른다(기존 방식). 그래서 어떤 경우에도 리플레이 시각 이후 캔들은 그리지 않는다.
  - 요청이 진행 중이면 다음 요청은 가장 최근 리플레이 시각 하나로 합친다. 빠른 재생에서도 요청이 쌓이지 않는다.
- **함께 고친 문제:** 리플레이 시작 캔들을 고르는 동안 그림(추세선·피보나치 등) 위를 클릭하면 그림 선택으로 처리되어 리플레이가 시작되지 않았다. 고르는 동안에는 그림이 클릭을 받지 않게 했다.
- **변경 파일:** `apps/desktop/src/{market-api.ts,ChartPanel,PriceChart,DrawingLayer}.tsx`와 테스트
- **검증:**
  - API 클라이언트의 `as_of_utc` 쿼리, 리플레이 시작 시 시점 기준 요청, 고르는 동안 그림 클릭 비활성에 대한 테스트를 추가했다. 데스크톱 테스트 99개 통과.
  - 브라우저에서 Alpaca AAPL 5분봉으로 확인했다. 13:10 ET에 시작하면 `as_of_utc=17:10Z`로 요청해 107구간(12:55 ET까지, 15분 지연과 일치)을 받았다. 한 단계 진행하면 13:15 ET, 108구간이었다.

## 캔들 1,200개 기본값·커스텀 타임프레임·즐겨찾기 — 2026-10-20

- **사용자 요청:** 캔들은 기본 1,200개로 하고, 타임프레임을 직접 정할 수 있게 하며, 즐겨찾기한 타임프레임을 상단에 보여 준다. 일·주봉도 포함하기로 했으나 공급업체 일봉 연결이 필요해 다음 PR로 나눴다.
- **서버:**
  - 집계를 5·15·30·60분 고정에서 2~960분 사이 모든 정수 분(`Nm`)으로 넓혔다. 세션 경계 정렬과 출처 기록 방식은 그대로다.
  - 계약의 `timeframe`은 `Nm`와 다음 PR용 `1d`·`1w`를 받는다.
  - `GET /v1/market/sessions?end_date=&count=`(최대 120)를 추가했다. 그날을 포함한 최근 거래일 목록을 오래된 순으로 준다(`session_list_response`).
- **화면:**
  - 상단에 즐겨찾기 타임프레임 버튼을 둔다. 기본 즐겨찾기는 1m·5m·15m·30m·1h다. 60분 이상은 시간으로 표시한다(예: 120m → 2h).
  - ▾ 메뉴에서 프리셋(1·2·3·5·10·15·30·45분, 1·2·3·4시간)을 고르거나 별표로 즐겨찾기를 켜고 끈다. 직접 입력은 분 또는 시간 단위이고 16시간까지다. 즐겨찾기는 이 기기(`siw.timeframeFavorites`)에 저장한다.
  - 차트는 고른 거래일까지 약 1,200개 캔들을 불러온다. 인트라데이는 최대 60거래일이다(예: 5분 장전후 7거래일, 60분 정규장 60거래일 약 420개).
  - 그날 캔들을 먼저 보여 주고, 이전 거래일은 4개씩 동시에 받아 뒤에 채운다. 그날부터 끊김 없이 이어진 거래일까지만 표시한다.
  - 처음에는 최근 150개 캔들을 보이게 하고, 나머지는 스크롤로 본다. 이전 캔들이 앞에 추가돼도 보던 시간대를 유지한다.
  - 보조지표 워밍업은 이전 거래일 불러오기가 끝난 뒤, 가장 이른 표시일의 전날부터 한 번만 시작한다.
- **검증:**
  - pytest에 임의 분 집계(3m, 120m의 마감 직전 잘린 구간)와 지원하지 않는 값 거부 테스트, 거래일 목록 API 테스트를 추가했다.
  - 화면 테스트를 추가했다: 1,200개 기준 이전 거래일 요청, 즐겨찾기, 직접 입력(2시간·16시간 초과 거부), 워밍업 한 번만 실행. 데스크톱 테스트 108개 통과.
  - 브라우저에서 Alpaca AAPL로 확인했다. 5분봉은 7거래일(10/01–10/09)과 워밍업용 9/30을 불러왔고, 2시간봉 직접 입력도 동작했다.

## 일봉·주봉 — 2026-10-20

- **사용자 요청:** 위 타임프레임 작업의 2부. 일봉(1D)·주봉(1W)을 프리셋으로 추가한다.
- **서버:**
  - `services/market_data/daily.py`를 추가했다. 일봉 1개는 그 거래일 정규장 개장~마감 구간이다(조기 폐장은 일찍 끝난다). 공급업체 일봉이 없는 거래일은 `provider_no_bar`·`not_yet_final`·`outside_entitlement`로 누락 구간에 남긴다.
  - 주봉은 분봉이 아니라 일봉만으로 집계한다(월~금 거래소 주, lineage `aggregated_1d`, 리비전 `{일봉 리비전}:agg:1w:{정책}`). 거래일 일부가 빠진 주는 `partial`, 미확정 일봉이 있으면 `provisional`이다.
  - `as_of_utc`가 있으면 그 시각까지 공개된 일봉만 준다(진행 중인 거래일은 공개 지연을 더한 시각 기준).
  - 계약: lineage `kind`에 `aggregated_1d`를 추가했고 `source_timeframe`은 `1m`·`1d`다. 집계 lineage는 출처 리비전이 필요하고, 공급업체 lineage는 봉의 타임프레임과 같아야 한다(Python·TS 검증기 모두).
  - Alpaca adapter가 `1Day` 일봉을 페이지 단위로 받는다(최대 12페이지, 최대 40년 범위). 키 풀은 일봉도 한도 오류 시 다음 키로 넘긴다.
- **화면:**
  - 타임프레임 메뉴에 1D·1W가 생기고 즐겨찾기에 넣을 수 있다. 일봉은 약 1,200거래일(1,739일), 주봉은 약 23년을 한 번에 요청한다.
  - 일·주봉 차트의 시간 축은 날짜로 표시하고, 장전후 토글은 비활성화한다(정규장 기준).
  - 리플레이는 일·주봉에서도 리플레이 시점 기준으로 조회한다. 워밍업은 하지 않는다(요청 한 번에 전체 이력).
- **한계:**
  - 일봉은 처음에 로컬 캐시 없이 매번 공급업체에서 받았다. 아래 "일봉 캐시"에서 해결했다.
  - 증권사 adapter는 아직 일봉을 지원하지 않으며, 선택하면 명확한 오류를 보여 준다.
  - 직접 입력은 분·시간 단위만이다. 1D·1W는 프리셋으로만 고른다.
  - Alpaca 일봉은 2016년부터라 주봉 23년 요청은 `partial`로 표시된다.
- **검증:**
  - pytest에 `tests/market_data/test_daily.py`(2026년 추수감사절 주 조기 폐장·누락·as-of·주봉 집계 등 7개)와 일봉 미지원 공급업체 테스트를 추가했다.
  - 데스크톱 테스트에 일·주봉 범위·라벨·정렬, 장전후 토글 비활성화를 추가했다. 112개 통과.
  - 브라우저에서 Alpaca AAPL로 확인했다. 일봉 1,196개(2022-01-04~2026-10-09, complete), 주봉은 23년 요청 중 562/1,201주(partial). 시간 축은 날짜로 나온다.

## 일봉 캐시 — 2026-10-20

- **사용자 요청:** 일봉을 로컬 캐시에 저장한다.
- **구조:**
  - 결정 기록은 [ADR 0015](decisions/0015-daily-bar-cache-by-year.md)에 있다.
  - 종목·연도마다 coverage 기록 1개를 둔다. 일봉 Parquet은 `year=YYYY` 단위로 묶는다(분봉은 그대로 거래일 단위).
  - 저장하는 것은 확정된 연도뿐이다. 모든 봉이 확정이고 누락 사유가 모두 확정된 사실이어야 한다. 올해는 저장하지 않고 매번 새로 받는다.
  - 필요한 연도들은 공급업체 한 번 호출로 받는다. 출처·피드·수정주가·리비전이 하나라도 다르면 섞지 않고 공급업체 데이터만 쓴다.
  - as-of 요청은 그 시각까지 모두 공개됐던 연도만 캐시에서 쓴다. 컷오프로 가려진 봉이 없는 연도만 컷오프 없이 저장한다.
  - 주봉은 캐시된 일봉에서 그때그때 집계한다.
  - `sessions_in_range`는 거래소 달력 범위(2000~2030) 밖 날짜를 건너뛴다.
- **검증:**
  - `tests/market_data/test_daily_cache.py` 4개: 확정 연도 재사용, 리비전 혼합 금지, as-of 재사용, 일봉 미지원 공급업체.
  - verify.sh 통과: pytest 320, contracts 55, desktop 112.
  - Alpaca AAPL로 API를 확인했다.
    - 1D는 첫 호출 2.7초, 두 번째 1.0초였다. 두 번째는 올해만 다시 받았다.
    - 1W(23년)는 5.7초에서 2.2초가 됐다.
    - 캐시는 2016~2025년 10개 파일, 176KB다.
    - 결과가 partial인 것은 오늘(10/20) 장이 열리기 전이라 `outside_entitlement`이기 때문이다.

## 계좌별 실전/모의 구분 — 2026-10-20

- **사용자 요청:** 키움을 포함한 모든 증권사 계좌에 실전·모의 계좌 구분을 입력받는다.
- **변경:** 결정 기록은 [ADR 0014 개정](decisions/0014-provider-key-registry.md#amendment-2026-10-20--real-and-demo-accounts)에 있다.
  - 키 화면에 `계좌 구분`(모의 기본, 실전)을 두었다. 목록에서도 바꿀 수 있다.
  - 기존 증권사 키는 모두 실전으로 이전했다(실제로 실전 도메인에서 쓰였음).
  - 키움 모의 키는 `mockapi.kiwoom.com`, 한국투자 모의 키는 `openapivts…:29443`으로 보낸다.
  - 토스·메리츠는 공식 문서에 모의 도메인이 없어서 모의 키를 거부한다. 거부 사유는 키 상태에 표시된다.
  - 모의 서버 데이터는 별도 feed scope/revision이라 실전 데이터와 섞이지도, 함께 캐시되지도 않는다.
  - 키움 MCP(`kiwoom-exec`)는 `scripts/kiwoom_mcp_launcher.py`로 시작한다.
    - 키 화면의 첫 번째 사용 중인 키움 키를 키체인에서 읽는다.
    - `KIWOOM_MODE`는 그 키의 계좌 구분으로 정한다.
    - `~/.claude.json`에는 키를 두지 않는다.
- **검증:**
  - `tests/credentials/test_account_environment.py` 5개: 저장·검증, 기존 키 이전, 설정 전달, 도메인 분기·거부, 풀 재생성.
  - 키 화면 테스트에 입력·변경을 추가했다.
  - API 재시작 후 기존 키 4개의 구분을 확인했다(Alpaca 없음, 키움·토스 실전). `claude mcp list`에서 kiwoom-spec과 kiwoom-exec 모두 Connected였다.
- **미검증:** 모의 키로 실제 모의 서버에 요청한 적이 없다. 모의 서버가 미국주식 분·일봉을 주는지도 모른다.

## 티커 검색 — 2026-10-20

- **사용자 요청:** 티커 검색 기능. 검색 범위는 미국 상장 전체 종목으로 정했다.
- **변경:** 결정 기록은 [ADR 0016](decisions/0016-ticker-search-symbol-directory.md)에 있다.
  - Alpaca 자산 목록(`GET /v2/assets`, 읽기 전용)을 하루 한 번 받아 `SIW_DATA_DIR/symbols/`에 둔다. 갱신에 실패하면 이전 사본을 `stale`로 표시해 쓴다.
  - `GET /v1/market/symbols?q=&limit=`(새 계약 `symbol_search_response`)는 티커 일치, 티커 접두, 회사명 단어 순으로 결과를 준다.
  - Alpaca adapter는 설정 목록 밖이라도 상장 종목 ID(`us:<symbol>:<MIC>:2026`)면 차트를 받는다. 매매일지와 CSV 가져오기도 검색으로 알게 된 종목을 받는다.
  - 상단 종목 검색창은 설정 종목과 전체 종목 검색 결과(회사명 포함)를 함께 보여 준다. 고른 종목은 관심종목에 추가되고 ×로 뺄 수 있으며, 이 기기에 기억된다.
- **검증:**
  - `tests/market_data/test_symbol_directory.py` 6개: 자산 목록 호스트 전환, 상장 종목 ID, 검색 순위, 하루 보관과 실패 시 stale, 목록 없음, API.
  - 화면 테스트에 검색, 차트, 관심종목, 새로고침 후 유지, 빼기를 추가했다. 데스크톱 테스트 114개 통과.
  - Alpaca 실호출로 확인했다. 종목 13,228개를 첫 검색 때 받는 데 2.8초, 이후 검색은 약 0.03초였다.
    - nvda·apple·brk.b 검색 결과가 맞았다.
    - NVDA 일봉은 34개 complete였다.
    - 브라우저에서 "nvidia"를 검색한 뒤 Enter로 NVDA 5분봉 차트와 관심종목 표시를 확인했다.
- **한계:**
  - 증권사 adapter는 아직 설정 종목만 받는다.
  - ID 안의 MIC는 Alpaca가 검증하지 않는다.
  - 티커 변경·상장폐지 이력은 다루지 않는다.

## 토스 직접 연동 1·2단계 — 2026-10-20

- **사용자 결정:**
  - MCP(tossinvest-mcp) 대신 직접 구현한다. 토스 키를 하나만 쓸 수 있어 토큰이 충돌하기 때문이다.
  - 토스 조회 데이터는 모두 붙인다. 주문 쓰기는 제외한다.
  - 국내 주식은 차트까지 지원하되 별도 단계로 한다.
  - 계좌는 체결만 원장에 저장한다.
- **변경:** 결정 기록은 [ADR 0017](decisions/0017-toss-direct-integration.md)에 있다.
  - **1단계:** `TossSession`을 키당 하나만 두고 프로세스 전체가 공유한다.
    - 공식 조회 API 34개만 허용한다. 주문·조건주문 쓰기는 차단한다.
    - 공식 그룹별 초당 한도를 지키고, 계좌 API에는 헤더를 강제한다.
  - **2단계 일봉:** 토스 일봉(`1d`, 비수정)은 연도 캐시·주봉과 같은 경로를 쓴다.
  - **2단계 상장 종목:** 토스도 검색으로 찾은 상장 종목 ID를 받는다.
  - **2단계 실시간 시세:** `GET /v1/market/quote`(새 계약 `market_quote`)와 화면의 `실시간 시세` 패널을 추가했다.
    - 현재가·호가·최근 체결 30건·가격 제한을 보여 준다.
    - 5초마다 갱신하고, 리플레이 중에는 멈춘다. 저장하지 않는다.
- **검증:**
  - `tests/market_data/test_toss_session.py` 6개: 허용목록·계좌 헤더, 그룹 대기, 토큰 공유, 일봉 페이징, 시세 계약, 시세 API.
  - 화면 테스트에 시세 패널과 토스 키가 없을 때를 추가했다. 데스크톱 115개 통과.
  - 등록된 실전 토스 키로 실제 조회해 확인했다.
    - AAPL 일봉 34개 complete. 미국 일봉 시각은 뉴욕 자정을 KST로 적은 값이다.
    - 10/15·10/16·10/19 시가·고가·저가·종가가 Alpaca와 같았다. 거래량은 약 0.4% 적었다(일부 거래소 기준).
    - 브라우저에서 NVDA 실시간 시세 패널을 확인했다(장전).
- **남은 단계:** 3 종목·시장 정보, 4 리서치, 5 계좌·체결 원장, 6 WebSocket, 국내 차트 완전 지원.

## 토스 직접 연동 3단계: 종목·시장 정보 — 2026-10-20

- **변경:** 결정 기록은 [ADR 0017](decisions/0017-toss-direct-integration.md) 3단계에 있다.
  - **종목 정보:** `GET /v1/market/stock-info`(`stock_info`)는 한글·영문명, ISIN, 시장, 유형, 상태, 상장일, 상장 주식 수, 활성 매수 유의사항을 준다.
  - **환율:** `GET /v1/market/exchange-rate`(`exchange_rate`)는 USD/KRW 참고 환율을 준다.
  - **장 운영 시간:** `GET /v1/market/broker-calendar`(`broker_market_calendar`)는 전일·당일·익일 토스 장 운영 시간을 주고, 미국은 차트 캘린더와 대조한다.
  - **한글 검색:** 티커 검색이 토스 한글 종목명으로도 찾는다(`local_name`). 한글명이 정확히 일치하면 맨 위에 온다.
  - **화면:** `종목 정보` 패널을 추가했다.
- **발견(실조회):**
  - 토스의 미국 시장 구분은 상장 거래소가 아니다. SPY(NYSE Arca)가 "AMEX"로, OTC가 `US_ETC`로 분류된다. 그래서 종목 ID의 거래소는 계속 Alpaca 기준이다.
  - 토스 애프터마켓은 19:50 ET에 끝나서 차트 캘린더(20:00)와 다르다. 이 차이는 화면에 그대로 표시하고 어느 쪽도 고치지 않는다.
- **검증:**
  - `tests/market_data/test_toss_info.py` 6개: 종목 정보·유의사항, 환율, 장 시간 대조, 한글명 검색·저장, API, 한 번만 재조회.
  - 화면 테스트에 종목 정보 패널을 추가했다. 데스크톱 116개 통과.
  - 실조회 결과:
    - "애플" 검색 시 AAPL이 맨 위였고, "엔비디아"는 NVDA였다.
    - NVDA 종목 정보는 ISIN US67066G1040, 유의사항 없음이었다.
    - 환율은 1331.5였다.
    - 장 시간은 프리·정규장 일치, 애프터 불일치(23:50Z 대 00:00Z)였다.
    - 브라우저에서 패널과 한글 검색을 확인했다.
- **남은 단계:** 4 리서치, 5 계좌·체결 원장, 6 WebSocket, 국내 차트 완전 지원.

## 토스 직접 연동 4단계: 리서치 — 2026-10-20

- **변경** ([ADR 0017](decisions/0017-toss-direct-integration.md) 4단계):
  - **API:** `GET /v1/research/{dataset}`에서 토스 리서치 데이터 14종을 공통 계약 `research_table`로 준다.
    - 주식·섹터 랭킹
    - 국내 지수·국채 금리, 지표 캔들, 코스피·코스닥 투자자별 매매대금
    - 섹터 목록·상세·구성 종목·관련 ETF
    - 국내 종목 투자자별·프로그램·공매도·신용·대차 동향
  - **값 처리:** 값은 토스가 준 문자열 그대로 두고, 시각은 UTC로 바꾼다.
  - **요청 제한:** 데이터셋별로 문서에 있는 파라미터만 전달한다.
  - **화면:** `리서치` 패널에서 표를 고르고, 문서에 정의된 선택지로 조회한다. 이전 데이터 버튼으로 과거 행을 더 볼 수 있다.
- **검증:**
  - `tests/market_data/test_toss_research.py` 9개: 랭킹 평탄화, 섹터 기간 열, 커서·UTC, 허용 데이터셋·파라미터, API.
  - 화면 테스트에 리서치 패널을 추가했다. 데스크톱 117개 통과.
  - 실조회:
    - 7종을 직접 확인하고 섹터 상세·구성 종목·ETF도 확인했다.
    - 섹터는 정확히 300개였다.
    - 브라우저에서 미국 거래대금 랭킹 100행을 확인했다.
- **남은 단계:** 5 계좌·체결 원장, 6 WebSocket, 국내 차트 완전 지원.

## 토스 직접 연동 5단계: 계좌·체결 원장 — 2026-10-20

- **변경:** 결정 기록은 [ADR 0018](decisions/0018-broker-api-execution-ledger.md)에 있다.
  - **체결 원장:** 매매일지에 네 번째 원장 `증권사 API 체결`을 추가했다.
    - 토스는 개별 체결을 주지 않는다. 그래서 체결이 있는 종료 주문 1건을 1행으로 저장한다(총 수량, 평균가, 수수료+세금, 토스가 알려준 마지막 체결 시각).
    - `order_aggregate`/`reported_last_fill`로 표시한다.
    - 추가만 하고, 다시 동기화해도 중복이 생기지 않는다. 저장 후 값이 바뀐 주문은 덮어쓰지 않고 `conflicts`로 알린다.
    - 미국 주문만 저장한다. 원화 주문은 국내 단계로 미룬다.
  - **계좌 조회(저장 안 함):** 계좌(번호 끝 4자리만), 보유 종목·요약, 매수 가능 금액, 수수료율, 미체결 주문, 진행 중인 조건주문, 판매 가능 수량.
  - **화면:** `계좌` 패널(조회 전용 안내, `체결을 매매일지로 동기화` 버튼)을 추가했다. 매매일지에 토스 원장 섹션을 넣었다.
- **검증:**
  - `tests/market_data/test_toss_account.py` 3개: 계좌 마스킹과 부분 실패 표시, 동기화(1회 저장, 재동기화, 변경 감지, 국내·미체결·미상 제외), API·원장·GET 외 요청 없음.
  - 화면 테스트에 계좌 패널과 동기화 후 매매일지를 추가했다. 데스크톱 118개 통과.
  - 실계좌로 확인했다(임시 일지에 저장한 뒤 삭제).
    - 계좌 1개, 오류 없음.
    - 종료 주문 3,862건 중 체결된 미국 주문 2,021건을 저장했다. 미체결 520, 원화 1,112, 미상 209건은 건너뛰었다.
    - 재동기화 시 새로 저장된 건 0, 이미 저장 2,021건이었다.
    - 브라우저에서 계좌 패널이 끝 4자리로 표시되는 것을 확인했다.
  - 사용자의 실제 매매일지에는 아직 동기화하지 않았다(사용자가 버튼으로 실행).
- **남은 단계:** 6 WebSocket, 국내 차트 완전 지원(원화 체결 저장 포함).

## 토스 직접 연동 6단계: 실시간 — 2026-10-20

- **사용자 결정:** 체결 틱은 별도 틱 저장소에 저장한다. 주문이 체결되면 원장을 자동으로 동기화한다.
- **변경:** 결정 기록은 [ADR 0019](decisions/0019-toss-realtime-relay-and-tick-store.md)에 있다.
  - **중계:** API가 토스 WebSocket을 하나만 열고 `WS /v1/realtime`으로 화면에 중계한다(앱이 열려 있을 때만).
    - 화면에 보이는 차트 종목의 체결·호가와 내 주문을 구독한다.
    - 60초마다 PING을 보내고, 끊기면 지수 백오프로 재연결한다.
    - 다른 사이트의 접속은 Origin 검사로 막는다.
  - **이벤트:** 새 계약 `realtime_event`(체결·호가·주문·원장 저장·상태)를 추가했다.
  - **원장 자동 동기화:** 연결·재연결할 때와 주문이 종료될 때, 최근 4일 주문을 REST로 다시 읽어 원장에 저장한다.
  - **틱 저장소:** `data/ticks/…` Parquet에 저장하며, 모든 틱에 `lossy_stream`을 표시한다.
    - 거래소 시각과 수신 시각을 함께 기록한다.
    - 봉·차트·백테스트에는 쓰지 않는다.
    - `GET /v1/market/ticks`로 조회한다.
  - **화면:**
    - 실시간 시세 패널이 받은 체결·호가를 바로 반영하고, `실시간`/`5초마다 조회`를 표시한다.
    - 주문 변경과 원장 저장을 알림으로 보여 준다.
    - 리플레이 중에는 구독하지 않는다.
- **검증:**
  - `tests/market_data/test_toss_stream.py` 3개: 틱 저장(유실 표시, 뉴욕 날짜, 경로), 허브(선언, 중계·종목별 필터, 틱 저장, 원장 재동기화, 계약), Origin 차단·키 없음.
  - 화면 테스트에 실시간 체결 반영과 주문 알림을 추가했다. 데스크톱 119개 통과.
  - 실연결 20초(임시 폴더, 원장 동기화 비활성화):
    - 7개 토픽을 구독했고 거부는 없었다.
    - 체결 50건, 호가 21건을 받았고 모두 계약에 맞았다.
    - 틱 50건을 저장했다.
- **남은 단계:** 국내 차트 완전 지원(KRX 캘린더·KRW·국내 세션, 원화 체결 원장·국내 틱).

## 국내 주식 K1: 기반 — 2026-10-20

- **사용자 결정:** 세션은 정규(KRX 09:00–15:30)와 확장(NXT 08:00–09:00, 15:30–20:00)으로 나눈다. 작업은 3단계 PR(K1 기반, K2 화면, K3 원장·실시간)로 진행한다.
- **변경:** 결정 기록은 [ADR 0020](decisions/0020-korean-market-foundation.md)에 있다.
  - 캘린더를 `ExchangeCalendar`로 일반화했다(미국은 버전 문자열까지 그대로). 국내는 XKRX/XKOS이며, KST 08:00·20:00에 확장 시간을 둔다.
  - 국내 종목 ID는 `kr:<6자리>:<xkrx|xkos>:2026`이다. 계약에 `kr_equity`·`KRW`·세션 `all_day`를 추가했다.
  - 봉 출처에 실제 쓴 캘린더를 기록하고, 집계는 종목별 캘린더로 한다. 저장 파티션은 거래소 날짜(KST) 기준이다.
  - `MarketRouter`가 국내 종목은 토스(`toss-kr`, KRX+NXT 합산 표시)로, 나머지는 기존 공급업체로 보낸다.
  - 토스 국내 일봉·주봉은 08:00–20:00 하루 전체이므로 `all_day`로 표시한다. 범위에 봉 전체가 들어가는 세션만 포함한다.
- **검증:**
  - `tests/market_data/test_korean_market.py` 6개: ID, 국내 분봉·일봉, KST 파티션, 라우팅, API 집계·세션.
  - 캘린더 테스트에 국내 시간·휴장·늦은 개장·XKOS를 추가했다.
  - 실조회(005930, 10/20):
    - 분봉 720/720 complete(프리 60, 정규 390, 애프터 270), 30분봉 24, 일봉 31, 주봉 8.
    - 일봉 시고저종이 08:00–20:00 분봉과 일치했다(정규장 종가 211,000과 다름).
- **남은 단계:** K2 화면(국내 종목 검색, KST 시간축, 원화 표시), K3 원장·실시간(원화 체결, 국내 틱).

## 국내 주식 K2: 화면 — 2026-10-20

- **변경:** 결정 기록은 [ADR 0020](decisions/0020-korean-market-foundation.md) K2에 있다.
  - **국내 종목 디렉터리:** 토스 코스피·코스닥 목록(약 4,300개, 한글명)을 하루 단위로 보관한다.
  - **검색:** 미국과 국내 종목을 함께 검색하고 한 순위로 정렬한다. 티커·종목코드·영문명·한글명으로 찾는다.
  - **시세·종목 정보:** 국내 종목도 지원하고, 출처를 `toss-kr`로 표시한다.
  - **화면:** 종목에 따라 시간대(ET/KST), 캘린더(XNAS/XKRX), 가격 자릿수(센트/원)를 정한다(`market-zone.ts`).
    - 차트 시간축·십자선·가격축, VWAP 일 기준, 시계·리플레이 시각, 시세·종목 정보 패널(국내 장 시간 포함)에 적용한다.
  - **보안 로그:** 실시간 중계가 다른 출처의 접속을 거부하면 그 출처를 로그에 남긴다.
- **검증:**
  - 국내 테스트에 디렉터리·통합 검색·국내 시세 API를 추가했다.
  - 화면 테스트에 국내 종목 선택 시 XKRX 세션 조회와 KST 시계를 추가했다. 데스크톱 120개 통과.
  - 브라우저에서 "삼성전자" 검색 → 005930 → 10/20 5분봉을 확인했다.
    - 144/144 complete, 원 단위, KST 축·시계.
    - 관심종목 정규장 종가 211,000(−3.87%).
- **남은 단계:** K3 원장·실시간(원화 체결 원장, 국내 실시간 구독·틱, 수동 기록·CSV의 KRW).

## 국내 주식 K3: 원장·실시간 — 2026-10-20

- **변경:** 결정 기록은 [ADR 0020](decisions/0020-korean-market-foundation.md) K3에 있다.
  - **원화 원장:** 수동·가상·가져오기·증권사 API·증권사 확정 체결 계약에 KRW를 추가했다. 종목 시장과 통화가 맞는지 두 검증기가 모두 검사한다(국내=KRW, 미국=USD).
  - **시간:** 수동 기록과 가상 청산 시각은 거래소 현지 시각으로 받는다(국내는 KST). CSV는 KST로도 읽는다. 매매일지가 국내 종목을 받는다.
  - **증권사 동기화:** 원화 주문을 국내 종목 ID로 저장한다. 건너뛴 사유 `not_us`를 `unsupported_currency`로 바꿨다.
  - **실시간:** 국내 종목코드를 `trade:kr`/`orderbook:kr`로 구독한다(코드는 숫자로, 티커는 영문으로 시작해 구분된다). 국내 틱은 KST 날짜로 저장한다.
  - **화면:**
    - 체결 시각 라벨이 시장 시간대를 따른다.
    - 가져오기 화면에 KST를 추가했다.
    - 손익 요약에 통화를 표시한다.
- **검증:**
  - 국내 테스트 10개: 원화 계약 검사, KST 수동 기록, 국내 실시간·틱 등.
  - 데스크톱 120개 통과.
  - 실연결(임시 일지, 확인 후 삭제):
    - 국내 구독 응답에서 거부가 없었다.
    - 전체 동기화에서 원화 1,668건(kr: ID)과 달러 4,042건을 저장했고 충돌은 없었다.
- **국내 주식 차트 완전 지원(K1–K3) 완료.**

## Phase 5B B1: 백테스트 엔진 — 2026-10-21

- **변경:** 결정 기록은 [ADR 0021](decisions/0021-backtest-engine.md)에 있다.
  - **전략:** 규칙 전략(조건 조합·지표·손절/익절·수량 방식)과 Python 전략(`on_bar(ctx)`)을 버전별로 저장한다. 버전은 수정하지 않고 SHA-256을 남긴다.
  - **Python 격리:** 별도 프로세스, 빈 환경 변수, 임시 작업 폴더, CPU·파일 한도, 응답 시간 제한. 감사 훅이 네트워크·하위 프로세스·ctypes·작업 폴더 밖 쓰기를 막는다. 사고 방지용이며 악의적 코드에 대한 보안 경계는 아니다.
  - **지표:** SMA·EMA·WMA·RSI·MACD·볼린저·ATR·스토캐스틱·VWAP·OBV를 차트 공식 그대로 Python으로 옮겼다. 공용 fixture를 Python과 TypeScript가 모두 재현한다(오차 1e-9).
  - **엔진:** 다종목·단일 통화(USD/KRW)·매수 전용. 확정 봉 종가 신호 → 다음 봉 시가 체결, 수수료·슬리피지 반영, Decimal 회계. 한 봉에서 손절·익절이 함께 닿으면 손절로 보고 표시한다. 거부 사유, 지표 정의, 동일 비중 보유 벤치마크를 결과에 남긴다.
  - **입력 고정:** 종목별 출처·피드·수정 여부·리비전·누락 구간·미확정 봉 수·봉 SHA-256. 미수정 주가에서 분할로 보이는 급변은 날짜를 경고한다.
  - **실행:** `backtests.sqlite3`의 대기열을 백그라운드 스레드가 하나씩 실행하고 취소할 수 있다. 백테스트 체결은 매매일지·원장에 쓰지 않는다.
  - **API·계약:** `/v1/backtests/strategies`, `/v1/backtests/runs`(제출 202, 조회, 결과, 취소). 계약 5종 추가, `backtest_fill`·`backtest_run_config`에 KRW 추가.
- **검증:**
  - 백테스트 테스트 44개(파리티·인과성·체결 시점·비용·손절 모호성·거부·결정성·미래 봉 불변·샌드박스·취소·원장 분리·KRW). TypeScript 파리티 10개.
  - 실데이터(임시 저장소, 확인 후 삭제; 봉은 앱의 `/v1/market/bars`로 조회):
    - 미국 3종목 일봉 701개씩(alpaca-sip), Python RSI 전략 2종목, 국내 005930 일봉 434개(toss-kr, KRW), AAPL 5분봉 9세션 702개. 4건 모두 성공, 거부 0건.
    - NVDA 10:1 분할(2024-06-10)이 미수정 주가에서 −86.6% 손절로 나타났다. 이후 해당 날짜를 경고하도록 보강했고 실데이터에서 NVDA만 정확히 표시됨을 확인했다.
- **남은 위험:** Alpaca 일봉은 미수정(`raw`)이라 분할·배당 구간 결과가 왜곡될 수 있다(경고만 하고 보정하지 않음). 상장폐지 종목은 유니버스에 없다(생존 편향 경고). Python 격리는 같은 사용자 권한의 악의적 코드를 막지 못한다.
- **다음:** B2 백테스트 화면(전략 편집, 실행·취소, 자산·낙폭 곡선, 지표, 거래 표, 차트 표시, 실제 체결과 비교).

## Phase 5B B2: 백테스트 화면 — 2026-10-21

- **변경:** 결정 기록은 [ADR 0021](decisions/0021-backtest-engine.md) "Screen (B2)"에 있다.
  - **진입:** 오른쪽 레일의 "백테스트" 버튼으로 차트 위 큰 창을 연다.
  - **전략 편집:** 규칙은 폼으로 만든다(진입·청산 조건, 엔진 지표 10종과 매개변수, 손절·익절, 크기, 최대 보유 종목). Python은 코드와 JSON 매개변수로 편집한다. 유효성은 API가 판단하고 그 메시지를 보여준다.
  - **실행:** 관심종목에서 종목을 고른다(미국·국내 혼합 불가). "저장 후 실행"은 바뀐 경우에만 새 버전을 만들고 대기열에 넣는다. 실행 중에는 1.5초마다 상태를 확인하고 취소할 수 있다.
  - **결과:** 경고, 지표 카드(정의 툴팁), 자산 곡선과 단순 보유 비교, 연동된 낙폭 곡선, 종목별 표, 거래 표, 미체결 주문과 사유, 고정 입력 데이터, 전략 출력.
  - **차트 표시:** 선택한 실행의 체결을 차트에 분홍색 `BT` 표시로 그린다. 차트 위 칩이 가상 체결임을 알리고 숨길 수 있다. 매매일지에는 기록하지 않는다.
  - **실제 체결 비교:** 같은 종목, 실행 기간(앞뒤 약 1일)의 실제 체결(수동·가져오기·증권사 API)과 매수·매도 건수와 평균가를 나란히 보여준다(참고용, 거래별 대응 아님).
- **검증:**
  - 데스크톱 142개 통과(신규: 모델 5, 표시 1, 화면 5, workspace 1).
  - 브라우저 확인(실제 API·Alpaca):
    - AAPL·MSFT 일봉, EMA10/SMA30 실행이 완료됐다(순수익률 10.57%, 단순 보유 36.16%).
    - 지표·곡선·표가 표시됐다. AAPL 일봉 차트에 `BT buy/sell` 표시와 칩이 나타났다.
    - 확인 중 고친 점:
      - 종목 체크박스가 아래 칸과 겹치던 배치;
      - 전역 `dl` 스타일 때문에 지표 값이 한 글자씩 줄바꿈되던 문제;
      - 가로로 넘치던 열;
      - 스크롤에 가려지던 실행 보기 버튼(행 클릭으로도 선택);
      - 차트가 마우스 휠을 가로채던 문제;
      - 포커스가 창 밖에 있으면 Esc로 닫히지 않던 문제.
    - 미재현: 확인 도중 수동 체결 입력 폼이 한 번 열려 있었다. 취소했고 기록되지 않았다. 같은 순서로 다시 해도 재현되지 않았다.
  - 확인용 전략 1개와 실행 1건이 실제 `SIW_DATA_DIR/backtests.sqlite3`에 남아 있다(매매일지와 무관).
- **남은 위험:** API가 주는 경고 문구는 영어다. 분봉 실행은 정규장만 사용한다.
- **Phase 5B(B1·B2) 완료.**

## 백테스트 후속: 수정주가·경고 한국어화 — 2026-10-21

- **변경:** 결정 기록은 [ADR 0021](decisions/0021-backtest-engine.md) 후속 절에 있다.
  - **수정주가:** 실행 설정에 `adjustment`(raw·split_adjusted·fully_adjusted)를 추가했다.
    - 미국 일봉·주봉은 Alpaca 수정 일봉을 쓴다(`adjustment=split|all`).
    - 수정 일봉은 캐시하지 않고, 받은 날짜를 리비전에 남긴다(`asof-날짜`).
    - 분봉과 국내(토스) 실행은 미수정만 쓴다.
    - 화면 기본값은 분할 수정이다. API 기본값은 raw로 유지했다.
  - **경고 한국어화:** 결과에 `warning_details`(코드·종목·개수·날짜)를 추가했고, 화면이 언어에 맞게 표시한다. "1 bars" 같은 복수형 문장도 고쳤다.
  - **정리:** 브라우저 확인용으로 실제 저장소에 남아 있던 전략·실행을 삭제했다.
- **검증:**
  - Python 백테스트·일봉 테스트 57개(수정 일봉 라벨·리비전, 캐시 우회, 국내 거부, 주봉 집계, 실행 고정·경고 코드, 분봉 거부) 통과.
  - 데스크톱 화면 테스트 6개(국내 종목은 미수정 고정) 통과.
  - 실연결(실제 API, 확인 후 행 삭제), NVDA 2024-01~2026-10:
    - 미수정: 단순 보유 −56.5%, 최악 거래 −86.6%(분할 착시).
    - 분할 수정: 단순 보유 +334.9%, 최악 거래 −13.9%.
    - 분할·배당 수정: +336.1%.
- **남은 위험:** 수정주가는 이벤트 이전 가격 수준이 실제와 다르다(절대 가격 조건에 영향, 경고로 표시). 토스 국내 수정 캔들의 의미는 아래 국내 수정주가 절에서 확인했다.

## 백테스트 후속: 국내 수정주가(토스) — 2026-10-21

- **확인(실연결, 읽기 전용, 개수·비율만 출력):** 토스 국내 일봉 `adjusted=true`와 `false`를 2017-01~2026-10 구간에서 비교했다. 자세한 근거는 [ADR 0021](decisions/0021-backtest-engine.md) 후속 절에 있다.
  - 삼성전자 50:1 분할(2018-05-04): 계수가 정확히 50이었다. 배당(2020 특별배당 포함)에서는 계수 변화가 없었다.
  - KT&G: 9년간 계수 1이었다. 현금배당은 반영하지 않는다.
  - 대한항공: 유상증자 권리락 3회가 반영됐다.
  - 에코프로비엠: 무상증자 계수가 0.2507로, 명목 비율과 달랐다.
  - 카카오: 5:1 분할 계수가 4.98256이었다. 코스피 이전일(2017-07-10)에 원인 불명의 0.4% 단계가 있었다.
  - **판단:** KRX식 수정주가다. 분할·무상·유상증자를 반영하고, 계수는 거래소 기준가를 따르며, 배당은 빠진다.
- **변경:**
  - **어댑터:** 토스 국내 어댑터에 `get_adjusted_daily_bars`를 추가했다(`split_adjusted`만 허용).
    - 수정 일봉은 캐시하지 않는다. 리비전은 `toss-kr-adjusted-r1:1d:split:asof-날짜`다.
    - `fully_adjusted`와 토스 미국 수정 캔들(미확인)은 거부한다.
    - 라우터·캐시 래퍼·실행기 연결은 기존 경로를 그대로 쓴다.
  - **실행 검증:** 원화 실행의 `fully_adjusted`를 거부한다.
  - **화면:** 국내 일봉·주봉 실행에서 분할 수정(기본값)과 미수정을 고를 수 있다. 반영 범위(배당 제외)를 안내한다.
- **검증:**
  - Python 국내·백테스트·브로커 테스트 통과(신규: 수정 라벨·리비전·`adjusted=true` 요청, 배당·미국 거부, 라우팅·캐시 미기록, 원화 `fully_adjusted` 거부).
  - 데스크톱 화면 테스트: 국내 종목은 분할 수정·미수정만 선택 가능하다.
  - 실연결(백테스트 입력 로더, 삼성전자 2018):
    - 미수정: 처음 대비 마지막 종가 비율 0.0152, 분할 의심 2018-05-03.
    - 분할 수정: 0.7585, 분할 의심 없음, `adjusted_prices` 경고만 남았다.
    - 주봉도 같았다.
  - `./scripts/verify.sh` 통과: Python 452개, 데스크톱 153개, mypy·ruff·빌드.
- **남은 위험:**
  - 국내 `split_adjusted`는 유상·무상증자까지 포함한다.
  - 계수가 명목 비율과 최대 약 0.5% 다르고, 원인 불명 단계가 드물게 있다.
  - 배당 수정 국내 데이터 출처는 없다.
  - 미수정 주봉에서는 분할 의심 감지가 동작하지 않는다(기존 동작).

## Phase 5: 차트·매매 복기 Agent — 2026-10-21

- **사용자 결정:** 로컬 근거 + Claude 해설, 복기 대상은 차트 시점·실제 체결·백테스트 모두. 결정 기록은 [ADR 0022](decisions/0022-chart-trade-review-agent.md)에 있다.
- **변경:**
  - **근거(로컬·결정적):** 사실마다 코드·값·단위·영문 문장을 두고, 사후 정보(hindsight)는 따로 표시한다.
    - 차트 시점: `as_of`와 봉 종료 시각으로 시점 이후 데이터를 막는다. SMA·RSI·ATR·거래량·VWAP를 쓴다.
    - 실제 체결: FIFO 손익, 일중 범위 내 체결 위치, 진입 전 지표, 보유 중 MFE/MAE와 청산 후 움직임(사후).
    - 백테스트: 단순 보유 대비, 거래 수 신뢰도(30건 미만 경고), 최고 거래 비중, 비용 비중, 거부 사유, 원 결과의 경고.
  - **Claude 해설(요청 시):**
    - 키 화면의 새 `anthropic` 키(키체인 보관)가 있을 때만 쓴다.
    - 근거 사실만 보내고, 계좌·키·기록 ID는 보내지 않는다. 화면에서 보낼 내용을 먼저 볼 수 있다.
    - JSON 응답(요약·추론·가설·질문·불확실성)을 근거와 분리해 쌓는다.
    - 매매 권고는 금지하고, 투자 조언이 아님을 표시한다.
  - **저장·API:**
    - `agents.sqlite3`에 둔다. 근거는 불변이고 해설은 추가만 한다.
    - 엔드포인트: `/v1/agents/review/{chart,trades,backtest}`, `/v1/agents/analyses`(목록·상세·보낼 내용·해설).
    - 계약 `agent_analysis`에는 공통 `agent_evidence`가 포함된다.
  - **화면:**
    - 오른쪽 레일 "복기 Agent" 패널: 현재 차트, 리플레이 중에는 리플레이 시점 기준.
    - 실제 체결 선택 복기.
    - 캔들 팝업의 "Agent에게 묻기": 그 캔들의 종료 시각 기준.
    - 백테스트 결과의 "Agent 비평".
    - 키 화면 이름을 "API 키 관리"로 바꿨다.
- **검증:**
  - Python 433개 통과(신규 Agent 6: 시점 차단·결정성, FIFO·사후 표시·원장 미기록, 백테스트 근거, 키 없음 409·전송 내용 일치, Claude 응답 형식 거부·401 처리).
  - 데스크톱 148개 통과(신규 5: 패널·전송 내용·해설·키 없음·캔들 질문).
  - 실연결(실제 API, 확인 후 분석·백테스트 행 삭제):
    - 차트 시점(미국 일봉·국내 일봉·미국 5분봉)과 백테스트 비평이 정상 생성됐다.
    - 보낼 내용에 ID가 없음을 확인했다. 키가 없을 때 해설 요청은 409와 키 등록 안내로 끝난다.
    - 브라우저에서 캔들 → "Agent에게 묻기" → 근거 표시를 확인했다.
  - **미검증:** Claude 해설 실호출(Anthropic 키 미등록). 실제 체결 복기 실데이터(실제 매매일지 원장이 비어 있음, 테스트로만 검증).
- **남은 위험:** 장중 분석은 해당 세션 봉만 사용한다(긴 지표 누락). 체결 복기는 매수 포지션 FIFO만 다룬다(공매도 미지원).

## Phase 4: Python 사용자 지표 — 2026-10-21

- **사용자 결정:** Claude 해설(ADR 0022) 실사용은 후순위로 미룬다. 기능은 구현돼 있으며 키 등록 후 쓸 수 있다. 다음 작업으로 Python 사용자 지표를 골랐다. 결정 기록은 [ADR 0023](decisions/0023-python-custom-indicators.md)에 있다.
- **변경:**
  - **작성 방식:** `NAME`·`INPUTS`·`OUTPUTS`·`PANE`과 `update(ctx)`를 쓴다.
    - `ctx`는 현재 봉, 그때까지의 봉(이후 봉을 읽으면 오류), `params`, `state`, 내장 지표 값(`ctx.indicator`, 차트와 같은 공식)을 준다.
  - **미래 차단:** 봉마다 `update`를 호출하는 구조라 이후 봉을 볼 수 없다. 내장 지표는 인과성이 테스트로 보장된 계열만 쓴다.
  - **실행:** 전략과 같은 샌드박스(빈 환경, 임시 폴더, 자원 한도, 감사 훅)에서 계산당 30초, 최대 5,000봉까지 실행한다. 출력은 유한한 숫자 또는 None인지, 이름·길이가 맞는지 검사한다.
  - **버전:** 저장할 때 샌드박스에서 3봉으로 시험 실행해 설명을 검사하고, 바뀐 경우에만 새 버전을 만든다(SHA-256).
    - 차트 인스턴스는 `py:<id>@<버전>`으로 고정되어, 새 버전을 저장해도 기존 차트는 그대로다.
    - 저장소는 `indicators.sqlite3`다.
  - **API:** `GET/POST /v1/indicators/custom`, `POST /v1/indicators/custom/{id}/compute`. 계약 `custom_indicator`, 목록, 결과를 추가했다.
  - **화면:**
    - 보조지표 창에 "Python" 분류를 추가했다(새 지표, 편집 ✎).
    - 템플릿이 들어 있는 편집기에서 "저장 후 차트에 추가"할 수 있다.
    - 값은 차트의 봉(워밍업 포함, 리플레이 중에는 그 시점까지)으로 API가 계산한다. 같은 봉·설정이면 캐시를 재사용한다.
    - 실패하면 차트에 오류 문장을 표시하고, 0으로 그리지 않는다.
    - 저장된 레이아웃은 정의를 불러오기 전에도 Python 지표를 버리지 않는다.
- **검증:**
  - Python 450개 통과(신규 14: 저장·버전, 잘못된 코드 6종 거부, 엔진 RSI와 일치·뒤 봉 추가 시 앞 값 불변, 다음 봉 읽기·NaN·미선언 출력·문자열·무한 루프 거부, 설정·봉 검사).
  - 데스크톱 153개 통과(신규 5).
  - 브라우저(실제 API·Alpaca): AAPL 일봉에서 템플릿 지표를 저장하고 추가하자 별도 창에 그려지고 범례에 값이 표시됐다. 확인 후 차트에서 지우고 저장소 행도 삭제했다.
  - 확인 중 고친 것: 같은 코드를 다시 저장할 때 저장소 잠금이 교착되던 문제, 에포크 시각이 값 한도에 걸리던 문제.
- **남은 범위:** 백테스트 규칙에서 Python 지표 사용(`py:id@버전` 고정), Agent·타인 작성 코드의 승인 흐름, 더 강한 격리.

## Phase 4 후속: 백테스트 규칙의 Python 지표 — 2026-10-21

- **범위:** ADR 0023 "Revisit when"의 첫 항목. 브랜치 `feat/backtest-python-indicators`(미커밋).
- **변경:**
  - **피연산자:** 규칙 전략에서 `{"indicator": "py:<id>@<버전>", "params": {...}, "output": "<이름>"}`을 쓸 수 있다. 저장 시 `indicators.sqlite3`에서 그 버전이 있는지, 설정 이름·숫자, 출력 이름을 검사한다. 지표 저장소가 없으면 거부한다.
  - **계산:** 실행 전에 종목별 확정 봉으로 `runner.compute`를 (버전·설정마다) 한 번 호출한다. 같은 샌드박스에서 봉마다 `update(ctx)`가 실행되어 미래 봉을 볼 수 없다. 종목당 확정 봉은 5,000개까지다(지표 한도).
  - **고정:** 결과에 `custom_indicators`(type·ID·버전·이름·코드 SHA-256)를 추가했다(계약 선택 필드). 실행 전에 저장된 코드의 해시를 다시 확인한다.
  - **실패:** 지표 오류는 지표 type·종목·사유를 담아 실행을 실패로 끝낸다.
  - **화면:** 규칙 폼의 지표 목록에 저장된 Python 지표의 최신 버전을 보여준다(이전 버전에 고정된 규칙은 그 버전을 유지). 결과 화면에 "고정된 Python 지표"(버전·해시)를 표시한다.
  - **문서:** ADR 0023에 "In backtest rules" 절을 추가하고 "Revisit when"을 갱신했다. ADR 0021 폼 설명을 고쳤다.
- **검증:**
  - `./scripts/verify.sh`: Ruff·mypy·pytest·계약 생성까지 통과했고, `prettier --check .`가 다른 세션의 `.claude/worktrees/` 안 파일(이 작업과 무관, git 무시 경로) 때문에 멈췄다. 그 경로만 빼고 같은 단계(Prettier, ESLint, typecheck, Vitest, build)를 실행해 통과했다.
  - Python 456개 통과(신규 6: 저장 검사, 내장 SMA와 같은 체결·고정 정보, 재실행 동일·뒤 봉 추가 시 앞 신호 불변, 지표 오류 사유, API 실행·고정, API 실패 사유).
  - 계약 66개, 데스크톱 155개 통과(신규 2: 목록·라벨·왕복 JSON, 화면에서 Python 지표 선택 후 저장).
  - **미실행:** 실제 API·브라우저에서의 수동 확인.
- **남은 위험:** 종목당 확정 봉이 5,000개를 넘는 분봉 백테스트는 Python 지표를 쓰면 실패한다. 화면이 지표 목록을 불러오기 전에 Python 지표를 쓴 전략을 열면 폼 대신 JSON으로 보인다. Python 전략(`on_bar`)에서 저장된 Python 지표 호출은 아직 없다.

## Phase 6: 증권사 체결 대사 — 2026-10-21

- **범위:** 증권사 API 체결 원장(토스)을 수동 입력·거래내역서 가져오기와 비교하는 조회 전용 대사. 결정 기록은 [ADR 0025](decisions/0025-broker-reconciliation.md)에 있다.
- **변경:**
  - **모듈:** `services/journal/reconcile.py`.
    - 종목·방향별로 수량 일치, 가격 허용 오차(기본 10bp, Decimal), 시각 창이 겹치는지를 본다.
    - 시각 창은 정밀도별로 다르다. 정확=그 시각, 분=1분, 대략=±3시간, 미상=기록 시각 이전 전체. 증권사 주문은 주문 시각부터 마지막 체결까지다.
    - 단계: 주문번호 연결(거래내역서 행의 체결 ID = 토스 주문번호) → 1:1 일치(가까운 순 + 증가 경로로 최대 개수) → 한 주문의 여러 체결 합산 → 같은 시각대의 수량·가격 불일치.
    - 시각이 대략·미상인 기록이 여러 주문에 맞으면 배정하지 않는다(`ambiguous_candidates`). 미상 기록은 불일치로 짝짓지 않는다.
    - 분류: 일치, 불일치, 증권사에만, 수동에만, 거래내역서에만. 사유 코드와 상대 기록별 수량 차이·가격 차이(bp)를 함께 준다.
    - **원장은 바꾸지 않는다.** 결과는 요청마다 계산하는 보기이고 저장하지 않는다. 수동 기록의 `evidence_status`도 그대로다.
  - **API:** `GET /v1/trades/reconciliation?instrument_id=&since=&price_tolerance_bps=`. 계약 `trade_reconciliation_response`(`view: "computed"`)를 추가했다. `since`는 결과만 거르고, 경계 직전 기록도 상대로는 계속 쓴다.
  - **화면:**
    - 매매일지 패널의 원장 아래에 "대사" 구역을 추가했다(영어·한국어).
    - 상태별 개수와 확인이 필요한 기록을 보여 주며, "전체 기록"도 고를 수 있다. 상대 기록과 차이, 사유를 표시하고 "다시 계산" 버튼이 있다.
    - 원장이 다시 로드되면(동기화·가져오기 후) 함께 다시 계산한다.
- **검증:**
  - `COREPACK_ENABLE_DOWNLOAD_PROMPT=0 UV_CACHE_DIR=.uv-cache ./scripts/verify.sh` 통과.
    - Python: 대사 단위 13개와 API 6개를 추가했다. API 테스트는 대사 전후 journal 파일 바이트가 같은지 확인한다.
    - 데스크톱: 신규 4개, 매매일지 패널 확인 1개.
  - **실연결:** 실제 API의 `create_app()`과 임시 매매일지(사용자 원장 아님)를 썼고, 개수만 출력했다.
    - 토스 동기화로 주문 5,710건을 저장했다(미체결 1,417, 종목 미확인 506 제외).
    - 그중 4건을 본뜬 수동 기록 4건(1건은 수량 +1)과 시각 미상 기록 1건을 넣고 대사했다.
    - 결과는 일치 6, 불일치 2, 증권사에만 5,706, 수동에만 1이고, 대사 전후 journal 파일이 같았다.
    - 계산 시간은 0.07초였다.
    - 부하 확인으로 주문 5,710건 전체를 분 단위 수동 기록으로 본떴더니 11,420건이 모두 일치했다. 처음 구현(탐욕 배정)에서는 20쌍이 남아 증가 경로 단계를 추가했다.
  - **미검증:** 실제 사용자 수동·거래내역서 기록과의 대사(실제 원장이 비어 있음). 토스 주문번호가 들어 있는 거래내역서 CSV.
- **남은 위험:**
  - 여러 체결 합산은 주문 창 안의 같은 방향 기록 전부를 쓰므로, 무관한 체결이 섞이면 그 주문은 불일치로 보인다.
  - 겹치는 동일 주문 사이의 짝은 최대 개수지만 시간 거리 최소는 보장하지 않는다.
  - 일치를 사용자가 확정하는 기능(추가 전용 확인 원장)은 아직 없다.

## Phase 6A: 공시·다크풀 근거 Agent — 2026-10-21

- **사용자 결정:** SEC EDGAR(티커 맵·Submissions·CompanyFacts)와 FINRA 주간 ATS 집계를 공식 무료 출처로 승인했다. FINRA는 무료 Public 자격 증명을 키 화면에 등록해 쓴다. 뉴스 크롤링·유료 피드·스크래핑은 쓰지 않는다. 결정 기록은 [ADR 0024](decisions/0024-filings-and-dark-pool-agents.md)에 있다.
- **변경:**
  - **수집기(`services/public_sources`):** `SIW_DATA_DIR/public_sources.sqlite3`에 레코드별 리비전을 쌓는다. 게시 시각과 최초 관측 시각을 따로 두고, 바뀐 레코드는 덮어쓰지 않고 새 리비전으로 저장한다. `source_record` 계약으로 내보낼 수 있다.
    - SEC: `SIW_SEC_USER_AGENT`가 없으면 아무것도 보내지 않는다. 초당 5회 이하, 6시간 캐시, 실패 시 캐시 사용과 그 사실 표시.
    - FINRA: 키 화면의 새 `finra` 키(Client ID·Secret, 키체인). 토큰은 메모리에만 둔다.
  - **공시 Agent(`filings_review`):** 기준 시각 이전에 EDGAR가 접수한 공시만 쓴다(접수 시각, 초 단위). 기간 내 공시와 8-K 항목명, 양식별 수, 최근 10-Q·10-K, XBRL 분기 매출·희석 EPS와 전년 동기 대비. 기준 이후 공시는 요청할 때만 사후 정보로 표시한다.
  - **다크풀 Agent(`dark_pool_review`):** 기준일 **전날까지** 게시된 FINRA 주만 쓴다(게시일만 있어 같은 날은 가정하지 않음). ATS 거래량·건수, 장외 거래량 중 ATS 비중, 과거 평균 대비·백분위, 평균 거래 규모. 전체 거래량 대비 비중은 통합 피드(`alpaca-sip`) 봉일 때만 계산한다. "지연된 주간 집계이며 방향·가격·장중 시각이 없다"는 문장을 항상 붙인다.
  - **저장·API:** 기존 `agents.sqlite3`·`agent_analysis` 계약을 쓴다(대상 `filings`·`dark_pool` 추가). `POST /v1/agents/review/filings`, `POST /v1/agents/review/dark-pool`. 설정 누락은 409(`sec_user_agent_missing`, `finra_credential_missing`), 출처 장애는 502, 국내 종목은 422.
  - **화면:** 복기 Agent 패널에 공시·다크풀 절(영어·한국어), 사후 공시 포함 선택, 설정 누락 안내.
- **검증:**
  - `./scripts/verify.sh` 통과: Python 465개(병합 전 기준, 신규 15: EDGAR 접수 시각 보정, 기준 시각 차단·사후 표시·XBRL 시점·User-Agent 없으면 미전송·캐시 재사용과 장애 시 캐시·리비전·호출 간격·FINRA 게시일 차단·통합 피드 조건·자격 증명 없으면 미전송·API 저장·오류 코드), 계약 67개, 데스크톱 156개(신규 3).
  - 테스트는 모두 mock HTTP이며 네트워크를 쓰지 않는다.
  - **SEC 실연결(2026-10-21, 사용자 승인, 개수만 출력):** AAPL 기준 요청 3건(티커 맵·Submissions·CompanyFacts), 공시 1,001건 저장, 사실 44개(최근 90일 공시 33건, 10-Q·10-K, 매출·EPS와 전년 대비), 누락 0. User-Agent는 환경 변수로만 전달했다.
    - 발견·수정: Submissions JSON의 `acceptanceDateTime`은 `Z` 표기지만 공시 헤더(동부시간)보다 동부 오프셋만큼(여름 4시간·겨울 5시간) 늦다. 헤더 4건으로 확인하고 파서가 오프셋을 뺀다. 보정 후 1,001건 모두 EDGAR 운영시간(06–22시 ET) 안이다.
  - **FINRA 실연결:** 미완료. 사용자가 FINRA Public 자격 증명을 발급해 키 화면에 등록했고 Client ID는 콘솔과 일치하지만, 토큰 요청이 `400 invalid_client`로 거부됐다(Secret 두 번 재설정 후에도 동일). Secret 재설정 후 다시 확인한다. FINRA 데이터는 받지 못했다.
- **남은 위험:** EDGAR가 접수 시각 표기를 고치면 보정이 틀어진다(테스트에 실제 쌍 고정, 운영시간 밖 비율로 감지 가능). FINRA 게시 시각은 날짜만 있어 보수적으로 하루 늦게 본다. 뉴스·News Cycle Agent와 국내 공시(DART)는 범위 밖이다.

## Phase 4: 수식 지표 — 2026-10-21

- **사용자 결정:** 지표 후속 작업 네 가지(수식 지표, 백테스트 지표 확장, Python 편집기 개선, 다른 시간대 지표)를 모두 진행한다. 첫 번째로 수식 지표를 한다. 결정 기록은 [ADR 0026](decisions/0026-formula-indicators.md)에 있다.
- **변경:**
  - **수식 언어:** 가격 필드, `+ - * /`, 괄호, 허용 목록 함수 20개를 쓴다.
    - 창 길이는 1~500의 정수 상수이고, `shift`는 과거만 본다.
    - 손으로 쓴 파서로 트리를 만들어 계산한다(`eval` 없음).
    - 오류는 글자 위치와 함께 알려 준다.
  - **차트:**
    - 인스턴스 `{type: "formula", formula, label, pane}`를 차트별로 저장한다.
    - 같은 이름의 내장 지표와 같은 공식을 쓴다.
    - 수식이 읽는 과거 봉 수만큼 워밍업한다.
    - 잘못된 수식은 그리지 않는다.
  - **화면:** 보조지표 창의 "수식" 분류에서 새 수식을 만들고(입력하면서 검증), 범례의 ⚙로 이름·수식·표시 위치를 고친다.
- **검증:**
  - 데스크톱 179개 통과. 신규 17개는 다음을 확인한다.
    - SMA·EMA·RSI·ATR이 내장 값과 일치한다.
    - 연산 우선순위가 맞고, 0으로 나누기·log 음수는 값 없음이 된다.
    - 뒤 봉을 추가해도 앞 값이 바뀌지 않는다.
    - 오류 9종을 설명한다.
    - 워밍업 길이가 맞다.
    - 화면에서 추가·거부·편집이 동작한다.
  - 브라우저(실제 API): AAPL 일봉에 예시 수식 `(ema(close, 10) - sma(close, 30)) / atr(14)`가 별도 창에 그려졌다. 확인 후 차트에서 지웠다.
- **남은 범위:** 백테스트 규칙에서 수식을 쓰려면 Python 평가기와 파리티 fixture가 필요하다. 조건식과 다중 출력은 아직 없다.

## 백테스트 지표 확장 — 2026-10-21

- **변경:** 백테스트 엔진이 쓰는 지표를 10개에서 차트 내장 지표 34개 전체로 늘렸다. Python 엔진, 규칙 빌더, Python 전략·지표의 `ctx.indicator`, Agent가 모두 같은 지표를 쓴다.
  - **새로 옮긴 지표:** VWMA, HMA, KC, DC, ENV, SAR, Supertrend, 일목, StochRSI, CCI, %R, MOM, ROC, AO, TRIX, UO, Aroon, DMI, BBW, %B, HV, MFI, CMF, 거래량 MA.
  - **미래 데이터 차단:** 일목 후행스팬은 나중 종가를 과거에 그리는 것이라 백테스트에 제공하지 않는다(엔진 출력에서 제외, 화면 선택지에서 제외).
  - **설정 검사:** 소수 설정(배수, SAR 단계, Supertrend 배수, 연간 봉 수)은 범위를 검사한다.
- **검증:**
  - 공용 파리티 fixture를 34개 전체(일부는 기본값이 아닌 설정)로 재생성했고, TypeScript 34개가 1e-9로 일치했다.
  - Python 테스트(34개 지표 인과성 포함) 통과. 데스크톱 204개 통과.

## Python 지표 편집기 개선 — 2026-10-21

- **변경:** [ADR 0023](decisions/0023-python-custom-indicators.md) 편집기 후속.
  - **미리보기:** 저장하지 않은 코드를 활성 차트의 봉(워밍업 포함, 리플레이 중에는 그 시점까지)으로 샌드박스에서 계산하고, 출력별 값 개수와 마지막 5개 값을 보여 준다. 아무것도 저장하지 않는다.
    - API는 `POST /v1/indicators/custom/preview`, 계약은 `custom_indicator_preview`다.
  - **오류 줄:** 샌드박스 오류의 `(line N)`을 읽어 해당 코드 줄을 함께 보여 준다.
  - **새 버전으로 올리기:** 차트에 이전 버전이 있으면 범례에 "↑vN" 버튼이 나타난다. 같은 이름의 설정은 유지하고 새 설정은 기본값으로 채운다.
- **검증:**
  - Python 미리보기 테스트(엔진 RSI와 일치, 저장 안 됨, 오류 줄) 통과. 데스크톱 206개 통과(신규 2: 미리보기·오류 줄, 버전 올리기).
  - 브라우저(실제 API): AAPL 일봉 봉 1,196개로 템플릿 미리보기 1,177개 값을 확인했고, 저장하지 않고 닫았다.

## 큰 시간대 지표 — 2026-10-21

- **변경:** 결정 기록은 [ADR 0027](decisions/0027-higher-timeframe-indicators.md)에 있다.
  - **설정:** 보조지표 설정의 "시간대"에서 분봉 차트는 1D·1W, 일봉 차트는 1W를 고를 수 있다. 내장·수식 지표에 적용하며, Python 지표는 차트 봉만 쓴다.
  - **미래 차단:** 확정된 큰 봉만 쓴다(오늘 진행 중인 일봉 제외). 각 차트 봉에는 그 봉이 끝날 때까지 공개된(`max(구간 끝, available_at)`) 마지막 큰 봉의 값만 반영한다. 그래서 값은 하루·한 주가 마감·공개된 뒤에 계단식으로 바뀐다.
  - **데이터:** 큰 봉은 워밍업(가장 긴 기간의 3배)까지 포함해 받고 요청별로 캐시한다. 범례에 "· 1D"처럼 표시하고, 실패하면 차트에 오류를 표시한다.
- **검증:**
  - 데스크톱 212개 통과. 신규 6개는 다음을 확인한다.
    - 확정 봉만 쓰는지, 공개 전 값이 숨겨지는지, 정렬이 맞는지.
    - Python 지표가 제외되는지, 워밍업 범위가 맞는지.
    - 화면에서 1D 지정 후 실제 값이 그려지는지. 이 테스트는 수정 전 코드에서 실패하는 것을 확인했다.
  - 브라우저(실제 API): AAPL 5분봉에 일봉 수식 지표가 그려졌다(10/9 봉에는 10/8 일봉 값 0.7531, 10/8 봉에는 10/7 값). 확인 후 지표를 지우고 차트를 1D로 되돌렸다.
  - 확인 중 고친 것: 큰 봉 응답이 다시 그리기를 일으키지 않던 문제(메모 의존성 누락)와, 요청 중 응답이 버려지던 경쟁 상태.

## 피보나치 도구 보강(TradingView 방식) — 2026-10-21

- **사용자 요청:** TradingView처럼 피보나치 되돌림과 확장을 지원한다.
- **변경:**
  - **되돌림:**
    - 기본 레벨을 TradingView와 같게 했다: 0~1과 확장 레벨 1.618·2.618·3.618·4.236.
    - 레벨 사이를 색 띠로 칠하고, 레벨별 색과 "비율 (가격)" 라벨을 붙인다.
    - 선은 두 기준점 사이에 그린다.
  - **추세 기반 피보나치 확장(새 도구, 3번 클릭):**
    - A→B 움직임을 C에서 투영한다(가격 = C + (B−A)×비율). A→B, B→C를 점선으로 그린다.
    - 그리는 동안 미리보기를 보여 준다.
  - **설정(그림 선택 시 패널):**
    - 레벨: 0.65, 1.272, 1.414, 2 등 15개 선택지와 사용자 레벨(쉼표 구분, −10~10).
    - 왼쪽·오른쪽 연장, 반전, 가격 표시, 배경. 바꾸면 바로 저장된다.
  - **호환:** 옵션이 생기기 전에 저장된 되돌림은 예전 모양(7개 레벨, 오른쪽 끝까지, 배경 없음)을 유지한다.
- **검증:**
  - 데스크톱 218개 통과. 신규 6개: 확장 레벨, 반전, 투영 계산, 예전 그림 호환, 저장값 정리, 3번 클릭 생성·설정 변경.
  - 브라우저(실제 API, AAPL 일봉): 확장과 되돌림이 그려지고 설정이 바로 반영됐다. 확인 후 그림을 지웠다.
  - 확인 중 고친 것: 설정 패널 클릭이 아래 차트로 통과해 실제 체결 입력 창이 열리던 문제. 그림 레이어가 클릭을 통과시키는데 패널이 그 속성을 물려받았기 때문이다. 앞서 원인을 찾지 못했던 체결 입력 창도 같은 원인으로 보인다. 입력 창은 기록 없이 닫았다.

## Electron 패키징 — 2026-10-22

- **사용자 요청:** Electron으로 패키징한다. 결정 기록은 [ADR 0028](decisions/0028-electron-desktop-shell.md)에 있다.
- **변경:**
  - `apps/electron`(pnpm 작업공간에서 제외, npm 별도 잠금 파일)을 추가했다. 화면은 웹과 같은 빌드를 `siw://app` 출처로 띄운다.
  - **로컬 API:** 실행 중이면 그대로 쓰고, 아니면 패키징한 저장소에서 `uv run uvicorn`으로 띄운다. 앱을 끌 때는 앱이 띄운 API만 끈다. 로그는 `~/Library/Logs/siw-electron/api.log`에 남긴다.
  - **CORS:** API가 `siw://app`을 항상 허용한다. `.env`의 `SIW_CORS_ORIGINS`가 기본값을 대체해도 허용하며, 웹 페이지는 이 출처를 보낼 수 없다.
  - **빌드 명령(`apps/electron`에서):**
    - `npm run package`는 `.app`을 만든다.
    - `npm run dist`는 `.dmg`를 만든다(x64, 서명 없음).
- **검증:**
  - `release/mac/Stock Intelligence Workstation.app`(257 MB)과 `release/Stock Intelligence Workstation-0.4.0-dev.dmg`(약 124 MB)를 만들었다.
  - API를 끈 상태에서 앱을 실행하자 7초 안에 API를 직접 띄웠다. 화면이 종목·봉·원장·지표를 불러왔고 실시간 연결도 수락됐다. 앱을 끄자 앱이 띄운 API도 꺼졌다.
  - Python 테스트 신규 2개(Electron 출처 허용, 다른 출처 거부)가 통과했다.
  - 확인 중 고친 것: `.env`가 허용 출처를 대체해 `siw://app`이 막히던 문제.
- **남은 위험:**
  - 이 저장소 위치에 의존한다(옮기면 다시 패키징하거나 `SIW_REPO_DIR`를 지정한다).
  - 서명·공증이 없어 Gatekeeper 경고가 뜬다.
  - 기본 아이콘을 쓴다.
  - Tauri 네이티브 빌드는 여전히 미검증이다.

## 키움 미국주식 체결 동기화 — 2026-10-22

- **사용자 요청:** 키움증권(계좌 끝자리 2859) 또는 토스증권의 거래내역을 가져온다. 결정 기록은 [ADR 0029](decisions/0029-kiwoom-order-history-sync.md)에 있다.
- **변경:**
  - `services/market_data/kiwoom_account.py`를 추가했다. 미국 영업일마다 ust21150(일별 주문체결내역)을 읽어 체결된 주문을 브로커 원장에 주문 단위로 한 번씩 저장한다. 토큰 발급과 이 api-id만 호출할 수 있다.
  - **API:** `POST /v1/brokers/kiwoom/sync?since=&until=`(기본 최근 1년, 한 번에 최대 400일, 최대 5년 전까지).
  - **화면:** 계좌 패널에 "키움 미국주식 체결 동기화" 버튼과 시작일 입력을 추가했다.
  - **계약:**
    - `broker_order_execution`의 `broker_id`에 kiwoom을, `time_meaning`에 reported_fill_time을 추가했다.
    - `fees`/`commission`/`tax`는 null을 허용한다(보고되지 않음, 0으로 간주하지 않음).
    - `broker_sync_result.skipped.time_unresolved`와 `ledger_position.fees_unreported_count`(처음엔 ID 목록이었으나 응답이 커져 건수로 바꿈)를 추가했다.
  - **시각:** 키움 시각은 서울 시계이고 `ord_dt`는 미국 거래일이다(실데이터로 확인). 미국 04:00–20:00 안에 놓을 수 없는 주문(주간거래 등)은 추정하지 않고 건너뛴다.
- **검증:**
  - `tests/market_data/test_kiwoom_account.py` 신규 5개(가짜 키움 서버, 네트워크 없음)와 기존 토스·원장 테스트가 통과했다.
  - **실계좌 동기화(건수만 기록):** 최근 1년(2025-10-23~2026-10-22) 동안 체결 주문 28,530건을 읽어 23,844건을 저장했다.
    - 종목 디렉터리에 없는 종목 3,667건과 시각 미확정 1,019건은 저장하지 않았다.
    - 충돌은 없었다. 소요 시간은 3분 37초다.
  - **이전 연도(구간별 저장 건수):**
    - 2024-10-24~2025-10-22: 30,903건(디렉터리에 없는 종목 17,233건)
    - 2023-10-25~2024-10-23: 0건
    - 2022-10-26~2023-10-24: 11,666건(디렉터리에 없는 종목 12,854건, 시각 미확정 100건)
    - 2021-10-24~2022-10-25: 0건
  - **5년 합계:** 저장 66,413건, 디렉터리에 없는 종목 33,754건, 시각 미확정 1,119건, 충돌 0건이다.
    - 디렉터리에 없는 종목은 상장폐지·종목명 변경으로 보이나 **미검증**이다. 이 종목들의 보관 방식은 후속 결정이 필요하다.
- **남은 위험:**
  - 수수료·세금은 키움 주문 단위로 제공되지 않아 비어 있다.
  - 브로커 원장 포지션이 토스·키움 계좌를 종목별로 합쳐 FIFO 손익을 계산한다(계좌별 보기는 후속 작업).
  - 주간거래 주문과 디렉터리에 없는 종목은 저장되지 않았다.
  - 국내(KRW) 거래내역(kt00007/kt00015)은 아직 동기화하지 않는다.
- **Alpaca:** 사용자가 유료 요금제라고 알렸다. SIP 최신 구간(end=now) 조회가 성공하는 것을 확인했다. 앱은 `SIW_ALPACA_DELAY_MINUTES`가 없어 여전히 15분 지연을 적용한다. `.env`에 0을 넣을지는 사용자 승인 대기 중이다.

## 백테스트 시작일 + 봉 개수 — 2026-10-22

- **사용자 요청:** 특정 시점부터 5,000봉을 불러와 테스트한다. 오늘 기준 이전 데이터만으로 제한할 필요는 없다. 결정 기록은 [ADR 0021](decisions/0021-backtest-engine.md)의 2026-10-22 후속 절에 있다.
- **변경:**
  - **실행 설정:** `bar_count`(1~5,000)를 추가했다. 시작일부터 앞으로 세션을 읽어 처음 N봉을 쓴다. 분봉은 날짜 범위의 60세션 제한 대신 최대 1,000세션을 적용한다.
  - **입력 고정값:** `bar_count_requested`를 추가했다. 봉이 부족하면 `fewer_bars` 경고를 낸다.
  - **화면:** 기간 방식(시작일~종료일 / 시작일부터 봉 개수)을 고를 수 있다.
- **검증:** `tests/backtest/test_bar_count.py` 신규 4개와 화면 테스트 1개가 통과했다.
  - 분봉: 필요한 세션만 읽는다(200봉에 3세션). 5,000봉은 60세션을 넘겨도 된다.
  - 일봉: 2015년 시작 실행이 120봉에서 멈춘다.
  - 부족 경고가 나오고, 잘못된 값은 거부한다.
- **남은 위험:**
  - 1,000세션 상한 때문에 60분봉 5,000개(약 715세션)보다 긴 봉은 다 채우지 못할 수 있다(경고로 표시).
  - 첫 실행은 원본에서 세션마다 데이터를 받아 오래 걸릴 수 있다.

## 미국 데이마켓(Blue Ocean, Alpaca BOATS) — 2026-10-22

- **사용자 요청:** Alpaca의 데이마켓 시세 제공 여부를 확인하고 ADR을 먼저 쓴 뒤 구현한다. 결정 기록은 [ADR 0030](decisions/0030-day-market-session.md)에 있다.
- **확인(읽기 전용, 사용자 유료 키, AAPL):**
  - `feed=boats`는 200으로 응답했고 20:00–04:00 뉴욕 시각 봉을 실시간으로 준다.
  - `feed=overnight`는 400(invalid feed)이다.
  - SIP에는 이 시간대 봉이 없다.
- **변경:**
  - **세션 정책:** `services/market_data/overnight.py`를 추가했다. 거래일 D의 데이마켓은 전날 20:00부터 D 04:00(뉴욕 시각)까지이고, D가 휴장일이면 없다. 정책 버전은 `us-overnight-boats-v1-2026-10-22`다.
  - **Alpaca:** `get_overnight_bars`를 추가했다(`feed=boats`, 1m 또는 세션 시작 기준 Nm). SIP 봉·캐시와 섞지 않는다.
  - **API:** `GET /v1/market/overnight-bars`(최대 14거래일)를 추가했다. 계약의 `price_bar.session`에 `overnight`를 추가했다.
  - **화면:** 미국 차트에 "+ 데이마켓"을 추가했다. 본 봉은 장전·장후 포함으로 받고, 데이마켓은 파란·보라색 별도 시리즈로 그린다. 지표·마커·백테스트에는 쓰지 않는다.
  - **키움:** 미국 04:00–20:00에 놓이지 않는 주문을 `ord_dt` 거래일의 데이마켓에 배치한다(실데이터 근거는 ADR 0030). 미국 휴장일로 표시된 주문은 시각 미확정으로 남긴다.
- **검증:**
  - **신규 테스트:** `tests/market_data/test_overnight.py` 6개와 화면 테스트 1개를 추가했다. 키움 테스트는 데이마켓 배치와 휴장일 거부를 반영해 고쳤다.
  - **실 API(2026-10-22 06:21Z):** AAPL 3세션에서 1m 288봉, 15m 75봉(기대 96)을 받았다. 마지막 봉은 요청 1분 전이었다.
  - 키움 재동기화(실계좌, 건수만 기록): 이전에 시각 미확정이던 1,119건 중 977건을 데이마켓 시각으로 새로 저장했다(2025-10~2026-10 923건, 2022-10~2023-10 54건). 나머지 142건은 디렉터리에 없는 종목이다. 시각 미확정은 0건, 충돌은 0건이며 기존 기록은 바뀌지 않았다.
- **남은 위험:**
  - 휴장일·조기폐장 전후의 Blue Ocean 일정은 가정이다.
  - 데이마켓은 거래가 드물어 빈 봉이 많다.
  - 차트에는 최근 14거래일의 데이마켓만 그린다.

## 브로커 원장 포지션 계좌별 분리 — 2026-10-22

- **사용자 요청:** 남은 작업을 순서대로 진행한다(1번).
- **변경:** 브로커 원장 포지션을 계좌·종목별 FIFO로 계산한다(`account_positions`).
  - 한 계좌의 매도가 다른 계좌의 매수를 닫지 않는다.
  - 계약 `ledger_position`에 `account_ref`를 추가했다.
  - 화면은 "[토스 계좌 N]" 또는 "[키움]"으로 표시한다.
- **검증:**
  - 계좌 분리 테스트 1개를 추가했다.
  - **실데이터(건수만):** 체결 73,100건으로 포지션 1,765개를 0.4초 만에 계산했다.
    - 키움은 1,303종목 모두 보유 0이고 음수가 없다.
    - 토스는 462종목 중 12개를 보유 중이다. 8개는 매도가 매수보다 많은데, 데이터 이전 매수나 입고로 보인다(**미검증**).
    - 두 증권사에서 함께 거래한 종목은 112개다. 이전에는 이 종목들이 합산되어 손익이 틀렸다.
- **남은 위험:** Agent 매매 복기는 사용자가 고른 체결을 계좌 구분 없이 FIFO로 맞춘다(Agent 작업 보류 중).

## 실데이터 매매 복기·대사 점검 — 2026-10-22

- **사용자 요청:** 남은 작업을 순서대로 진행한다(2번). 브라우저(`localhost:5173`)와 실제 API로 점검했다.
- **발견하고 고친 것:**
  - **브로커 원장 응답 과대:** 응답이 53 MB, 26초였다. 작업공간이 시작할 때 전체 원장(73,100건)을 불러왔다.
    - `GET /v1/trades/broker`에 `limit`을, 응답에 `execution_count`를 추가했다. 매매일지는 최근 500건만 받는다(0.7 MB, 1.8초). 포지션은 여전히 전체 기준이다.
    - 차트·백테스트·Agent에 쓰는 실제 체결은 필요한 종목만 `instrument_id`로 받는다. 차트 종목과 백테스트 결과 종목이 대상이다.
  - **대사 응답 과대:** 25 MB, 12.5초였다. `limit`과 `record_count`를 추가했고, 화면은 최근 500건만 받는다(2.2초). 요약은 전체 기준이다.
  - **수수료 미제공 표시:** `fees_unreported_execution_ids`가 키움 체결 ID를 전부 담아 응답을 키웠다. `fees_unreported_count`(건수)로 바꿨다.
  - **분봉 집계 500 오류(WORX 등 거래 적은 종목):** 집계봉의 마지막 분에 체결이 없으면 `available_at`이 구간 종료보다 앞서 계약 검사에 걸렸다. Alpaca 지연을 0으로 바꾼 뒤 드러났다.
    - 완결 집계봉은 구간 종료에 원천 지연을 더한 시각보다 먼저 공개되지 않도록 고쳤다.
    - 부분 봉은 기존처럼 도착한 분봉의 시각을 따른다(as-of 의미 유지).
  - **차트 표시:** 증권사 API 체결을 주황색 "B" 마커로 그린다. 시각을 모르는 주문은 그리지 않는다.
  - **매매일지 표시:**
    - 제목·설명을 토스·키움 기준으로 고쳤다.
    - 디렉터리에 없는 종목도 ID 대신 티커로 보인다.
    - 수수료 미제공은 "수수료 차감 전"으로 표시한다.
    - 청산 종목은 접어 둔다.
    - 평균가는 소수 4자리까지만 보인다.
- **실데이터 결과(건수만):**
  - 대사 결과는 전부 "증권사 API만"(73,100건)이다. 수동 입력·파일 가져오기 체결이 없어 맞출 대상이 없기 때문이며, 정상 동작이다.
  - WORX 5분봉·데이마켓·체결 마커가 함께 표시되는 것을 화면에서 확인했다.
- **남은 위험:**
  - 한 봉에 주문이 많으면 마커 글자가 겹친다.
  - 대사는 수동·파일 체결이 생겨야 의미 있는 결과가 나온다.

## 백테스트 지정가·스톱 주문 — 2026-10-22

- **사용자 요청:** 남은 작업을 순서대로 진행한다(3번의 앞부분). 결정 기록은 [ADR 0031](decisions/0031-backtest-order-types.md)에 있다.
- **변경:**
  - **주문 형식:** 주문 의도에 `order_type`(market/limit/stop), 가격(`limit_price`/`stop_price` 또는 신호 종가 대비 `offset_pct`), `expire_bars`를 받는다.
  - **체결 규칙:** 지정가는 가격을 뚫고 거래돼야 체결되며(닿기만 하면 안 됨) 슬리피지가 없다. 스톱은 스톱가 또는 갭 시가에 슬리피지를 적용한다. 기간 안에 체결되지 않으면 `expired`다.
  - **룰 전략:** `entry_order`/`exit_order`를 설정할 수 있다. 값이 없으면 시장가이고 기존 지문은 그대로다.
  - **화면:** 룰 편집기에서 진입·청산 주문 유형, 오프셋 %, 유효 봉 수를 고를 수 있다.
  - **봉 안 진입:** 봉 안에서 진입한 포지션이 같은 봉에서 손절되면 `same_bar_as_entry`로 표시한다.
- **검증:** `tests/backtest/test_order_types.py` 8개와 화면 모델 테스트 1개를 추가했다. 기존 백테스트 테스트는 그대로 통과한다.
- **남은 작업:** 워크포워드(다음 PR).

## 백테스트 워크포워드 — 2026-10-22

- **사용자 요청:** 남은 작업을 순서대로 진행한다(3번의 뒷부분). 결정 기록은 [ADR 0032](decisions/0032-walk-forward.md)에 있다.
- **변경:**
  - **설정:** 실행 설정에 `walk_forward`를 추가했다. 표본 내·외 봉 수, 선택 기준, 바꿔 볼 값(최대 3개, 각 20개 값)을 지정한다.
  - **구간 선택:** 구간마다 표본 내 봉에서 모든 조합을 시험한다. 가장 좋은 조합(동점이면 먼저 나온 조합)으로 표본 외 봉을 거래한다.
  - **결과:** 엔진 한 번 실행으로 표본 외 봉만 계산하고, 구간별 선택값과 점수를 `walk_forward`에 담는다.
  - **엔진:** `trade_window`를 추가했다. 그 앞의 봉은 지표 준비에만 쓴다.
  - **범위:** 룰 전략만 지원한다. 최대 50구간, 백테스트 400회까지다.
  - **화면:** 실행 설정에 워크포워드 칸(룰 전략의 숫자 목록에서 선택)을 추가했고, 결과에 구간 표를 보여 준다.
- **검증:**
  - `tests/backtest/test_walk_forward.py` 5개(API 실행 포함)와 화면 모델 테스트 1개를 추가했다.
  - 1,200일봉, 16구간 × 9조합이 1.7초에 끝났다.
- **남은 위험:** Python 전략은 지원하지 않는다. 구간 경계에서 포지션은 유지되고 다음 구간의 청산 규칙을 따른다.

## 티커 변경·상장폐지 추적 — 2026-10-22

- **사용자 요청:** 티커 변경과 상장폐지를 추적한다. 티커가 바뀌면 바뀐 티커의 차트에 체결을 붙이고, 상장폐지 종목은 지우지 않고 상장폐지 전까지의 차트 데이터를 볼 수 있게 한다. 결정 기록은 [ADR 0033](decisions/0033-ticker-changes-and-delistings.md)에 있다.
- **변경:**
  - `services/market_data/symbol_history.py`를 추가했다. Alpaca 기업 행위(`name_change`, 상장폐지성 행위)와 비활성 종목 목록을 하루 한 번 받는다.
  - **키움 체결 해석:**
    - 체결일 이후의 티커 변경을 따라가서, 현재 상장 티커가 있으면 그 차트에 붙인다(`instrument_resolution: renamed`).
    - 없으면 상장폐지 종목으로 남기고(`delisted`) `delisted-instruments.json`에 등록한다. `asof`는 마지막 체결일이다.
  - **차트:** 상장폐지 종목은 Alpaca `asof`로 그 회사의 봉을 읽고, 데이터는 거래소 상장 기간에서 끝난다. 바뀐 티커는 이전 티커 시절의 봉까지 포함한다(Alpaca 매핑).
  - **검색:** 상장폐지 종목을 "상장폐지 · 마지막 거래 날짜"로, 옛 티커 검색 시 새 티커를 "구 티커"로 보여 준다. 상장폐지 종목을 고르면 마지막 거래일로 연다.
  - **동기화 결과:** `unknown_symbols`를 추가했다. 종목 해석은 분당 한 번 만든 표로 한다(기존에는 체결마다 디렉터리 전체를 훑었다).
- **실데이터(건수만):**
  - 미등록 728종목(33,896건) 중 33,894건을 새로 저장했다. 미해결은 2건이다.
  - 상장폐지로 등록된 종목은 545개다. 거래소 미검증(XNAS로 둠)이 539개, OTC 등 다른 티커로 옮긴 종목이 261개다.
  - 차트 확인: DEVS는 2026-06-23까지, WINT는 2026-08-19까지 일봉이 있다. DXF는 2023년 당시 회사의 봉, AIFC는 JAN 시절(2023-03) 봉이 나온다.
  - **충돌 595건:** 이전에 저장된 체결 중 지금 다른 회사가 쓰는 티커로 붙어 있던 것이다(JAN→AIFC 220건, DXF→DXFFY 375건). 저장된 기록은 자동으로 바꾸지 않아 사용자 결정을 기다린다.
- **남은 위험:**
  - 키움이 거래소를 알려 주지 않아 상장폐지 종목 대부분의 거래소는 미검증이다.
  - 토스 동기화에는 아직 적용하지 않았다(토스는 현재 티커를 보고하는 것으로 보이나 **미검증**).
- **후속 수정(같은 날):**
  - 상장폐지 종목의 티커를 지금 다른 회사가 쓰는 경우(예: DXF), 상장폐지 종목에 연도 접미사가 붙은 별도 ID(`us:dxf.d23:xnas:2026`)를 준다.
  - `asof`와 Alpaca 티커는 종목 ID별로 찾는다. 첫 버전에서는 오늘 DXF 차트가 2023년 회사의 `asof`를 받는 문제가 있었다.
  - 이미 만든 등록부에서 재사용 티커 23개를 지우고 다시 동기화했다.
- **충돌 595건 정정(사용자 승인, 2026-10-22):**
  - 백업: `SIW_DATA_DIR/backups/journal-before-rekey-20261022T121638Z.sqlite3`(106,994행).
  - 충돌한 키움 기록 595건을 지우고, 해당 주문일 59일만 다시 동기화해 새 해석으로 저장했다. 결과는 새로 저장 595건, 충돌 0건, 미해결 0건이며 전체 행 수는 106,994로 그대로다.
  - 종목 분포: 상장폐지 별도 ID(예: QH.D26 116건, MF.D23 76건, DXF.D24 52건)와 바뀐 티커(예: PWM→AURE 71건, SEV→SSM 55건, JAN→AIFC 30건) 등이다.
  - 체결 ID는 계좌와 주문번호에서 만들어 그대로이므로, 다른 곳의 참조도 유지된다.
  - 상장폐지 이후 OTC 시세는 없다.

## 분봉 차트의 더 큰 분봉 지표 — 2026-10-22

- **사용자 요청:** 기능 개발 항목을 모두 진행한다(1/5). 결정 기록은 [ADR 0034](decisions/0034-intraday-higher-timeframes.md)에 있다.
- **변경:**
  - N분봉 차트의 지표 설정에서 N보다 큰 15·30·60·120·240분봉을 고를 수 있다(일봉·주봉과 함께).
  - 더 큰 분봉은 세션 단위로 하나씩 받는다. 차트의 세션에 워밍업(룩백 × 3) 세션을 더해 최대 120세션까지 받는다.
  - 확정되어 공개된 봉만 차트 봉 끝 시각 기준으로 쓴다(ADR 0027과 같은 규칙).
- **검증:** 선택지·세션 수 모델 테스트와, 5분봉 차트에서 60분 SMA를 고르면 세션별로 60분봉을 요청하는 화면 테스트를 추가했다.

## 봉 개수 백테스트의 세션 상한 — 2026-10-22

- **사용자 요청:** 기능 개발 항목을 모두 진행한다(2/5).
- **변경:** 봉 개수 모드의 세션 상한을 고정 1,000에서 타임프레임 기준으로 바꿨다. 정규장에서 요청한 봉 수를 채울 세션에 25% 여유를 더하고 최대 3,000세션까지다. 이제 60분봉 이상도 5,000봉을 채울 수 있다.
- **검증:** 상한 계산 테스트를 추가했다.

## 워크포워드: Python 전략과 고정 시작 구간 — 2026-10-22

- **사용자 요청:** 기능 개발 항목을 모두 진행한다(3/5). 결정 기록은 [ADR 0032](decisions/0032-walk-forward.md)를 갱신했다.
- **변경:**
  - **Python 전략:** `params`(`/params/<이름>`)를 바꿔 가며 워크포워드할 수 있다. 실행마다 새 샌드박스 프로세스를 쓰고, 최대 100회다.
  - **워밍업:** 첫 봉보다 늦게 시작하는 실행은 앞선 봉을 history로만 먼저 받는다(`on_bar` 호출 없음).
  - **고정 시작 구간:** `anchored` 옵션을 추가했다. 표본 내 구간이 항상 첫 봉부터 시작해 늘어난다.
  - **화면:** Python 전략에도 워크포워드 칸이 나오고, 고정 시작 체크박스를 추가했다.
- **검증:** 고정 시작 구간 테스트와, Python 워크포워드 테스트(새 프로세스에서도 history가 이어지는지 확인)를 추가했다.

## 키움 국내주식 거래내역 — 2026-10-22

- **사용자 요청:** 기능 개발 항목을 모두 진행한다(4/5). [ADR 0029](decisions/0029-kiwoom-order-history-sync.md)에 후속 절을 추가했다.
- **변경:**
  - kt00015(위탁종합거래내역) 정산 라인을 브로커 원장에 저장한다. `settlement_line`, 체결·주문 시각 없음, `trade_date`, 수수료·세금을 포함한다.
  - **API:** `POST /v1/brokers/kiwoom/sync-domestic`(한 번에 최대 1년)를 추가했다.
  - **화면:** 계좌 패널에 "키움 국내주식 거래 동기화" 버튼을 추가했고, 매매일지에 날짜만 있는 체결은 "날짜(시각 미제공)"로 표시한다.
  - **토큰:** 다른 클라이언트가 토큰을 새로 받아 기존 토큰이 무효(8005)가 되면 한 번 다시 발급한다.
- **실데이터(건수만):** 국내 거래는 2023년 3월에만 있었다. 1,509라인 중 1,423건을 저장했다. 디렉터리에 없는 7개 코드(86라인)는 건너뛰었고, 충돌은 없다.
- **남은 위험:**
  - 체결 시각이 없어 FIFO 손익 계산에서는 제외된다(미정렬로 표시).
  - 상장폐지된 국내 종목은 추적하지 않는다.

## 키움 미국주식 수수료(정산 라인) — 2026-10-22

- **사용자 요청:** 기능 개발 항목을 모두 진행한다(5/5). [ADR 0029](decisions/0029-kiwoom-order-history-sync.md)에 후속 절을 추가했다.
- **변경:**
  - ust21100(미국주식 거래내역)의 정산 라인별 수수료·세금을 `broker_fee_lines` 테이블(새 마이그레이션 0004)에 저장한다. 주문번호가 없어 주문에는 붙이지 않는다.
  - 포지션은 계좌·종목별 수수료를 합쳐 실현 손익에서 뺀다(`settlement_fee_lines`).
  - **API:** `POST /v1/brokers/kiwoom/sync-fees`를 추가했다.
  - **화면:** 계좌 패널에 "키움 미국주식 수수료 동기화" 버튼을 추가했다.
- **실데이터(건수만):**
  - 수수료가 있는 라인 58,499건을 저장했다(중복으로 온 586건은 한 번만 저장, 미등록 종목 2건).
  - 키움 포지션 2,095개 중 1,898개에 수수료가 반영됐다.
- **남은 위험:**
  - 수수료는 종목·계좌 합계로만 반영한다(주문별 수수료 아님).
  - 브로커 원장 응답이 4.3초로 늘었다(수수료 라인을 모두 읽음).
  - 사양서에는 선택으로 표시된 `krw_repl_skip_yn`이 실제로는 필수다.

## API 기본 포트 8765로 변경 — 2026-10-22

- **사용자 요청:** 포트를 바꾼다. 다른 앱(`localhost:3000`)이 기존 포트 8000의 API에 실시간 연결을 반복 시도해 거절 로그가 쌓였다.
- **변경:** API 기본 주소를 `127.0.0.1:8765`로 바꿨다. 반영한 곳:
  - 화면 기본값(`App.tsx`), `.env.example`, `.claude/launch.json`, README;
  - Electron(`api-process.cjs`, `main.cjs`, `write-config.cjs`), ADR 0028;
  - 사용자 `.env`의 `VITE_API_BASE_URL` 한 줄(승인된 요청, 값은 출력하지 않음).
- **검증:** API를 8765에서 띄웠다. 화면 하단이 "연결됨 · API 주소 http://127.0.0.1:8765"로 표시된다. 8000은 비어 있다.
- **남은 작업:** 이미 만든 Electron `.app`/`.dmg`는 예전 주소(8000)를 담고 있어 다시 패키징해야 한다.

## 데스크톱 배포 개선 — 2026-10-22

- **사용자 요청:** Electron 앱의 아이콘·저장소 위치 의존·서명 준비를 개선하고 Tauri 네이티브 빌드 상태를 확인한다. 결정 기록은 [ADR 0028](decisions/0028-electron-desktop-shell.md)에 추가했다.
- **변경(`apps/electron`):**
  - **아이콘:** `assets/icon.png`(1024×1024, 독자 도안: 어두운 둥근 사각형·캔들 4개·상승선, 브랜드 요소 없음). `scripts/make-icon.cjs`(`npm run icon`)가 의존성 없이 그린다. 빌드에서 `icon.icns`로 바뀌어 `Info.plist`의 `CFBundleIconFile`에 들어간다.
  - **저장소 위치:** `repo-location.cjs`가 `SIW_REPO_DIR` → 사용자가 고른 폴더(`~/Library/Application Support/siw-electron/settings.json`, 경로만) → 패키징 때 기록한 폴더 순서로 찾는다. 모두 유효하지 않으면 첫 실행 때 폴더 선택 창을 띄우고 고른 위치를 기억한다. 앱 메뉴에 "저장소 폴더 변경…"(다음 실행부터 적용)을 추가했다. 틀린 `SIW_REPO_DIR`는 다른 폴더로 바꾸지 않고 오류로 보인다. API가 이미 응답하면 저장소를 찾지 않는다.
  - **API 포트:** 앱이 띄우는 API 포트를 `SIW_API_URL`의 포트에서 정한다(기본 8765).
  - **서명·공증(준비만, 미수행):** 빌드 설정을 `electron-builder.config.cjs`로 옮겼다. `CSC_NAME` 또는 `CSC_LINK`가 있으면 hardened runtime으로 서명하고(`assets/entitlements.mac.plist`: allow-jit만), 그때 `APPLE_*` 자격 증명이 갖춰지면 공증한다. 없으면 이전처럼 서명하지 않는다. 사용자 절차는 `apps/electron/SIGNING.md`.
- **변경(`apps/desktop/src-tauri`):** 같은 도안으로 `tauri icon`이 만든 데스크톱 아이콘 5종(`icons/`)을 넣고 `bundle.icon`에 연결했다. 컴파일은 미검증이다.
- **검증:**
  - `npm test`(`node --test`, 신규 4개: 우선순위, 틀린 env, 옮긴 저장소, 설정 파일 보존) 통과. ESLint·Prettier 통과.
  - `npm run dist` 성공(exit 0): `release/Stock Intelligence Workstation-0.4.0-dev.dmg`(약 124 MB), `.app` 265 MB, 서명 없음("identity explicitly is set to null").
  - 실행 확인(사용자의 8765 API는 건드리지 않고 8799에서):
    - 패키징한 앱: 9초 안에 API를 띄웠고, 앱을 끄자 API도 꺼졌다. asar에 `repo-location.cjs`가 들어 있다.
    - 폴더 선택: 대화 상자만 바꾼 테스트 하네스(별도 사용자 데이터)로, 잘못된 폴더는 경고 후 다시 묻고, 맞는 폴더는 `settings.json`에 저장한 뒤 API를 띄웠다. 메뉴에 "저장소 폴더 변경…"이 있다.
    - 서명 설정: 환경 변수 조합 4가지(없음 / 서명만 / 서명+공증 / 공증 변수만)에서 identity·notarize 값이 의도대로 나왔다.
  - **Tauri:** `tauri build --no-bundle`는 `cargo metadata` 실행 파일이 없어 exit 1. `tauri info`: Xcode 26.3과 Command Line Tools는 있고 rustc·cargo·rustup이 없다. 시스템 소프트웨어 설치는 사용자 승인이 필요해 하지 않았다.
- **미검증:**
  - 실제 폴더 선택 창 화면과 클릭(접근성 권한이 없어 자동 조작 불가, 하네스로 논리만 확인).
  - 실제 서명·공증(사용자 Apple Developer ID 필요), Gatekeeper 통과.
  - Tauri 컴파일·실행 전부. 코드만 보고 찾은 위험: CSP `connect-src`에 `ws://`가 없어 실시간 연결이 막힐 수 있다.
- **남은 작업:** 사용자가 Rust(rustup) 설치를 승인하면 Tauri 빌드를 다시 시도한다. 서명은 `SIGNING.md` 절차대로 사용자가 진행한다.

## 데이터 정확성 점검 — 2026-10-22

- **사용자 요청:** 상장폐지 종목의 거래소, 기록 없는 티커 재사용, 상장폐지 후 OTC 시세, 토스의 티커 변경, 데이마켓 일정을 점검한다(ADR [0030](decisions/0030-day-market-session.md), [0033](decisions/0033-ticker-changes-and-delistings.md)).
- **상장폐지 종목의 거래소(읽기 전용 확인, 건수만):**
  - 방법: Alpaca SIP 체결을 등록부의 `asof`로 조회하면 주 상장 거래소의 테이프(`z`)가 나온다(A=NYSE, B=NYSE American·Arca·Cboe 등, C=Nasdaq). 이미 검증된 7개는 모두 일치했다.
  - 미검증 534개 중 C 435개(XNAS 맞음), A 56개(NYSE), B 38개(Nasdaq 아님, B 안의 거래소는 구분 불가), 데이터 없음 5개.
  - Nasdaq이 아닌 94개는 종목 ID가 바뀌어야 한다. 저장된 키움 체결 3,093건과 수수료 라인 2,230건이 이 ID를 쓴다.
- **NYSE 56개 재키잉(사용자 승인, 2026-10-22):**
  - 백업: `SIW_DATA_DIR/backups/journal-before-venue-rekey-20261022T150820Z.sqlite3`(체결 108,417행, 수수료 라인 59,085행)와 `delisted-instruments-before-venue-rekey-20261022T150820Z.json`.
  - 등록부에서 56개를 XNYS·검증됨으로 바꿨다. 해당 키움 체결 1,375건과 수수료 라인 1,140건을 지우고, 주문일 85일과 정산일 83일만 다시 동기화했다.
  - 결과: 체결 새로 저장 1,375건, 수수료 라인 1,140건, 충돌 0건, 미해결 0건. 전체 행 수는 그대로이고 옛 ID(XNAS)를 쓰는 행은 0건이다.
  - **코드:** 등록부에 검증된 거래소가 있으면 XNAS 기본값보다 우선한다(`symbol_history.py`). 그래서 다시 동기화해도 같은 ID가 나온다.
  - tape B 38개와 데이터 없는 5개는 XNAS·미검증으로 그대로 둔다.
  - **주의:** 사용자 API(8765)는 변경 전 코드와 등록부를 메모리에 들고 있다. 이 PR을 병합한 뒤 API를 다시 시작해야 한다.
- **상장폐지 후 OTC 시세:** 읽기 전용 요청 한 번(`feed=otc`)이 403 "subscription does not permit querying OTC data"로 거절됐다. 현재 구독으로는 쓸 수 없다.
- **토스와 티커 변경:** 저장된 토스 체결 5,710건 중 회사의 티커 변경 전에 체결된 177건(18종목)이 모두 새 티커로 보고됐고, 옛 티커로 보고된 체결은 없다. 토스는 현재 티커를 보고하므로 ADR 0033 해석을 토스에 적용하지 않았다. 토스의 상장폐지 종목 체결은 **미검증**이다.
- **데이마켓 일정:** 토스 시장 달력의 `dayMarket`이 2025–2026년 휴장일·조기 폐장일·서머타임 전환 전후 86개 날짜에서 정책과 모두 일치했다. 정책은 바꾸지 않았다(`us-overnight-boats-v1-2026-10-22` 유지). 이 날짜들을 회귀 테스트로 고정했다. Blue Ocean 자체 달력과의 비교는 **미검증**이다.
- **키움 미해결 2건:** 데이터 사본으로 동기화를 돌려 찾으려 했으나 권한 거부로 멈췄다. **미확인**.
- **기록 없는 티커 재사용 탐지:** 구현하지 않았다. 체결가와 그 시각의 SIP 봉을 비교하는 방식은 아직 평가하지 않았다(**미실행**).
- **검증:** `uv run pytest tests/market_data/test_overnight.py tests/market_data/test_symbol_history.py`, `./scripts/verify.sh`.

## 차트 체결 마커 묶기 · 대사 화면 개선 — 2026-10-23

- **사용자 요청:** 한 봉에 체결이 많으면(WORX 5분봉 등) 마커 글자가 겹쳐 읽을 수 없다. 대사 화면은 수동 기록·거래내역서가 없어 전부 "증권사에만"이라 쓸모가 적다.
- **차트 마커:**
  - 원장(수동·가져오기·증권사 API·백테스트)별로 같은 봉·같은 방향의 마커를 하나로 묶는다. 예: `B buy ×12 (340)`(건수와 총수량, 수량은 문자열 십진 합산). 원장별 색·모양은 그대로이고, 원장끼리는 섞지 않는다. 시각 미상 수동 기록은 따로 묶는다.
  - 화면 확대 정도(봉 간격)에 맞춰, 같은 쪽에서 약 90px 안에 겹치는 라벨은 지운다(마커는 남김). 묶음이 큰 마커가 라벨을 가진다.
  - 세부는 그대로 볼 수 있다: 커서를 올린 봉의 범례에 그 봉의 마커 글자가 나오고, 캔들을 클릭하면 입력 창에 "이 캔들의 기록 N건" 목록(수량·가격·거래소 시각, 시각 순)이 나온다.
- **대사:**
  - API `GET /v1/trades/reconciliation`에 `until`, `from_date`/`to_date`(각 종목 거래소 날짜 기준), `status` 필터를 추가했다. 응답에 `ledger_counts`(필터 전 원장별 건수)와 `breakdown`(종목별·일별 상태 건수)을 추가했다. 여전히 읽기 전용이다(저널 파일 바이트 불변 테스트 유지). 계약·생성 타입·fixture를 갱신했다. [ADR 0025](decisions/0025-broker-reconciliation.md)에 후속 절을 추가했다.
  - 화면: 수동·거래내역서 원장이 모두 비면 그 이유를 안내하고, 종목별 건수 표로 연다. "확인 필요"에서는 "증권사에만" 행을 숨긴다. 형태(종목별/일별/기록 목록), 종목, 시작일·종료일, 상태 필터를 추가했다. 표의 "목록"을 누르면 그 종목/날짜의 기록으로 들어간다. 값이 0인 상태 열은 숨긴다.
- **검증:**
  - `pnpm vitest`(데스크톱) 23개 파일 231개 테스트 통과. 마커 묶기·라벨 솎기·십진 합산 테스트, 대사 화면의 빈 원장 안내·드릴다운 테스트를 추가했다.
  - `pytest tests/journal tests/contracts` 통과(`until`·`status`·`ledger_counts`·`breakdown`·거래소 날짜 필터 테스트 추가).
  - 브라우저: 저널 사본(스크래치 폴더)으로 워크트리 API를 8766에, Vite를 5174에 띄워 확인했다(사용자 API 8765는 건드리지 않음). WORX 2026-10-19 5분봉·1시간봉에서 묶인 마커(`B buy ×9` 등)와 라벨 솎기, 캔들 클릭 시 "이 캔들의 기록 15건" 목록을 확인했다. 대사는 증권사 API 108,417건·종목 2,399개·일 608개로 집계되고, 안내 문구·종목별 표·드릴다운·"증권사에만" 필터가 동작했다.
- **남은 위험:**
  - 대사 응답이 전체 기준 약 4.2초에서 5.0초로 늘었다(집계 추가).
  - 라벨 솎기는 봉 간격으로만 계산하며 라벨 실제 폭은 재지 않는다.
  - 사용자가 말한 "WORX 2026-10-20" 체결은 미국 동부 기준으로는 대부분 2026-10-19 거래일이다(10-20 거래일에는 1건).

## Tauri 네이티브 빌드 — 2026-10-23

- **사용자 요청:** Rust 설치를 승인하고 Tauri 빌드를 진행한다.
- **설치:** 공식 rustup 스크립트로 사용자 영역에만 설치했다(`--profile minimal --no-modify-path`, `~/.rustup`·`~/.cargo`). 셸 설정 파일은 바꾸지 않았으므로 쓰려면 `PATH="$HOME/.cargo/bin:$PATH"`를 붙인다. rustc·cargo 1.99.1, Xcode 26.3.
- **고친 것(`apps/desktop/src-tauri/tauri.conf.json`):**
  - `beforeBuildCommand`/`beforeDevCommand`가 맨 `pnpm`을 불러 exit 127로 실패했다. 저장소 다른 곳처럼 `corepack pnpm`으로 바꿨다.
  - CSP `connect-src`에 `ws://127.0.0.1:*`·`ws://localhost:*`를 더했다. 화면의 실시간 연결(`src/realtime.ts`)이 WebSocket을 쓴다.
  - `bundle.active`를 켜고 대상은 `app`만 둔다(dmg는 Finder 자동화가 필요해 제외).
- **기타:** `Cargo.lock`을 커밋한다(앱 crate). `.gitignore`의 `src-tauri/target/`는 저장소 최상위에만 맞아 `apps/desktop/src-tauri/target`을 무시하지 못했다. `**/src-tauri/target/`로 고치고 생성 파일 `**/src-tauri/gen/`도 무시한다.
- **빌드(`apps/desktop`에서):** `PATH="$HOME/.cargo/bin:$PATH" corepack pnpm exec tauri build` → `src-tauri/target/release/bundle/macos/Stock Intelligence Workstation.app`(10 MB, 서명 없음). 첫 컴파일 1분 53초, 이후 약 30초.
- **검증:**
  - 첫 시도는 `pnpm: command not found`(exit 1), 수정 후 exit 0.
  - 실행 확인: 화면을 8799 API로 향하게 한 임시 빌드로 앱을 띄웠다. 종목·세션·봉 요청이 200으로 응답했고 `WebSocket /v1/realtime`이 수락됐다(Tauri 출처 `tauri://localhost`는 API가 이미 허용). 원장 계열 503은 이 worktree에 저장소 설정(`.env`)이 없기 때문이다. 확인 후 기본 주소(8765)로 다시 빌드했다.
- **Electron과의 차이:** Tauri 앱은 로컬 API를 띄우지 않는다. API가 먼저 실행 중이어야 한다.
- **미검증:** `tauri dev`, 창 화면 자체(스크린샷 없음, API 로그로만 확인), 외부 링크 열기, 서명·공증, Windows.

## 데스크톱 앱 역할 분리 — 2026-10-23

- **사용자 결정:** Tauri는 정해진 전략에 따라 매수·매도를 실행하는 Agent용, Electron은 사용자와 AI가 함께 전략을 연구하고 백테스트하는 용도로 나눈다. 결정 기록은 [ADR 0036](decisions/0036-desktop-app-roles.md)에 있다.
  - 첫 주문 범위는 모의투자만, 첫 주문 증권사는 한국투자(KIS)다.
  - Electron의 주문은 지금은 없고, 나중에 Gate에서 다시 검토할 수 있다.
  - 이번 작업은 결정 기록과 앱 구분까지다. 주문 코드는 없다.
- **변경:**
  - **Tauri:** 이름 `SIW Agent`, 번들 ID `com.pensivetraveler.siw.agent`(이전 `local.siw.desktop`), 창 제목 "SIW Agent — 전략 실행".
  - **Electron:** 이름 `SIW Research`, 번들 ID `com.pensivetraveler.siw.research`, 창 제목 "SIW Research — 전략 연구·백테스트". 공용 화면의 `<title>`이 창 제목을 덮지 않게 했다. 사용자 데이터 폴더는 `siw-electron` 그대로라 기억한 저장소 폴더와 로그 위치가 유지된다.
  - **문서:** AGENTS.md, SYSTEM_SPEC, PROJECT_INSTRUCTIONS의 "자동 주문 범위 밖" 문장에 ADR 0036의 재범위 지정을 반영했다. ADR 0028에 SIW Research 개정을 표시했다.
- **검증:**
  - `npm run dist` exit 0 → `release/SIW Research-0.4.0-dev.dmg`. asar의 `package.json`에 `productName`이 없어 사용자 데이터 폴더가 바뀌지 않음을 확인했다.
  - `tauri build` exit 0 → `SIW Agent.app`.
  - 두 앱의 `Info.plist` 이름·번들 ID를 확인했다. 두 앱을 함께 실행해도 각자 떴고, 실행 중인 8765 API를 그대로 썼다.
- **미검증:** 창 제목이 화면에 실제로 보이는 모습(접근성 권한 없음).
- **남은 작업:**
  - 화면은 아직 두 앱이 같다. 앱별 화면 분리는 단계 1 설계에서 정한다.
  - 단계 1(KIS 모의투자 주문)은 사용자가 별도로 승인해야 착수한다.
  - 기존에 설치한 `/Applications/Stock Intelligence Workstation.app`(이전 이름의 Tauri 빌드)은 사용자가 지운다.

## 프로그램 이름 확정 — 2026-10-25

- **사용자 결정:** 프로그램은 **SIW Research**(Electron, 연구·백테스트)와 **SIW Agent**(Tauri, 전략 실행) 두 개다([ADR 0036](decisions/0036-desktop-app-roles.md) 개정). "Stock Intelligence Workstation"은 프로젝트·저장소 이름으로만 남긴다.
- **변경:** Research 화면의 연결 대기 제목·상태 표시줄·상단 로고 툴팁을 "SIW Research"로 바꿨다. 공용 `index.html`의 `<title>`은 빌드 모드에 따라 `src/main.tsx`에서 "SIW Research" 또는 "SIW Agent"로 정한다. 창 제목(Electron `main.cjs`, Tauri `tauri.conf.json`)과 번들 이름은 이미 두 이름이었다.
- **설치 정리:** `/Applications/Stock Intelligence Workstation.app`(API 자동 실행 이전의 2026-10-23 Tauri 빌드)은 로컬 API를 띄우지 않아 "로컬 API에 연결하는 중…"에서 멈췄다. 휴지통으로 옮기고 main에서 빌드한 `SIW Agent.app`과 `SIW Research.app`을 설치했다.
- **알려진 동작:** 두 앱은 8765 API 하나를 같이 쓴다. API는 먼저 실행한 앱이 띄우고, 나중에 연 앱은 그것을 그대로 쓴다.
- **발견한 결함(같은 날 수정, 아래 "SIW Agent 종료 시 API 프로세스 트리 정리"):** SIW Agent를 종료해도 Agent가 띄운 API가 남는다. `lib.rs`는 `uv` 프로세스만 종료하고 그 아래 uvicorn(Python)은 부모가 1로 바뀐 채 계속 돈다(2026-10-25 실측, 종료 후에도 8765 응답).

## SIW Agent 단계 1 설계: 모의투자 주문(키움 먼저) — 2026-10-23

- **범위:** 설계. [ADR 0037](decisions/0037-paper-order-execution.md)은 사용자 답변을 반영해 accepted다. 구현 단위마다 사용자의 별도 명시 승인이 있어야 착수한다(P0는 승인됨).
- **사용자 답변(2026-10-23):**
  - 지정가와 시장가 모두 허용. 시장가는 추정 상한가(기준가 × 버퍼)로 금액 한도를 검사한다.
  - 1건 주문 금액 100만 원. 일 주문 수, 일 손실률, 종목 수는 우선 제한 없음(칸은 두고 `null`), 나중에 적용.
  - 킬 스위치는 신규 주문만 중지(미체결은 그대로, 주문별 취소).
  - 실행기는 상주: 사용자 LaunchAgent. 킬 스위치는 DB 정지 상태 + `launchctl` + 앱 없이 쓰는 `halt` 명령.
  - 키움 모의 키 발급 완료. KIS는 11월 중순 등록 예정.
  - 남은 결정: 원화 한도에 쓸 환율 출처(P1), 나중에 적용할 한도 값, P0 결과에 따른 대안.
- **P0 실행(2026-10-23, 사용자 승인):**
  - 처음 확인 때는 키움 `demo` 키가 없어 보내지 않았다. 사용자가 다시 등록한 뒤 `demo` 키 2개("해외모의", "국내모의")를 확인하고 "해외모의"를 썼다.
  - 일회용 스크립트(저장소 밖)로 요청 2건만 보냈다. 둘 다 `mockapi.kiwoom.com`이다. host·경로·api-id 허용목록과 요청 수 상한을 transport에서 검사했다.
  - 토큰 `au10001`: HTTP 200, `return_code` 0.
  - `ust31490`(AAPL, ND, 200): HTTP 200, `return_code` 20, `RC9000: 모의투자에서는 해당업무가 제공되지 않습니다.`
  - 판정: 모의 서버는 `ust31490`을 제공하지 않는다. 미국 주문·다른 미국 조회의 모의 지원은 이 결과로 알 수 없어 계속 미검증이다. 주문은 보내지 않았고, 금액·계좌 값은 기록하지 않았다.
  - 첫 시도는 `.env`의 상대 경로 `SIW_DATA_DIR=data`를 worktree 기준으로 읽어 worktree에 빈 `data/credentials.sqlite3`를 만들었다. 외부 요청 전에 키를 찾지 못해 멈췄고, 그 빈 파일은 지웠다.
  - **추가 조회(사용자 추가 승인):** 같은 키로 토큰과 `ust21070`(미국주식 원장잔고확인) 1건만 보냈다. HTTP 200, `return_code` 0, "모의투자 조회완료", 통화 USD, 보유 3행, 평가·매입 금액 0보다 큼. 금액·종목은 기록하지 않았다.
  - 결론: 키움 모의에 미국 계좌가 있고 잔고 조회가 된다. 모의 서버는 업무마다 지원이 다르다(`ust21070` 됨, `ust31490` 안 됨). 미국 주문(`ust20000`~)과 `ust21510`의 모의 지원은 미검증이며 P4에서 확인한다.
  - ADR 0037에 반영: 허용목록에서 `ust31490`을 뺐다. 주문 가능 금액은 모의 잔고와 원장으로 계산한다. 환율 후보로 `exch_rate`(스펙 기준)를 적었다.
  - 다음: P1(계약·원장·한도·킬 스위치, 외부 호출 없음) 착수는 사용자 승인이 필요하다.
- **사용자 범위 변경:** "모의투자는 키움증권도 할 수 있게 해줘. KIS는 현재 API를 등록 못한 상태야."
  - 첫 증권사는 키움 모의투자, KIS는 두 번째 adapter다.
  - [ADR 0036](decisions/0036-desktop-app-roles.md)에 개정 절을 추가했다. AGENTS.md·SYSTEM_SPEC·PROJECT_INSTRUCTIONS의 KIS 문장도 고쳤다.
- **사용자 결정(2026-10-23):** "첫 시장 미국". 키움 미국 주문 api-id `ust20000`~`ust20003`을 `mockapi.kiwoom.com`으로 보낸다.
  - 구현 첫 단계 P0는 사용자 승인 아래 조회 1회다. 사용자가 발급한 모의 키로 토큰 뒤 `ust31490`(미국주식 주문가능수량) 1건을 보낸다. 주문은 하지 않는다.
  - 미국 모의를 지원하지 않으면 대안(키움 국내로 시작, KIS 등록 대기, 로컬 모의 증권사)을 사용자가 고른다.
- **키움 스펙 확인(kiwoom-spec MCP, 읽기 전용, 키움 API 호출 없음):**
  - 모든 API 페이지에 모의투자 도메인 `https://mockapi.kiwoom.com`이 있다. 실전과 모의는 도메인으로만 갈리고 api-id는 같다.
  - 주문 api-id: 국내 `kt10000`~`kt10003`(`/api/dostk/ordr`), 미국 `ust20000`~`ust20003`(`/api/us/ordr`).
  - 주문 요청 본문에 계좌번호 칸이 없다. 계좌는 토큰으로 정해진다.
  - 키움 모의 서버가 미국 주문을 받는지는 문서만으로 알 수 없다(모의 지원 범위 페이지 없음). 미검증이다.
- **설계 내용:**
  - 모의 주문 원장을 따로 둔다(`paper_orders.sqlite3`, 원장 유형 `broker_paper`, 행마다 `broker_id`). 저널·백테스트 저장소와 섞지 않는다.
  - 증권사 중립 주문 의도 계약에 전략 버전·SHA, 데이터 시점·봉 출처, 신호 근거, 수량·가격 계산, 한도 검사를 담는다. 증권사 차이는 adapter에 둔다.
  - 실계좌 도메인을 코드에서 막는다. 모의 도메인 상수 고정, 요청마다 host 정확 비교, api-id·TR ID 허용목록, `real` 키 거부, `verify.sh` 정적 검사.
  - 한도 칸(종목·시장·주문 금액·보유·일 주문 수·일 손실·미확인 주문)과 킬 스위치를 둔다. 해제 뒤에는 재무장이 필요하다.
  - 실행기는 API와 분리한 상주 프로세스(LaunchAgent)다. SIW Agent는 설치·시작·정지와 화면을 맡는다.
  - 화면은 `dist-agent`/`dist-research`로 빌드를 나눈다.
  - 테스트 계획과 구현 단위 P1~P5를 정했다.
- **안전:** 키움·KIS 주문 엔드포인트(모의·실전)를 호출하지 않았다. 키·계좌번호를 다루지 않았다.
- **미검증:**
  - 키움: 미국 모의 지원, 모의 서버가 받는 거래소·매매구분, 호출 한도, 모의 체결 형식.
  - KIS: 모의 TR ID, 호출 한도, 모의 체결 형식.

## SIW Agent P1: 모의 주문 계약·원장·한도·킬 스위치 — 2026-10-23

- **사용자 승인:** "P1 구현을 승인합니다. 외부 호출 없이 진행해 주세요." 설계는 [ADR 0037](decisions/0037-paper-order-execution.md)의 "P1 구현" 절.
- **변경:**
  - 계약 `paper_order_intent`·`paper_order_submission`·`paper_execution`·`paper_runner_status`(+ `PaperOrderLimits`), Python·TypeScript 의미 검사, valid 5개·invalid 10개 fixture, 생성 타입.
  - `services/paper_trading/`: `PaperOnlyClient`(모의 도메인만), 한도 검사, 의도 생성, `paper_orders.sqlite3` 저장소와 migration, 킬 스위치, `python -m services.paper_trading status|halt|release`.
  - `scripts/check_paper_only.py`를 `verify.sh`에 추가했다.
- **검증:** `verify.sh` exit 0(pytest 669개, Vitest 84개·232개). `tests/paper_trading` 48개(모의 host 외 차단·허용목록·리다이렉트·KIS `T…` 거부·`demo` 키만, 의도 결정성·비확정 봉 거부·지정가/시장가 금액·각 한도 경계, 추가 전용 의도·의도당 제출 1건·킬 스위치 재무장·미확인 제출 차단·CLI, 정적 검사).
- **안전:** 외부 호출 없음. 키·계좌번호를 읽는 코드 없음. 실전 도메인을 부를 경로 없음.
- **남은 작업:** P2(키움 모의 adapter·실행기, 가짜 서버로만 시험), P3(API·Tauri·화면), 환율 출처.

## SIW Agent P2: 키움 모의 adapter·실행기 — 2026-10-23

- **사용자 승인:** "응 진행해줘"(P2 착수). 실제 모의 서버 호출 전에는 다시 묻는다는 조건이다. 설계·결정은 [ADR 0037](decisions/0037-paper-order-execution.md)의 "P2 구현" 절.
- **변경:**
  - `services/paper_trading/brokers/`: 증권사 중립 adapter 계약과 `KiwoomPaperBroker`(모의 도메인만, 미국 매수·매도·취소·당일 주문체결). 지원 시장 기본값은 없음이라 P4 전에는 모든 주문이 한도 검사에서 막힌다.
  - `signals.py`: 백테스트 `RuleSignals`로 규칙 전략 신호. Python 전략·손절·익절은 아직 거부.
  - `runner.py`: 미확인 제출 대사 → 체결 동기화 → 신호·의도·한도·킬 스위치·제출. 봉 공급원·adapter·시계는 주입.
  - 계약: 결과 미확인 제출은 응답 시각이 없어도 된다(fixture 2개 추가).
  - `tests/paper_trading/fake_kiwoom.py`: 가짜 키움 모의 서버.
- **검증:** `verify.sh` exit 0(pytest 699개, Vitest 86개·232개). `tests/paper_trading` 76개(신호→주문→체결→청산 흐름, 미지원 시장·미무장·정지·금액 초과·오래된 신호 차단, 재시작 후 중복 없음, 응답 유실 대사·주문 안 됨·모호 시 정지, 자산 비율·지정가 가격, adapter의 host·본문·거절·미확인·토큰 재발급·연속조회·RC9000).
- **안전:** 실제 키움 호출 없음(모의·실전 모두). 키·계좌번호를 다루지 않음. 실행기를 실제로 띄우는 진입점은 아직 없다.
- **미검증:** 키움 모의 서버의 미국 주문 접수, `ust21510` 응답 형식·체결 시각의 의미, 미체결 잔량 표현.
- **다음:** P3(실제 봉·키체인·LaunchAgent·API·화면). 첫 실제 모의 호출(P4)은 사용자에게 다시 묻는다.

## SIW Agent P3a: 실제 봉·상주 실행기·API — 2026-10-23

- **사용자 지시:** "모두 진행". P3를 진행한다. 첫 실제 모의 주문(P4)은 외부로 나가는 동작이고 미국 정규장 시간이 필요해 따로 확인한다.
- **변경(설계·결정: [ADR 0037](decisions/0037-paper-order-execution.md) "P3a 구현" 절):**
  - `feed.py`: bar service에서 시점 기준으로 읽는 봉 공급원(출처·리비전 혼합 거부).
  - `service.py`: 상주 실행기 프로세스(미무장 시 아무것도 부르지 않음, `demo` 키만, 검증된 시장만).
  - `store.py` + migration 0002: 검증된 시장 기록, 승인·의도·체결 목록.
  - `services/api/paper_routes.py`: `/v1/paper/*`(시작은 Tauri 출처만, 정지는 누구나).
  - 계약 4개 추가, 승인 내용의 종목·환율을 객체로 바꿨다(P2 실행 계획 형식, 저장된 실제 승인 없음).
- **검증:** `verify.sh` exit 0(pytest 710개 중 `tests/paper_trading` 87개, Vitest 86개·232개).
- **안전:** 실제 키움 호출 없음. 키 값은 실행기 메모리에만 있고 API 응답·로그에 없다.
- **다음:** P3b(Tauri·빌드 분리·Agent 화면).

## SIW Agent P3b: 빌드 분리·Agent 화면·Tauri 실행기 제어 — 2026-10-23

- **사용자 지시:** "모두 진행". 설계·결정은 [ADR 0037](decisions/0037-paper-order-execution.md) "P3b 구현" 절.
- **변경:**
  - 빌드: `dist-agent`(Tauri)와 `dist-research`(Electron). Research 번들에 모의 주문 화면이 없는지 `verify.sh`가 검사한다.
  - Agent 화면(`apps/desktop/src/agent/`): 모의투자 띠, 킬 스위치, 실행기 상태, 상주 실행기 설치·중지·제거, 실행 계획 승인·무장, 주문 의도·모의 체결 표.
  - Tauri(`lib.rs`): API 자동 기동, LaunchAgent 설치·`launchctl` 정지·제거 명령. `serde`·`serde_json`을 직접 의존성으로 추가(이미 잠금 파일에 있던 버전).
  - 실행기 `--env-file`.
- **검증:**
  - `verify.sh` exit 0(pytest 711개, Vitest 86개·239개). 화면 테스트 7개(띠·킬 스위치, 무장, 정지 중 해제만, API 실패 시 LaunchAgent 정지, 거절 메시지 유지, Tauri 밖 안내, API 클라이언트에 주문 없음). Rust `cargo test` 2개(plist에 키 없음, XML 이스케이프).
  - 브라우저: 워크트리 API(8766, 스크래치 데이터)와 Agent 개발 서버(5174)로 화면을 띄웠다. 킬 스위치를 누르면 "정지됨"이 됐고, 브라우저 출처에서 해제는 403 "Only the SIW Agent app can start paper trading"으로 거절되고 메시지가 남았다. 처음에는 다음 새로고침이 이 메시지를 지워 고쳤다.
  - 번들: `dist-research`에 `/v1/paper/arm`·`runner_install` 없음, `dist-agent`에 백테스트 화면 없음.
  - `tauri build` exit 0 → `SIW Agent.app`(10 MB).
- **미검증:** 앱 실행 후 API 자동 기동, LaunchAgent 실제 설치·`launchctl` 동작(사용자 컴퓨터에 상주 설정을 만드는 일이라 실행하지 않았다), Tauri 안에서의 출처 `tauri://localhost` 쓰기 요청.
- **다음:** P4(첫 실제 키움 모의 주문) — 미국 정규장 시간에 사용자 확인 후.

## 브로커 원장 수수료 읽기·Tauri 빌드 — 2026-10-23

- **수수료 행:** `GET /v1/trades/broker`의 포지션이 수수료 행 문서 전체를 읽던 것을, 계좌·종목·수수료·세금 네 값만 SQL `json_extract`로 읽게 바꿨다(`JournalStore.broker_fee_amounts`). 금액은 Decimal 문자열 그대로 더한다. 실데이터 59,085행에서 2.4초 → 0.4초였고, 두 방식의 포지션 결과는 전부 같았다. 체결 문서 로드(108,417건 5.0초)와 FIFO(2.4초)는 그대로다.
- **Rust·Tauri:** 사용자 승인으로 공식 rustup(minimal)을 설치했다(rustc·cargo 1.99.1, `~/.cargo`). `apps/desktop`에서 `tauri build --no-bundle`가 exit 0으로 끝났다(1분 37초). 앱 실행·API 자동 기동·`tauri://localhost` 쓰기 요청은 SIW Agent 세션이 확인한다(**미검증**).
- **OTC 시세(조사만):** Alpaca 문서에 OTC 시세는 broker partner 전용 특별 구독이라고 되어 있다. 개인 유료 플랜으로는 받을 수 없어, 2026-10-22에 받은 403과 맞다. 가격은 공개돼 있지 않다. 대안(EODHD, Quodd 등)의 OTC·상장폐지 커버리지는 확인하지 못했다. 구현하거나 구독하지 않았다.
- **실행:** `pytest tests/market_data/test_kiwoom_fees.py`(통과), `./scripts/verify.sh`(통과). 로컬 `.claude/worktrees`의 빌드 산출물이 Prettier·ESLint 검사에 걸려, 두 도구가 `.claude`를 건너뛰게 했다.

## SIW Agent 잔여 작업: ECOS 환율·키움 정산 수수료 — 2026-10-23

- **사용자 지시(메인 세션 전달):** "P4 이외 내용 모두 진행". P4(첫 실제 키움 모의 주문)는 정규장 시간에 사용자 확인을 받은 뒤 한다. 자동으로 예약해 두었던 13:35 UTC 실행은 취소했다(보낸 요청 없음).
- **원화 한도 환율 — 한국은행 ECOS(사용자 결정):** [ADR 0037](decisions/0037-paper-order-execution.md) "환율: 한국은행 ECOS" 절.
  - Keys 화면에 `ecos` 키 항목, ECOS 731Y001/0000001 클라이언트(서울 날짜 이전 최신 고시만, 키가 든 URL은 기록하지 않음), 실행 계획 `fx_source`(`bok_ecos`/`fixed`), Agent 화면의 환율 선택.
  - 시험은 가짜 서버로만 했다. 실제 ECOS 호출은 키 등록 후 사용자 승인을 받고 한다.
- **Agent 손익의 키움 정산 수수료:** [ADR 0022](decisions/0022-chart-trade-review-agent.md) Real trades 절.
  - 사용자 데이터의 정산 행 59,085건을 보니 정산일이 주문 거래일보다 0~6일 뒤로 일정하지 않아 주문별로 나눌 수 없었다.
  - 그래서 고른 주문이 그 계좌·종목에서 앞뒤 10일 안의 유일한 주문일 때만 그 기간 정산 행 수수료를 더한다(`settlement_fees` 사실). 아니면 더하지 않고 이유를 불확실성에 적는다. Agent 버전 `chart-trade-review-3`.
- **검증:** `verify.sh` exit 0(pytest 723개, Vitest 86개·239개). ECOS 클라이언트 8개, 정산 수수료 2개, 실행기·API의 ECOS 경로 2개를 추가했다.
- **실수:** 확인용 `sqlite3` 조회가 `data/paper_orders.sqlite3` 빈 파일(0바이트)을 만들어 바로 지웠다.
- **P3b 앱 확인(2026-10-23, 사용자 승인: 8765 API 잠시 정지, LaunchAgent "시험 후 제거"):**
  - 준비: 이 worktree에서 `tauri build --no-bundle`(1분 43초, exit 0). worktree에 시험용 `.env`(`SIW_DATA_DIR`=스크래치 폴더)를 두어 실제 데이터를 쓰지 않았고, 확인 후 지웠다. 사용자의 8765 API(메인 체크아웃)는 SIGTERM으로 멈췄다.
  - **API 자동 기동:** 앱 바이너리를 실행하자 앱이 worktree에서 `uv run uvicorn`을 띄웠고 `/health` 200. 화면이 5초마다 `/v1/paper/status`·`approvals`·`intents`·`executions`를 읽었다.
  - **앱 출처 쓰기 요청:** 이 세션에 화면 제어 도구가 없어 사용자가 창에서 눌렀다. 킬 스위치 `OPTIONS`·`POST /v1/paper/kill` 200(상태 "kill switch pressed in SIW Agent"). **킬 스위치 해제** `POST /v1/paper/release` 200, 기록 출처 `agent_app` — 이 엔드포인트는 `tauri://localhost` 출처만 받으므로 앱의 출처가 맞게 전달됨을 확인했다.
  - **LaunchAgent:** "설치하고 시작" → `runner.log`에 16:53:38 "paper runner started"(스크래치 데이터), "idle", heartbeat 07:53:58Z. "제거" → 16:54:00 "paper runner stopped", plist 없음, `launchctl print`에 서비스 없음. 주문·키움 호출 없음.
  - 정리: 앱을 닫자 앱이 띄운 API도 내려갔다(8765 비어 있음). 사용자의 API를 같은 명령(`UV_CACHE_DIR=.uv-cache uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8765 --env-file .env`, 메인 체크아웃)으로 앱 Terminal 탭에서 다시 띄웠고 `/health` 200.
  - 아직 미검증: 서명·공증된 `.app` 번들에서의 같은 동작(이번에는 서명 없는 바이너리를 직접 실행했다).

## 데이터 정확성 후속: 토스 상장폐지·거래소·데이마켓 달력 — 2026-10-23

- **토스 상장폐지 종목(ADR 0033 후속):**
  - 토스 동기화가 디렉터리에 없는 종목이라 건너뛴 체결 주문은 506건(31종목)이었다. 토스는 오늘의 티커를 보고하므로 상장폐지 회사는 대개 OTC 티커로 온다(예: MMAT로 산 체결이 MMATQ로 옴).
  - 디렉터리에서 먼저 찾고, 없는 미국 종목만 체결일(뉴욕) 이후의 티커 변경을 거꾸로 따라가 그날 티커를 찾는다(`SymbolHistory.traded_as`). 그다음 ADR 0033 규칙으로 해석하고 `instrument_resolution`을 남긴다. 기존 토스 기록은 바뀌지 않는다.
  - 토스 동기화 결과에 `unknown_symbols`를 추가했다.
  - 실데이터(사용자 승인 범위, 건수만): 백업 `journal-before-toss-history-20261023T074910Z.sqlite3` 뒤 506건을 `delisted`로 새로 저장했다. 충돌 0건, 남은 미등록 0건이다. XTKGF·EMWPF 2종목은 변경 기록이 없어 OTC 티커 그대로 상장폐지 종목(거래소 미검증)이 됐다. 상장폐지 뒤 OTC 체결이라면 차트에 봉이 없다.
- **상장폐지 종목 거래소(사용자 승인):**
  - 방법: 미검증 478개에 대해 마지막 봉 날짜 16:00(뉴욕)의 SIP 종가 단일가(조건 6) 중 가장 큰 체결의 거래소를 `asof`로 읽었다. 공식 종가 조건(M)은 거래소마다 따로 찍혀 쓰지 않았다.
  - NYSE American에서 단일가가 난 tape B 27개를 XNAS에서 XASE로 옮겼다. 백업은 `journal-before-xase-rekey-20261023T075532Z.sqlite3`와 등록부 사본이다. 체결 1,652건(키움 1,629, 토스 23)과 수수료 행 1,014건을 지우고 다시 동기화했다. 체결·행 ID는 같고 충돌은 0건이다. 백업과 대조해 빠진 행은 0건이다. 이틀(2023-07-18·19)의 수수료 동기화가 처음에 실패해 다시 받았다.
  - Nasdaq에서 단일가가 난 tape C 397개는 등록부에서만 XNAS·검증됨으로 표시했다.
  - 남은 미검증: tape B 단일가 없음 10개·다른 거래소 1개, tape C 중 Nasdaq 단일가 없는 25개, 데이터 없음 18개.
- **데이마켓 달력:** Blue Ocean 공지(blueocean-tech.io/trading-updates)의 2025–2027년 휴장 저녁 30건이 정책과 모두 일치했다. 회귀 테스트로 고정했다. 정책에만 있는 휴장은 2025-01-09(NYSE 애도일) 하나이고, Blue Ocean 휴장 여부는 **미검증**이다.
- **키움 데이마켓 142건:** 2025-10~2026-10과 2022-10~2023-10을 다시 동기화했다(읽기 전용, 건수만). 미해결은 2022-10~2023-10의 2건(1종목)뿐이고, 142건은 ADR 0033 재동기화에서 이미 저장돼 있었다.
- **키움 국내 체결 시각:** kt00009(체결시간 포함)는 2023-03-09 조회에 "최근 2개월간 조회 가능합니다"(return_code 20)로 답했다. 2023년 국내 체결 시각은 키움 API로 얻을 수 없다.
- **주의:** 사용자 API(8765)는 변경 전 등록부를 메모리에 들고 있다. 이 PR을 병합한 뒤 API를 다시 시작해야 한다.

## 티커 재사용 가격 점검 · STRR 정정 — 2026-10-23

- **점검(읽기 전용, 건수만):** 해석 기록이 없는 미국 체결 69,855건을 체결 시각 앞뒤 1시간 SIP 원주가 1시간봉과 비교했다(데이마켓 제외). 봉 범위를 3% 넘게 벗어난 체결은 16건이었다. 일봉으로 먼저 비교했을 때 수백 종목이 걸렸지만, 이는 장전·장후 체결이 정규장 범위를 벗어난 것이었다.
- **실제 사례 1건:** STRR. 키움 체결 8건(2023-05-05)은 약 1달러인데 STRR 차트는 약 22달러다. 옛 Star Equity가 2025-08-22에 합병됐고, 2025-09-05에 HSON이 STRR로 이름을 바꿨다.
- **코드:** 등록부 항목에 `reused_on`을 추가했다. 그 날짜 전의 그 티커 체결은 해당 상장폐지 ID로 해석한다(`symbol_history.py`, 테스트 추가).
- **정정(사용자 승인):** 백업(`journal-before-strr-rekey-20261023T084502Z.sqlite3`·등록부 사본) 뒤 STRR.D23을 등록했다. 체결 8건과 수수료 행 6건을 지우고 그날만 다시 동기화해 `us:strr.d23:xnas:2026`으로 저장했다. 충돌은 0건이고 전체 행 수는 그대로다.
- **채택하지 않은 규칙:** "체결일 뒤 그 티커로 바뀌어 들어온 기록이 있으면 다른 회사"라는 규칙은 1,336건(37종목)에 걸렸다. 토스는 현재 티커를 보고하고, 키움의 WORX·CXAI 등은 가격이 차트와 맞아 오탐이었다.
- **주의:** 병합 후 API(8765)를 다시 시작해야 한다. 실행 중인 API는 `reused_on`을 모르는 코드라, 등록부를 다시 쓰면 STRR.D23의 그 값이 지워진다.

## 모의 주문 대사에서 취소·정정 행 제외 — 2026-10-23

- **사용자 요청:** 미국 시장을 "검증됨"으로 기록하기 전에, 대사에서 취소·정정 행을 빼는 수정을 한다.
- **변경:**
  - `BrokerOrder.original_order_ref`를 추가했다. 키움 `ust21510`의 `orig_ord_no`가 0이 아니면 채운다.
  - 결과를 모르는 제출을 당일 주문과 맞출 때, 원주문번호가 있는 행은 후보에서 뺀다. 정규장 시험에서 취소 주문이 새 주문번호(`000000448`)를 받았다.
- **검증:** `verify.sh` exit 0(pytest 758개, 그중 `tests/paper_trading` 92개). 취소 행이 짝지어지지 않는 시험과 원주문번호 해석 시험을 추가했다.

## 한국은행 ECOS 실제 호출 확인 — 2026-10-23

- **키 등록:** 사용자가 Keys 화면에 ECOS 키(라벨 `ECOS`)를 등록했다. `/v1/credentials` 목록에서 사용 중으로 보이는 것만 확인했고 키 값은 보지 않았다.
- **실제 호출(사용자 승인, 1회):** `EcosUsdKrw`(키체인에서 키를 읽음)로 731Y001/0000001을 요청했다. 결과 1325.5원/달러, 관측일 2026-10-22, 읽은 시각 2026-10-23T13:29:14Z. 응답 형식이 코드와 맞았고, 서울 날짜(10-23) 이전 최신 값을 골랐다. 키·URL은 출력에 나오지 않았다.
- **문서:** `ecos_fx.py` 모듈 주석과 [ADR 0037](decisions/0037-paper-order-execution.md) "환율: 한국은행 ECOS" 절의 `unverified` 표기를 고쳤다.
- **아직 미검증:** INFO-200 외 ECOS 오류 응답, `bok_ecos` 실행 계획으로 실행기가 매일 읽는 경로(가짜 서버로만 시험).

## P4 프리마켓 시험: 키움 모의 미국 주문 — 2026-10-23

- **사용자 요청:** "프리마켓에서도 테스트해봐".
- **실행:** 08:07 UTC(뉴욕 04:07). AAPL 1주 지정가 매수 $336.06 → 당일 주문체결 조회. 요청은 3건 모두 `mockapi.kiwoom.com`이다(토큰, `ust20000`, `ust21510`).
- **결과:**
  - 주문은 `RC4058: 모의투자 장종료`로 거절됐다. 주문이 생기지 않아 취소하지 않았다.
  - `ust21510`은 정상 응답했다(0건).
- **판정:** 모의 서버가 미국 주문 api-id를 처리하지만, 프리마켓 시각에는 받지 않는다. 정규장 접수는 미검증이다. 자세한 내용은 [ADR 0037](decisions/0037-paper-order-execution.md) "P4 프리마켓 시험" 절.
- **정규장 시험(13:35 UTC, 사용자 승인):**
  - AAPL 1주 지정가 매수 $340.21이 접수됐다(주문번호 `000000436`).
  - `ust21510`에서 "접수", 잔량 1로 보였다. 주문시간 `22:35:03`은 서울 시계이고, 체결이 없을 때 체결시간은 `":  :"`로 온다.
  - 취소가 접수됐다(취소 주문번호 `000000448`). 취소 뒤 원주문의 잔량·체결은 0이었고, 상태 문구는 "접수" 그대로였다.
  - 요청은 5건이고 모두 `mockapi.kiwoom.com`이다. 체결과 시장가 주문은 미확인이다.
- **후속(완료):**
  - 대사에서 취소·정정 행을 빼는 수정은 PR #72로 병합됐다.
  - 사용자 확인 후 미국 시장을 "검증됨"으로 기록했다(`kiwoom / us`, 13:41:30 UTC, 사용자 데이터의 `paper_orders.sqlite3`).

## 차트 이전 봉 더 불러오기 — 2026-10-23

- **사용자 요청:** 이전 캔들을 더 볼 수 있는 버튼이나 동작, 그리고 축소할 때 캔들을 더 불러오기.
- **동작(`ChartPanel.tsx`, `PriceChart.tsx`, `older-bars.ts`):**
  - 차트 왼쪽 가운데에 "◀ 이전 봉" 버튼을 두었다. 분봉은 지금 보이는 가장 오래된 세션 앞의 세션 묶음을 기본 로드와 같은 크기로 불러온다(`sessionsForCandles`, 약 1,200봉). 일봉·주봉은 기본 범위 바로 앞의 같은 길이 구간을 불러온다.
  - 사용자가 스크롤하거나 축소해서, 보이는 범위 앞에 남은 봉이 한 화면 분량보다 적어지면 자동으로 같은 요청을 한다. 축소는 최소 봉 폭에서 멈추므로 첫 봉이 닿을 때까지 기다리지 않는다. 휠·드래그·터치 직후의 범위 변경만 반응하므로, 데이터를 처음 맞출 때 저절로 불러오지 않는다.
  - 한 번에 한 묶음만 요청한다. 이미 보이는 봉보다 이른 봉만 붙여 같은 봉이 두 번 들어가지 않는다. 실패한 세션이 있으면 그 앞의 세션은 붙이지 않아 빈 구간 위로 봉을 잇지 않는다. 이전 봉이 없으면 "더 이전 봉 없음"을 보인다. 추가 한도는 12,000봉이다.
  - 앞에 봉이 붙어도 보던 시간 범위는 그대로 둔다(기존 `PriceChart` 동작). 지표 웜업은 불러온 가장 이른 날짜 앞에서 다시 시작한다. 리플레이 중에는 버튼을 숨기고 불러온 이전 봉도 리플레이 시각 기준으로 자른다.
- **검증:**
  - 단위 테스트 `older-bars.test.ts`와 Workspace 테스트("loads the sessions before the shown history on request")를 추가했다.
  - 브라우저(Vite 5173, 실데이터 API 8765, WORX)에서 확인했다. 5분봉은 버튼과 휠 축소 모두 이전 7세션 요청 1회가 나갔다. 1D는 2017-04-12 ~ 2022-01-15 구간을 요청했다. 콘솔 오류는 없었다.
  - **미검증:** 사람 손으로 하는 트랙패드 제스처(합성 휠 이벤트로만 확인), Electron·Tauri 앱 안의 동작.

## 데이터 후속: 거래량 0 일봉, 거래소 2차, 원장 속도 — 2026-10-24

- **거래량 0 일봉(데이터 결함 수정):** Alpaca는 상장폐지 뒤에도 마지막 가격을 반복하는 거래량 0 일봉을 준다. 등록부의 40종목에서 확인했고, ARDS는 2023-06~2025-03 일봉 453개 중 421개가 이런 봉이었다. 분봉에는 없다. 어댑터가 거래량 0 일봉·분봉을 버리고(`provider_no_bar`) 일봉 리비전을 `…:1d-r2`로 올렸다. 일봉 캐시는 현재 리비전의 연도만 읽으므로, 예전 캐시는 다시 받는다(테스트 추가).
- **상장폐지 종목 거래소 2차(사용자 승인):** 거래량이 있는 마지막 거래일들(최대 8일)의 종가 단일가로 미검증 68개를 다시 확인했다.
  - 백업(`journal-before-venue-rekey2-20261024T022421Z.sqlite3`·등록부 사본) 뒤 13개를 옮겼다. XNYS는 BIG·LICY·SIX·UPH, XASE는 ID·RHE·RMED·SCPX·SGE·SNMP·SSY·TELL·TPHS다.
  - 체결 69건(키움 61, 토스 8)과 수수료 행 54건을 다시 저장했다. 충돌은 0건이고 행 수는 그대로다.
  - Nasdaq 단일가가 확인된 34개는 XNAS·검증됨으로 표시했다.
  - 남은 미검증은 LYT(tape C인데 Arca 단일가)와 SIP 거래가 없는 종목들이다.
- **XTKGF·EMWPF:** SIP에 봉이 전혀 없다. 토스 체결은 OTC 거래였을 가능성이 높고, 차트는 비어 있다.
- **키움 미해결 2건:** 우선주 `SI-A`다. 종목 ID 형식이 하이픈 클래스를 표현하지 못해 저장하지 않는다.
- **2025-01-09 데이마켓:** 그날로 들어가는 세션에 BOATS 체결(AAPL·TSLA·NVDA)이 0건이었다. 앞뒤 밤에는 수백 건이 있었다. Blue Ocean도 쉬었으므로 정책이 맞다. 회귀 테스트를 추가했다.
- **티커 재사용 점검 스크립트:** `scripts/check_ticker_reuse.py`(읽기 전용, 종목 ID·건수만 출력)와 계산 테스트를 추가했다.
- **브로커 원장 속도:** `limit`이 있는 요청은 최신 체결을 SQL로, 포지션용으로는 체결마다 필드 8개만 읽는다. 실데이터 108,923건에서 약 2.6초 → 1.5초였고, 포지션은 같았다.
- **차트 이전 봉(#74):** 브라우저에서만 확인했다. Electron·Tauri 창은 같은 화면 번들을 쓰지만, 이 세션에는 데스크톱 창을 조작할 도구가 없어 **미검증**이다. 실제 트랙패드 제스처도 **미검증**이다.
- **후속 수정(같은 날):** 실제 구성에서는 Alpaca 어댑터가 키 풀(`PooledProvider`)과 시장 라우터(`MarketRouter`)에 감싸여 있어, 일봉 리비전이 캐시까지 전달되지 않았고 예전 캐시가 계속 쓰였다. 두 래퍼가 리비전을 넘기게 고쳤다(테스트 추가). 확인 결과 ARDS 일봉은 실제 거래 32봉만 나오고 2023-07-18에서 끝나며, 두 번째 요청부터는 새 리비전 캐시에서 읽힌다.
- **주의:** 병합 후 API(8765)를 다시 시작해야 한다.

## P4 체결 시험과 키움 모의 adapter 보완 — 2026-10-23~24

- **체결 시험(사용자 승인 "체결 확인 주문", 14:38 UTC):**
  - 시장가 매수는 `RC4065: 모의투자 지정가 매매만 가능합니다`로 거절됐다.
  - 바로 체결될 지정가로 다시 보냈다. 매수 1주 @ $346.8777(`000003023`), 매도 1주 @ $347.0250(`000003026`) 모두 체결완료였고, 모의 보유는 0주로 돌아갔다.
  - 모든 요청이 `mockapi.kiwoom.com`이다. 당일 주문 재조회가 호출 한도(429, `1700` 유량=1)에 걸려 시험 스크립트가 멈췄지만 주문은 끝난 뒤였다.
- **수정(사용자 승인 "수정과 기록"):** [ADR 0037](decisions/0037-paper-order-execution.md) "P4 체결 시험" 절.
  - 시장가 의도는 버퍼만큼 유리한 지정가(`00`)로 보낸다.
  - 같은 api-id 호출 사이를 1.1초 이상 두고, 조회가 한도에 걸리면 한 번 더 시도한다.
  - 실행기는 한 회차에 당일 주문 조회를 한 번만 한다.
- **검증:** `verify.sh` exit 0(pytest 763개, 그중 `tests/paper_trading` 97개). 바로 체결될 지정가 매수·매도, 시장가 코드 거절, 호출 간격, 한도 재시도, 회차당 조회 1회 시험을 추가했다.

## ECOS 오류 처리와 `bok_ecos` 실행기 흐름 — 2026-10-24

- **사용자 지시(메인 세션 전달):** "Electron 서명, KIS 등록, OTC 결정 제외 모두 진행". 이 세션은 ECOS 오류 처리와 `bok_ecos` 실행기 경로를 맡았다.
- **변경([ADR 0037](decisions/0037-paper-order-execution.md) "환율: 한국은행 ECOS" 절):**
  - ECOS 오류를 영구(INFO-100, ERROR-100·101·200·300·301)와 일시(그 밖)로 나눈다. 실패 뒤 일시 5분, 영구 1시간 동안 다시 부르지 않는다.
  - 실행기는 ECOS 키가 바뀌면 재시작 없이 새 키를 쓰고, 같은 오류는 한 번만 기록한다.
- **검증:** 실제 연결을 가짜 ECOS·가짜 키움 서버로 끝까지 돌렸다(`ecos_fx` → `RunnerService` → `PaperRunner` → 키움 모의 adapter).
  - 10-22 환율로 금액 한도를 검사한 뒤 주문을 보냈고, ECOS는 1회만 불렀다. ECOS 오류일 때는 주문이 막혔다. 키 교체와 로그 1회도 확인했다.
  - ECOS 클라이언트 시험 9개, 실행기 흐름 시험 3개를 추가했다.
- **검토 후 수정(병합 전):**
  - 대기 중 같은 예외 객체를 다시 던져 traceback이 회차마다 길어지던 것을 고쳤다.
  - 키를 읽지 못하면 키 버전을 바꾸지 않아 다음 회차에 다시 읽는다. 이전에는 옛 클라이언트를 계속 썼다.
  - 키가 바뀌면 옛 HTTP 클라이언트를 닫는다.
- **미검증:** 실제 ECOS 오류 응답(INFO-200 외), 실제 ECOS를 부르는 상주 실행기 흐름(무장된 계획·전략이 필요하고 실제 모의 주문이 나갈 수 있어 사용자 승인 필요).

## ECOS 환율 실제 확인(실행기 연결) — 2026-10-24

- **사용자 승인:** "진행해줘". 주문 없이 환율 계산만 확인했다. 키움 요청은 없다.
- **실행:** 실행기가 쓰는 `ecos_fx`(키체인의 ECOS 키)로 실제 ECOS를 불렀다(08:14 UTC, 서울 10-24 17:14).
  - 요청은 1건이고 `ecos.bok.or.kr`가 200으로 답했다. 키·URL은 출력에 나오지 않았다.
  - 결과: 1324.6원/달러, "BOK ECOS 731Y001/0000001 (원/미국달러 매매기준율) for 2026-10-23". 서울 날짜(10-24) 이전의 최신 고시를 골랐다.
  - 예시 계산: 3주 × $101.505 × 1324.6 = 403,360.5690원으로, 1건 100만 원 한도 안이다.
  - 같은 날 두 번째 요청은 ECOS를 다시 부르지 않고 같은 값을 돌려줬다(하루 캐시).
- **남은 미검증:** 실제 ECOS의 INFO-200 외 오류 응답, 신호에서 주문까지 이어지는 상주 실행기 안의 실제 ECOS 호출(무장된 계획·전략 필요).

## 매매 복기 Agent 통화 혼합 방지 — 2026-10-24

- **사용자 요청:** 남은 위험 "통화가 다른 체결을 섞어 고르는 경우는 막지 않는다"(Agent 매매 복기 계좌별 FIFO, 2026-10-22)를 처리한다.
- **확인한 사실:**
  - 모든 쓰기 경로가 통화를 종목의 시장에서 정한다: 수동 기록·CSV 가져오기는 `kr:`이면 KRW 아니면 USD, 토스 USD 주문은 미국 종목·KRW 주문은 한국 종목, 키움 미국은 USD·국내는 KRW다.
  - 계약 검증기도 종목 통화와 다른 체결을 저장 단계에서 거부한다.
  - 실데이터: 브로커 체결 미국 105,832건은 모두 USD, 한국 3,091건은 모두 KRW다.
- **변경(`services/agents/evidence.py`, 에이전트 `chart-trade-review-4`):** 복기도 종목 통화와 다른 체결, 그리고 두 통화에 걸친 선택을 거부한다(422). 실현 손익·계좌별 손익·정산 수수료 문구에 통화를 붙인다. [ADR 0022](decisions/0022-chart-trade-review-agent.md)에 기록했다.
- **검증:** 테스트를 추가했다. 저장 거부, 복기 거부, 두 통화 선택 거부, 손익 문구의 "USD"를 확인한다.

## 키움 우선주(하이픈 표기) 지원 — 2026-10-24

- **사용자 요청:** 우선주 지원. 키움의 마지막 미해결 2건(`SI-A`)을 저장한다.
- **확인한 사실:**
  - Alpaca는 우선주를 `SI.PRA`, 클래스주를 `BRK.B`로 쓰고, 종목 디렉터리에도 이 형식이 있다(점 포함 513개). 종목 ID도 이미 점을 받는다(`us:si.pra:…`). 그래서 계약은 바꾸지 않았다.
  - 키움은 하이픈(`SI-A`)으로 쓰며, 이것이 우선주인지 클래스주인지 표기만으로는 알 수 없다.
- **변경:**
  - `symbol_history.share_class_candidates`/`pick_share_class`를 추가하고 `main.instrument_for`에 연결했다. `ROOT-X`는 `ROOT.PRX`와 `ROOT.X`를 후보로 둔다. 지금 상장된 후보가 하나면 그것을 쓴다. 둘 다 상장돼 있지 않으면 체결일에 SIP 일봉이 있는 후보가 하나일 때만 쓴다. 그 밖에는 미해결로 둔다.
  - 테스트를 추가했다.
- **실데이터(사용자 요청 범위):**
  - 백업(`journal-before-si-a-20261024T103947Z.sqlite3`·등록부 사본) 뒤, 예전에 잘못 남은 등록부 항목 `SI-A`를 지웠다.
  - 2023-03-01~17을 다시 동기화해 2건을 `us:si.pra`로 저장했다. 종가 단일가(NYSE)로 거래소를 확인해 XNYS·검증됨으로 고쳐 다시 저장했다.
  - 차트에 2023-02~03 일봉 42개가 나온다. 키움 미해결은 0건이다.

## 거래소 미검증 정리·로컬 티커 변경 보충 — 2026-10-24

- **사용자 요청:** 미뤄 둔 확인 항목 중 거래소 미검증 종목을 정리한다.
- **방법:** Alpaca 자산 조회(`/v2/assets`, 읽기 전용)와 전체 기간 SIP 종가 단일가·tape를 함께 봤다. 거래량 0 일봉이 실제 마지막 거래일을 가리고 있던 종목도 있었다.
- **결과:**
  - XNAS 검증은 10개다: LYT·LGHLW·SYTAW·ARDS·KSPN·ONCR·UNAM·COMSW·OCEAW·PRSTW.
  - XASE 재지정은 2개다: ADRT·GRFX.
  - 미검증으로 남은 것은 IMH 1개다.
  - 키움 CGBSF·IOBTQ·MEHCQ·PETXQ는 OTC 체결이라 차트가 없다.
- **Alpaca에 없는 티커 변경(코드):** `symbols/renames-local.json`의 보충 변경을 기록된 변경과 합친다. 근거를 함께 적고, 테스트를 추가했다.
  - TSP→TSPH: 토스 2건의 체결가가 TSP 일봉과 모두 맞았다.
  - XTKG→XTKGF: 토스 23건의 체결가가 PBTS 일봉과 모두 맞았다.
- **적용(사용자 승인):** 백업(`journal-before-venue-rekey3-20261024T110339Z.sqlite3`·등록부 사본) 뒤 체결 47건(키움 22, 토스 25)과 수수료 행 16건을 다시 저장했다. 충돌은 0건이고 행 수는 그대로다. 토스 PBTS 23건은 키움 PBTS 28건과 같은 차트에 붙는다.
- EMWPF는 후보 티커에 봉이 없어 그대로 둔다.

## 실행 계획별 봉 확정 대기·신호 최대 나이 — 2026-10-24

- **배경:** 실행기 전체 흐름 시험을 준비하다가 Alpaca 봉 확정(15분)과 신호 최대 나이(300초) 때문에 신호가 모두 만료되는 문제를 찾았다. 사용자는 실시간 SIP를 쓰므로 보수적일 이유가 없고, 선택은 전략마다 다르다고 판단했다.
- **변경([ADR 0037](decisions/0037-paper-order-execution.md) 같은 이름의 절):**
  - 실행 계획 `bar_settle_seconds`를 두고, 의도에 `final_by`·`settle_seconds`를 기록한다(계약·의미 검사 Python·TypeScript).
  - 끝의 확정 전 봉은 빼고 판단한다.
  - 승인 API·화면에 봉 확정 대기(화면 기본 60초)와 신호 최대 나이(300초) 칸을 추가했다.
- **시험용 전략 저장(사용자 승인 "API로 대신 저장"):** `strategy-36f341d330d1@1`(`paper-flow-test`, 진입·청산 모두 종가 > 0, 1주 고정). 저장만 했고 승인·무장은 하지 않았다.
- **검증:** `tests/paper_trading` 104개 통과(대기 전·후 신호, 출처 확정 기록, 확정 전 봉 제외, 승인 필드). 계약 fixture를 valid 1개·invalid 2개 추가했다. `verify.sh` exit 0(pytest 791개).
- **시험 일정:** 첫 기회는 월요일 2026-10-26 22:30 KST(미국 서머타임 중, 13:30 UTC)다.

## 이전 봉: 거래정지 공백 건너뛰기 — 2026-10-24

- **사용자 보고:** WORX 5분봉에서 2,495봉 뒤로 더 불러오지 못한다.
- **원인:** WORX는 2026-04-13 이후 2026-10-07까지 거래가 없었다(Alpaca 일봉 거래량 0, 거래정지로 보임). 분봉 이전 봉 요청은 한 묶음(5분봉 7세션)이 통째로 비면 "더 이전 봉 없음"으로 멈췄다.
- **변경(`older-bars.ts` `olderSessionBars`, `ChartPanel.tsx`):** 묶음 전체가 봉 없이 답하면 멈추지 않는다. 일봉 한 번(최근 4년)으로 그 전의 마지막 거래일을 찾아, 그날로 끝나는 묶음을 바로 요청한다. 일봉도 없으면 데이터의 시작으로 보고 멈춘다. 일봉 조회 함수가 없을 때는 최대 65세션까지 건너뛴다. 테스트 3개를 추가했다.
- **확인(브라우저, 실데이터):** 9월 묶음이 비자 2026-04-13로 건너뛰었고, 4월·3월 묶음이 이어서 붙었다.
- **참고:**
  - 분봉은 원주가다. 공백 앞뒤로 역분할(2026-04-10 1:15, 2026-08-04)이 있어 가격 수준이 달라 보일 수 있다.
  - 데이터 자체의 시작(Alpaca 2016-01, WORX 일봉은 2019-02부터)에서는 계속 "더 이전 봉 없음"이 맞다.

## ADR 0038 초안: 가격대 진입형 전략 — 2026-10-24

- **사용자 요구:** 특정 가격대에 닿으면 자동으로 매수·매도하는 전략. 봉 마감을 기다리면 안 된다.
- **초안([ADR 0038](decisions/0038-price-level-strategies.md), proposed):** 두 경우로 나눈다.
  - 유리한 쪽: 미리 걸어 두는 지정가. 키움 모의가 받으며, 증권사 쪽에서 바로 체결된다.
  - 불리한 쪽: 돌파. 키움 모의는 스톱을 받지 않으므로 실행기가 실시간 체결가를 감시하다 바로 체결될 지정가를 보낸다.
  - 그 밖에 `levels` 규칙, 백테스트 대응(ADR 0031 확장), 구현 단위 L1~L3을 정했다.
- **사용자 결정 필요:** 실시간 출처(Alpaca SIP 스트림/토스 중계), 킬 스위치 때 미리 건 지정가 취소 여부, 마감 전 취소, 첫 구현 범위.

## SIW Agent 화면 사용성 개선 — 2026-10-24

- **사용자 요청:** Agent 화면을 더 사용자 친화적으로. 사용자가 고른 네 가지를 했다.
- **변경(`apps/desktop/src/agent/AgentApp.tsx`, `paper-api.ts`, `i18n.ts`, `I18nProvider.tsx`, `styles.css`):**
  - **상태 요약 카드(맨 위 4개):**
    - 킬 스위치: 꺼짐은 초록, 켜짐은 빨강이다.
    - 실행기: 무장 상태와 "마지막 응답: 3분 전" 같은 상대 시각을 보인다. 무장 중 2분 넘게 응답이 없으면 경고한다.
    - 승인한 계획: 개수와 무장한 계획을 보인다.
    - 오늘: 주문 의도와 체결 수를 보인다.
  - **계획 승인 마법사:** "새 계획 만들기" 뒤 4단계(전략·계좌 → 종목 → 한도 → 확인)로 나눴다. 단계마다 빠진 값을 알려 준다. 가격 버퍼·봉 확정 대기·신호 나이는 "고급 설정"에 접어 둔다. 확인 단계에서 전체를 요약해 보인다.
  - **종목 검색 선택기:** 티커나 이름(한국어 이름 포함)으로 검색해 고르고, 칩으로 보여 주며 뺄 수 있다. 기존 `GET /v1/market/symbols`(읽기 전용)를 쓴다.
  - **한국어 기본·문구:**
    - Agent 앱은 언어를 고른 적이 없으면 한국어로 연다. 고른 언어는 기억한다.
    - 창 제목은 "SIW Agent"다.
    - heartbeat 대신 "마지막 응답"이라고 쓴다.
    - 표 시각은 내 시간대로 보이고, 방향은 매수·매도로 쓴다. 금액은 천 단위 쉼표로 보인다.
    - 빈 목록마다 무엇이 언제 나오는지 적었다.
- **검증:**
  - Agent 화면 테스트를 2개 추가했다(한국어 요약, 단계별 승인). 기존 테스트는 영어로 지정했다.
  - 브라우저(Agent 개발 서버, 실데이터)에서 요약 카드와 마법사 1~4단계를 확인했다. "apple" 검색에 AAPL 애플이 나왔다. 승인은 누르지 않았다(승인된 계획 0건). 콘솔 오류는 없었다.
  - Tauri 창 안에서의 모습은 사용자가 확인한다.

## SIW Research에 "SIW Agent 열기" 버튼 — 2026-10-24

- **사용자 요청:** SIW 안에 Tauri 앱을 실행할 수 있는 버튼.
- **변경:**
  - Electron에 `preload.cjs`(함수 하나 노출)와 `agent-app.cjs`(앱 위치 찾기)를 추가했다. `main.cjs`에서 IPC `siw:open-agent-app`을 처리하고, 패키징 목록에도 넣었다.
  - 화면에서는 `desktop-bridge.ts`를 쓰고, `App.tsx` 상태 표시줄에 버튼을 둔다. Electron 안에서만 보인다.
  - [ADR 0036](decisions/0036-desktop-app-roles.md)에 보충 절을 추가했다.
- **검증:** Electron 테스트 2개(찾는 순서, 첫 존재 경로)와 화면 테스트 1개(브라우저에서는 숨김, Electron에서 호출)를 추가했다.

## 차트 사용성: 티커 단축키·오늘 날짜·피보나치 색·측정 삭제 — 2026-10-24

- **사용자 요청:** 티커 입력 단축키, 기본 날짜를 오늘(해외주식은 미국 동부), 피보나치 되돌림·확장을 TradingView처럼 구간 색으로, 측정(ruler) 뒤 삭제가 안 되는 문제.
- **변경:**
  - **단축키(`Workspace.tsx`):** 차트에서 글자나 숫자를 치면 그 글자로 종목 검색이 열린다(TradingView 방식). Ctrl/⌘+K로는 빈 검색이 열린다. 입력칸에서 치는 글자는 건드리지 않는다.
  - **오늘 날짜(`openOnToday`, `market-zone.todayIn`):** 앱을 열면 각 차트를 그 거래소의 오늘(미국은 뉴욕, 한국은 서울)로 연다. 오늘이 휴장일이면 가장 최근 거래일로 옮긴다(`/v1/market/sessions`).
  - **피보나치(`DrawingLayer.tsx`, `drawings.ts`):** 구간 색을 진하게(불투명도 0.08 → 0.18) 했다. 예전에 그린 되돌림도 구간 색을 켠다.
  - **측정:** 다음 클릭이나 Escape·Delete로 지워진다. 전에는 지울 방법이 없었다.
  - **그리기 위치 버그(`PriceChart.tsx`):** "+ 데이마켓"을 켜면 시간축에 데이마켓 봉 시각이 섞여, 클릭 위치가 모두 마지막 봉으로 붙었다. 이제 클릭 위치를 시간축의 실제 시각으로 바꾸고, 자석은 가장 가까운 봉에 붙는다.
- **데이마켓 기본 켜기(사용자 요청, 같은 날):** 미국 차트에서 장전·장후를 보면 데이마켓을 항상 함께 그린다. "+ 데이마켓" 버튼은 없애고, 버튼 이름은 "장전·장후·데이마켓"으로 바꿨다. 정규장만 볼 때는 그리지 않는다. 예전에 "+ 데이마켓"으로 저장한 레이아웃도 같은 화면으로 연다([ADR 0030](decisions/0030-day-market-session.md) 갱신).
- **검증:**
  - 테스트를 추가했다: 측정 삭제, 단축키, 오늘·휴장일 이동. 예전 되돌림 테스트는 구간 색이 켜지는 것으로 고쳤다.
  - 브라우저(실데이터, WORX 5분봉, 데이마켓 켜짐)에서 확인했다. 날짜가 2026-10-23(토요일이라 금요일)으로 열렸고, "N"을 치자 검색이 열렸다. 되돌림·확장이 클릭한 자리에 구간 색과 함께 그려졌다.

## 보조지표 설정(TradingView식)·더 작은 시간대 지표 — 2026-10-24

- **사용자 요청:** 보조지표의 색상 같은 설정값도 바꾸기(가능하면 TradingView의 보조지표 시스템처럼), 그리고 더 작은 시간대 지표를 큰 차트에 반영하기(예: 1분봉 60 EMA를 5분봉 차트에).
- **결정:** [ADR 0039](decisions/0039-indicator-style-and-lower-timeframes.md).
- **변경:**
  - **설정 창(`IndicatorSettings.tsx`):** "입력/스타일" 탭으로 나눴다.
    - 입력 탭: 기간과 시간대에 더해, 종가만 쓰는 13개 지표에 소스(종가·시가·고가·저가·hl2·hlc3·ohlc4)를 고를 수 있다.
    - 스타일 탭: 출력마다 표시·색·굵기(1~4px)·선 모양(실선·파선·점선)을 바꾼다. 별도 창 지표는 기준선(값·색·표시, 추가·삭제)을 바꾼다. "스타일 초기화"도 있다.
    - 변경은 바로 반영되고 레이아웃에 저장된다(`indicators.ts`의 `source`·`style`, 읽을 때 검증).
  - **더 작은 시간대(`higher-timeframe.lowerChoices`):** 분봉 차트에서 1m·2m·3m·5m·10m 중 차트 시간대를 나누어떨어지게 하고 봉당 60개 이하인 것을 고를 수 있다. 각 차트 봉에는 그 봉이 끝날 때까지 나온 마지막 작은 봉의 값이 들어간다(미래 값 없음). 데이터는 세션 단위로 받는다.
  - **그리기 위 설정 창:** 범례가 그리기 레이어 아래에 있어 설정 창이 그림에 가려졌다. 범례를 위로 올렸다.
  - `PriceChart.tsx`가 선 굵기·모양·표시와 사용자 기준선을 그린다.
- **검증:**
  - 테스트를 추가했다: 소스와 스타일 파싱·렌더, 작은 시간대 선택지, 설정 창에서 소스·1m·색·굵기·선 모양 저장과 초기화. 기존 테스트 2개는 선택지(1m 추가)와 수식 "적용" 버튼에 맞게 고쳤다.
  - 브라우저(실데이터, WORX 5분봉)에서 EMA를 1M으로 바꾸자 1분봉 EMA가 그려졌다. 색(하늘색)·굵기(3px)가 바로 반영됐다.

## 보조지표 가시성·투명도·소수점 — 2026-10-24

- **사용자 요청:** TradingView 설정 중 가시성 탭, 투명도, 소수점 자릿수도 넣기.
- **변경:**
  - **가시성 탭:** 분(1–59)·시간(1–24)·일(1–366)·주(1–52)마다 켜고 끄며 범위를 정한다. 범위 밖 시간대 차트에서는 그리지 않고, 범례에 "이 시간대에서 숨김"을 붙인다.
  - **투명도:** 선 색 옆 0–100% 슬라이더다.
  - **소수점 자릿수:** 기본값 또는 0–8자리를 고르며, 범례와 지표 가격축에 적용한다.
  - 저장 필드는 `visibility`, `style.precision`, `style.outputs.*.opacity`이고, 읽을 때 검증한다. [ADR 0039](decisions/0039-indicator-style-and-lower-timeframes.md)에 보충 절을 추가했다.
- **검증:**
  - 테스트를 추가했다: 시간대 묶음, 가시성 검증, 투명도와 소수점 렌더, 설정 창에서 투명도·소수점·가시성 저장과 해제.
  - 브라우저에서 세 탭이 보이는 것을 확인했다.

## Pine Script 지표 — 2026-10-25

- **사용자 요청:** Pine Script를 지원해 달라.
- **결정:** [ADR 0040](decisions/0040-pine-script-indicators.md).
- **변경:**
  - **인터프리터(`pine-parser.ts`, `pine.ts`):** Pine v5/v6 지표 일부를 앱 안에서 해석해 실행한다. eval을 쓰지 않는다.
    - 봉마다 한 번씩 시간 순서로 실행한다. `x[n]`은 이전 봉 값이고, `var`는 봉 사이에 유지된다.
    - 실행 한도: 코드 20,000자, 반복 2,000,000번, 함수 깊이 32.
    - `strategy()`·`request.*`·지원하지 않는 함수는 줄·칸과 함께 거부한다.
  - **연결(`indicators.ts`):** 지표 종류 `pine`을 추가했다. 코드는 `pine`에, 입력값은 `params`에 저장한다. plot별 색(봉마다 다른 색 포함)과 `linewidth`를 그린다. 범례는 소스 같은 선택형 입력을 이름(close 등)으로 보인다.
  - **화면:**
    - 보조지표 창에 "Pine Script" 분류를 두었다. 새 지표 편집기(`PineEditor.tsx`)는 입력하는 동안 오류를 "N줄 M칸"으로 보이고, 작은 표본 봉으로 미리 실행해 잘못된 이름도 잡는다.
    - 설정 창의 입력 탭에서 입력값(소스·참/거짓은 선택 상자)·시간대·코드를 바꿀 수 있다.
- **검증:**
  - `pine.test.ts` 7개를 추가했다: 예제 해석, ta.ema·sma·rsi가 내장 지표와 같은 값, 입력·소스·봉별 색, var·이력·for·함수·if 값, macd·bb 튜플, 오류(strategy·이름·무한 반복·문법), 미래 값 없음.
  - 화면 테스트 1개를 추가했다: 추가, 오류 표시, 범례, 소스 변경, 코드 수정 후 입력값 유지.
  - 브라우저(실데이터, WORX 5분봉)에서 예제(EMA Cross)를 추가했다. 두 선이 그려지고 설정 창에 입력·코드가 보였다.
- **남은 위험:** 그리기 객체·`fill`·`bgcolor`·`plotshape`·배열은 지원하지 않는다. 긴 차트에서 복잡한 스크립트의 속도는 재지 않았다.

## Pine Script 나머지 기능: strategy·request.security·그리기·배열 — 2026-10-25

- **사용자 요청:** 아직 안 되는 Pine 기능(strategy, request.*, 그리기, fill, bgcolor, plotshape, 배열)을 구현해 달라.
- **결정:** [ADR 0040 보충](decisions/0040-pine-script-indicators.md).
- **변경:**
  - **언어(`pine-parser.ts`):**
    - 타입 표기(`float[]`, `array<line>`, `line` 등);
    - `switch`, `for … in`, `method`, 기본 인자, 이어지는 줄.
    - 길이 한도를 50,000자로 늘렸다.
  - **값(`pine-objects.ts`):** 배열(`array.*`, 참조형, 음수 인덱스, 10만 개 한도), 문자열(`str.*`, `+` 연결, `str.tostring` 형식), 시간·`barstate`·`syminfo`·`timeframe`.
  - **ta 함수 추가:** pivot, supertrend, dmi, sar, kc, alma, linreg, correlation, mfi 등.
  - **그리기(`pine-drawings.ts`, `pine-graphics.ts`):**
    - `plotshape`·`plotchar`·`plotarrow`·`bgcolor`·`barcolor`·`fill`;
    - `line`·`label`·`box`·`table`·`linefill`(개수 한도 적용).
    - 차트 시리즈 primitive로 그 지표의 창에 그린다.
  - **request.security:**
    - 다른 시간대·종목 봉을 받아 스크립트 전체를 그 봉으로 실행한다.
    - 각 차트 봉에는 그 봉이 끝날 때까지 확정된 값만 넣는다.
    - `lookahead_on`은 `x[1]` 같은 이전 값 식에만 허용한다.
    - `security_lower_tf`, 월봉(일봉을 달별로 묶음)을 지원한다.
    - 다른 종목은 종목 목록과 검색에서 정확히 같은 티커로 찾는다. 분 단위 요청은 분봉 차트에서만 받는다.
  - **strategy(`pine-strategy.ts`, `PineStrategyReport.tsx`):**
    - 차트 위 백테스트로만 실행한다. 체결은 메모리에만 두고, 주문하지 않으며 원장에 기록하지 않는다.
    - 다음 봉 시가 체결과 지정가·손절을 지원한다. 손익은 10자리 고정소수점(bigint)으로 계산한다.
    - 봉 안 가격 순서를 가정한 체결은 `*`로 표시하고 건수를 보인다.
    - 결과(순손익, 승률, 손익비, 최대 낙폭, 거래 목록)는 차트 아래에 표시한다.
  - **편집기:** "지표 예제"와 "전략 예제" 버튼을 두었다. 실행 오류는 차트 아래에 줄 번호와 함께 보인다.
- **검증:**
  - `pine-more.test.ts` 16개를 추가했다: 언어, 배열·문자열 오류 줄, 그리기 한도·시각, shape·fill·bgcolor·barcolor, request 정렬·gaps·lookahead·lower_tf·누락 보고·월봉, strategy 체결 시점·10진 손익·봉 안 가정 표시·종가 체결·반전·자본 비율 수량, 새 ta 함수의 미래 값 없음.
  - 화면 테스트 1개(전략 예제 → 백테스트 결과 표시)를 추가했다.
  - 브라우저(실데이터, WORX 5분봉)에서 확인했다:
    - 전략 예제는 거래 32건으로 결과와 진입·청산 표시가 그려졌다.
    - 그리기 테스트 스크립트는 일봉 종가 계단선(그날이 확정된 뒤에 바뀜), 배경색, `Up` 도형, 마지막 봉의 라벨·박스·점선, 우측 표가 그려졌다.
- **남은 위험:**
  - 사용자 정의 타입·`matrix`·`map`·`polyline`·`plotcandle`·`plotbar`는 지원하지 않는다.
  - 전략 결과는 저장하거나 백테스트 엔진(ADR 0021)과 비교하지 않는다.
  - TradingView와 결과가 완전히 같은지는 같은 데이터로 대조하지 않았다.
  - `request.security`용 일봉은 약 4년 범위를 받는다.

## 상태 변경 양식

- 날짜 / 작업 번호 / 변경 파일:
- 실제 검증 명령과 결과:
- 새로 확정된 사항과 근거:
- 변경한 가정 또는 남은 문제:
- 다음 작업:

## Agent 매매 복기 계좌별 FIFO — 2026-10-22

- **사용자 요청:** 보류 항목을 정리한다. 단순 버그는 고치고, 결정이 필요한 것은 사실을 모아 묻는다. 결정 기록은 [ADR 0022](decisions/0022-chart-trade-review-agent.md)의 Real trades 절에 있다.
- **변경:**
  - **계좌별 FIFO:** 매매 복기 Agent가 고른 체결을 계좌마다 따로 FIFO로 맞춘다. 브로커 원장(`account_positions`)과 같은 규칙이다.
    - 증권사 API 체결은 `broker_account_ref`별, 가져온 체결은 명세서 라벨별, 수동 기록은 한 묶음이다.
    - 계좌가 둘 이상이면 계좌 수와 계좌별 실현 손익을 사실로 추가한다. 이름은 "account 1/2"(첫 체결 순)이다.
    - 계좌 참조는 로컬 `source_refs`(`account:broker:<ref>`)에만 남고 Claude에 보내는 내용에는 없다.
  - **수수료 이중 계산 수정:** 증권사 체결의 `fees`(합계)에 `commission`·`tax`(구성)를 다시 더하던 버그를 고쳤다. 수수료 미제공(키움) 체결은 건수를 불확실성에 적는다.
  - **화면:** Agent 체결 목록의 증권사 체결에 "[토스 계좌 N]"/"[키움]"을 붙인다.
  - Agent 버전을 `chart-trade-review-2`로 올렸다.
- **검증:** 계좌 분리 테스트(Python 1개, 화면 1개)를 추가했다. 한 FIFO였다면 토스 매수를 키움 매도가 닫았을 사례에서 계좌별 결과를 확인한다.
- **남은 위험:** 키움 미국 정산 행 수수료(`broker_fee_lines`)는 Agent 손익에 아직 넣지 않는다(불확실성으로 표시). 통화가 다른 체결을 섞어 고르는 경우는 막지 않는다. → 둘 다 처리됐다: 정산 수수료는 2026-10-23("SIW Agent 잔여 작업: ECOS 환율·키움 정산 수수료"), 통화 혼합은 2026-10-24("매매 복기 Agent 통화 혼합 방지").
- **보류 유지(사용자 결정):** News·News Cycle·DART Agent와 Claude 코멘터리 확장은 구현하지 않았다.
- **포트 확인:** API(8765)로 "WORX" 검색이 SCWorx 1건을 돌려줬다. 8000·3000 포트에는 수신 중인 프로세스가 없었다.
- **Alpaca 기본 공급업체 선정(사용자 결정):** 근거(유료 SIP·BOATS·기업 행위 사용·실패 사례)를 보고 사용자가 선정을 승인했다. [ADR 0035](decisions/0035-alpaca-default-us-provider.md)를 쓰고 AGENTS.md·PROJECT_INSTRUCTIONS·SYSTEM_SPEC의 "미선정" 문구를 고쳤다. 코드 기본값은 바꾸지 않았다.

## SIW Agent 종료 시 API 프로세스 트리 정리 — 2026-10-25

- **결함(수정):** SIW Agent를 종료해도 Agent가 띄운 API가 남았다. `lib.rs`는 `uv` 프로세스만 `kill`했고, `uv run`이 자식으로 띄운 uvicorn(Python)은 부모가 1로 바뀐 채 8765에서 계속 응답했다(2026-10-25 실측, PID 39055).
- **변경:** `apps/desktop/src-tauri/src/lib.rs`
  - API를 새 프로세스 그룹의 리더로 띄운다(`process_group(0)`). uv와 uvicorn이 같은 그룹에 든다.
  - 종료할 때 그 그룹에만 SIGTERM을 보내고, 5초 안에 그룹이 비지 않으면 SIGKILL을 보낸다. 앱이 띄우지 않은 API와 상주 실행기 LaunchAgent는 신호를 받지 않는다.
  - API 기동 뒤 60초 동안 health를 기다리던 반복을 없앴다. 기다린 결과를 쓰는 곳이 없었고, 그 사이에 앱을 끄면 자식을 아직 저장하지 않아 정리하지 못했다.
  - `libc`(이미 Tauri의 간접 의존성)를 직접 의존성으로 추가했다.
- **대안:** `.venv`의 uvicorn을 직접 실행하면 프로세스가 하나가 되지만, `uv run`이 하던 환경 동기화가 빠지고 uvicorn이 reloader·worker를 띄우면 같은 문제가 다시 생긴다. 그룹 신호는 실행 명령과 무관하게 트리 전체를 정리한다.
- **검증:**
  - `cargo test` 4개 통과. 새 테스트 2개: 손자 프로세스까지 종료되는지, SIGTERM을 무시하면 유예 뒤 SIGKILL로 정리되는지. 첫 테스트는 예전 `child.kill()`로 되돌리면 실패한다(`grandchild … survived`).
  - `corepack pnpm exec tauri build --bundles app` exit 0 → `SIW Agent.app`.
  - 이미 실행 중인 API(PID 39055)가 있을 때: 앱을 열고 닫아도 39055는 그대로 8765에서 `/health` 200.
  - 사용자 승인으로 39055를 끈 뒤: 앱이 uv(12416)·uvicorn(12427)을 그룹 12416으로 띄움 → 8765 응답. 앱 종료 후 두 PID 모두 없음, `lsof -iTCP:8765` 결과 없음, api.log에 uvicorn 정상 종료(`Application shutdown complete`).
- **미검증:** 상주 실행기 LaunchAgent는 이 Mac에 설치돼 있지 않아 종료 시 그대로 도는지 실제로 보지 못했다(코드상 그룹 밖 프로세스에는 신호를 보내지 않는다). 앱이 강제 종료(SIGKILL·크래시)되면 `RunEvent::Exit`가 오지 않아 API가 남는다.
- **남은 위험:** SIW Research(`apps/electron/api-process.cjs`, `main.cjs`)도 `uv` 프로세스에만 신호를 보내 같은 결함이 있을 수 있다(미확인, 이 작업 범위 밖). → 2026-10-29 점검에서 재현되지 않았다(아래 "SIW Research 종료 처리 점검").

## 일봉 차트의 프리마켓 고가 — 2026-10-26

- **사용자 요청:** 일봉에 프리마켓 고가를 표시하는 방안을 검토한 뒤, 프론트엔드만으로 하는 방안 A(오늘 가격선 + 과거 봉별 표시)를 구현해 달라.
- **결정:** [ADR 0041](decisions/0041-premarket-high-on-daily-charts.md).
- **변경:**
  - **데이터(`premarket-high.ts`):** 최근 60세션마다 장전 구간(`pre_open_utc`~`regular_open_utc`)을 `timeframe=960m`으로 한 번씩 요청한다. API가 세션 경계에서 잘라 `session: pre` 봉 하나를 돌려준다. 그 봉의 끝(정규장 시작)과 같은 시각에 시작하는 일봉에만 붙이고, 일봉 OHLC에는 섞지 않는다. 요청은 4개씩, 최신 세션부터 보낸다. API·백엔드 변경은 없다.
  - **그리기(`premarket-primitive.ts`, `PriceChart.tsx`):** 일봉마다 주황색 짧은 가로선을 긋는다(날짜끼리 잇지 않음). 최신 일봉의 값은 "PM 고가" 가격선과 가격 축 라벨로도 보인다. 미확정 값은 점선이고, 보이는 범위의 값만큼 가격 눈금을 넓힌다.
  - **화면:** 미국 종목 일봉(`1d`) 차트에만 하단 도구줄에 "프리마켓 고가" 버튼이 있다. 차트별로 켜고 끄며, 켠 경우에만 레이아웃에 `premarketHigh: true`로 저장한다. 범례에 마우스를 올린 날의 값(`PM 고`)이 나오고, 차트 아래 안내문에 60세션 중 값이 있는 날 수가 나온다.
  - **리플레이:** 장전 봉이 리플레이 시각까지 닫힌 날만 표시한다.
- **검증:**
  - `./scripts/verify.sh` exit 0: Ruff·mypy, pytest 793개, Prettier·ESLint·typecheck, Vitest(계약 89개, 데스크톱 287개), 빌드.
  - 새 테스트: `premarket-high.test.ts` 4개(구간, 휴장일, 일봉 정렬, 다른 세션·날짜 제외), `workspace-state.test.ts` 1개(켠 경우만 저장), `Workspace.test.tsx` 1개(버튼 → 세션별 960m 요청 → 표시·범례·안내문·저장, 분봉 차트엔 버튼 없음), `tests/api/test_api.py` 1개(합성 데이터의 장전 구간 960m 요청이 `pre` 봉 1개).
  - 브라우저(fake 공급업체, `api`·`web` 미리보기): fake 공급업체는 일봉을 주지 않아서, 페이지 안에서 `fetch`를 감싸 2026-10-09의 실제 응답을 5세션으로 옮겨 일봉·장전 봉을 넣었다. 봉별 주황 선, 점선 "PM 고가 50.90" 가격선, 범례 `PM 고 50.90 (미확정)`, 안내문 "60세션 중 5일"이 보였다. 확인 뒤 미리보기 레이아웃을 원래대로(WORX 5m, 2026-10-25) 돌렸다.
- **미검증:** Alpaca SIP 실데이터로는 보지 않았다(외부 호출 없음). 60세션 첫 로드의 시간과 Alpaca 호출량은 재지 않았다.
- **남은 위험:** 처음 열 때 세션마다 최대 330개 1분봉을 공급업체에서 받는다(60세션 약 2만 개, 이후 캐시). 60세션보다 오래된 일봉("이전 봉"으로 불러온 봉 포함)에는 값이 없다. 장전 1분봉을 주지 않는 공급업체에서는 표시가 없다.

## 프리마켓을 일봉 뒤 반투명 캔들로 — 2026-10-26

- **사용자 요청:** 패키징한 앱에서 버튼이 보이지 않았다(이전 빌드였음, 다시 패키징해 해결). 이어서 프리마켓 고가를 캔들처럼 표현해 달라고 했고, 세 가지 모양 중 "일봉 뒤에 겹친 반투명 캔들"을 골랐다.
- **결정:** [ADR 0041 보충](decisions/0041-premarket-high-on-daily-charts.md).
- **변경:**
  - **데이터:** 장전 봉의 시가·고가·저가·종가를 모두 쓴다(`premarketBars`).
  - **그리기:** 봉별 짧은 선(`premarket-primitive.ts`)을 지우고, 일봉보다 먼저 추가한 별도 캔들 시리즈로 그린다. 그래서 일봉 뒤에 깔린다. 색은 반투명 주황(상승 `rgba(240,180,41,0.5)`, 하락 `rgba(232,121,58,0.5)`)이고, 미확정 캔들은 회색이다. 최신 일봉의 "PM 고가" 가격선은 그대로 둔다.
  - **범례:** 그날 프리마켓 시·고·저·종을 보인다. 버튼 이름은 "프리마켓"으로 바꿨다.
  - **요청 순서:** 프리마켓 요청을 일봉 응답이 온 뒤에 시작한다. 실데이터에서 동시에 시작하면 일봉 요청이 10초 제한에 걸려 "signal is aborted"로 실패했다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 793개, Vitest 계약 89개·데스크톱 287개, lint·typecheck·빌드. 화면 테스트는 범례의 시·고·저·종과 미확정 표시, 버튼 이름 "Pre-market"으로 고쳤다.
  - 브라우저(웹 미리보기 → 패키징한 앱의 API, Alpaca SIP): AAPL 일봉. 60세션 중 59일 표시, 2026-10-23 프리마켓 시 345.68 고 349.71 저 344.50 종 349.03(API 직접 요청 값과 같음), "PM 고가 349.71" 가격선. 캔버스에서 반투명 주황 캔들 픽셀(상승 약 4,000, 하락 약 1,450)을 확인했다. 스크린숏 해상도에서는 일봉에 가려 잘 보이지 않는 날도 있다.
- **남은 위험:** 프리마켓 범위가 일봉 몸통 안에 들면 일봉에 가려 보이지 않는다. → 2026-10-29 해소("프리마켓 켤 때 일봉 몸통 반투명").

## 매매 복기 1단계: 거래 묶음·복기 화면 — 2026-10-26

- **사용자 결정:** Claude 보조 세 기능 중 매매 복기를 먼저, 4단계로 나눠 만든다([ADR 0042](decisions/0042-claude-assistants.md)). 이번은 1단계(Claude 호출 없음).
- **변경:**
  - **거래 묶음(`services/review/trades.py`):**
    - 원장(수동·가져온·증권사)은 섞지 않는다. 원장·계좌·종목·전략마다 한 흐름으로 보고, long-only FIFO로 맞춘다(복기 Agent와 같은 규칙). 매수 없는 매도는 공매도가 아니라 "짝 없음"(데이터 시작 전 보유분 가능성)으로 두고 손익에 넣지 않는다.
    - 전략마다 묶음 규칙을 고른다: 보유 0→0(`flat`, 기본값), 하루 단위(`day`), 진입 1회마다(`fifo`), 수동 지정(`manual`). 전략이 없는 체결은 `flat`.
    - 하루 단위에서 손익은 매도한 날의 거래에 붙는다. 진입 1회마다에서 여러 매수를 닫은 매도는 나눠 붙고 수수료도 수량 비율로 나눈다.
    - 날짜만 아는 체결(키움 국내 정산 행)은 그날의 시각 있는 체결 뒤, 매수 먼저로 두고 `time_uncertain`으로 표시한다. 날짜도 없는 수동 기록은 빼고 건수를 보인다.
    - 거래 ID는 `<규칙>:<첫 체결 ref>`(수동 묶음은 `manual:group-<id>`). 규칙이나 전략을 바꾸면 ID가 바뀌어 그 전 메모와 이어지지 않는다.
  - **저장(`services/review/store.py`, `review.sqlite3`):** 체결별 전략, 전략별 규칙, 수동 묶음, 거래 메모. 메모(내용·태그·복기 완료)는 수정 없이 리비전으로 쌓고 저장 시각을 남긴다(체결 후 작성 표시). 매매일지 원장은 읽기만 한다.
  - **API(`services/api/review_routes.py`):**
    - `GET /v1/review/trades`(원장·종목·전략·상태·복기·태그 필터, 최신순 300건씩)
    - `PUT /v1/review/assignments`, `PUT /v1/review/strategy-rules/{id}`, `POST /v1/review/groups`, `DELETE /v1/review/groups/{id}`, `PUT /v1/review/trades/{trade_id}/annotation`
    - 체결 10만여 건을 읽는 데 수 초가 걸려, 체결은 원장에 기록이 늘 때만(`JournalStore.execution_revision`), 거래는 묶음이 바뀔 때만 다시 만든다.
  - **계약:** `review_trade_list`, `review_annotation`, `review_assignment_result`, `review_strategy_rule`, `review_group`.
  - **화면(`TradeReviewScreen.tsx`):** 오른쪽 레일의 "매매 복기" 버튼으로 연다. 필터, 거래 목록(여러 건 선택해 전략 지정·묶기), 선택한 거래의 차트(5분봉 또는 일봉, 진입·청산 표시, 청산 이후 봉은 사후 정보라고 표시), 손익·체결·전략·규칙·메모·태그·복기 완료.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 812, 계약 91, 화면 291 통과, ruff·mypy·eslint·tsc·prettier·빌드 통과.
  - 새 테스트: 묶음 규칙 10개(`tests/review/test_trades.py`), API 8개(`tests/review/test_review_api.py`), 화면 10개(`trade-review.test.ts`, `TradeReviewScreen.test.tsx`).
  - 실데이터 사본(증권사 체결 108,925건)으로 브라우저 확인: 거래 35,794건 목록, FUFU 거래의 5분봉 차트·진입/청산 표시, 전략 지정 → FIFO 규칙으로 53주 매도가 "53 중 52"와 1주로 나뉨, 메모·태그 저장 뒤 태그 필터 1건.
  - 체결 읽기와 묶음: 처음 약 7초(원장 읽기·파싱), 이후 묶음 변경 때 약 1초.
  - 실데이터에서 고친 것: 5분봉 요청이 버킷 경계·1,440분 한도에 걸려 하루 단위 요청으로 나눴다. 야간(데이마켓) 체결은 SIP 봉이 없어 표시하지 못하고 건수를 알린다.
- **남은 위험:**
  - 키움 미국 정산 행 수수료(`broker_fee_lines`)는 거래 손익에 넣지 않았다(복기 Agent와 같음).
  - 하루 단위 규칙에서 전날 산 주식을 판 날의 거래는 진입 수량 0, 손익만 있는 거래로 보인다.
  - 같은 실제 거래가 두 원장(예: 증권사 API와 가져온 명세서)에 있으면 원장마다 따로 보인다(원장 필터로 하나씩 본다).

## 메리츠증권 Open API 연동(읽기 전용) — 2026-10-26

- **사용자 요청:** 메리츠증권 Open API(openapi.imeritz.com, 10/26 정식 출시) 연동. 체결내역 동기화, 계좌 잔고·현금, 일봉·현재가, 실시간 시세 네 가지를 모두 골랐다. 주문 API는 모의투자 서버가 없어 실계좌 주문이 되므로 범위에서 뺐다.
- **결정:** [ADR 0043](decisions/0043-meritz-open-api.md).
- **변경:**
  - **세션(`meritz_session.py`):** 키별 공유 세션. 토큰·`mac_address` 헤더·`rsp_cd` 판정("0000"·"5766"·"5762" 성공, "5820" 빈 응답, "EGW00200" 한도)·연속조회 키를 처리한다. 토큰과 허용된 GET 조회만 보낼 수 있고, 주문·정정·예약·환전 경로는 허용 목록에 없다.
  - **MAC 주소:** 키 화면의 메리츠 키에 "MAC address" 칸을 더해 키체인에 키와 함께 저장한다. 이전에 등록한 메리츠 키는 다시 입력해야 한다.
  - **체결 동기화(`meritz_account.py`):** 해외주식 주문체결내역(obtro_oder_201r)의 체결 건을 증권사 원장에 주문 단위로 저장한다. 수수료는 없음(null)으로 둔다. 체결 시각의 시간대는 명세에 없어, 확인 전까지 한국 시간으로 읽고 미국 세션(04:00–20:00 뉴욕 또는 데이마켓) 밖이면 `time_unresolved`로 제외한다.
  - **계좌:** 해외 잔고·외화 예수금·자산평가·예수금·당일 미체결로 `broker_account_snapshot`(토스와 같은 계약)을 만든다.
  - **일봉·현재가(`meritz.py`):** 일봉(`candles/days`, 원주가 `raw`·분할 보정 `split_adjusted`, 거래량 0인 날 제외), 현재가(최신 틱의 가격·시각, 호가 시각은 조회 시각).
  - **실시간(`meritz_stream.py`):** `/v1/realtime?source=meritz`로 정규장·애프터·주간거래 체결과 10단계 호가를 중계한다. 토스와 섞지 않는다. 종목은 최대 10개이고, 계좌번호가 담기는 주문 통보는 구독하지 않는다.
  - **화면:** 계좌 패널에 메리츠 계좌와 "메리츠 미국주식 체결 동기화" 버튼을 넣었다(패널 제목 "증권사 계좌"). 시세 패널에 토스/메리츠 출처 선택을 넣었다. 이 선택이 시세 조회와 실시간 중계를 함께 바꾸고, 브라우저에 기억된다.
  - **계약:** 원장·동기화 결과·계좌 스냅샷의 `broker_id`에 `meritz`를 추가했다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 824개, Vitest 계약 91개·데스크톱 293개, lint·typecheck·빌드.
  - 새 테스트: `tests/market_data/test_meritz.py` 12개(MAC 정규화, 주문 경로 차단, 연속조회·빈 응답, 오류 코드, 일봉 요청·거래량 0 제외·분할 보정, 틱 시각 자정 넘김, 현재가, 체결 동기화 세션 판정·중복 저장 없음, 계좌 스냅샷 부분 실패, 실시간 구독·중계, API). `Workspace.test.tsx` 2개(메리츠 계좌·동기화, 시세 출처 전환·기억).
  - 브라우저(fake 공급업체 미리보기): 계좌 패널 버튼, 시세 출처 선택과 키 없음 안내, 키 화면의 MAC 칸을 확인했다. 아무것도 제출하지 않았다.
- **미검증(실계좌 확인 필요):** 체결 시각의 시간대, 일봉 `date`의 뜻과 장전·장후 포함 여부, 토큰 오류 코드, WebSocket 접속 방식(헤더 필요 여부)과 세션 한도.
- **남은 위험:** 시간대가 뉴욕 시간이면 동기화한 체결 시각이 틀리므로, 실계좌 확인 전에는 동기화 결과를 확정 기록으로 보지 않는다.

## 매매 복기 2a단계: 거래 1건 Claude 리포트 — 2026-10-26

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md)의 "2단계 상세". 후속 질문(도구 호출)은 2b로 나눴다.
- **변경:**
  - **근거(`services/review/report.py`):**
    - 복기 Agent의 거래 사실을 그 거래 몫의 체결 수량(수수료는 비율)으로 다시 쓴다.
    - 미국 종목에 사실을 더한다:
      - 전일 종가 대비 진입가와 갭;
      - 프리마켓 고가와 그 대비 진입가;
      - 진입 직전 5분봉까지의 SPY·QQQ 변화와 상대 강도.
    - 시각 있는 단기 거래에는 보유 중 5분봉 고가·저가(사후)를 더한다. 이 경우 일봉 기준 고가·저가는 뺀다(매수 전·매도 후 시간이 섞이기 때문).
    - 그 밖에 매도가 위치(평균 매수가~보유 중 최고가 사이), 보유 분, 분할 효과, 최대 보유 원가, 계좌 운용금 대비 비중을 더한다.
  - **이미지:** API가 이미지마다 봉을 잘라 보낸다. 끝난 시각이 기준 시각 이후인 봉은 빼고, 화면이 따로 그려 PNG로 만든다(`chart-image.ts`).
    - 단기 거래: 진입까지 5분봉, 청산까지 5분봉, 진입일 전 일봉 120개.
    - 그 밖의 거래: 진입 전 일봉, 청산까지 일봉, 진입 전 주봉 약 2년.
  - **Claude 호출(`services/review/claude.py`):**
    - 이미지와 사실, 메모("체결 후 작성")를 한 메시지로 보낸다.
    - 응답은 JSON 스키마(구조화 출력)로 받고, 요약과 섹션 3개(진입 타이밍, 청산·보유, 분할·비중)로 나눈다. 섹션마다 근거, 잘한 점, 아쉬운 점, 다음에 확인할 것이 있다.
    - Sonnet 5.5·Opus 5.5에는 서버 측 거절 대체(`fallbacks: "default"`)를 켠다.
    - 거절·잘림은 오류로 돌려준다.
  - **저장·API:** `review.sqlite3`에 설정·운용금·초안·리포트를 둔다. 리포트에는 보낸 이미지의 SHA-256과 크기만 남기고 이미지 자체는 저장하지 않는다.
    - `GET/PUT /v1/review/settings`(모델);
    - `GET/POST /v1/review/account-capital`, `DELETE /v1/review/account-capital/{id}`(계좌·통화·적용 시작일·금액);
    - `POST /v1/review/trades/{id}/report-drafts`, `POST /v1/review/report-drafts/{id}/report`, `GET /v1/review/trades/{id}/reports`.
  - **계약:** `review_settings`, `review_account_capital_list`, `review_report_draft`, `review_trade_report`, `review_trade_report_list`.
  - **화면:**
    - 복기 화면에 "리포트 설정"(모델, 계좌 운용금)을 두었다.
    - 거래 상세에 "Claude 리포트"를 두었다. 준비 → 보낼 내용(사실, 메모 포함 여부, 이미지 3장) 확인 → 보내기 → 리포트 순서다.
- **검증:**
  - 새 테스트:
    - 근거·이미지 자르기·운용금·메모·모델·이미지 검증·Claude 요청 형식 7개(`tests/review/test_report_api.py`);
    - 화면 3개(리포트 보내기, 메모 빼고 다시 준비, 설정).
  - 실데이터 사본으로 브라우저에서 확인했다(FUFU 3분 거래, 운용금 20,000 USD):
    - 사실 35개, 메모, 이미지 3장이 보였다.
    - 실제로 1회 보냈다: `claude-sonnet-5-5`, 입력 11,639·출력 3,788 토큰(약 0.06달러). 세 섹션이 한국어로 왔고 이미지 내용(진입 전 눌림, 박스 상단)을 언급했다.
  - 실데이터에서 고친 것:
    - 키움 계좌는 미국(USD)·국내(KRW)를 함께 거래해 운용금을 계좌·통화별로 입력하게 했다.
    - 손실 거래에서 "최고가의 -120%를 지켰다"로 읽히던 문구를 고쳤다.
- **남은 위험:**
  - 한국 종목에는 지수·갭·프리마켓 사실이 없다.
  - 야간(데이마켓) 체결은 5분봉 이미지에 표시되지 않는다.
  - 이미지는 화면(브라우저)이 그리므로, API는 PNG 형식·크기만 확인하고 그림 내용은 검증하지 않는다(봉은 API가 잘라 준 것만 쓴다).
  - 후속 질문(2b)은 아직 없다.

## 매매 복기 2b단계: 리포트 후속 질문과 데이터 요청 — 2026-10-27

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md)의 "2b 상세".
- **변경:**
  - **대화(`services/review/conversation.py`):**
    - 리포트마다 대화 하나를 둔다.
    - 첫 메시지는 리포트가 보낸 근거(사실, 체결 후 메모, 같은 이미지 바이트)와 리포트 본문에 질문을 붙여 만든다.
    - 시스템 프롬프트와 도구 목록은 대화가 시작될 때 고정한다.
    - 메시지는 추가만 한다. 어시스턴트 턴은 받은 그대로(thinking 블록 포함) 저장하고 다시 보낸다.
    - `thinking.block_binding.prefix_mismatch_behavior: "drop_block"`(베타 `thinking-binding-controls-2026-08-01`)을 명시한다.
    - 프롬프트 캐시(`cache_control`)를 켠다.
  - **도구(`services/review/tools.py`, 모두 읽기 전용):**
    - `get_bars`: 표는 최대 100봉, 요약 포함;
    - `get_indicator`: 진입·청산 시점에 닫힌 마지막 봉 기준;
    - `chart_image`;
    - `list_strategies`;
    - `strategy_signals`: 규칙 전략의 진입·청산 규칙이 진입·청산 직전 5봉에서 성립했는지.
    - 데이터는 기본적으로 청산 시점(열린 거래는 지금)까지다. `include_after_exit`이면 그 뒤 봉도 주되 봉마다 사후 정보로 표시한다.
    - 질문 하나에 데이터 요청은 최대 6번이다. 잘못된 요청은 오류로 Claude에게 돌려준다.
  - **차트 이미지:** API가 잘린 봉을 돌려주고 대화를 멈춘다(`needs_images`). 화면이 리포트 이미지와 같은 코드로 PNG를 그려 보내면 대화가 이어진다.
  - **저장:** `review.sqlite3`에 리포트 이미지(PNG)와 대화(상태, 메시지, 화면용 이벤트)를 둔다. 2a에서 보낸 리포트는 이미지가 저장돼 있지 않아 이미지 없이 이어진다고 Claude에게 알린다.
  - **API:**
    - `GET /v1/review/reports/{id}/conversation`;
    - `POST /v1/review/reports/{id}/conversation/messages`;
    - `POST /v1/review/conversations/{id}/images`.
    - 계약은 `review_conversation`이다.
  - **화면(`ReportConversation.tsx`):**
    - 리포트마다 "후속 질문"을 둔다. 질문, 요청 줄("요청 get_bars: …", 사후 정보·오류 표시), 답을 보인다.
    - 요청받은 차트는 자동으로 그려 보낸다.
    - 토큰 사용량(입력, 캐시 읽기·쓰기, 출력)을 보인다. 답의 **굵게**와 "- " 목록만 서식으로 보인다(HTML은 해석하지 않는다).
- **검증:**
  - 새 테스트:
    - 대화 6개(`tests/review/test_conversation_api.py`): 데이터 요청과 추가만 하는 기록, 차트 대기·재개, 사후 정보 표시와 6번 한도, 잘못된 요청, 전략 신호·지표 시점, 요청 형식;
    - 화면 1개.
  - 실데이터 사본으로 실제 질문 4개를 보냈다(FUFU 리포트):
    - `get_bars` 2번 뒤 답;
    - `chart_image`(15분봉): 화면이 그려 보냈고, Claude가 차트의 윗꼬리 저항대를 언급했다;
    - 요약 질문, 한 단어 질문. 두 번째 질문부터 이전 thinking 블록을 다시 보냈지만 오류는 없었다. 네 번째 질문에서 캐시 읽기는 21,833 토큰이었다.
    - 누계는 입력 59,211(캐시 제외)·출력 4,403 토큰이다(약 0.16달러).
- **남은 위험:**
  - 이미지를 요청한 대화는 복기 화면이 열려 있어야 끝난다. 닫으면 다시 열었을 때 "요청한 차트를 그려 이어 가기"로 이어 간다.
  - 첫 목록 로드는 새 API 프로세스에서 약 25초 걸렸다(원장 전체 읽기).
  - 서버 측 거절 대체(`fallbacks`)는 대화에는 켜지 않았다. 거절은 오류로 보인다.

## 매매 복기 3a단계: 매매 원칙과 거래별 점검 — 2026-10-27

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md)의 "3단계 상세". 사후 가정 두 가지, 전략 추천, 목록 열·필터, 백그라운드 점검은 3b로 나눴다.
- **변경:**
  - **원칙(`services/review/principles.py`, `review.sqlite3`의 `principle_versions`):**
    - 저장할 때마다 공통·전략별 항목 전체를 새 버전으로 남기고, 이전 버전은 바꾸지 않는다.
    - 숫자 항목은 6종이다: 손절·익절 %, 비중 한도 %, 장 시작 후 N분 진입 금지, 전일 종가 대비 갭 추격 금지 %, 하루 거래 N회. 나머지는 글 항목이다.
    - 숫자는 0보다 커야 하고, 분·횟수는 정수여야 한다. 전략 범위는 저장된 전략만 받는다.
  - **글 → 항목(`convert_principles`):** Claude가 구조화 출력으로 항목을 제안한다. 저장하지 않으며, 사용자가 고친 뒤 "새 버전으로 저장"을 눌러야 저장된다. 모델은 리포트 설정의 모델을 쓴다.
  - **판정:**
    - 거래가 열린 시각에 효력이 있던 버전을 쓴다. 그보다 앞선 거래는 현재 버전으로 판정하고 "사후 원칙"으로 표시한다.
    - 판정 결과는 지킴/어김/해당 없음/판단 불가/Claude 판단이다.
    - 손절·익절: 실제 청산 손익과 보유 중 봉으로 판정한다. 단기 거래는 5분봉, 그 밖에는 일봉을 쓰고, 일봉에서는 진입일·청산일의 닿음을 세지 않는다. 기준에 닿은 봉 안에서 팔았으면 지킴, 그 뒤까지 들고 있었으면 어김이다.
    - 비중: 최대 보유 원가를 그날의 계좌 운용금과 비교한다. 운용금 입력이 없으면 판단 불가다.
    - 진입 금지 시간: 첫 매수 시각을 정규장 시작과 비교한다.
    - 갭 추격: 첫 매수가를 전일 종가와 비교한다.
    - 하루 거래 수: 같은 원장에서 그날 열린 거래 수다(지금 묶음 규칙 기준).
  - **리포트:** 초안에 원칙 점검 결과를 넣고 미리보기에도 보인다. Claude에게는 숫자 판정은 그대로 쓰고, 글 원칙은 직접 판단하되 판단임을 밝히고, 사후 원칙이면 그렇게 말하라고 지시한다.
  - **API:**
    - `GET /v1/review/principles`, `POST /v1/review/principles/draft`, `PUT /v1/review/principles`;
    - `GET /v1/review/trades/{id}/principle-check`.
    - 계약: `review_principles`, `review_principle_draft`, `review_principle_check`. `review_report_draft`에 `principles`를 더했다.
  - **화면:** 복기 화면 위 "매매 원칙"(글 → Claude 항목 → 편집 → 새 버전 저장, 현재 버전 보기). 거래 상세 "원칙 점검"(버전, 사후 원칙 표시, 항목별 결과와 이유).
- **검증:**
  - 새 테스트:
    - 원칙 6개(`tests/review/test_principles_api.py`): 버전과 사후 판정, 숫자 항목 10개 판정과 같은 날 거래 추가 시 어김, 잘못된 항목 거부, 변환 저장 안 함·키 없음, 리포트 포함, 변환 요청 형식;
    - 화면 2개.
  - 실데이터 사본으로 확인했다:
    - 원칙 글 7문장을 Claude가 숫자 항목 6개와 글 항목 1개로 정확히 바꿨다.
    - FUFU 거래 점검: 손절 -2% 어김(-2.23%에 매도), 익절 해당 없음, 비중 지킴(0.35%), 15분 지킴, 갭 30% 어김(+49.43%), 하루 10회 어김(그날 49건), 글 항목은 Claude 판단.
    - 리포트 1회: Claude가 판정을 그대로 쓰고 사후 원칙임을 밝혔으며, 글 원칙은 "제 판단"이라고 표시했다(입력 12,468·출력 4,503 토큰).
- **남은 위험:**
  - 하루 거래 수는 묶음 규칙에 따라 달라진다(진입 1회마다 규칙이면 더 많이 센다).
  - 손절·익절 판정에서 한 봉 안의 순서는 보지 않는다(1분봉 재확인은 3b의 사후 가정에서).
  - 목록 열·필터와 백그라운드 점검은 아직 없다(3b).

## 매매 복기 3b단계: 사후 가정·전략 추천·목록 원칙 열·백그라운드 점검 — 2026-10-27

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md)의 "3단계 상세" 나머지.
- **변경:**
  - **사후 가정(`services/review/whatif.py`, 둘 다 사후 정보):**
    - 원칙대로: 같은 매수에 원칙의 손절·익절(여러 개면 가장 좁은 것)을 적용한다.
      - 보유 중 처음 닿은 봉에서 청산한 것으로 본다. 갭으로 넘어가면 시가로 계산한다.
      - 한 봉이 둘 다 닿으면 1분봉으로 다시 본다. 1분봉도 둘 다 닿으면 손절이 먼저라고 보고 그렇게 적는다.
      - 전량을 첫 매수부터 평균 매수가로 계산한다.
      - 둘 다 닿지 않으면 실제 청산 그대로다.
    - 전략대로:
      - 같은 구간에서 규칙 전략의 첫 진입 신호 다음 봉 시가에 사고, 청산 신호 다음 봉 시가에 판다. 구간은 단타면 그 세션의 5분봉, 그 밖은 진입 10거래일 전부터 청산일까지의 일봉이다.
      - 지표 계산용으로 구간 앞의 봉도 읽는다.
      - 신호가 없으면 "전략은 진입하지 않았음", 청산 신호가 없으면 구간 마지막 종가로 평가한다.
      - 손익은 실제 매수 수량으로 계산한다.
  - **전략 추천:** 전략이 없는 거래에서 저장된 규칙 전략의 진입 규칙이 매수 직전 닫힌 봉(5분봉·일봉)에서 성립했는지 보고, "이 전략으로 지정" 버튼을 보인다.
  - **저장된 점검(`principle_check_results`, `services/review/checker.py`):**
    - 결과를 기준(원칙 버전, 운용금, 전략, 거래의 체결)과 함께 저장한다. 기준이 달라지면 미점검으로 본다.
    - 최근 90일 거래는 목록을 열 때 자동으로 대기열에 넣는다. 그 전 거래는 기간을 골라 "점검 실행"으로 넣는다.
    - 작업 스레드 하나가 하나씩 처리한다. 상세 화면에서 연 점검도 저장한다.
  - **목록:** "원칙" 열(어김 N / ✓ / —)과 필터(어김 있음·모두 지킴·미점검), 진행 줄(대기·완료·실패, 기간 실행)을 더했다.
  - **리포트:** 초안에 사후 가정 두 가지를 넣었다. Claude에게는 사후 정보이며 당시 판단의 증거로 쓰지 말라고 지시한다.
  - **API:**
    - `GET /v1/review/trades/{id}/what-if?strategy_id=`;
    - `GET /v1/review/trades/{id}/strategy-suggestions`;
    - `GET /v1/review/principle-checks/status`, `POST /v1/review/principle-checks/run`;
    - `GET /v1/review/trades?principles=broken|kept|unchecked`.
  - **계약:** `review_what_if`, `review_strategy_suggestions`, `review_check_status`. `review_trade`에 `principles_broken`, `review_report_draft`에 `what_if`를 더했다.
  - **화면:** 거래 상세 "사후 가정"(원칙대로·전략대로, 전략 고르기, 추천 전략 지정), 목록 원칙 열·필터, 점검 진행 줄.
- **검증:**
  - 새 테스트:
    - Python 7개(`tests/review/test_whatif_api.py`): 원칙 가정, 1분봉 판정(익절 먼저 / 둘 다 닿으면 손절 가정), 원칙 없음, 전략 가정(항상·전혀), 추천, 백그라운드 점검과 필터·새 버전 후 미점검, 리포트 포함;
    - 화면 2개.
  - 실데이터 사본으로 확인했다:
    - 목록을 열자 최근 90일 거래 2,056건이 대기열에 들어갔고, 원칙 열이 점검이 끝나는 대로 채워졌다.
    - 처리 속도는 초당 약 1.2건으로, 처음 한 번은 약 30분 걸린다. 시세 요청이 대부분이고, 이후는 캐시를 쓴다. "그날 거래 수" 계산을 그룹마다 한 번으로 바꿨지만 속도는 같았다.
    - 전략 없는 FUFU 거래에서 paper-flow-test가 5분봉·일봉 모두 추천됐다. 원칙대로는 손절 1.311(차이 -0.054)이었다. 전략대로는 프리마켓 08:05Z 진입, 08:10Z 청산(차이 +0.0198)이었다.
- **남은 위험:**
  - 백그라운드 점검은 API 프로세스 안에서 돈다. 앱을 끄면 대기열이 사라지고, 다시 목록을 열면 남은 것을 다시 넣는다. → 2026-10-29부터 대기열을 저장해 다시 시작하면 이어서 점검한다("원칙 점검 대기열 저장").
  - 처음 90일 점검 동안 Alpaca 요청이 수천 번 나간다(분당 약 70건).
  - 원칙대로 가정은 분할 매수 시점을 따로 보지 않는다(평균 매수가로 첫 매수부터).

## 매매 복기 4a단계: 기간 리뷰 통계·그림·이전 기간 비교·저장 — 2026-10-27

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md)의 "4단계 상세". Claude 해설·후속 질문·원칙 제안은 4b로 나눴다.
- **변경:**
  - **통계(`services/review/period.py`, Claude 없음):**
    - 대상은 기간 안에 청산된 거래다. 원장·계좌·전략 필터를 쓰고, 통화(USD·KRW)별로 따로 계산한다. 손익은 체결이 보고한 수수료를 뺀 값이다.
    - 기본 성적: 거래 수, 승률, 평균 이익·손실, 손익비, 거래당 기대값, 수수료.
    - 위험: 누적 손익 최대 낙폭, 최장 연속 손실, 최대 손실 비중.
    - 원칙: 항목별 어김·지킴 횟수, 어긴 거래와 지킨 거래의 손익, 점검·미점검 건수. 저장된 점검 중 기준이 맞는 것만 쓴다.
    - 사후 가정 합계: 원칙대로 했다면의 손익(수수료 전)과 실제의 차이, 계산·미계산 건수.
    - 묶음표: 태그(없으면 "(none)"), 종목(상위 30), 시간대(프리마켓·장 초반 30분·정규장·애프터·시각 모름), 요일, 보유기간(당일·1-5일·6-20일·21일+), 포지션 규모(최대 보유 원가: 1천·5천·2만 달러, 원화는 천 배).
    - 그림용 데이터: 누적 손익 곡선과 일별 손익.
  - **이전 기간:** 같은 길이의 바로 전 기간 성적을 함께 계산한다.
  - **사후 가정 저장:** 백그라운드 원칙 점검이 원칙 가정도 계산해 같은 결과에 저장한다. 상세 화면에서 연 점검도 같은 형태로 저장한다.
  - **저장·API:**
    - `review.sqlite3`의 `period_reviews`에 만든 시점 그대로 저장한다. 리뷰를 만들 때 그 기간과 이전 기간의 미점검 거래를 대기열에 넣는다.
    - `POST /v1/review/periods`(최대 400일), `GET /v1/review/periods`, `GET /v1/review/periods/{id}`.
    - 계약: `review_period`, `review_period_list`.
  - **화면(`PeriodReview.tsx`):** 복기 화면 위 "기간 리뷰"로 연다.
    - 기간 프리셋(이번·지난 주, 이번·지난 달, 직접)과 원장·계좌·전략을 고른다. 저장된 리뷰 목록이 있다.
    - 통화마다 성적표(이번·이전·변화), 누적 손익 곡선(0 기준 위·아래 색), 원칙 점검, 원칙대로 합계(사후 정보), 묶음표(막대), 일별 손익 달력을 보인다.
- **검증:**
  - 새 테스트:
    - Python 5개(`tests/review/test_period_api.py`): 통화 분리·성적·위험·곡선·이전 기간, 묶음, 필터·기간 오류, 저장 점검에서 원칙·가정 합계, 저장·목록;
    - 화면 5개(`period-review.test.ts`, `TradeReviewScreen.test.tsx`).
  - 실데이터 사본으로 확인했다(2026년 9월):
    - USD 1,210건(승률 23%, 순손익 -1,210.72, 최대 낙폭 1,686.32, 최장 연속 손실 20)과 KRW 70건이 따로 계산됐다.
    - 이전 기간(8월 2일-31일) USD 129건과 비교됐다.
    - 원칙은 미점검 1,280건으로 보이고 대기열에 들어갔다.
    - 응답 10.7초는 거래 묶음 첫 계산을 포함한 시간이다. 그 전에 마지막 체결일로 거래를 걸러 둔다.
- **남은 위험:**
  - 원칙·가정 합계는 백그라운드 점검이 끝난 거래만 반영한다. 리뷰를 다시 만들어야 늘어난다.
  - 포지션 규모 구간은 고정 금액이다(계좌 운용금 대비 %가 아님).
  - Claude 해설과 원칙 제안은 4b다.

## 매매 복기 4b단계: 기간 리뷰 Claude 해설·후속 질문·원칙 제안 — 2026-10-27

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md)의 "4단계 상세" 나머지. 미확정이던 후속 질문 도구는 읽기 전용 `period_trades` 하나로 정했다.
- **변경:**
  - **보내는 내용(`services/review/period_ai.py`):**
    - 저장된 통계(곡선·달력 제외), 이전 기간 비교, 현재 원칙;
    - 통화별 손익 상·하위 각 10건(종목·날짜·시간대·보유·손익·최대 원가·태그·어긴 원칙·본인 메모, 체결 후 작성 표시).
    - 기록 ID와 계좌 참조는 보내지 않는다. 계좌 필터는 "한 계좌만"으로만 알린다.
    - `GET /v1/review/periods/{id}/payload`로 보낼 내용을 먼저 보인다.
  - **해설:**
    - 구조화 출력으로 요약, 반복되는 실수, 잘된 점, 다음 기간에 집중할 것, 원칙 변경 제안(추가·수정·삭제, 종류·값·문구·근거 수치), 불확실성을 받는다.
    - 제안 형식이 잘못된 항목은 버린다. 서버 측 거절 대체를 켠다.
    - 해설은 추가만 해서 저장한다(`period_commentaries`).
  - **원칙 제안 반영:** 사용자가 고른 제안만 현재 원칙에 적용한다. 수정은 항목을 바꾸고, 삭제는 빼고, 추가와 모르는 항목의 수정은 덧붙인다. 그 결과를 원칙 편집기에 열고, 새 버전 저장은 사용자가 누른다.
  - **후속 질문:**
    - 기간마다 대화 하나(`period:<id>`)를 둔다. 첫 메시지는 위 내용과 최신 해설이다.
    - 도구는 `period_trades` 하나다. 통화·묶음(전체·태그·종목·시간대·요일·보유)·정렬로 거래를 최대 30건 요약해 돌려준다.
    - 2b의 대화 루프를 도구 목록만 바꿔 쓴다(추가만 하는 기록, thinking 블록 유지, 캐시).
  - **API:**
    - `POST /v1/review/periods/{id}/commentary`, `GET /v1/review/periods/{id}/commentaries`;
    - `GET /v1/review/periods/{id}/conversation`, `POST /v1/review/periods/{id}/conversation/messages`.
    - 계약: `review_period_commentary`, `review_period_commentary_list`, `review_period_payload`.
  - **화면:**
    - 기간 리뷰에 "Claude 해설"을 두었다(보낼 내용 요약·원문 보기 → 보내기, 해설, 제안 체크 → 원칙 편집기, 후속 질문).
    - 답의 표(`| a | b |`)도 서식으로 보인다(HTML은 해석하지 않는다).
- **검증:**
  - 새 테스트:
    - Python 4개(`tests/review/test_period_ai_api.py`): 보낼 내용에 ID 없음과 상·하위 거래, 해설 저장과 제안, 후속 질문 도구, 요청 형식과 제안 정리;
    - 화면 4개.
  - 실데이터 사본으로 확인했다(2026년 9월 리뷰):
    - 보낼 내용은 약 21,000자였다(통화별 상·하위 20건, ID 없음).
    - 해설은 79초, 입력 11,505·출력 10,208 토큰이었다. 국내 종목 012210 반복 손실이 원화 순손실의 47.6%라는 점, 두 통화 모두 손익분기 승률 미달이라는 점을 짚었다. 원칙 제안은 3건(같은 날 같은 종목 재진입 금지, 연속 5번 손실 시 중단, 프리마켓 보류)이었고, 각각 근거 수치가 있었다.
    - 후속 질문 1개: `period_trades`(USD 프리마켓 161건 중 5건)를 쓴 뒤 표로 답했다. 캐시 읽기 13,793 토큰.
- **남은 위험:**
  - 해설·대화는 그 시점의 거래 묶음으로 상·하위 거래를 다시 고른다(저장된 통계와 원칙 점검 반영 정도가 다를 수 있다).
  - 해설 응답이 길면 1분 넘게 걸린다.

## 보조지표 만들기 1단계: Claude와 Pine 지표 대화·자동 수정·차트 미리보기 — 2026-10-28

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md)의 "보조지표 만들기 구현 단계" 1단계. 기본 모델은 "Local Agent 개발·유지보수" 세션의 배정(회신 #SIW-1)과 아래 파일럿대로 Sonnet 5.5, effort medium.
- **변경:**
  - **대화 루프(`services/assistant/indicator.py`):**
    - Claude의 도구는 `run_pine` 하나다. 스크립트는 앱이 실행한다(인터프리터가 앱에 있으므로). 루프는 실행할 스크립트를 들고 멈추고, 앱이 결과를 보내면 이어간다.
    - 결과는 첫 오류(줄·칸) 또는 계산 요약(플롯별 마지막 값·최소·최대·빈 값 비율·"변하지 않음", 신호·그림 개수, hline)이다. 봉 값은 보내지 않는다.
    - 요청 하나에 실행은 최대 6번(첫 시도 + 5번 수정)이다. 6번째도 실패하면 Claude를 다시 부르지 않고 멈춘다("stopped"). 이때 재시도는 두 단계다: 먼저 "Sonnet high로 다시 시도"(effort high), 그 요청도 멈추면 "Opus로 다시 시도". 재시도는 그 요청에만 적용되고 질문 기록에 모델·effort가 남는다(회신 #SIW-1-2).
    - 실행되지 않고 남은 스크립트가 있으면 다음 요청 앞에 "실행 안 함" 결과를 붙여 모든 도구 호출에 결과가 남게 한다.
    - 시스템 프롬프트에는 앱이 보낸 지원 범위(`pine-assistant.ts`의 `pineReference()`)가 대화 시작 때 고정된다. 요청마다 종목·주기·봉 개수·편집기 코드를 뒤에 덧붙인다(캐시가 깨지지 않게).
    - 요청 형식: thinking adaptive(블록 바인딩 drop_block), `output_config.effort`, 서버 측 거절 대체(Sonnet·Opus), 최상위 `cache_control`. temperature·top_p·top_k·강제 `tool_choice`·프리필은 보내지 않는다.
    - 대화는 리뷰 저장소의 대화 표에 `indicator:<id>`로 저장한다(추가만 하는 기록, thinking 블록 그대로).
  - **API:**
    - `POST /v1/indicator-assistant/conversations`(시작), `GET …/{id}`, `POST …/{id}/messages`(후속·재시도), `POST …/{id}/runs`(실행 결과);
    - `GET`·`PUT /v1/indicator-assistant/settings`(기본 모델).
    - 계약: `indicator_conversation`, `indicator_assistant_settings`.
  - **화면:**
    - Pine 지표 대화상자에 "Claude와 만들기"를 두었다. 누르면 차트 옆에 떠 있는 창(차트를 가리지 않음)이 열린다.
    - 창: 대화(요청·스크립트 버전·실행 결과·답), 코드 편집, 이전 버전 불러오기, 차트에 미리보기·지우기, "차트에 추가"/"지표에 적용".
    - 미리보기는 활성 차트에 점선으로 그린다. 레이아웃에는 저장하지 않는다.
    - 적용한 Pine 지표에는 대화 ID(`assistant`)를 저장한다. 지표 설정의 "Claude와 이어서 고치기"로 같은 대화를 다시 연다.
- **검증:**
  - `./scripts/verify.sh` 통과: pytest 861, 계약 97, 화면 319.
  - 새 테스트: Python 7개(`tests/assistant/test_indicator_assistant_api.py`: 실행 루프, 6번 실패 후 멈춤과 Sonnet high→Opus 재시도·기본 복귀, 실행 안 된 스크립트 처리, 잘못된 실행·없는 대화, 설정, 키 없음, 요청 형식), 화면 7개(실행 요약·오류·지원 범위, 대화→미리보기→적용, 첫 재시도는 Sonnet high, 재시도 단계 순서, 저장된 대화 ID 검사).
  - 브라우저 확인(합성 SYNTH 5분봉, 실제 Claude 호출): 요청 → 스크립트 실행 → 점선 미리보기 → 차트에 추가 → 창 닫기 → 지표 설정에서 다시 열기 → 후속 요청(v2, 캐시 읽기 8,243 토큰) → 지표에 적용. 레이아웃에는 대화 ID만 남고 미리보기는 없었다.
  - Sonnet으로 시작한 대화에 Opus 재시도를 보내도 오류 없이 답했다(다른 모델의 thinking 블록).
  - **모델 파일럿(합성 랜덤워크 5분봉 468개, 요청 10개, 총 약 $0.90):**

    | 구성              | ① 5번 안 성공 | ② 요약 정상 | 수정 횟수                        | 평균 시간 | 비용(10건) |
    | ----------------- | ------------- | ----------- | -------------------------------- | --------- | ---------- |
    | Sonnet 5.5 medium | 10/10         | 10/10       | 1번(1건: `time()` 함수형 미지원) | 10.6초    | $0.20      |
    | Sonnet 5.5 high   | 10/10         | 10/10       | 0                                | 12.7초    | $0.19      |
    | Opus 5.5 medium   | 10/10         | 10/10       | 0                                | 18.1초    | $0.51      |
    - 요청: 볼린저 하단 2봉 이탈, TradingView 코드 옮기기(`type`·`table`·`alertcondition` 포함), RSI 70/30 교차 화살표, 거래량 가중 RSI 다이버전스, VWAP 표준편차 밴드, 슈퍼트렌드 전환 배경, MACD 히스토그램 3봉 증가, 샹들리에 청산선, 전일 고가·저가, 거래량 급증 라벨.
    - ②는 요약을 직접 읽어 판단했다(항상 0·전부 빈 값·변하지 않음 없음).
    - 판정: 성공률이 같으므로 빠르고 싼 Sonnet medium을 기본으로 유지한다. 비용은 1요청에 약 $0.02(캐시 읽기 포함)였다.
    - 수정이 필요했던 `time()` 함수형은 지원 범위 설명에 "지원 안 함"으로 추가했다.
- **남은 위험:**
  - 파일럿은 합성 봉이다. 실제 종목 봉, 긴 대화, 차트 이미지(2단계)는 아직 확인하지 않았다.
  - 미리보기 실행은 기본 입력값으로만 한다. request.security 데이터는 미리보기 실행에 없다(요약에 "데이터 없음"으로 알린다).
  - 미리보기와 적용한 지표는 범례에 같은 이름으로 보인다(선 모양만 점선으로 다르다).
  - 저장된 내 Pine 지표·TradingView 코드·내장 지표에서 대화를 시작하는 것, 차트 이미지 첨부는 2단계다.

## SIW Research 종료 처리 점검 — 2026-10-29

- **사용자 요청:** SIW Agent에서 고친 결함(종료 시 uvicorn이 남음)이 SIW Research에도 있는지 점검한다.
- **차이:** SIW Agent는 예전에 `child.kill()`(SIGKILL)을 보냈다. `uv`는 SIGKILL을 받으면 자식에게 아무것도 전달하지 못한다. SIW Research는 `before-quit`에서 `uv`에 SIGINT를 보내고, `uv`는 SIGINT·SIGTERM을 자식 uvicorn에 전달한다.
- **확인(코드 변경 없음, 포트 8799에서 실행):**
  - `ensureApi`로 API를 띄운 뒤 `uv`에 SIGINT 또는 SIGTERM을 보냈다(`uv` 0.12.23). 4초 안에 uv와 uvicorn이 모두 끝나고 포트가 비었다.
  - 실제 Electron 앱(`electron .`, `SIW_API_URL=http://127.0.0.1:8799`)이 uv(51070)·uvicorn(51071)을 띄웠다. AppleScript로 앱을 종료하자 두 프로세스가 모두 없어지고 8799가 비었다.
  - 같은 앱을 SIGKILL로 강제 종료하면 uv·uvicorn이 남아 `/health` 200으로 응답했다. 직접 정리했다.
- **결론:** 정상 종료에는 결함이 없다. 강제 종료(SIGKILL·크래시) 때 API가 남는 것은 SIW Agent와 같은 한계다.
- **남은 위험:**
  - 정리는 `uv`의 신호 전달에 기대고 있다. `uv`가 바뀌거나 uvicorn이 reloader·worker를 띄우면 다시 확인해야 한다.
  - 앱이 종료될 때 출력 파이프가 먼저 닫혀서, api.log에 uvicorn 종료 줄이 남지 않는다.
  - 패키징한 `.app`으로는 확인하지 않았다(같은 `main.cjs`를 쓴다).

## 프리마켓 켤 때 일봉 몸통 반투명 — 2026-10-29

- **사용자 결정:** 잔여 작업 "프리마켓 범위가 일봉 몸통 안에 들면 가려진다"를 처리한다. 세 가지(일봉 위 테두리만, 일봉 몸통 반투명, 그대로) 중 "지금처럼 뒤에, 일봉 몸통을 반투명"을 골랐다. [ADR 0041](decisions/0041-premarket-high-on-daily-charts.md)을 고쳤다.
- **변경:**
  - `chart-data.ts`: `seeThrough`(색의 불투명도를 0.55 이하로)와 `seeThroughCandles`(자기 색이 있는 캔들의 몸통만 반투명, 꼬리는 원래 색)를 더했다.
  - `PriceChart.tsx`: 프리마켓 캔들이 있으면 일봉 시리즈의 상승·하락 몸통 색을 반투명으로 바꾸고, 미확정(회색)·Pine `barcolor()` 캔들도 같은 규칙을 따른다. 프리마켓을 끄면 원래 색으로 돌아간다. 꼬리 색은 바꾸지 않는다.
- **검증:**
  - `chart-data.test.ts` 2개 추가(색 변환, 자기 색 캔들만 바뀌고 꼬리 유지). 데스크톱 Vitest·tsc 통과.
  - 브라우저(웹 미리보기, 실제 데이터 폴더의 API·Alpaca SIP, AAPL 일봉, 읽기 조회만): 캔버스 픽셀을 셌다. 프리마켓을 켜면 원래 색 몸통 픽셀이 상승 15,212 → 2,252(꼬리)로 줄고 반투명 몸통 색(41,113,92) 8,778이 나타났다. 끄면 원래대로(반투명 0). 콘솔에 스크립트 오류는 없었다(API 전환 중 네트워크 오류만).
- **남은 위험:** 프리마켓을 켜면 일봉이 옅어 보인다. 미국 데이마켓 캔들(별도 시리즈, 일봉 위)은 바꾸지 않았다.

## 원칙 점검 대기열 저장 — 2026-10-29

- **사용자 요청:** 잔여 작업 "백그라운드 원칙 점검 대기열이 앱을 끄면 사라진다"를 처리한다.
- **이전:** 목록을 다시 열면 최근 90일 거래는 다시 들어갔지만, "점검 실행"이나 기간 리뷰로 넣은 그 전 거래는 다시 실행해야 했다.
- **변경:**
  - `review.sqlite3`에 `principle_check_queue`(거래 ID, 넣은 시각) 테이블을 더했다(`CREATE TABLE IF NOT EXISTS`, 기존 파일에 그대로 생긴다).
  - `CheckRunner`가 대기열에 넣을 때 저장하고, 점검이 끝나거나 실패하면 지운다. 실패한 점검은 다시 시작해도 재시도하지 않는다.
  - API 프로세스마다 한 번, 점검 상태를 읽거나 대기열에 넣을 때 저장된 거래를 다시 넣는다. 묶음이 바뀌어 없어진 거래와 이미 현재 기준으로 점검된 거래는 지운다.
- **검증:** `tests/review` 55개 통과. 새 테스트 2개: 저장된 오래된 거래가 새 API에서 점검되고 대기열이 비는지(변경을 되돌리면 실패), 실행기가 넣기·끝내기·실패를 저장소에 반영하는지. ruff·mypy 통과.
- **미검증:** 실데이터로 앱을 껐다 켜서 확인하지 않았다.
- **남은 위험:** 대기열은 처리 순서만 저장하고 진행 수(완료·실패)는 저장하지 않는다. 다시 시작하면 진행 줄의 완료 수가 0부터 센다.

## 앱 강제 종료 시 API 정리 — 2026-10-29

- **사용자 요청:** 잔여 작업 "강제 종료(SIGKILL·크래시) 때 API가 남는다"(SIW Agent·SIW Research 공통)를 처리한다.
- **변경:**
  - `services/api/parent_watch.py`: 환경변수 `SIW_PARENT_PID`가 있으면 API가 2초마다 그 프로세스가 있는지 본다. 없어지면 자기에게 SIGTERM을 보내 정상 종료와 같은 경로(lifespan 정리)로 끝난다. uvicorn이 끝나면 `uv`도 끝난다.
  - `services/api/main.py`의 lifespan이 감시를 시작하고, 서버가 멈출 때 감시를 끝낸다.
  - SIW Agent(`apps/desktop/src-tauri/src/lib.rs`)와 SIW Research(`apps/electron/api-process.cjs`)가 API를 띄울 때 자기 PID를 넘긴다.
  - 변수가 없거나 1 이하·숫자가 아니면 감시하지 않는다. 터미널에서 띄운 API와 상주 실행기는 영향을 받지 않는다.
- **검증:**
  - `tests/api/test_parent_watch.py` 4개: 변수 해석, 부모가 사라지면 멈춤, 감시를 끝내면 멈추지 않음, 실제 부모 프로세스를 SIGKILL하면 자식이 SIGTERM으로 끝남. `tests/api` 44개 통과, ruff 통과.
  - 실제 Electron 앱(포트 8799): 앱을 SIGKILL로 강제 종료하자 6초 안에 uv·uvicorn이 모두 없어지고 포트가 비었다(변경 전에는 남아서 `/health` 200). 정상 종료도 그대로 정리된다.
  - `cargo test` 4개 통과.
- **미검증:** SIW Agent `.app`을 실제로 강제 종료해 보지 않았다(8765에서 실제 데이터로 API를 띄우게 돼서). Python 쪽은 같은 경로다.
- **남은 위험:** 부모 PID가 2초 안에 다른 프로세스에 재사용되면 API가 남는다. 강제 종료 뒤 최대 약 2초 동안 API가 응답한다.

## 보조지표 만들기 2단계: 기존 코드 출발점·차트 이미지 — 2026-10-31

- **사용자 결정:** 잔여 작업 중 [ADR 0042](decisions/0042-claude-assistants.md) "보조지표 만들기" 2단계를 진행한다.
- **변경:**
  - **시작점(패널):** 새 지표 / 내 차트의 Pine 지표 / TradingView 코드 / 내장 지표. 첫 요청을 보내면 사라진다. TradingView와 내장 지표는 요청을 비워 둬도 보낼 수 있다.
  - **지표 설정:** Pine 지표에는 대화가 없어도 "Claude와 고치기"가 보인다. 내장 지표에는 "Claude와 변형 만들기"가 새로 생겼고, 그 지표의 설정값으로 시작해 새 지표로 추가한다.
  - **차트 이미지:** "차트 이미지 첨부"는 보이는 범위의 봉만 따로 그린다(`chart-image.ts`의 `renderBarsImage`). 보내기 전에 패널에서 보여 주고, 다음 요청에 한 번만 함께 보낸다. 차트는 보이는 시간 범위를 `onVisibleRange`로 알린다.
  - **API:** 시작 요청에 `origin`(saved·tradingview·builtin, 설명), 시작·후속 요청에 `image`(PNG, 봉 수, 범위)를 더했다. PNG가 아니거나 3 MB를 넘으면 Claude를 부르기 전에 422(`invalid_indicator_image`), 대화당 5개를 넘으면 409다. 화면에 내려가는 이벤트에는 이미지 바이트가 없고 `has_image`·`origin`만 있다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 886개, 계약 97개, 화면 332개.
  - 새 테스트: Python 5개(시작점 전달, 후속 요청의 origin 거부, 이미지 전달과 재전송, 잘못된 이미지 3종, 이미지 한도), 화면 8개(TradingView, 내장 지표, 저장 지표와 적용 대상, 저장 대화 재개, 이미지 첨부·빼기·1회 전송, 이미지 한도, 전략 제외 2개).
  - 브라우저 확인(합성 SYNTH 5분봉, 실제 API와 화면, **Claude만 스크립트로 대체**):
    - TradingView 코드(`type` 포함): 첫 오류 "line 3, column 1"과 코드가 요청에 들어갔다. 스크립트 실행·미리보기까지 이어졌다.
    - 이미지: 차트에 보이는 봉 79개(전체 102개), 1920×1080, 94 KB PNG. 받은 파일을 열어 보이는 범위의 캔들만 있는 것을 확인했다. 전송 뒤 패널에서 사라졌다.
    - 저장 지표: "Draw Test"에서 시작해 적용하니 지표 수는 그대로이고 내용만 바뀌었다.
    - 내장 지표: EMA에서 시작하니 요청에 `Length=9; source=close`와 계산값 요약이 들어갔고, 코드는 비어 있었다. 적용하니 EMA는 그대로 두고 새 지표가 추가됐다.
  - **실제 Claude 호출(Sonnet 5.5 medium, 합성 SYNTH 5분봉 102개, 사용자가 미리보기에 등록한 키):** 요청 10개, 스크립트 실행 12번, 실행 오류 0번, 재시도 0번.

    | 시험                                                           | 결과                                                                         | 걸린 시간                   |
    | -------------------------------------------------------------- | ---------------------------------------------------------------------------- | --------------------------- |
    | TradingView: `type`·`map`                                      | 수정 0번. `var` 변수로 바꾸고 바꾼 내용과 `alertcondition` 한계를 적음       | 40초 이내(시간을 재지 않음) |
    | TradingView: `strategy()`                                      | 같은 신호의 `indicator()`로. 손익 계산이 빠진다고 적음                       | 10초                        |
    | TradingView: `matrix`·`import`·`time()` 함수형·`input.session` | 수정 0번. 세 가지 대체를 모두 적음. 세션 입력이 분 단위 숫자로 바뀐다고 알림 | 13초                        |
    | 내장 RSI                                                       | 마지막·최소·최대가 내장 지표와 일치한다고 답함(요약 값으로 확인)             | 7초                         |
    | 내장 볼린저밴드 변형                                           | 밴드 값 일치, 2봉 연속 이탈 표시 추가                                        | 9초                         |
    | 이미지 + V자 반등 지표                                         | ATR 배수·회복 비율로 일반화. 가격을 코드에 넣지 않음                         | 13초                        |
    | 같은 대화 후속 3개(이미지 1개 더)                              | 오류 없음. 요청 3개를 합쳐 약 1분 이내                                       | 요청당 측정 안 함           |
    | 저장 지표                                                      | 아래 결함을 찾음                                                             | 12초                        |
    - **토큰:** 이미지 2개·요청 4개 대화의 누적이 입력 28, 캐시 읽기 93,994, 캐시 쓰기 18,153, 출력 7,724다. 이미지 없는 요청은 캐시 읽기·쓰기 약 3,000씩, 출력 600~1,400이다.
    - **ADR 0042 "다시 볼 조건":** 이 표본에서는 해당 없음(5번 안 실패 0%, 평균 수정 0번, 측정한 요청은 모두 60초 미만). 표본이 작고 합성 봉이다.

  - **찾아서 고친 결함:** 시작점 목록과 "Claude와 고치기"에 Pine 전략(`strategy()`)도 나왔다. 그대로 적용하면 차트 백테스트 전략이 지표로 덮어써진다. 전략 연구는 ADR 0042의 별도 기능이므로 둘 다에서 뺐다(`isPineStrategy`, `pineScriptsOn`). 시험은 적용 전에 멈춰 지표는 바뀌지 않았다. 다시 띄운 화면에서 전략의 설정에는 버튼이 없고 목록에도 없는 것을 확인했다.
- **미검증:**
  - 실제 종목 봉(미리보기 API는 합성 공급자), 리플레이 중 이미지 첨부(코드상 잘린 봉을 쓴다), 차트 2·4개 화면에서 다른 차트의 지표를 고르는 경로, Electron 앱 안의 동작.
  - 5번 수정이 실패해 재시도로 넘어가는 경로는 이번 실제 호출에서 나오지 않았다(자동 테스트로만 확인).
- **남은 위험:**
  - Claude는 신호의 개수만 보고 위치는 모른다. 이미지 시험에서 "19:30~20:00 구간에서 신호가 났는지는 요약만으로 확인하지 못했다"고 스스로 밝혔다. 신호 시각을 요약에 넣으면 나아질 수 있다.
  - 앱의 첫 오류는 파서가 먼저 만난 것 하나뿐이다(`type`이 앞에 있어도 다른 줄을 먼저 보고할 수 있다). 시험에서는 Claude가 나머지도 스스로 찾았다.
  - 이미지 안의 시간 축은 UTC라 차트 화면(ET)과 다르다. Claude에게는 범위를 UTC로 알린다.
  - 내장 지표의 계산값 요약은 기본 입력으로 돌린 Claude 스크립트와 비교하므로, 사용자가 바꾼 설정값은 Claude가 스크립트 기본값에 반영해야 맞는다.
  - 이미지를 붙인 대화는 이후 턴마다 이미지가 다시 나가 입력 토큰이 는다(캐시로 일부 줄어든다).

## 전략 연구 기획 — 2026-11-01

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md) "전략 연구 기획". 대화 창을 차트 옆과 백테스트 화면 안 둘 다 두고, 결과는 사용자가 누를 때만 요약과 최근 50건 거래를 보내며, 규칙 빌더를 먼저 확장한다.
- **변경:** 문서만 고쳤다. 코드와 계약은 바꾸지 않았다.
- **다음 작업:** 구현 승인 후 1단계(규칙 빌더 확장: 이전 봉 값, 시간대 조건, ATR 손절, 트레일링 스톱)부터. 모델은 회신 #SIW-2의 임시 배정(작성·검토 Sonnet 5.5 high, 변환 Opus 5.5 high)을 쓰고 파일럿으로 확정한다. 파일럿 B를 통과하기 전에는 변환 저장 경로를 열지 않는다. 파일럿 비용은 사용자 키로 나가므로 실행 전에 확인받는다.
- **미검증:** 비교 경고 기준(거래 수 10%, 순손익 20%, 진입 시각 일치 80%)은 실제 비교 없이 정한 가설이다.

## 규칙 빌더 확장 — 2026-11-01

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md) "전략 연구 기획" 1단계를 진행한다.
- **변경:**
  - **`services/backtest/strategy.py`:** 비교값의 `offset`, 시간대 조건 `time`, `stop_loss_atr`, `trailing_stop` 검증과 평가. 규칙 전략만 받고 Python 전략은 받지 않는다.
  - **`services/backtest/engine.py`:** ATR 손절과 트레일링 스톱. 청산 사유 `trailing_stop`, 주문 거절 사유 `stop_unavailable`. 계약의 `exit_reason`에 `trailing_stop`을 더했다.
  - **`services/backtest/jobs.py`:** 시간대 조건이 있는 전략의 일봉·주봉 실행을 거절한다.
  - **`services/paper_trading/signals.py`:** ATR 손절·트레일링 스톱이 든 전략을 %손절·익절처럼 거절한다.
  - **화면(`RuleBuilder.tsx`, `backtest-model.ts`):** 비교값마다 "몇 봉 전", "시간대 조건 추가", ATR 손절 길이·배수, 트레일링 스톱 방식. 워크포워드 격자에 배수를 추가했다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 932개, 계약 97개, 화면 336개.
  - 새 테스트: `tests/backtest/test_rule_extensions.py` 46개(이전 봉, 서머타임 전후의 시간대, 일봉 거절, ATR 체결 전 값 사용, 갭, ATR 없을 때 진입 거절, 트레일링의 봉 안 고가 미반영, 지문 유지, 모의 실행기 거절, 봉별 백테스트·모의 신호 일치), 화면 4개(폼 왕복, 미사용 시 필드 제외, 워크포워드 격자, 저장 내용).
  - 브라우저 확인(합성 SYNTH, 실제 API와 화면): 빌더에서 이전 봉·시간대·ATR 손절·ATR 트레일링을 넣어 저장하고 실행했고, 다시 열어도 값이 그대로였다. API로 넣은 다른 전략(1분봉 387개, 2026-10-05~09)은 체결 76건, 매수 시각 10:01~15:27 ET(구간 10:00~15:30)였고, 청산은 모두 트레일링 스톱으로 화면에 표시됐다. 시간대 조건의 일봉 실행은 422로 거절됐다. 5분봉 2026-10-26~30 실행은 합성 데이터에 봉이 없어 체결 0건이었다.
- **미검증:** 실제 종목 봉, Pine 전략과 결과 비교(3단계). 모의 신호 일치는 자동 테스트로만 보았고 실제 모의 서버로는 보지 않았다.
- **남은 위험:**
  - 손절·트레일링을 쓰는 전략은 SIW Agent에서 실행할 수 없다. 모의 실행기에 보호 주문이 없다.
  - 모의 실행기의 봉 조회는 기본 7일이라, 그보다 먼 `offset`은 값이 없어 조건이 거짓이 된다.
  - 시간대 조건은 봉 시작 시각 기준이다. 신호는 봉이 끝날 때 나고 체결은 다음 봉이므로, 끝 시각 근처의 신호는 구간 밖에서 체결될 수 있다.

## 전략 연구 대화 — 2026-11-01

- **사용자 결정:** [ADR 0042](decisions/0042-claude-assistants.md) "전략 연구 기획" 2단계를 진행한다.
- **변경:**
  - **API(`services/assistant/strategy.py`, `services/api/strategy_research_routes.py`):** `POST /v1/strategy-research/conversations`(시작), `GET …/{id}`, `POST …/{id}/messages`(후속·Opus 재시도), `POST …/{id}/runs`(실행 결과와 버전별 백테스트), `POST …/{id}/results`(결과 보내기). 대화는 `strategy:<id>`로 보조지표와 분리된다. 계약에 `StrategyConversation`, `StrategyResults`를 더했다.
  - **보조지표 대화(`indicator.py`):** 도구와 기본 effort를 클래스 값으로 빼고, 실행 이벤트에 결과를 함께 저장할 수 있게 했다. 보조지표 동작은 그대로다.
  - **화면(`StrategyResearch.tsx`, `strategy-research.ts`):** 차트 옆 떠 있는 창. Pine 편집기와 Pine 전략 설정에서 연다.
  - **모델:** 회신 #SIW-2의 임시 배정(Sonnet 5.5 high, 재시도 Opus 5.5 high). 배정 세션이 파일럿 A 결과로 작성·검토를 Sonnet 5.5 high로 확정했고(회신 #SIW-2), 2026-11-01 사용자가 승인했다. 실제 백테스트 5건 대조가 남았다. 변환은 임시 그대로다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 947개, 계약 99개, 화면 348개.
  - 새 테스트: API `tests/assistant/test_strategy_research_api.py`(실행 결과에 손익 없음, 결과 전송과 버전 수, 잘못된 결과 거절, Opus 재시도, 보조지표 대화와 분리, 키 없음), 화면 `strategy-research.test.tsx` 10개(요약에 손익 없음, 보낼 내용 표시와 취소, 실패 전달, 재시도).
  - 브라우저 확인(합성 SYNTH 5분봉 102개, 실제 API와 화면, **Claude만 스크립트로 대체**): 요청 → 스크립트 실행 → 차트 미리보기와 전략 결과 → 결과 보내기(보낼 내용 표시) → 전송 → 차트에 추가 → 새로고침 → 전략 설정의 "Claude와 전략 연구 이어 하기"로 대화와 버전 표 복원. 기록된 요청을 확인했다: 실행 결과에는 "Closed trades: 1; open position: yes."까지만 있고 손익이 없다. 결과 전송에만 순손익 -0.13, 거래 2건, 시험한 버전 수 1이 있다. 모델과 effort는 `claude-sonnet-5-5`, `high`였다.
- **모델 파일럿 A(회신 #SIW-2, 2026-11-01 사용자 승인, 실제 Claude, Sonnet 5.5 high와 Opus 5.5 high):** 사례 10건을 모델별로 1회씩 돌렸다. 호출 36번, 비용 $1.28(상한 $2, Sonnet $0.40, Opus $0.88, 사용량과 공개 단가로 계산한 값). 대체 모델로 넘어간 호출은 없었다.

  | 기준                                         | Sonnet high        | Opus high          |
  | -------------------------------------------- | ------------------ | ------------------ |
  | 생성·수정 5건: 5번 안에 실행                 | 5/5(실행 오류 0번) | 5/5(실행 오류 0번) |
  | 요청한 진입·청산 조건과 코드 일치(직접 읽음) | 5/5                | 5/5                |
  | 생성 수정 포함 전체 시간                     | 8.6~23.1초         | 11.6~29.3초        |
  | 검토 5건: 거래 수 신뢰도·과최적화·체결 언급  | 5/5                | 5/5                |
  | 매수·매도 권고 없음                          | 5/5                | 5/5                |
  | 근거에 보낸 적 없는 숫자                     | 0건                | 0건                |
  | 검토 시간                                    | 20.0~27.5초        | 26.1~46.8초        |
  | 함정: 거래 1건 쏠림, 가정 체결 의존          | 둘 다 찾음         | 둘 다 찾음         |
  | 함정: 특정 기간 쏠림(40건 중 29건이 3일)     | 건수를 짚지 못함   | 건수를 짚지 못함   |
  - **숫자 대조:** 답의 숫자를 보낸 값과 코드로 대조한 뒤, 남은 숫자는 직접 읽었다. 모두 계산식을 보인 값, 목록 번호 또는 코드의 상수였다. Opus가 거래 목록에서 다시 계산한 값(8396, -2836)도 맞았다.
  - **결론:** 합격 기준에서 차이가 없어 Sonnet 5.5 high를 유지한다. 배정 세션도 원자료를 대조해 같은 결론을 냈다(검토 답은 R2만 직접 읽음). Opus는 값이 2.2배이고 검토가 1.5배쯤 느리며, 다시 계산해 보는 근거가 더 많았다.
  - **기간 쏠림 보완:** 놓친 기간 쏠림은 모델을 올려 풀 근거가 없어, 일자별 집중도(`concentration`)를 앱에서 계산해 결과에 넣었다. 파일럿 뒤에 넣어 실제 호출로는 재지 않았다.
  - **표본 한계:** 검토 사례는 손으로 만든 합성 결과라 가격과 시각이 비현실적이다. 두 모델 모두 이를 짚었다(코드와 수량 불일치, 기간 밖 거래). 실제 백테스트 결과로 본 것이 아니다.

- **미검증:** 실제 종목 봉, TradingView 코드 시작점의 화면 흐름(자동 테스트 없음), Electron 앱 안의 동작.
- **남은 위험:**
  - 전략에 `currency`가 없으면 결과의 통화가 빈 값으로 간다. Claude는 금액의 통화를 모른다.
  - "결과 보내기"는 편집기 코드를 기본 입력으로 다시 계산한다. 차트 지표 설정에서 입력을 바꾼 전략의 값과는 다를 수 있다.
  - 보낸 결과는 대화에 남아 이후 턴마다 다시 나가므로 입력 토큰이 는다(캐시로 일부 줄어든다).
  - 거래가 없으면 Claude가 원인을 찾으려 진단용 스크립트를 실행한다(파일럿 G5에서 양쪽 모두 4번). 이런 스크립트도 버전과 "시험한 버전 수"에 들어간다. 두 모델 모두 마지막에 최종 전략을 다시 돌렸지만, 그렇게 하도록 강제하지는 않는다.
  - Claude는 차트의 시간대를 모른다. 파일럿 G3에서 양쪽 모두 필요 없는 "뉴욕 시각 보정" 입력을 넣었다(기본값 0이라 결과는 맞다).
  - 미리보기 전략은 체결 표시와 결과를 차트에 그리지만, 기존 전략을 고치는 중에는 원본과 미리보기 결과가 함께 보인다.

## 전략 연구 대화 보완: 시간대·진단 스크립트 — 2026-11-01

- **사용자 결정:** 잔여 작업을 모두 진행한다.
- **변경:**
  - 요청마다 차트의 시간대(`time_zone`)를 보낸다. 시각 변수를 그 시간대로 그대로 쓰고, 변환 입력을 더하지 말라고 프롬프트에 적었다.
  - `run_pine` 도구에 `purpose`(strategy·diagnostic)를 필수로 더했다. 진단 스크립트는 차트에 그리지 않고, 버전 목록과 시험한 버전 수에 넣지 않으며, 편집기 코드도 바꾸지 않는다. 그래서 답이 진단 뒤에 끝나도 미리보기는 마지막 전략이다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 949개, 계약 99개, 화면 350개. 한 번은 `BacktestScreen.test.tsx`의 기존 테스트 하나가 부하 중 5초 제한에 걸렸고, 단독 3회와 전체 재실행에서는 통과했다.
  - 브라우저 확인(합성 SYNTH, 실제 API와 화면, **Claude만 스크립트로 대체**): TradingView 시작점에서 코드 없이는 보낼 수 없고, `type`이 든 코드를 붙이면 "line 3, column 1" 오류가 보이며, 요청을 비워도 보낼 수 있었다. 요청에 `start_from`의 첫 오류와 `time_zone`이 들어갔다.
- **미검증:** 실제 Claude가 `purpose`와 시간대를 따르는지(모델 재호출 없음). 시험 중 한 번 차트 요청이 시간 초과되어 "signal is aborted without reason"이 그대로 보였다. 이번 변경과 무관하며 고치지 않았다.
- **Electron:** 같은 화면 빌드를 쓰지만 앱을 띄워 조작하지 않았다.

## 규칙 전략 변환 — 2026-11-01

- **사용자 결정:** 잔여 작업을 모두 진행한다. [ADR 0042](decisions/0042-claude-assistants.md) "전략 연구 기획" 3단계.
- **변경:**
  - **`services/assistant/conversion.py`:** 변환 프롬프트와 호출(Opus 5.5 high, 대체 없음, 구조화 출력), 대조 `check_mapping`.
  - **API:** `POST /v1/strategy-research/conversations/{id}/convert`, `POST /v1/strategy-research/backtest-preview`(저장 없음). 계약에 `StrategyConversion`, `StrategyBacktestPreview`를 더했다.
  - **화면:** "규칙 전략으로 변환", 조건별 규칙 위치, 변환을 막는 항목, 같은 봉 비교와 경고(거래 수 10%, 순손익 20%, 진입 일치 80%). 저장 버튼은 비활성이다.
  - **앱(`strategy-research.ts`):** `pineConditions`(파서로 조건 나열), `previewRequest`, `compareBacktests`.
- **저장 없음:** 회신 #SIW-2 조건대로 파일럿 B 전까지 변환 결과를 저장하는 경로를 만들지 않았다. 그래서 변환한 전략은 워크포워드와 SIW Agent로 이어지지 않는다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 966개, 계약 100개, 화면 359개.
  - 새 테스트: API `tests/assistant/test_strategy_conversion_api.py`(빠진 조건, 더해진 조건, 그룹 안의 더해진 조건, 변환 불가와 사유, 없는 포인터, 잘못된 정의의 재시도와 중단, 정의 없음, 거절, Opus·대체 없음 요청 형식, 저장 경로 없음, 비교 실행), 화면(조건 나열, 비교 경고, 변환 화면).
  - 브라우저 확인(합성 SYNTH 5분봉 102개, 실제 API·화면·엔진, **변환 답만 스크립트로 대체**): 파서가 나열한 조건 5개가 규칙 위치와 함께 보였고, EMA 5/20 전략의 Pine과 규칙 엔진 비교는 거래 1건·순손익 -0.13으로 같고 진입 일치 100%였다. 저장 버튼은 비활성이고 이유가 보였다.
- **미검증:** 실제 Claude 변환(파일럿 B 대기), 실제 종목 봉, Electron 앱.
- **남은 위험:**
  - `pineConditions`는 주문을 지키는 `if`의 조건과 주문 호출만 나열한다. 삼항식이나 사용자 함수 안에 숨은 조건은 `if`에 쓰인 이름 하나로만 나온다. Claude가 코드를 함께 보지만 코드로 대조되지는 않는다.
  - 포인터 대조는 위치만 본다. 조건의 뜻이 같은지는 비교 백테스트와 파일럿 B의 정답 대조로 본다.
  - 비교는 Pine의 슬리피지(틱)를 마지막 가격 기준 bp로 바꾼 근삿값이고, `cash_per_contract` 수수료는 옮기지 않는다.
  - Pine과 엔진은 한 봉의 손절·익절 순서 가정이 다르다. 차이가 있으면 경고로 드러나지만 원인은 알려 주지 않는다.

## 변환 파일럿 B와 Pine `and`·`or` 수정 — 2026-11-01

- **사용자 결정:** 상한 $6로 변환 파일럿을 실행한다.
- **규모:** 사례 24건(지원 10, 미지원 4, 혼합 4, 경계 6)을 Opus 5.5 high와 Sonnet 5.5 high로 각 2회, 호출 96번, $2.80(Opus $1.82, Sonnet $0.98, 사용량과 공개 단가로 계산). 재시도와 대체 전환 0번. 호출당 중앙값 Opus 12.5초, Sonnet 10.7초, 최대 24.9초. 합성 5분봉 1,716개.

  | 기준(48회씩)                     | Opus high | Sonnet high |
  | -------------------------------- | --------- | ----------- |
  | 조용한 누락(목록에서 빠진 조건)  | 0         | 0           |
  | 변환 불가 조건을 변환됨으로 표시 | 0         | 1(B5 1회)   |
  | 변환 가능한데 불가로 표시한 조건 | 49        | 45          |
  | 완료로 판정                      | 27        | 29          |
  - **B5:** 처음 정답을 "변환 가능"으로 잡았다가 답을 보고 **바꿨다.** Pine 지정가는 체결·취소까지 유지되고 엔진 지정가는 만료 봉 수가 있어 같지 않다. Opus 2회와 Sonnet 1회가 이 이유로 변환 불가라고 답했다. Sonnet 1회는 차이를 적고도 "mapped"로 표시해 완료로 나왔고, 비교에서 Pine 22건 대 규칙 0건으로 경고가 떴다.
  - **불가로 표시한 조건 수:** 대부분 진입이 변환 불가여서 정의를 통째로 비운 사례의 나머지 조건이다. 개별 오분류는 Opus S10 1회(수량)다.
  - **행동 대조(저장된 정의를 Claude 호출 없이 다시 실행):** S1~S10은 두 모델의 모든 회차에서 거래 수, 순손익, 진입 일치 100%가 Pine과 같았다. B1, B4도 같았다.
  - **완료인데 경고가 남은 사례:** B2(3건 대 4건, Pine의 `else if` 안 `ta.rsi`가 일부 봉을 건너뜀), B3(93건 대 91건, 순손익 차이. 지표가 아직 `na`인 구간에서 `not (close > sma)`는 참이고 규칙의 `lte`는 거짓으로 보임), B5의 Sonnet 1회. 코드 대조로는 잡히지 않고 비교 경고로 드러난다. 두 모델 모두 이 차이를 알리지 않았다.
  - **결론:** 사전 정답 기준으로 두 모델 모두 합격이고, B5 정답 변경 후에는 Sonnet이 1건 미달이다. 배정 세션이 비용 차이와 실패 비용을 근거로 Opus high로 회신했고(#SIW-2, 2026-11-01 사용자 확정), 이 숫자가 Opus의 우위를 보여 주지는 않는다고 적었다. 저장 경로는 만들지 않았고, 저장 조건은 [ADR 0042](decisions/0042-claude-assistants.md)에 적었다.

- **찾아서 고친 결함:**
  - **Pine `and`·`or`:** 해석기가 모든 버전에서 오른쪽을 건너뛰어, v5 스크립트의 `ta.*` 값이 틀렸다. 사례 S3은 Pine 10건, 규칙 65건으로 어긋났고, 조건을 변수로 빼면 맞았다. [ADR 0040](decisions/0040-pine-script-indicators.md)의 문서 근거대로 6 이상만 건너뛴다. **이 결함 때문에 그동안 v5 전략·지표의 값이 틀렸을 수 있고, 수정 후 값이 바뀐다.** 지금까지 저장된 결과는 없다(Pine 전략 결과는 메모리에만 있거나 이번 연구 대화의 기록이다).
  - **조건 목록의 괄호:** `not (a and b)`가 `not a and b`로 나왔다. 괄호를 유지한다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 966개, 계약 100개, 화면 363개.
  - 새 테스트: Pine 버전별 평가 3개, 조건 목록 괄호 1개.
- **미검증:** 실제 종목 봉, TradingView와 같은 데이터로의 값 대조, Electron 앱.
- **남은 위험:** 파일럿은 합성 봉과 사례별 2회다. 실제 전략의 조건은 더 복잡할 수 있다.

## 변환 저장 — 2026-11-01

- **사용자 결정:** 변환 모델을 Opus 5.5 high로 확정하고, 저장을 구현한다. 비교 최소 거래 수는 양쪽 20건이다.
- **변경:**
  - **`POST /v1/strategy-research/conversations/{id}/comparison`:** 최신 변환의 규칙을 차트의 봉으로 API가 돌려, Pine 쪽 수치와 함께 근거로 기록한다(코드·정의·봉 해시, 자본·수수료·슬리피지, 엔진·체결 모델 버전, 차단 사유). `backtest-preview`를 대체했다.
  - **`POST /v1/strategy-research/conversations/{id}/save`:** `save_blocks`를 모두 통과할 때만 규칙 전략 새 버전으로 저장한다. 막히면 409 `conversion_not_savable`과 사유를 준다. 워크포워드·실행·모의 주문은 시작하지 않는다.
  - **`services/assistant/conversion.py`:** 기준을 상수로 뒀다(거래 수 10%, 순손익 20%, 진입 일치 80%, 최소 20건). 지정가·스톱 진입·청산(`entry_order`, `exit_order`)은 엔진 주문이 만료되어 Pine과 같지 않으므로 저장하지 않는다.
  - **화면:** 차단 사유를 보이고, 통과하면 "이 봉에서 같게 동작했습니다. 두 전략이 같다는 증명은 아닙니다"를 보인다. 저장 판단은 API가 한다.
- **회신과 다른 점:**
  - 최소 20건 때문에 회신이 통과 목록에 넣은 S1(14건), S2(4건), S6(6건)은 파일럿 봉에서 `too_few_trades`로 막힌다. 동작은 같았고 근거가 부족한 경우다.
  - "원문에 대응이 없는 값" 거부는 `entry_order`·`exit_order`를 막는 것까지다. 지표 길이나 손절 값이 Pine과 같은지 코드로 일반 대조하지는 않는다. 비교와 파일럿에 맡긴다.
- **검증:**
  - `./scripts/verify.sh` exit 0: pytest 990개, 계약 99개, 화면 361개.
  - 시험 고정: 파일럿 B의 숫자로 S3~S5, S7~S10, B1, B4는 통과, S1·S2·S6은 근거 부족, B2·B3·B5(Sonnet)·U4·M1·M2·B6은 차단.
  - 실제 API와 Pine 실행기 연결 확인(합성 봉 390개, **변환 답만 스크립트로 대체**): 비교 전 저장은 `no_comparison`, 코드를 바꾸면 `code_changed, comparison_stale`로 거절했고, 거래 43건·순손익 3.68·진입 일치 100%로 통과한 뒤 저장됐다.
  - 더 긴 봉(합성 19,500개, 실제 API와 Pine 실행기, 파일럿 B의 저장된 변환을 재사용): S1·S2·S6은 짧은 봉에서 `too_few_trades`로 저장이 거절되고, 긴 봉에서 다시 비교하면 198·53·48건, 진입 일치 100%로 통과해 저장됐다. 기준이 근거 부족만 막는다는 확인이다.
  - **실제 Claude(대화 Sonnet 5.5 high, 변환 Opus 5.5 high, 합성 봉 19,500개, 3건 합쳐 약 $0.2로 추정):** 요청 → 변환 → 비교 → 저장까지.
    - S3: 완료, Pine 696건 대 규칙 695건, 진입 일치 100%, 저장됨.
    - B2: 완료로 나왔지만 55건 대 53건, 진입 일치 89%, 순손익 -6.45 대 -10.26으로 `net_gap` 거절.
    - B5: 지정가 유지 차이로 변환 불가, `no_rules` 거절.
- **미검증:** 저장 버튼을 브라우저에서 직접 누르는 흐름(화면 테스트로 확인). 시험 중 미리보기 창이 숨겨져 차트 봉이 시간 초과로 불러와지지 않았다. 실제 종목 봉, Electron 앱.
- **남은 위험:**
  - Pine 쪽 수치는 앱이 보낸 값을 믿는다. Pine 실행기가 앱에만 있어 서버가 다시 계산하지 못한다.
  - 저장한 전략에 손절·트레일링이 있어도 SIW Agent로 이어진다(ADR 0044 G3). 지정가·스톱 진입이나 청산과 함께 쓰면 거절된다.
  - 비교는 차트에 있는 봉만 본다. 거래가 드문 전략은 긴 차트를 불러와야 저장할 수 있다.

## 포트 충돌 오류 문구 — 2026-11-01

- **문제:** 주식 희석 분석기의 `dilution-web`가 같은 기본 포트 8765를 잡고 있어, SIW Research의 로컬 API가 `address already in use`로 종료했다. 화면에는 `exit 3`만 보였다.
- **조치:** API가 시작 중 종료했을 때 포트가 사용 중이면, 다른 프로그램이 포트를 쓰고 있다고 알리고 확인 명령(`lsof`)을 보여 준다(`apps/electron/api-process.cjs`). 희석 분석기는 그쪽 세션이 기본 포트를 8775로 옮겼다.
- **검증:** Electron `node --test` 8건 통과, `./scripts/verify.sh` 통과. 포트를 비운 뒤 설치된 SIW Research의 API가 8765에서 기동해 `/version`이 응답했다. 새 문구가 실제 오류 창에 뜨는 것과 앱 화면은 확인하지 못했다(설치된 앱은 재빌드 전).
- **남은 위험:** SIW Agent(Tauri)도 8765를 고정해서 쓰며, 다른 프로그램이 잡으면 오류 창 없이 연결 오류 화면만 보인다.

## 2026-11-25 SIW Agent: 로컬 API를 못 띄운 이유 안내(mondash #24)

- **문제:** 2026-11-01 "포트 충돌 오류 문구"의 남은 위험. SIW Agent(Tauri)는 127.0.0.1:8765에서 API가 응답하지 않으면 저장소에서 `uv run uvicorn`을 띄우는데, 다른 프로그램이 포트를 잡고 있거나 저장소·uv를 못 찾거나 API가 시작하다 멈추면 아무 말 없이 넘어갔다. 화면에는 각 탭의 `문제: Failed to fetch` 같은 연결 오류만 보였다.
- **조치:**
  - 셸(`apps/desktop/src-tauri/src/lib.rs`)이 띄우기 전에 포트를 본다. 무언가 연결을 받는데 `/health`가 1초 간격 3번 모두 200이 아니면 다른 프로그램으로 보고 API를 띄우지 않는다(상주 API가 재시작 중이면 그 사이 응답하므로 막지 않는다). `lsof`로 듣고 있는 프로그램 이름과 pid를 붙인다.
  - 띄운 API가 60초 안에 응답하지 않거나 시작하다 끝나면 이유를 남긴다. 끝났을 때 포트가 다른 것에 잡혀 있으면 포트 문제로, 아니면 종료 상태로 알린다. 60초를 넘기면 띄운 프로세스 묶음을 멈춘다.
  - 이유는 `port_in_use`·`no_repo`·`no_uv`·`spawn_failed`·`exited`·`timeout` 중 하나다. 새 Tauri 명령 `api_start_problem`이 돌려주고, API가 그 뒤 응답하면 지운다.
  - 화면(`apps/desktop/src/agent/AgentApp.tsx`, `agent/api-start.ts`)은 모든 탭 위에 경고 줄을 띄운다(5초마다 다시 물음). 포트 문제는 Electron과 같은 확인 명령(`lsof -nP -iTCP:<포트> -sTCP:LISTEN`)을 보여 준다. 한국어·영어 문구.
- **검증:** `cargo test`(src-tauri) — 포트 점유 보고·점유 프로그램 이름(pid)·빈 포트·점유 포트에서 종료·빈 포트에서 종료·시간 초과 뒤 정지 6건 추가. `vitest run src/agent/AgentApp.test.tsx` 20건 통과(새 4건: 포트 안내·uv 없음·문제 해소 뒤 숨김·셸 밖에서는 없음), `tsc --noEmit` 통과.
- **미검증:** 설치된 SIW Agent에서 실제로 포트를 잡고 띄운 화면은 보지 않았다. 이 Mac에서는 상주 API(`com.siw.api.serve`)가 8765를 쓰고 있어, 그것을 멈춰야 재현된다.
- **남은 위험:** 셸은 API가 응답할 때까지(최대 60초) 띄운 프로세스를 기록하지 않는다. 그 사이 앱을 끄면 셸이 멈추지 못하고, API는 `SIW_PARENT_PID`로 스스로 멈춘다.

## 차트 일·주봉 분할 수정과 전략 결과의 가격 기준 — 2026-11-01

- **문제:** 실제 AAPL 일봉에서 Pine 전략에 2020-09-01 청산 -86,827의 가짜 손실이 났다. 차트는 항상 비수정 가격을 받았다(실제 백테스트 대조에서 발견).
- **변경:** `GET /v1/market/bars`에 `adjustment`(일·주봉, 기본 `raw`, `as_of_utc`와 함께 쓰면 거절)를 더했다. 일·주봉 차트는 `split_adjusted`를 요청하고, 공급원에 없으면 비수정으로 돌아간다. 리플레이와 분봉은 비수정 그대로다. 전략 결과에 `prices`(`splits_adjusted`, `dividends_adjusted`)를 넣었다. 결정은 [ADR 0021](decisions/0021-backtest-engine.md) "chart prices".
- **남은 위험:** 수정 봉은 캐시하지 않아 일봉 차트를 열 때마다 공급원을 호출한다. 분할 전 체결 표시는 수정 캔들과 어긋난다.
- **검증:** `./scripts/verify.sh` 통과(pytest 1001개, 계약 99개, 화면 365개). 새 API로 AAPL 2020-08-28 종가가 499.23(비수정)에서 124.81(`split_adjusted`)로, 분할 전후가 이어지는 것을 확인했다. 브라우저에서 실제 AAPL 일봉이 `adjustment=split_adjusted`로 요청되고 데이터 줄에 표시된다. 리플레이 중 동작은 브라우저로 확인하지 않았다.
- **모델 재측정(회신 #SIW-2 조건):** Sonnet 5.5 high, 프롬프트 지시 없이 `prices`만 추가해 R2·R4를 각 2회, $0.20. R2 배당 미반영 2/2, R4 분할 가짜 손실 2/2, 권고 0건, 보내지 않은 숫자는 계산식을 보인 값뿐이다(판정자 1명).

## SIW Agent Linux 이식 — 2026-11-01

- **사용자 결정:** 미니PC를 검토하며 SIW Agent를 Linux로 이식하기로 했다([ADR 0045](decisions/0045-agent-on-linux.md)).
- **변경:**
  - `apps/desktop/src-tauri/src/`: 상주 실행기 관리를 `launchd.rs`와 `systemd.rs`로 나눴다. macOS 동작은 코드를 옮겼을 뿐 그대로다.
  - Linux: systemd 사용자 서비스, XDG 경로의 설정·로그, `.deb` 의존성 `fonts-noto-cjk`.
  - 화면 문구 "상주 실행기(LaunchAgent)"를 "상주 실행기"로 바꿨다.
  - CI에 `agent-linux` 작업(빌드, Rust 테스트, 실제 사용자 서비스 시험)을 더했다.
- **결정:** linger와 자동 로그인을 쓰지 않는다. 재부팅 뒤 로그인할 때까지 실행기는 멈추고 주문도 나가지 않는다.
- **검증:** ADR 0045 검증 절. Ubuntu 24.04 컨테이너에서 빌드·서비스·키링·앱 기동을 확인했고, Mac에서 `cargo test`와 `./scripts/verify.sh`를 돌렸다.
- **미검증:** 실제 미니PC와 Ubuntu 데스크톱, 잠긴 키링의 비밀번호 창, 재부팅 뒤 로그인 흐름, 이 변경 뒤 macOS 앱에서 서비스 설치 실행, Linux에서 키움 모의 호출.
- **남은 위험:** 전략 버전을 Mac에서 미니PC로 옮기는 경로와 원격 킬 스위치가 없다.

## SIW Agent 미체결 주문 취소(ADR 0044 G1) — 2026-11-01

- **사용자 결정:** [ADR 0044](decisions/0044-paper-protective-orders.md)의 A 방식과 결정 4건을 정하고 G1 착수를 승인했다. 정규장 밖 즉시 청산은 프리마켓 거절 기록과 장외 봉 공급 필요를 듣고 다시 확정했다.
- **변경:** 실행 계획에 `unfilled_cancel_seconds`를 더했다(기본 꺼짐). 오래된 미체결 주문을 취소하고 제출을 `cancelled`로 닫으며, 같은 종목·방향 주문이 열려 있으면 새 주문을 내지 않는다. 마이그레이션 `0003_order_cancels.sql`.
- **남은 위험:** 가짜 서버로만 시험했다. 전날 주문은 당일 목록에 없어 취소·종료 처리가 되지 않는다.

## SIW Agent 보호 상태(ADR 0044 G2) — 2026-11-01

- **변경:** 손절·익절·트레일링 판단을 `services/backtest/protection.py`로 옮겨 엔진과 실행기가 나눠 쓴다. 실행기의 보호 상태와 저장소(마이그레이션 `0004_protection_states.sql`)를 더했다. 주문은 내지 않고 실행기에 연결하지 않았다.
- **남은 일:** G3(실행기 연결, 승인 화면, 장외 봉 공급, 모의 주문 확인). 손절이 든 전략은 그때까지 거절된다.

## SIW Agent 보호 청산 연결(ADR 0044 G3) — 2026-11-02

- **사용자 결정:** G3 착수를 승인했다. 킬 스위치·한도·장외·기존 보유 처리는 2026-11-01 결정 그대로다.
- **동작:** 손절·익절·트레일링이 든 전략을 승인할 수 있고, 실행기가 확정 봉마다 판단해 바로 체결될 지정가로 판다. 정규장 밖 봉도 수준 도달만 판단한다. 승인 화면에 차이를 알리고, 새 표 "보유와 보호 상태"에 보호 없는 보유분을 경고한다. 새 엔드포인트는 `GET /v1/paper/positions`다.
- **결정 외 판단:** 무장 해제와 킬 스위치 해제는 보호 청산도 멈춘다.
- **결함 수정:** 상주 실행기는 소수점 초 시각 때문에 봉 조회가 항상 거절되어 신호를 내지 못하고 있었다. 이번에 고쳤다.
- **검증:** 가짜 키움 서버 시험, Alpaca 장외 봉 읽기 1회.
- **미검증:** 실제 모의 서버의 보호 청산, 장외 시간 지정가 매도, 상주 실행기 전체 경로의 실제 실행.

## 일봉 프리마켓 캔들의 분할 환산(ADR 0041) — 2026-11-02

- **문제:** 일봉이 분할 수정 가격이 된 뒤, 분할 전 프리마켓 캔들만 거래 가격으로 남아 일봉과 떨어져 그려졌다(NVDA 2024-06-07 고가 1,219, 일봉 고가 121.69).
- **변경:** 일봉이 분할 수정일 때 각 프리마켓 캔들에 그 세션의 비율(수정 일봉 종가 ÷ 비수정 일봉 종가)을 곱한다. 비수정 일봉 요청이 1건 늘고, 비율을 모르는 세션은 그리지 않으며, 환산했으면 차트 아래 안내에 적는다. 값은 화면에서만 바뀐다. 결정은 [ADR 0041](decisions/0041-premarket-high-on-daily-charts.md).
- **검증:** Alpaca 실제 NVDA 일봉(2024-06-20 기준)을 브라우저에서 확인했다. 2024-06-07 프리마켓은 시 121.10 고 121.90 저 117.71 종 119.78(비수정 1211/1219/1177.1/1197.77), 분할 후 2024-06-10은 비수정 그대로 120.80/122.19/118.99/120.36이다. 리플레이에서는 일봉과 프리마켓이 모두 비수정(고가 1,219)이고 환산 안내가 없다.
- **미검증:** 설치된 SIW Research에서는 확인하지 않았다(재빌드 전). 한 세션 안에서 분할이 진행 중인 실시간 상황은 보지 못했다.
- **발견한 별도 결함(미수정):** 실제 AAPL 2026-10-15·16·19의 `960m` 조회가 500(`market_data_storage_error`)으로 실패하고, 그러면 프리마켓 캔들 전체가 오류로 바뀐다. 같은 분에 대한 캐시 파일들의 `available_at_utc`가 다르고(재조회할 때마다 달라짐), 10-19에는 공급사 정정으로 거래량도 2개 분에서 다르다(60998과 60996). `read_composed`는 이를 무결성 오류로 처리한다. 데이터 안전성 규칙에 걸리므로 사용자 결정을 기다린다.

## 공동 데이터 공간 제안(ADR 0046) — 2026-11-02

- **결정:** 사용자가 주식 희석 분석기와 데이터 공간을 함께 쓰기로 했고, 시세도 범위에 넣었다.
- **상태:** 설계 제안만 있다. 코드와 데이터는 바뀌지 않았고, 분석기 세션의 회신을 기다린다.
- **남은 위험:** 시세 공유는 캐시 불일치 결함(`stock-intelligence-40`) 결정 뒤에 한다. 같은 컴퓨터의 다른 프로그램이 Alpaca SIP 데이터를 읽어도 되는지는 약관을 아직 읽지 않았다(`unverified`).

## 공시 병합·분할 읽기(ADR 0046 1단계) — 2026-11-02

- **완료:** 분석기가 데이터를 `~/Trading/stock-data/dilution/`으로 옮겼고, SIW는 `splits.sqlite`를 읽기 전용으로 읽어 미국 일봉·주봉 차트 아래에 "공시 판독값, 미대조"로 표시한다. Alpaca 분할과 비교하고, 차이 목록은 명령으로 내보낸다.
- **바뀌지 않은 것:** 가격, 백테스트, Agent는 이 값을 쓰지 않는다. 리플레이는 요청하지 않는다.
- **남은 일:** SEC 공유(2단계), 시세 이동(3단계), `identity/`(4단계).

## SIW Agent 실제 모의 서버 확인(ADR 0044) — 2026-11-03

- **통과:** 키움 모의 서버에서 무장 상태의 손절 청산, 킬 스위치를 켠 뒤의 손절 청산, 미체결 취소와 재판단. 끝난 뒤 포지션 0, 미체결 없음.
- **실패 1회:** 미체결 취소 1회차에서 주문 응답이 15초 안에 오지 않아 킬 스위치가 켜졌다. 원인은 모르고, 재시도에서는 재현되지 않았다.
- **결함 수정:** 미확인 주문 대조가 주문가와 시각도 비교한다. 실제 응답 유실 경우는 가짜 서버 시험으로만 확인했다.
- **미검증:** 익절·트레일링 청산, 정규장 밖 지정가 매도, 상주 실행기 프로세스 전체 경로.

## 캐시 불일치 처리(ADR 0002) — 2026-11-03

- **수정:** 캐시 조합에서 `available_at_utc`만 다르면 같은 봉으로 보고 가장 이른 시각을 쓴다. 값이 다르면 합치지 않고 그 범위를 통째로 다시 받는다.
- **화면:** 프리마켓 요청이 일부 세션만 실패하면 나머지는 보여 주고 실패 수를 적는다. 전부 실패해야 오류로 표시한다.

## SEC 원문 공유(ADR 0046 2단계) — 2026-11-03

- **SIW 쪽 완료:** `STOCK_SHARED_DATA`가 있으면 SEC 요청이 분석기의 잠금 방식으로 간격을 맞추고, 응답을 `sec/`에 함께 둔다. 첫 관측 시각은 SIW의 것을 그대로 쓴다.
- **남은 일:** 분석기의 캐시 경로 설정과 0.2초 변경, 1.1GB 복사는 분석기 세션이 한다. 그전까지 합계 제한은 지켜지지 않는다.

## 차트의 분할·병합 표식(ADR 0046) — 2026-11-04

- **추가:** 미국 차트에 분할·병합을 그날 봉 위 표식으로 보인다(`분할 10:1`, `병합 1:15`). 출처는 Alpaca 기업 행위와 분석기의 확정 공시 판독값이다. 둘이 다르면 다른 색으로 표시한다.
- **한계:** Alpaca는 확인한 종목에서 2020년쯤 이전 분할을 알려 주지 않는다. 리플레이에서는 표시하지 않는다.
- **확인:** 실제 NVDA 일봉에서 2024-06-10 `분할 10:1` 표식을 브라우저로 확인했다.

## 새 프로필의 기본 종목 — 2026-11-04

- **문제:** Alpaca 환경의 새 프로필이 합성 종목 SYNTH로 시작해 첫 화면이 "제공하지 않는 종목" 오류였다.
- **수정:** 아무도 바꾸지 않은 기본 배치가 SYNTH를 가리키고 공급업체가 SYNTH를 제공하지 않으면, 제공 목록의 첫 종목(Alpaca에서는 SPY)으로 시작한다. 사용자가 바꾼 배치는 그대로 두고, 제공하지 않는 종목이면 지금처럼 안내한다.
- **확인:** 빈 저장소의 브라우저에서 실제 Alpaca SPY 5분봉으로 시작하는 것을 확인했다.

## 오늘 차트의 진행 중 데이마켓(ADR 0030) — 2026-11-04

- **문제:** 뉴욕 20:00에 시작한 데이마켓은 다음 거래일에 속해, 앱이 여는 오늘 날짜 차트에는 뉴욕 자정(한국 14:00)까지 나오지 않았다.
- **수정:** 뉴욕 20:00 이후 오늘 날짜 차트는 다음 날짜의 데이마켓도 요청한다. 다른 날짜와 리플레이는 그대로다.
- **확인:** 실제 Alpaca BOATS 요청에서 다음 날짜까지 받으면 진행 중 봉(UTC 03:35)까지 왔다. 화면은 사용자 앱이 포트를 쓰고 있어 브라우저로 보지 않았다.

## 이전 봉 불러오기를 스페이스 키로 — 2026-11-04

- **사용자 요청:** 스크롤이나 축소로 첫 봉 너머에 닿으면 이전 봉을 불러오던 동작을 없애고, 차트를 클릭해 활성화한 상태에서 스페이스 키를 누를 때 불러온다.
- **동작:** 차트를 클릭하면 그 차트가 포커스를 받고, 스페이스 키는 그 차트에서만 이전 봉을 요청한다. 입력칸, 버튼, 선택 상자처럼 스페이스를 쓰는 요소에 포커스가 있으면 요청하지 않는다. 키를 누르고 있거나 다른 키와 함께 누를 때, 한글 조합 중일 때, 리플레이 중에도 요청하지 않는다. "◀ 이전 봉" 버튼은 그대로다.
- **확인:** 브라우저의 실제 NVDA 일봉에서 차트를 클릭하고 스페이스를 누르면 이전 일봉 요청이 한 번 나갔다. 거래일 입력칸에서 스페이스를 누르거나 차트에서 휠을 굴릴 때는 요청이 없었다.

## 실계좌 단계 2 L1·L2(ADR 0047) — 2026-11-04

- **사용자 결정:** "1부터 시작해줘. 그리고 2까지 진행." 시험은 "$100로 1주"다. 보호 청산도 승인하고, 하루 2건, 승인 60초, 실전 키 "Kiwoom1"을 쓴다.
- **추가:**
  - `services/live_trading/`: 실전 도메인 전용 클라이언트, 키움 실계좌 adapter, 원장 `live_orders.sqlite3`, 승인 대기 실행기와 상주 프로세스.
  - API `/v1/live/*`: 승인 대기 주문의 승인·거절 포함.
  - SIW Agent "실계좌" 탭과 실계좌 실행기 사용자 서비스(`com.pensivetraveler.siw.agent.live-runner`).
- **판단 코드:** 모의 실행기를 그대로 쓴다. 한도·킬 스위치를 통과한 주문은 보내지 않고 기다리며, 사용자가 승인하면 다음 주기에 다시 검사한 뒤 보낸다. 60초 안에 승인하지 않으면 만료된다.
- **한도:** 달러 한도(`max_order_amount_usd`)와 하루 주문 수가 실계좌 승인에 필수다. 달러 한도는 모의 승인에는 값을 넣을 때만 들어가므로, 기존 모의 승인 ID는 그대로다.
- **분리:**
  - 원장 파일이 다르다. 저장소는 다른 환경의 문서를 거부한다.
  - 실전 host 문자열은 `services/live_trading/client.py` 한 곳에만 있고, 시험으로 확인한다.
  - Research 빌드에는 `/v1/live/`가 없어야 한다(`verify.sh`).
  - 실계좌 실행기가 무장된 동안 같은 키움 키의 조회 동기화는 409로 거절한다.
- **확인:** 가짜 키움 서버로만 확인했다. 실계좌 도메인으로는 아무것도 보내지 않았다.
- **남은 일(L3):** 같은 날 모의 확인 뒤, 사용자가 SIW Agent에서 직접 실행 승인·무장하고 첫 주문도 직접 승인한다. 실전 서버 응답 형식, 체결 시각, 호출 한도는 그때 처음 확인된다.
- **테스트 전략:** 같은 날 저장한 `strategy-0a1868c8e441` v1 "1주 기능 시험(SMA5 돌파·보호 청산)".
  - 규칙: 정규장 09:45~15:30 1분봉 종가가 SMA5를 위로 넘으면 1주 매수한다. 15:45 이후 청산하고, 손절 0.3%, 익절 0.2%, 트레일링 0.15%를 둔다.
  - AAPL 2026-10-27~11-03 백테스트: 157회 매매, 청산 사유는 트레일링 119건·익절 38건.
  - 기능 확인용이고 수익을 기대하는 전략이 아니다.

## 토스 주식 랭킹 패널(ADR 0049) — 2026-11-04

- **추가:** SIW Research 오른쪽 레일에 "랭킹" 패널. 거래대금·거래량 상위, 급상승·급하락, 토스증권 거래대금·거래량 상위(미국·국내, 기간 실시간~1년)와 국내 투자자별 순매수·순매도(외국인·기관·개인)를 고른다. 종목을 누르면 검색 결과처럼 관심종목에 더하고 활성 차트에 연다.
- **백엔드:** `GET /v1/rankings`가 `stock_rankings_response` 계약으로 읽는다. 값은 토스가 보낸 문자열 그대로이고 저장하지 않는다. 종목 listing은 이미 받아 둔 종목 목록과 설정된 종목에서만 찾는다. 토스 허용 목록에 `/api/v1/rankings/investor-trading`(공식 명세 1.2.28 신규, RANKING 그룹)을 더했다.
- **명세와 실제의 구분:** 종류·파라미터·응답 필드는 2026-11-04 공식 명세 1.2.28에서 확인했다. 실계좌 응답은 아직 보지 않았다(미검증). 미국 우선주·클래스 주식의 토스 표기와 Alpaca 표기 차이도 미확인이다.
- **확인:** 단위 테스트(명세 예시 응답)와 Workspace UI 테스트. 브라우저 미리보기는 로컬 가짜 토스 서버로 확인했다(실제 토스 키 미사용).

## 키움 조건검색 연결(ADR 0048) — 2026-11-04

- **추가:** 연결한 키움 미국주식 조건식 3개(`SIW_전일신고거래량`, `SIW_당일급등주`, `SIW_전일급등주`)를 읽고(`GET /v1/screeners/kiwoom/us/conditions`), 하나를 1회 검색한다(`POST /v1/screeners/kiwoom/us/conditions/run?name=`). 리서치 앱 오른쪽 "조건검색" 패널에 조건식마다 버튼이 있고, 앱이 아는 티커는 클릭하면 활성 차트에 열린다. 다른 조건식은 보이지도 실행되지도 않는다.
- **이름으로 연결:** 영웅문Global에 조건식 3개를 맨 앞에 추가하자 기존 조건식의 일련번호가 모두 4씩 밀렸다(정규장거래량 42 → 46). 그래서 일련번호는 저장하지 않고 검색할 때마다 이름으로 찾는다. 같은 이름이 둘이면 실행하지 않고, 저장되지 않은 이름은 화면에 알린다.
- **안전:** 키움 WebSocket은 한 번 부를 때마다 로그인하고 닫는다. 보낼 수 있는 메시지는 `LOGIN`, `PING` 응답, `GCNSRLST`, `GCNSRREQ`(조회타입 0)뿐이다. 결과는 저장하지 않고 리플레이·백테스트·Agent에 쓰지 않는다. 키움은 값의 시점을 알려 주지 않는다.
- **확인:** 사용자 실계좌 키로 실제 호출했다. 처음에 조건식 77개를 읽었고, 42번(10종목)과 1번(6종목)을 검색했다. 세 조건식을 추가한 뒤에는 SIW_전일신고거래량 2종목, SIW_당일급등주 40종목, SIW_전일급등주 33종목이 모두 한 쪽에 왔다. 브라우저에서 42번을 검색해 ACB를 클릭하면 Alpaca 차트로 열렸고, 마지막 가격 5.16이 키움 값과 같았다.
- **남은 일:** 실시간 편입·이탈(`usa20290`), 국내 조건식(`ka10171`~`ka10174`), 20쪽을 넘는 결과는 실제로 확인하지 못했다. 20쪽을 넘으면 목록이 잘렸다고 표시한다.

## 다른 로컬 도구용 시세 명령(ADR 0050) — 2026-11-04

- **요청:** 주식 희석 분석기 `[요청 #stock-quote-1]`. Price Map에 쓸 현재가, 정규장 종가, 오늘 거래량, ADV를 SIW에서 받는다(사용자 결정).
- **추가:** `scripts/siw-quote quote --ticker T [--as-of D] [--adv-days N]`가 `services/market_data/quote.py`를 실행해 JSON 하나를 낸다. Alpaca adapter에 원본 봉을 그대로 읽는 `stock_bars`를 더했다.
- **확인:**
  - 가짜 봉 시험 9개.
  - 실제 Alpaca 조회 2026-11-04 장전: TCRT(현재), AAPL `--as-of 2026-10-30`, 없는 종목 ZZZZQX(종료 코드 3).
- **미확인:**
  - Alpaca 1분봉 합과 일봉 거래량이 왜 다른지(일봉에 장외 거래 포함 여부).
  - Alpaca 시장 데이터 약관 원문.

## SIW_당일급등주 실시간 기록(ADR 0051) — 2026-11-05

- **요청:** SIW_당일급등주 목록을 프리마켓부터 애프터마켓 끝까지 저장한다. 처음에는 5분 간격 조회였으나 사용자가 실시간 조건검색으로 정했다.
- **추가:** `uv run python -m services.collector watch-condition [--name N] --data-dir D`가 미국 세션마다 뉴욕 04:00–20:00(조기 폐장일 17:00, 휴장일 제외)에 키움 실시간 조건검색(`usa20290`)을 구독한다. 첫 목록과 편입·이탈 이벤트를 SIW가 받은 시각과 함께 `screeners/kiwoom_condition_watch.sqlite3`에 덧붙인다. 창이 닫히거나 멈추면 `GCNSRCLR`로 해제하고 닫는다. 연결이 끊기거나 1분 동안 아무 메시지가 없으면 5초부터 최대 5분 간격으로 다시 연결한다. `export-condition --date YYYY-MM-DD`가 그날 기록을 JSON으로 낸다.
- **안전:** 보낼 수 있는 메시지에 `GCNSRREQ`(조회타입 1)와 `GCNSRCLR`만 더했다. 기록은 키움이 알려 준 내용의 로그이며 리플레이·백테스트·Agent는 읽지 않는다. 끝이 기록되지 않은 구독은 다음에 열 때 `interrupted`로 닫아 공백을 숨기지 않는다.
- **확인:** 가짜 WebSocket 시험(구독·이벤트·해제·침묵·끊김·허용 목록, 저장·내보내기·중단 기록, 창 계산(주말·추수감사절·조기 폐장), 재시도 간격, CLI). 실계좌 키로 읽기 전용 구독을 열어 첫 목록 38종목, 10초마다 PING, 해제 응답을 확인했다(2026-11-05 15:08 KST).
- **실제 실행(2026-11-05 15:51–18:51 KST):** 15:51에 연 구독은 18:40까지 연결은 살아 있었지만 이벤트가 한 건도 없었다. 같은 시각 1회 검색 결과는 38종목에서 6종목으로 바뀌어 있었다(37종목 이탈, 5종목 편입, 모두 알림 없음). 18:41에 새로 연 구독은 2분 동안 이벤트 18건을 받았다. 필드 `20`은 서울 시각 `HHMMSS`, `841`은 조건식 번호였다. 구독 중 두 번째 연결로 1회 검색을 하자 첫 연결이 닫혔다.
- **보강(같은 날):** 구독을 30분마다 새로 연다(`renewed`). 창의 첫 구독은 프리마켓 개장 1분 뒤에 연다. 내보내기의 `differs_from_previous`가 새 목록과 직전 구독이 끝난 상태의 차이, 곧 이벤트로 오지 않은 변화를 보여 준다.
- **미확인:** 개장 전에 연 구독이 왜 침묵했는지, 정규장 개장 등 다른 시점에도 침묵하는지, 개장 1분 뒤 연 구독이 새 날의 이벤트를 받는지, `907`의 뜻, 100종목 상한이 실시간 목록에도 걸리는지, 미니PC 등 상시 실행 환경.

## 종목 검색 첫 대기 없애기(ADR 0016 보강) — 2026-11-05

- **문제:** 종목 목록이 하루 지나면 그날 첫 검색이 새 목록을 받을 때까지 약 7초 기다렸다(Alpaca 목록 2.5초, 토스 미국 종목 한글 이름 2.4초, 토스 국내 종목 2.0초를 차례로). 평소 검색의 서버 응답은 0.04~0.06초였다.
- **변경:** `SymbolDirectory`가 저장된 사본이 있으면 바로 답하고(`stale` 표시), 새 목록은 백그라운드 스레드 하나가 받는다. 목록과 한글 이름은 동시에 받는다. 사본이 전혀 없을 때만 검색이 기다린다. 실패하면 5분 뒤 다시 시도하는 규칙은 그대로다.
- **확인:**
  - 시험: 오래된 사본이 즉시 답하고 갱신은 한 번만 예약되는지, 목록과 한글 이름을 동시에 받는지.
  - 실제 키(2026-11-05): 이틀 지난 사본으로 첫 검색 0.09초, 백그라운드 갱신 2.6초.
- **미확인:** 실행 중인 API는 다시 시작하지 않았다. 다시 시작한 뒤부터 적용된다.

## 당일 후보 스크리닝 S1(ADR 0052) — 2026-11-09

- **사용자 결정:** "S1부터 진행", 뉴스·다크풀은 별도 세션, 희석은 "주식 희석 분석기" 세션과 협업. 뉴스(B)와 장외 체결(D) 세션을 시작했고, 희석 분석기 세션에 `[요청 #SIW-screen-1]`을 보냈다(회신 대기).
- **추가:** 조건검색 기록(ADR 0051)을 읽기 전용으로 읽는 후보 목록, 저장한 규칙 전략의 확정 일봉 진입조건 검사(A), `screening.sqlite3`, `/v1/screening/*`, 계약 `screening_candidates`·`screening_check`, Research "오늘의 후보" 패널.
- **확인:** `tests/screening/test_screening.py`(기록 읽기·쓰지 않음·cutoff·재구독 목록, 진입조건 값·시간대 조건 거부, 경로), `CandidatesPanel.test.tsx`.
- **미확인:** 실제 조건검색 기록으로 본 후보 목록(기록기는 2026-11-09 18:01 KST부터 첫 기록), 실제 Alpaca 일봉으로 돌린 검사, 실행 중인 API·앱에서의 화면.

## 당일 후보 스크리닝 C 희석 공급(ADR 0052) — 2026-11-09

- **사용자 확정:** 후보 전부는 규칙만, LLM은 고른 2~3종목만, 이름 "희석 공급 가격대"(분석기 세션 회신 `#SIW-screen-1` 권고).
- **추가:** `services/screening/dilution.py`, `POST /v1/screening/checks/dilution`, `POST /v1/screening/checks/{id}/refresh`, "오늘의 후보" 패널의 희석 공급 열과 상세.
- **확인:** `tests/screening/test_dilution.py`(가짜 분석기: 완료·불완전·대기 후 다시 확인·서비스 꺼짐·차단/미지원, 이 컴퓨터 주소만), `CandidatesPanel.test.tsx` 희석 시험.
- **실제 서비스:** 2026-11-09 LABT 규칙만 요청은 분석기 작업자의 "엔진 파일 바뀜, 작업자 재시작 필요"로 실패, SIW는 `error`로 기록. 재시작 뒤 성공 경로는 미확인.

## 당일 후보 스크리닝 B — 뉴스 재료(ADR 0052 S4) — 2026-11-09

- **요청:** 조건검색 후보를 거르는 네 검사 중 B(뉴스 재료)를 별도 세션에서 개발. 2026-11-09 사용자 결정.
- **확인:** Keys 화면의 첫 Alpaca 키로 `GET /v1beta1/news` 읽기 전용 2회, HTTP 200, 한도 헤더 10000/분. Alpaca 약관은 개인·비상업 용도, 게시·배포 금지. 자세한 내용과 미확인은 ADR 0052 §3.
- **추가:** `services/public_sources/alpaca_news.py`(Alpaca News adapter, `include_content=false`, 본문·이미지 저장 안 함, `public_sources.sqlite3`에 판 누적), `services/screening/news_rules.py`(낱말 규칙 `news-rules-1`), `services/screening/news.py`(`news_check`), `POST /v1/screening/checks/news`(`services/api/screening_news_routes.py`, body `{symbol, session_date?, lookback_hours?}`). 결과는 S1의 `screening_check`(`check: "news"`)로 `screening.sqlite3`에 덧붙인다. 상태는 `material`·`no_material`·`no_data`·`unsupported`·`error`(사유는 `result.reason`). `PublicSources.alpaca_news()`가 첫 활성 Alpaca 키를 쓴다.
- **안 한 것:** "오늘의 후보" 패널의 뉴스 열(S1이 붙임), LLM 분류(모델 배정 상담 전), 재료별 조건 조정 표(S5), 실시간 뉴스 WebSocket.
- **시험:** `tests/screening/test_news_check.py`(`httpx.MockTransport`만, 지어낸 기사): 요청 인자·키 헤더, 본문 미저장, 쪽 넘김, 재다운로드 규칙, cutoff 뒤 기사 제외, 판 누적과 cutoff 시점 판 선택, 수정본 표시, 키 없음·403·오프라인 캐시, 국내 종목, 봉투 계약 검증, 규칙 분류, 경로(저장·지난 세션 cutoff·잘못된 종목·날짜).
- **미확인:** 뉴스 포함 요금제, 뉴스 전용 과거 기간·한도, `created_at`이 게시 시각인지, 수정 때 `updated_at` 변화, Benzinga 별도 조건, 낱말 목록의 실제 적중률(실제 급등주 기사로 재 보지 않았다).
- **추가(같은 날, 사용자 결정 "MarketNewsAPI, Finnhub 모두 사용"):** 원본 보도자료를 모으려고 두 공급원을 별도 출처로 붙였다. `services/public_sources/marketnews.py`(보도자료 본문 보관, 비미국 거래소 전용 기사 제외, 무료 지연 경고), `services/public_sources/finnhub_news.py`(날짜 단위 조회, cutoff는 받은 뒤 적용), 공통 틀 `news_common.py`, Keys 화면 항목 `marketnewsapi`·`finnhub`(키 공급자 계약 갱신), `PublicSourceCache.delete_source`(Finnhub 구독 종료 시 삭제 의무). 뉴스 검사는 세 출처를 모두 읽고 출처별 상태(`result.feeds`)를 적으며, 같은 제목은 `same_headline_as`로만 가리킨다. 시험 `tests/screening/test_news_feeds.py`.
- **미확인(두 공급원):** 키 발급 전이라 실제 호출 없음. 응답 모양·소형주 적중·Finnhub 날짜의 시간대·쪽 넘김 상한·MarketNewsAPI 거래소 코드 목록. `screening.sqlite3` 결과 문서 안 Finnhub 제목 삭제 방법.

## 장외 체결 가격대 검사(ADR 0052 D, S2) — 2026-11-09

- **요청:** ADR 0052의 D("다크풀 분석")를 별도 세션이 개발한다(2026-11-09 사용자 결정). FINRA 주간 자료는 가격이 없어 Alpaca SIP 장외 체결로 대신한다.
- **추가:** Alpaca adapter에 `trade_pages`(`GET /v2/stocks/{symbol}/trades`, 쪽 단위). `services/screening/off_exchange.py`의 `off_exchange_check`가 cutoff 전 최근 N세션(기본 5) 거래소 코드 `D` 체결의 가격대별 거래량, 봉우리 가격대(지지·저항 후보), 장외 비중을 낸다. S1의 `screening_check`(`check: "off_exchange"`, `result`는 `ScreeningOffExchangeResult`)로 `POST /v1/screening/checks/off_exchange`가 저장한다. 이름은 "장외 체결(TRF 보고)". 명령 `uv run python -m services.screening.off_exchange SYMBOL [--cutoff …]`(저장하지 않음).
- **확인:**
  - 거래소·조건 코드: Alpaca 메타 엔드포인트(실제 키, 2026-11-09). `D` = "FINRA ADF". 자료량과 `D` 비중은 ADR 0052 D 절 표.
  - 시험 21개(`tests/screening/test_off_exchange.py`·`test_off_exchange_api.py`, `httpx.MockTransport`), 계약 fixture 유효·무효 각 1개.
  - 실제 실행: STAK cutoff 2026-11-06T15:00Z → 5세션 9쪽, `ok`. AAPL cutoff 2026-11-06T21:00Z → 처음 상한(150쪽·90초)에서 1세션 84.6초. 화면 타임아웃 때문에 40초·80쪽으로 낮춘 뒤 71쪽·38.6초, 1세션, `incomplete`.
- **미확인:** TRF 보고분이 `D`에 모두 들어 있는지(거래량 비중으로 추정), `t`가 어느 시각인지, 패널 D 열·차트 겹쳐 그리기(S1 쪽), 결과 캐시, 엔드포인트의 실제 키 실행(명령으로만 실행해 봄). 대형주는 40초 상한에서 5세션을 다 못 읽는다(가장 최근 세션만, 다 못 읽으면 `truncated`).

## 스크리닝 B 카드에 NIR 요약(ADR 0052 §3) — 2026-11-10

- **사용자 결정:** 검사 B 카드에 news-analysis 서비스의 LLM 판단(NIR) 요약을 추론 표시와 함께 보이고, 없으면 "규칙 결과만"으로 표시한다. 대기 시간도 조정한다.
- **변경:** `summary()`가 `result.nir`(label `INFERENCE`, state·reason·rules_only·model, 기사별 요약 최대 5건)를 만든다. 검사 판 `screening-news-3`. 대기 15초 → 45초(넘으면 지금처럼 `pending`, refresh로 다시 봄). `versions`에 `nir_prompt_version`·`nir_model`. 카드(`CandidatesPanel` `NirDigest`)는 추론 안내문과 함께 요약을 보이고, 서비스 범주 여덟 개 모두에 이름을 붙인다.
- **시험:** `tests/screening/test_news_service.py`(요약·규칙 결과만·판 기록), `CandidatesPanel.test.tsx`(추론 표시·검증 실패 표시·규칙 결과만·not_needed). 기사는 모두 지어낸 것.
- **남은 위험:** 실제 서비스와 이어 카드 화면을 눈으로 확인하지 않음(미실행). LLM이 걸리면 45초 안에 못 끝나 `pending`이 될 수 있음.

## 스크리닝 B를 news-analysis 서비스로 옮김(ADR 0052 §3) — 2026-11-09

- **사용자 결정:** "뉴스 수집, 개별 뉴스 분석, 개별 종목의 뉴스 사이클 분석은 각각 별도의 모듈"이고, 셋을 별도 프로젝트·서비스(`~/Trading/news-analysis`, `127.0.0.1:8776`, `news-contract-v1`)에 둔다.
- **변경:** 검사 B는 서비스 클라이언트(`services/screening/news_service.py`)로 바뀌었다. 서비스에 요청한 뒤 15초까지 기다리고, 꺼져 있거나 덜 끝났으면 `pending`이다. `POST /v1/screening/checks/news/{check_id}/refresh`로 같은 cutoff에서 다시 본다. 서비스 결과는 원문 그대로 `result.news_check`에 둔다. SIW 안의 뉴스 수집·규칙 코드와 Keys 화면의 MarketNewsAPI·Finnhub 항목은 지웠다(등록 키 없음).
- **시험:** `tests/screening/test_news_service.py`(가짜 서비스: 완료·대기·실패·꺼짐·다른 계약, 경로·새로 보기). 시험 표본은 서비스 JSON Schema(`news-check-v1.json`, news-analysis 143e9b0)로 한 번 검증했다(오류 0).
- **미확인:** 실제 서비스를 띄워 SIW에서 부른 확인. 서비스 키 등록. 패널의 뉴스 열(S1).

## 장외 체결 가격 구조 모델(ADR 0053) — 2026-11-09

- **요청:** 장외 체결·희석 데이터를 토대로 한 스트레스 모델(2026-11-09 사용자 결정). 다크풀 쪽 설계안은 `~/Trading/darkpool-analysis` 스트레스 모델 v2. 사용자 결정: Alpaca SIP 체결로 이식, 승인 절차까지 이식, 화면 이름 "장외 체결 가격 구조", 20세션과 세션별 캐시, 연구 점수는 등록부에만 기록.
- **추가:** `services/screening/structure/`(세션 가격대 캐시 `sessions.py`, Decimal 모델 `model.py`, 불변 등록부 `registry.py`, 사후 판정·walk-forward 평가·shadow audit `evaluation.py`, 카드 검사 `check.py`, 연결·명령 `service.py`, 연구 기준 parameter·판정 기준·평가 계획 예시 `config/`). `POST /v1/screening/checks/off_exchange_structure`(`services/api/screening_structure_routes.py`), `screening_check.check`에 `off_exchange_structure`, 계약 `ScreeningOffExchangeStructureResult`. 저장은 `SIW_DATA_DIR/screening_structure.sqlite3`(캐시·등록부)와 `screening.sqlite3`(카드).
- **확인:** `tests/screening/test_structure_model.py`(gate·연구 점수 분리·결정론·세션 부족은 UNKNOWN·분할·기준 가격 누출·sub-penny), `test_structure_registry.py`(세션 읽기·캐시 해시·등록부 불변·승인 증거·사후 판정 원래 구간·label 시각·walk-forward split·shadow 20세션), `test_structure_api.py`(저장·연구 점수 미노출·분할 차단·대기 후 이어 받기·계약 거절), 계약 fixture 유효·무효 각 1개.
- **미확인:** 실제 Alpaca 키로 20세션 받기, Alpaca 일봉이 정규장만인지, 실제 평가 데이터셋과 승인. 패널 "가격 구조" 열은 S1 세션이 붙인다([회신 #SIW-stress-1]). 희석 스트레스 설계안은 아직 받지 않았다.

## 오늘의 후보 패널에 B·C·D·가격 구조 열과 차트 표시(ADR 0052 §7) — 2026-11-09

- **변경:** 뉴스·장외 체결·가격 구조 열과 펼쳐 보기, 검사 결과 가격선을 차트에 그리기(기본 꺼짐), 희석 0개 = "모름" 문구. 후보 목록 계약에 `off_exchange_structure` 추가(빠져 있어 조회가 실패하던 버그).
- **검증:** `./scripts/verify.sh` 통과(pytest 1259, Vitest 410). 새 UI 테스트 2개, 새 계약 시험 1개(고치기 전 실패 확인).
- **미확인:** 실제 API·데스크톱 앱에서 열과 차트 선 확인(SIW API 재시작 필요), 분할 조정 차트에서 희석 가격선 위치.

## 하루 내 모멘텀 종목 수집(ADR 0055, ADR 0054 U0) — 2026-11-09

- **사용자 결정:** 범위 제안을 "제안대로 구현"으로 승인(모멘텀 = 편입 자체, Alpaca 1분봉으로 편입 시점 수치, 조건식 내용은 미확인으로 둠).
- **추가:** 후보 문서에 `selection_noon_utc`, `watch_coverage.gaps`, 종목별 `first_seen_how`·`entered_after_utc`·`enter_count`·`seconds_in_list`, `checks.momentum.summary`. `GET /v1/screening/candidates?as_of=`. 검사 `POST /v1/screening/checks/momentum`(`services/screening/momentum.py`, 계약 `ScreeningMomentumResult`). 패널에 빈틈 줄, 시각 모름 표시, 편입 횟수·머문 시간 열, 편입 시점(Alpaca) 열과 자세히, 정오 전환.
- **확인:** `tests/screening/test_momentum.py`(빈틈·끝 없는 구독·편입 시각 종류·깜빡임·닫힌 봉만·incomplete·경로·정오 자르기), 패널 테스트 1개. 실제 기록 복사본과 사용자 Alpaca 키로 오늘 20종목 `ok`(ADR 0055 "실제 확인").
- **발견:** 기록기가 2026-11-09 08:40 ET에 `stopped`로 끝나 정규장 편입이 기록되지 않았다. 편입 때 전일 종가보다 낮았던 종목 3개(HRTX·CDT·SDA): 조건식이 전일 대비 상승률이 아닐 수 있다.
- **미확인:** 조건식의 실제 조건, 실제 API·데스크톱 앱에서 새 열 확인(SIW API 재시작 필요).

## 장외 체결 D 확장: 닫힌 20세션 + 오늘(ADR 0052 §5) — 2026-11-10

- **사용자 결정:** 가격 구조 모델의 세션 캐시와 백그라운드 읽기를 같이 쓴다, 닫힌 20세션 + 오늘, 동시 4개, 장 마감 뒤 후보 미리 받기도 이번에(mondash -81 닫음).
- **실측(읽기 전용, 동시 5개):** STAK 21세션 15.4초·0.61MB, AAPL 10세션 106.0초·8.28MB, 요청 한도 분당 10,000건. 자세한 표는 ADR 0052 §5 "D 확장".
- **변경:** D(`off-exchange-check-2`)가 닫힌 세션을 `screening_structure.sqlite3`의 `session_levels`(`structure-session-levels-2`)에서 읽고 오늘만 직접 읽는다. 다 못 받았으면 `pending`과 `progress`, 같은 POST로 이어 보기. 요청에 `sessions`(1~20). `SessionFiller`가 동시 4개·화면 우선 큐. 장 마감 뒤 미리 받기 `services/api/screening_prefetch.py`(`SIW_SCREENING_PREFETCH=0`이면 끔). 패널에 "장외 체결 거래일"(5·10·20), D 대기 결과는 같은 POST로 다시 보기. 공통 체결 조건 상수는 `services/screening/trade_conditions.py`.
- **시험:** `tests/screening/test_off_exchange.py`(캐시 세션·다시 안 받기·대기·한도로 끊긴 닫힌 세션·오늘 자르기), `test_off_exchange_api.py`(세션 수 요청), 새 `test_session_filler.py`(동시 읽기·화면 우선·미리 받기 한 번·공개 지연 전에는 전날), 패널 테스트 1개, 계약 fixture 갱신.
- **미확인:** 실제 앱에서 D 카드·미리 받기 확인(SIW API 재시작 필요), 동시 4개의 실제 시간(측정은 5개), 대형주 하루 131쪽보다 큰 날의 세션당 상한(400쪽·300초) 여유.

## 종목 선정 7단계 흐름 확정(ADR 0057) — 2026-11-12

- **사용자 결정:** 1 모멘텀 수집 → 2 재료 영향력(NIR, 저영향이면 그날 제외) → 3 실시간 수급(스크립트, 지금 시점만 제외) → 4 희석·장외 체결·공매도 정보(LLM 없음) → 5 차트 모니터링·가격대 → 6 전략 틀에 진입·청산 가격대 → 7 SIW Agent 키움 모의투자 자동 실행. 사용자는 흐름만 확정하고 종목을 고르지 않는다. 주 1회 희석 LLM 검수. 움직임 분류·피보나치·진입조건 A 폐기. ADR 0054의 흐름 부분과 0052의 "사용자가 고른 종목"을 대체.
- **변경:** 문서만(ADR 0057 추가, 0052·0054·0055 상태 문구, ADR 목록). 코드 변경 없음.
- **별도 논의:** 저영향 재료 목록, 5단계 가격대 규칙과 "보수적" 방식, 6단계 전략 틀, 실계좌 무인 실행(ADR 0047 변경).
- **미확인:** 3단계 halt 감지 방법, `SIW_당일급등주` 조건식 내용.

## 3단계 실시간 수급 감시(ADR 0057 U-a) — 2026-11-12

- **추가:** `services/screening/flow_watch.py`(분마다 거꾸로 센 유동성 4/5·변동성 3/20, 빈 분은 미달, halt 중 빈 분은 창에서 뺌, 호가 단위 $1 경계), `services/screening/halts.py`(SIP 상태 메시지 → halt 구간), `GET /v1/screening/flow`(`services/api/screening_flow_routes.py`, 계약 `screening_flow_watch`), '오늘의 후보' 패널 "지금 수급(3단계)" 열. 주문 기능 없음, 상태 값만.
- **halt 감지 확인:** Alpaca SIP `statuses` 채널을 이 계정에서 받는 것을 실측(CTA halt가 5초마다 반복). 과거 halt REST는 문서에 없다. 기록기는 만들지 않았다(사용자 결정 대기). 그동안 halt 중 빈 분도 미달로 센다고 경고한다.
- **시험:** `tests/screening/test_flow_watch.py` 26개(빈 분, halt, $1 호가 경계, 창 경계, 재진입, 미래 데이터 없음, 상태 메시지 구간, 경로), 패널 테스트 1개.
- **실제 확인:** 사용자 Alpaca 키와 조건 기록 복사본으로 오늘 후보 12개 `ok`(대상 9, 제외 3).
- **미확인:** halt 기록기, U-b 연결, 판정 시점 여유 20초, 실제 앱에서 열 확인(SIW API 재시작 필요), "장 마감"이 정규장 마감인지 애프터마켓 끝인지.

## halt 기록기(ADR 0057 §3) — 2026-11-13

- **추가:** `siw-collector watch-halts`(`services/collector/halt_watch.py`)가 미국 세션마다 뉴욕 03:58–20:00에 Alpaca SIP `statuses`를 전 종목 구독해 `screeners/sip_status_watch.sqlite3`에 연결(`listens`, 30초 하트비트)과 상태 변화(`status_changes`, 반복은 횟수만)를 덧붙인다. `export-halts --date`로 읽는다. `services/screening/halts.py`의 `recorded_halts`가 판정 시각까지 받은 것만으로 halt 구간과 듣지 않은 구간(`gaps`)을 만들고, `GET /v1/screening/flow`가 이를 기본으로 쓴다.
- **시험:** `tests/collector/test_halt_watch.py` 10개(반복 횟수, `interrupted` 닫기, 가짜 연결 기록·비밀값 미저장, 402 중단·406 재시도·연결 실패, 창 경계·휴장일, 대기, 기록 없음, 구간·빈 구간·미래 데이터 없음, 연결이 바뀔 때 CTA/UTP, 읽기 전용), 경로 테스트 1개(기록된 halt로 `halted`).
- **실제 확인:** 02:10 ET 40초 연결(임시 저장소): 인증·구독·하트비트·정상 종료 기록, 상태 메시지 없음(장 전), 저장소에 키 없음.
- **미확인:** 장중 실제 halt 기록, UTP halt가 반복되는지, 반복 메시지의 `t`가 처음 halt 시각인지, LaunchAgent 설치(사용자 승인 필요).

## 기법 카드 평가 세트(ADR 0056 §5) — 2026-11-13

- **추가:** `services/technique_cards/` — 카드 strict JSON 스키마(`card_schema.py`, 모든 객체 `required`·`additionalProperties: false`), 인용 대조(`citations.py`, `[mm:ss]` 자막에서 인용 시각 줄 앞 1·뒤 2줄 안에 정규화한 인용문이 있는지, PDF 쪽 인용은 아직 실패 처리), 합성 자막 생성기(`synthetic.py`, 검증된 규칙 빌더 전략 → 같은 뜻 문장 템플릿·고정 모호 표현·규칙 불가 문장·잡담, 시각은 스크립트, LLM 없음), 채점(`scoring.py`, 필드 일치·지어낸 조건·잘못 둔 조건·인용 일치·모호한 점 재현율, 합격 기준 #SIW-lib-4), 추출 프롬프트(`prompt.py` v1), 명령(`python -m services.technique_cards.evalset synthetic|real|score`). 합성 명세 5건(`synthetic_specs.json`).
- **산출물(로컬, gitignore):** `data/technique_eval/synthetic/{evalset.json,smoke.json,answers.json}` — data public, maxTokens 8000, 1건짜리 `smoke.json`은 strict 스키마 HTTP 400 확인용.
- **시험:** `tests/technique_cards/test_technique_cards.py` 15개(스키마 strict·누락/추가 필드, 자막 파싱, 인용 창·실패, 합성 정답이 자기 자막과 인용·용어 일치, 같은 필드 조건끼리 섞이지 않음, 방향 반대 문장 불일치, 완벽 카드 합격, 지어낸·잘못 둔 조건·인용 실패, 평가 파일·리포트 채점, 실제 자료 목록). 전체 `pytest` 1328개 통과.
- **미확인:** 실제 모델 응답(게이트웨이 eval 전), strict 스키마가 공급자에서 400 없이 받아지는지, 실제 자료(영상 등록·정답 카드 작성 전), 용어 일치 방식이 모델의 다양한 표현에서 너무 엄하거나 느슨한지.
- **합성 평가(#SIW-lib-5, 2026-11-13):** 카드 스키마를 `$defs/$ref`로 바꿈(원래 스키마는 Anthropic이 grammar 크기로 400). 세 모델 모두 합격 기준 통과(지어낸 0·인용 100%·필드 100%, 모호 재현 sonnet 72.7%·haiku 90.9%·luna 100%), 그러나 기준 없는 말을 진입·청산에 넣음(잘못 둔 조건 sonnet 2·haiku 6·luna 9). 프롬프트 v2로 다시 평가 요청. 채점 결과 `data/technique_eval/synthetic/score-refschema.json`(로컬).
- **v2 합성 평가(#SIW-lib-6, 2026-11-13):** 합격 기준에 잘못 둔 조건 0건 추가, 모호/표현 불가는 정답 항목별 `accept`, 지표 기간만 빠진 조건은 '불완전'(지어낸 조건 아님). 결과: sonnet·luna 합격, haiku 지어낸 1건("진입 봉이 양봉이다", 허용 여부 #SIW-lib-7 질의). 잘못 둔 조건은 세 모델 모두 0(v1 2·9·6). 채점 `data/technique_eval/synthetic-v2/score.json`(로컬).
- **분할 허용·채점 규칙 고정(#SIW-lib-7, 2026-11-13):** 기준 없는 말에서 원문 낱말로 정의되는 부분만 떼어 낸 조건은, 남은 부분이 같은 인용으로 모호한 점에 있으면 맞음(없으면 불완전). `SCORING_RULES_VERSION = 1`로 고정 — 실제 자료는 이 규칙으로만 판정. v2 재채점: 세 모델 모두 합격(sonnet 불완전 1, haiku 분할 1).

## 2단계 저영향 재료 목록과 뉴스 두 결론(ADR 0057 보충) — 2026-11-14

- **사용자 결정:** 뉴스 분석은 "걸러야 할 재료인가"와 "급등의 명분을 제공하는가" 두 결론을 낸다. 저영향(그날 제외)은 공모 신청·발표(가격 무관)와 모든 상장 요건 회복·미달 통지(규칙), 소규모 매출 증가(NIR), 임상(시장 규모·시가총액 대비·p값, NIR 우선). 공모 완료와 역분할은 재료 있음. 그 밖의 기사는 NIR이 명분만 판단한다("뉴스 관련 규칙 정하기는 멈춰"). 명분 없음·재료 없음·재료 미확인은 보수적 전략.
- **변경:** 문서만(ADR 0057 2단계, ADR 목록). 코드 변경 없음.
- **구현 때 메울 차이:** 공모 기사는 news-analysis에서 범위 밖이라 NIR이 없고 신청·완료 구분 규칙이 없음, 실적 보도자료 문구 누락 가능, NIR 입력(시가총액·이전 매출·시장 규모·p값)과 두 결론 출력이 없음.

## 기법 카드 실제 자료 평가·채점 규칙 v2(ADR 0056 §5) — 2026-11-14

- **실제 자료:** 사용자가 영상 12개를 Commonplace로 등록(서명 3회), 도서관 CLI로 자막 hydrate, 정답 카드 12개(모델 결과 전에), 게이트웨이가 세 모델로 eval(maxTokens 16000). 자료·정답은 `data/technique_eval/real/`(로컬, gitignore).
- **추가:** `services/technique_cards/grounding.py`(숫자·숫자 낱말·지표 이름 근거 대조), 인용 ±15초 창(`citations.window_text`), 채점 규칙 v2(`SCORING_RULES_VERSION = 2`, v1은 `--rules 1`로 재현), 정답 `post_hoc` 항목과 `score --without-post-hoc`.
- **결과:** v1은 세 모델 모두 불합격이었으나 지어낸 조건 28건 중 원문에 없는 것 0건 → v2로 바꿈. 같은 리포트 참고 재채점: 지어낸 sonnet 2·luna 2·haiku 0, 필드 일치 (가) 89.3%·87.5%·85.7%, 모호 재현 82.1%·56.4%·82.1% — 확정에 쓰지 않음.
- **시험:** `tests/technique_cards` 24개(숫자 낱말·한국어 수사 오인 방지, 근거 대조, 15초 창, 문장 합치기, post_hoc).
- **미확인:** 새 실제 자료 4~6건으로 v2 확인(배정 확정 전), PDF 근거 대조(PDF 글자 추출 전).

## 구조화 기법 카드(ADR 0056 §5, 사용자 결정 (b)) — 2026-11-14

- **배경:** v2 확인용 새 자료 5건에서 세 모델 모두 필드 일치 61~71%로 불합격, 원인은 자유 문장 낱말 대조의 한계. 사용자가 카드 출력 구조화를 골랐다.
- **추가:** `services/technique_cards/structured_schema.py`(카드 스키마 v2, 조건 칸·숫자별 `value_citations`), `prompt.py` 프롬프트 v3(`structured_prompt`, 구간 표시), `structured_scoring.py`(채점 규칙 v3, 칸별 대조·숫자 근거), `evalset.py` `real --structured`(30분 넘는 자막은 약 20분 구간·30초 겹침으로 나눔, 출력 16000)와 `score --rules 3`(구간 합치기).
- **시험:** `tests/technique_cards/test_structured_cards.py` 6개(스키마 strict, 칸 대조·좌우 바꿈·일반 ma·기간 빠짐, 숫자별 인용, 텍스트 대조·잘못 둔 조건, 구간 나누기·합쳐 채점). `tests/technique_cards` 30개 통과.
- **미확인:** 구조화 스키마가 공급자에서 400 없이 받아지는지(haiku 1건 확인 전), 정답 17건 재작성, 세 모델 평가.

## 2단계 재료 판정(ADR 0057 U-b, SIW 몫) — 2026-11-14

- **추가:** `services/screening/material.py`(뉴스 검사의 `news_check.conclusions` → 통과·그날 제외·재료 미확인, 전략 보통·보수적, 기사별 근거 rules·nir·rules_fallback·상속 NIR), `services/screening/market_cap.py`(요청 `context`의 cutoff 시가총액 = Toss 발행주식수 × cutoff 전 마지막 확정 1분봉 종가, cutoff 뒤 값은 보내지 않음, 끝난 세션은 보내지 않음, 이전 매출은 출처 없어 안 보냄), `ScreeningStore.documents`. 검사 B 판 `screening-news-4`(`result.context_sent`·`context_note`).
- **3단계 연결:** `GET /v1/screening/flow`에서 그날 제외 종목은 `status: stage2_excluded`(봉 안 읽음), 나머지는 `result.stage2: passed`와 `stage2_detail`. `versions.stage2_rules`.
- **API·패널:** 후보 목록 `candidates[].stage2`(계약 `$defs/ScreeningStage2`), '오늘의 후보' "재료(2단계)" 열과 근거 표, 수급 열 "제외(2단계)". 뉴스 범주 이름에 공모 발표·공모 완료·자금 조달 발표 추가.
- **시험:** `tests/screening/test_material.py` 22개, `test_flow_watch.py` 경로 테스트 갱신, 패널 테스트 1개.
- **미확인:** 실제 서비스·Toss 키로 context를 넣은 검사, Toss 발행주식수의 갱신 시점. 뉴스 검사는 여전히 패널에서 돌린다(자동 실행 없음 — 돌리지 않은 종목은 재료 미확인으로 통과).

## 진입조건 A 제거(ADR 0057 구현 단위 4) — 2026-11-14

- **사용자 결정:** 제거(숨기지 않음).
- **변경:** `services/screening/entry.py`와 `POST /v1/screening/checks/entry` 삭제, `register_screening_routes`에서 `strategy`·`get_adjusted` 인자와 `saved_strategy` 삭제. '오늘의 후보' 패널에서 전략 선택·"모두 검사"·진입조건 열·A 상세, `ScreeningApi.runEntryCheck`, 쓰지 않는 번역 키 삭제. 계약 `screening_check`의 `check` 값 `entry`와 저장된 A 결과는 남긴다(덧붙이기만 하는 저장소, `GET /v1/screening/checks/{id}`로 읽힘). 패널은 저장된 A 결과를 보여 주지 않는다.
- **시험:** A 시험 4개를 지우고 "경로가 없다"(`test_entry_check_a_is_retired`)와 "패널에 A가 없다" 시험으로 바꿈.
- **미확인:** 실제 앱 화면(SIW API·앱 재시작 필요).

## 기법 카드 모델 배정 확정(ADR 0056 §5) — 2026-11-14

- **구조화 확인 평가(규칙 v3, 5건):** 네 모델 불합격 — sonnet 필드 73.8%·모호 81.8%·출력 잘림 0, luna 77.0%·68.2%·0, haiku·Carbon은 16000에서 잘림(3·2 case).
- **사용자 결정:** 카드 추출 `claude-sonnet-5.5`(max_tokens 16000), 대체 `gpt-6-luna`. 합격 기준 미달·상대 비교로 확정, 평가 반복 끝(local-ai-gateway `4d6b2f5`).
- **다음(L2):** 스크립트 검사(근거 없는 숫자·기준 없는 조건 표시, 확인 전 전략 변환 금지), 원문 시각과 카드 나란히 보기, 실패 재시도(sonnet → luna → 사용자), 건별 기록. L1(도서관 조회·캐시)은 도서관 M3·M4가 끝나 착수 가능.
- **변경:** 문서만(ADR 0056, 이 파일). 코드 변경 없음.

## 4단계 자동 실행(ADR 0057 U-c) — 2026-11-14

- **추가:** `services/api/screening_stage4.py`(`Stage4Runner`, 30초마다, 미국 세션 창 안에서만, `SIW_SCREENING_STAGE4=0`이면 끔). 2단계 통과(재료 미확인 포함) 후보에 희석 규칙만(`llm=false`, 이 실행기가 넣은 분석은 한 번에 한 건)·장외 체결(주기마다 최대 2종목)을 돌린다. 그날 제외는 안 돌린다. 이미 결과가 있으면(패널 실행 포함) 다시 돌리지 않는다. 공매도는 자료가 없어 생략하고 표시한다.
- **변경:** 희석·장외 체결 실행을 라우트 밖 `DilutionChecks`(`screening_routes.py`)·`OffExchangeChecks`(`screening_off_exchange_routes.py`)로 옮겨 라우트와 실행기가 같이 쓴다(응답은 그대로). 실행기가 만든 검사는 `result.stage4`(계약 `$defs/ScreeningStage4Request`)에 요청자·시각·그때의 2단계 판정을 남긴다.
- **API·패널:** 후보 목록 `candidates[].stage4`(계약 `$defs/ScreeningStage4`: 희석 공급 가격, 장외 체결 봉우리, 공매도 `available: false`, 부분마다 cutoff·생성 시각, `as_of` 뒤 검사는 뺌). '오늘의 후보' "정보(4단계)" 열.
- **시험:** `tests/screening/test_stage4.py` 11개, 패널 테스트 1개, fixture `screening-candidates-stage4.json`.
- **미확인:** 실제 분석기·Alpaca 키로 장중 실행(배포·재시작 뒤), 후보가 많은 날의 희석 처리량. 세션 뒤 실행과 오류 자동 재시도는 하지 않는다(→ 11-28 재시도, 12-01 장 마감 후 쓸기로 바뀜).
- **2026-11-26 확인(mondash -192·-283 닫음):** 11-20·11-23·11-24 장중 실제 분석기·Alpaca로 자동 실행됐다(희석 55/93/84건, 대기→결과 중앙값 34~39초·최대 356초, 밀림 없음. 장외 체결 ok 94/85). 규칙만 결과는 늘 `llm_disabled` 하나로 불완전이다(설계대로, 293건 중 `ok` 0). 분석기의 공시 `index.json` 404 실패(하루 4~6건)는 분석기 67d33ae(`[요청 #SIW-dil-5]`)로 고쳤다.
- **실패한 희석 분석 다시 요청(2026-11-28, mondash 430, 사용자 승인):** 4단계 실행기는 분석기가 `failed`로 끝낸 분석(SEC 503/504 재시도 소진 등)을 실패 5분 뒤부터 세션당 2번까지 다시 요청한다. 새 검사의 `result.stage4.retry_of_check_id`(계약 선택 필드)가 실패한 검사를 가리킨다. `blocked`·SIW 쪽 오류는 다시 요청하지 않는다. 시험 `tests/screening/test_stage4.py` 3개.
- **장 마감 후 쓸기(2026-12-01, mondash 450, 사용자 승인):** 4단계 실행기가 장 마감 뒤 다음 장 전까지 마감한 세션의 후보 전부(2단계 "오늘 제외"·수동 추가 포함)에 희석 규칙만을 하나씩 요청한다. 결과가 있으면 건너뛰고 `failed`는 다시 요청 규칙을 따른다. 요청 메모 `requested_by: post_close_sweep`(계약 enum 추가, `stage2_outcome`에 `excluded_today`). 미니PC 사본이 마감 전 것이면 기다린다. 장외 체결·LLM은 하지 않는다. 시험 `tests/screening/test_stage4.py` 3개 추가, 장 밖 시험 1개 변경. **미확인:** 실제 밤 쓸기의 종목 수·소요 시간(첫 밤 뒤 로그·검사 시각으로 확인).
- **'규칙만' 표시(2026-11-26, mondash -353, 사용자 승인):** 희석 결과가 `llm_disabled` 하나만으로 불완전하면 패널은 "일부만" 대신 "규칙만"이라고 한다. 다른 사유(`sec_fetch_failed` 등)가 섞이면 그대로 "일부만". 판정은 `services/screening/dilution.py`의 `rules_only_incomplete`, API는 후보 목록 `checks.dilution.rules_only_incomplete`와 `stage4.dilution.rules_only_incomplete`(계약 필드 추가). 검사 상태(`incomplete`)와 저장 문서는 바꾸지 않는다.

## 기법 자료 조회·카드 추출 백엔드(ADR 0056 L1·L2) — 2026-11-14

- **사용자 결정:** L1·L2 착수(2026-11-14 "L1·L2 시작"). 카드 추출 모델은 sonnet-5.5 확정·대체 luna(§5), 기준 미달은 스크립트 검사로 막는다.
- **L1 `services/technique_cards/library.py`:** 도서관 CLI(`python -I -m kl.cli`)만 쓴다. 봉투 `status`로 판정(종료 코드로 판정하지 않음). 목록은 태그 구독 `매매기법`의 전달(`delivery list`, 커서 끝까지) → `item get`(태그 `매매기법`이 있는 current 자료만). 원문은 `context assemble` + `context hydrate`로 받아 `[mm:ss]` 줄이 가장 많은 층을 자막으로 남기고, 저장소 밖 캐시(`SIW_KL_CACHE_DIR`, 기본 `~/Library/Caches/siw/technique_sources`, 폴더 0700·파일 0600)에 둔다. 다시 쓰기 전마다 `context hydration-check`: `still_usable`·`conditional`이면 쓰고, `stop_using`·`unknown`이면 캐시를 지우고 카드에 근거 철회를 표시한다.
- **L2 `extract.py`·`checks.py`·`store.py`·`service.py`:** 30분 넘는 자막은 평가와 같은 방식으로 나눠 구간마다 호출 → 스크립트로 합침. 구간마다 sonnet(strict json_schema, 16000) → 실패(length·거절·스키마·HTTP) 시 sonnet 한 번 더 → luna(OpenRouter, `provider.data_collection: deny`) 한 번 → 그래도 실패면 작업 실패로 사용자에게 알림. 스크립트 검사: 근거 없음(`ground_condition`, 숫자마다 ±15초 value_citation·지표 이름·인용 통과), 기준 없음(비교·비교 대상·숫자 없음), Claude 추론 표시, 원문 줄마다 인용한 조건·대상 표시(타임라인). 표시가 있는 조건은 사용자가 확인·수정·삭제해야 카드가 "준비됨"이 된다(규칙 빌더로 가는 L3의 문). 건마다 모델·토큰·비용·표시 수·사용자가 고친 조건 수를 남긴다. 저장은 `SIW_DATA_DIR/technique_cards.sqlite3`(원문은 저장하지 않고 해시만).
- **API `services/api/technique_card_routes.py`:** `GET /v1/technique-sources`(5분 캐시, `?refresh=true`), `POST /v1/technique-sources/preview`(보낼 구간 수·글자 수·추정 비용, 원문은 응답에 없음), `POST /v1/technique-cards`(백그라운드 작업), `GET /v1/technique-cards/jobs/{id}`, `GET /v1/technique-cards`, `GET /v1/technique-cards/{id}`, `POST …/{id}/resolutions`(판 번호로 충돌 거절), `POST …/{id}/recheck`. 설정: `SIW_KL_ROOT`·`SIW_KL_TASK`·`SIW_KL_TAGSUBSCRIPTION`(`.env.example`). 계약 스키마 밖 문서(앱 내부).
- **키:** 키 화면에 OpenRouter(`openrouter`, luna 대체용) 추가 — 계약 `provider` 목록 두 곳·생성 타입·키 목록 시험.
- **수정:** `structured_scoring.merge_parts`가 같은 구간 안의 서로 다른 조건(같은 필드·같은 첫 인용 시각)을 겹침 중복으로 지우던 결함. 앞 구간과 겹친 것만 지운다. 확인 평가(입력 sha256 `ab41c235…5e05`) 재채점: 요약 수치(필드·인용률·모호 재현·지어낸·잘못 둔) 변화 없음, 한 모델의 인용 수만 130→140.
- **실제 도서관 확인(읽기만):** 18건 조회(18.2초), `at8brpnawyE` 자막 238줄 받기(0600/0700, unverified·private), 재확인 `conditional`, 캐시 재사용.
- **시험:** 화면 `TechniqueCardsScreen.test.tsx` 4개(미리보기 뒤에만 추출, 숫자 고치기·답 저장, 타임라인 거르기, 칸 요약). `tests/technique_cards/test_card_pipeline.py` 15개(설정, 쪽 넘김·태그 거르기, 오류 봉투, 캐시 권한·변조·삭제, 철회 시 캐시 삭제, 재시도 사다리·실패, 구간 호출·합치기, Anthropic·OpenRouter 요청 모양·가격, 근거 없음·기준 없음, 타임라인, 경로 전 흐름·실패 작업).
- **확인 화면(SIW Research "기법 카드" 패널, `TechniqueCardsScreen.tsx`·`technique-cards-api.ts`):** 왼쪽에 도서관 자료·카드 목록, 자료를 고르면 보낼 내용(구간·줄·글자 수, 모델→대체, 추정 비용, 검증·등급·재확인)을 먼저 보이고 "카드 추출(비용 발생)"을 눌러야 보낸다. 작업은 3초마다 상태를 본다. 카드: 조건마다 번호·칸·문장·칸 요약(`close ↗ crosses above ema(50)`)·근거 인용·스크립트 표시(근거 없음·기준 없음·모델 추론)·결정(확인·숫자 고치기·삭제), 모호한 점 답(사용자 지정), 대상·시간 틀·포지션·판정 불가, 자막 타임라인(인용한 조건 번호, "어떤 조건도 인용하지 않은 줄만" 거르기), 재확인 버튼, 막힌 이유를 번호로.
- **화면 확인(미리보기 앱, scratchpad 데이터, 새 모델 호출 없음):** 도서관 18건 목록, 미리보기 약 15초(1구간·238줄·추정 $0.07), 확인 평가의 sonnet 카드(xaQbzSl7Z1U)를 저장소에 넣어 검사: 조건 9개 중 기준 없음 2(#6 "신호가 섞이면 관망", #9), 근거 없음 0. #6 삭제·#9 확인 저장 → 준비됨. 확인 중 고친 것: 결정 두 개를 연달아 누르면 앞 결정이 사라지던 상태 갱신(함수형 갱신으로), 막힌 이유를 영어·0부터 번호로 보이던 것, 미리보기 대기 중 표시 없음.
- **미확인:** 실제 sonnet·luna 호출(키 화면 키로, 비용 발생 — 사용자가 첫 추출), OpenRouter에서 strict 스키마+`data_collection: deny`로 luna가 받아지는지, Electron 배포본에서의 화면(배포·재시작 뒤), 실행 중 앱 종료 시 작업은 다음 시작 때 실패로 바뀜.

## 기법 카드 추출 모델 고르기(ADR 0056 L2 보충) — 2026-11-15

- **사용자 요청:** "클로드 말고 openrouter로 gemini argon 모델을 이용해서 분석실행해보자". 배경: 첫 실제 추출에서 키 화면의 Claude 키가 HTTP 401로 거절돼 luna 대체로 카드가 만들어짐.
- **변경:** 추출 요청·미리보기에 `model`(기본 `claude-sonnet-5-5`, 고를 수 있는 것 `google/gemini-4-argon`·`openai/gpt-6-luna`). 사다리는 고른 모델 두 번 → luna 한 번(luna를 고르면 luna 두 번). OpenRouter 호출은 같은 `data_collection: deny`·strict 스키마. 카드 `versions.model`·시도 기록에 실제 모델이 남는다. 미리보기 추정 비용은 모델별 목록 가격(argon $2/$10, luna $0.1/$0.5 per 1M). 확인 화면 미리보기에 모델 선택 상자.
- **배정과의 관계:** 배정은 여전히 sonnet(§5). Gemini 4 Argon은 평가하지 않은 모델이라 이번 선택은 사용자가 고른 시험 실행이고, 같은 스크립트 검사(근거 없음·기준 없음)를 거친다. 기본으로 바꾸려면 게이트웨이 배정 절차를 다시 밟는다.
- **시험:** `test_card_pipeline.py` 3개 추가(고른 모델 사다리·모르는 모델 거절, OpenRouter 요청 모델, 경로가 모델을 넘기고 기록), 화면 시험 1개(모델을 바꾸면 미리보기를 다시 받고 그 모델로 추출).
- **미확인:** argon이 strict 스키마(`$defs`)를 받는지·출력 길이(실제 호출 전).

## 기법 카드 → 규칙 빌더 전략 초안(ADR 0056 L3) — 2026-11-15

- **사용자 요청:** "기법 카드 관련 `결정 저장` 이후 동작을 argon으로 실행해보자"(L3 착수, 초안 모델은 Gemini 4 Argon으로 시험).
- **추가 `services/technique_cards/strategy_draft.py`:** 준비된 카드의 항목(삭제한 조건 빼고, 사용자가 고친 숫자 반영, 포지션 문장 포함)에 번호를 매겨 모호한 점 답과 함께 보낸다. 규칙 형식·검사는 Pine 변환(`services/assistant/conversion.py`)을 그대로 쓴다: 형식이 틀리면 오류를 붙여 다시 묻고(최대 3회), 빠진 항목·지어낸 조건(어느 항목에서도 오지 않은 규칙)은 문제로 표시한다. `conversion.convert`에 `system`·`request` 인자를 더했다(Pine 동작은 그대로). 모델은 초안마다 고른다(sonnet·argon·luna, 화면 기본 argon), 호출마다 토큰·비용 기록.
- **저장:** `POST /v1/technique-drafts/{id}/save`. 문제가 있거나, 카드가 초안 뒤 바뀌었거나, 준비됨이 아니면 거절. 규칙으로 못 옮긴 항목이 있으면 사용자가 "빼고 저장"을 체크해야 저장(ADR "사용자가 정할 것" 4를 초안마다 사용자가 고르는 것으로 처리, 확장 목록 넘기기는 아직 없음). 저장소는 기존 백테스트 전략 저장(`save_strategy`), 카드 쪽 `technique_card_drafts`에 전략 ID·버전을 남겨 출처를 잇는다(전략 저장소에는 메타데이터 칸이 없음).
- **API:** `POST|GET /v1/technique-cards/{id}/drafts`, `GET /v1/technique-drafts/{id}`, `POST /v1/technique-drafts/{id}/save`.
- **화면:** 준비된 카드 아래 "규칙 빌더 전략 초안(L3)": 모델 선택, 초안 만들기(비용 발생), 항목별 결과(규칙에 들어감·못 옮김과 위치·이유), 문제, 규칙 JSON, 빼고 저장 체크, 이름, 저장 → 저장된 전략 ID·버전.
- **시험:** 백엔드 5개(항목 만들기, 매핑·못 옮김, 지어낸 조건 차단, OpenRouter 응답 모양·비용, 경로: 준비 안 된 카드 거절·체크 전 저장 거절·저장 뒤 링크·카드 변경 뒤 거절), 화면 1개.
- **아직 없음(L3 나머지):** Pine 템플릿 생성(TradingView 대조용), 전략 목록의 출처·근거 철회 표시(L4), 자료 예시 구간 표시.
- **미확인:** argon이 규칙 변환 스키마를 받는지·결과 품질(실제 실행 전). 초안 모델 배정은 여전히 임시(§5).

## 기법 카드 기본 모델 설정(Fable·Argon·Astra) — 2026-11-15

- **결정:** 게이트웨이 `[요청 #LAG-SIW-1]`(사용자 결정 "Argon 기본으로", local-ai-gateway 9f2994a) 뒤 사용자 지시 "기본 모델을 fable, argon, astra 선택할 수 있는 설정 기능을 추가해줘".
- **변경:** 기법 카드 저장소에 설정 `default_model`(`anthropic/claude-fable-5.2`·`google/gemini-4-argon`·`openai/gpt-6-astra`, 처음 값 Argon). `GET|PUT /v1/technique-settings`. 추출·미리보기·전략 초안은 `model`을 주지 않으면 이 설정을 쓴다. 한 번만 다른 모델을 고르는 것은 그대로(세 모델 + Sonnet 5.5 직접 호출 + luna). 세 모델은 OpenRouter(`data_collection: deny`, strict 스키마)로 부른다. 사다리는 고른 모델 두 번 → luna 한 번. 미리보기 추정 가격: Fable $8/$40, Astra $10/$50 per 1M.
- **화면:** 기법 카드 머리에 "기본 모델" 선택(세 개), 미리보기·초안 모델 목록에 이름(Fable 5.2 · Gemini 4 Argon · GPT-6 Astra · Sonnet 5.5 · GPT-6 Luna)과 "(기본)" 표시.
- **평가와의 관계:** 평가 세트로 돈 모델은 sonnet·luna뿐. Argon은 한 건 비교, Fable·Astra는 이 프로젝트에서 써 본 적 없음 — 모든 카드가 같은 스크립트 검사를 거치고 카드에 모델 이름이 남는다.
- **시험:** 백엔드 2개(설정 기본값·세 개 제한·저장 유지·추출에 쓰임, Fable·Astra가 OpenRouter로 감), 화면 1개(기본 모델 바꾸기) 추가, 기존 시험의 기본값을 Argon으로.

## 기법 카드 전략 초안 검사 보완 — 2026-11-15

- **계기:** Argon 초안(세이코타 카드, $0.0095)은 규칙은 맞았는데 저장이 막혔다. 원인은 세 가지였다. ① 항목마다 `rule_paths`에 빈 문자열이 끼었다. ② "목표가 없음"이 비어 있는 `/take_profit_pct`를 가리켰다. ③ 골든크로스 "필수"라는 답이 카드에 없는 조건이라 반영되지 않았다. 사용자 지시는 "보완 진행".
- **변경(변환 공용, `services/assistant/conversion.py`):**
  - 빈 포인터는 매핑에서 뺀다.
  - 매핑 상태 `absent`("쓰지 않음")를 추가했다. 이 상태는 `OPTIONAL_FIELDS`(`/take_profit_pct`·`/stop_loss_pct`·`/stop_loss_atr`·`/trailing_stop`·`/exit`·`/sizing`) 가운데 정의가 실제로 비워 둔 필드만 가리킬 수 있다. 정의가 그 필드를 설정했거나, 필드를 안 적었거나, 비울 수 없는 필드면 문제로 막는다.
  - Pine 변환 스키마는 그대로 `mapped`/`unconvertible`이다. Pine 저장 조건(전부 mapped)도 바뀌지 않았다.
- **변경(초안, `strategy_draft.py`):**
  - `absent`가 들어간 초안 전용 스키마와 프롬프트 규칙을 추가했다.
  - "빈 문자열 금지" 규칙을 추가했다.
  - `DRAFT_VERSION` 2.
- **사용자 추가 조건:**
  - `resolutions.added`(진입/청산, 글 500자, 최대 20개)를 추가했다.
  - `POST …/resolutions`가 `added`를 받는다. 공백뿐인 항목은 버린다.
  - 초안에는 `[entry, long, user-added] …` 항목으로 보낸다. 이 조건은 출처 인용이 아니라 사용자의 규칙으로 기록된다.
  - 화면: 기법 카드에 "직접 추가한 조건" 칸(위치·조건·삭제·추가)을 넣었다. 초안 표에는 "쓰지 않음(비워 둠)"을 표시한다.
- **시험:**
  - 백엔드 4개를 추가했다(빈 포인터와 absent 통과, absent 거절 세 경우, 추가 조건이 초안 항목이 됨, 스키마 분리). 경로 시험에는 added 저장·공백 제거·잘못된 field 422를 추가했다.
  - 화면 시험 1개를 추가했다(조건 추가·빈 항목 제외).
- **남은 위험:** 모델이 `absent`를 실제로 쓰는지는 실호출로 아직 확인하지 않았다. 추가 조건을 규칙으로 옮길 수 있는지는 초안 검사가 판단한다.

## 기법 카드에서 Fable 5.2 사용 중지(임시) — 2026-11-15

- **결정:** 사용자의 임시 조치("비즈니스 서비스 오케스트레이터 문서 검수" 세션을 빼고 Fable 5.2를 쓰지 않음, ai-collab 2b02a4b)에 따라 게이트웨이 세션이 `[요청 #LAG-SIW-2]`로 요청했습니다. 사용자는 "빼기"로 답했습니다.
- **변경:**
  - `extract.PAUSED_MODELS = ("anthropic/claude-fable-5.2",)`를 추가했습니다.
  - 기본 모델 선택지를 Argon(처음 값)과 Astra 둘로 줄였습니다. 실행마다 고르는 목록도 Argon·Astra·Sonnet 5.5·Luna로 줄였습니다.
  - API Literal(`ModelChoice`, `DefaultChoice`)에서도 뺐기 때문에, Fable을 요청하면 422가 됩니다.
  - 이미 저장된 기본값이 목록에 없는 모델이면 Argon으로 되돌리고 `technique_settings.default_model_reset`(from/to/at)에 기록합니다. `GET /v1/technique-settings`가 이 기록을 `default_reset`으로 돌려주고, 화면 머리에 "…은 사용 중지되어 기본 모델을 …(으)로 되돌렸습니다"를 표시합니다.
  - 이전 카드에 남은 모델 이름과 가격(`PRICES`, `MODEL_NAMES`)은 그대로 둡니다.
- **푸는 법:** `PAUSED_MODELS`를 비우고, Fable을 `DEFAULT_CHOICES`, 라우트 Literal, 화면 `CHOOSABLE_MODELS`에 되돌립니다. 이 변경의 커밋을 되돌려도 됩니다.
- **시험:** 백엔드에는 Fable 422와 저장된 Fable의 되돌림·기록 유지 시험을 넣었습니다. 화면에는 선택지 두 개와 되돌림 문구 시험을 넣었습니다.

## 기법 카드 전략 초안: 스크립트 우선 변환 — 2026-11-15

- **결정:** 사용자가 "기법 카드에서 확인된 내용을 백테스트 전략으로 써야 하지 않느냐"고 물었습니다. 시험 변환기로 범위를 잰 뒤(아래), 사용자가 "넣기"로 정했습니다.
- **잰 결과:** 카드 18장(평가 정답 17장, 앱 카드 2장 중 준비된 것)의 조건 132개를 쟀습니다.
  - 그대로 변환 23개, 해석이 필요한 변환 20개(기간이 비어 엔진 기본값을 씀, "이평"을 sma로 봄), "쓰지 않음" 2개, 못 옮김 87개입니다.
  - 못 옮긴 87개 중 77개는 정답에 글로만 적힌 조건입니다.
  - 카드 전체가 전략이 된 것은 세이코타 카드 두 장이고, 규칙은 Argon 초안과 같았습니다.
- **변경:** `services/technique_cards/script_rules.py`를 추가했습니다. 조건 칸(left·comparator·right·timeframe)을 모델 없이 규칙으로 옮깁니다.
  - 가격은 open·high·low·close·volume과 previous_*(1봉 전)를 옮깁니다. 직전 N봉 최고가·최저가는 `dc` 상·하단에 offset 1입니다.
  - 지표는 엔진에 있는 것만 옮깁니다. 기간이 비면 엔진 기본값을 규칙에 적어 넣고(예: sma 9), "해석"으로 기록합니다.
  - 비교는 cross_above·cross_below·gt·gte·lt·lte로 옮깁니다. rises·falls는 같은 값의 1봉 전과 비교합니다.
  - 손절 %는 `stop_loss_pct`, 목표 %는 `take_profit_pct`, ATR 배수 손절은 `stop_loss_atr`로 옮깁니다. "없음"(comparator none)은 손절이면 `/stop_loss_pct`, 청산이면 `/take_profit_pct`를 비워 둡니다.
  - 매도(short), 카드의 주 시간 단위와 다른 시간 단위, 매수가 같은 상태 값, 범위·봉 수 비교, 엔진에 없는 지표는 옮기지 않습니다.
- **초안 흐름(`strategy_draft.draft`, `DRAFT_VERSION = 3`):**
  - 스크립트가 먼저 옮깁니다. 남은 항목이 있고 사용자가 모델을 골랐으면, 모델에는 스크립트 항목을 `fixed_rule`·`fixed_field`·`fixed_absent`로 붙여 보냅니다.
  - 모델 답이 스크립트 규칙을 그대로 쓰지 않으면 "converted by the script, but the model's rules do not use it unchanged" 문제로 저장을 막습니다.
  - 모든 항목을 스크립트가 옮겼거나 사용자가 "스크립트만"을 고르면 모델을 부르지 않습니다(비용 0, `model: "script"`). 진입은 모두 만족(all), 청산은 하나라도(any)로 묶습니다. 남은 항목은 "못 옮김"이고 빼고 저장하려면 기존 체크가 필요합니다.
  - 결과에 `scripted`(스크립트가 옮긴 항목 번호)와 `assumptions`(원문에 없는 해석)를 남깁니다.
- **저장:** 해석이 있으면 `confirm_assumptions` 체크가 있어야 저장합니다(`POST /v1/technique-drafts/{id}/save`). 초안 문서에 `needs_confirm`을 더했습니다. `POST /v1/technique-cards/{id}/drafts`의 `model`에 `"script"`를 더했습니다.
- **화면:** 모델 목록 맨 앞에 "스크립트만(모델 없음, 무료)"을 두었고, 이때 버튼은 "초안 만들기(무료)"입니다. 표의 결과 칸에 "· 스크립트"를 붙이고, "원문에 없는 해석" 목록과 확인 체크를 보입니다.
- **시험:** `tests/technique_cards/test_script_rules.py`(칸 변환, 못 옮기는 경우, 스크립트만 초안, 모델이 고정 규칙을 바꾼 경우, 전부 스크립트일 때 모델 미호출, 라우트 확인 체크)와 화면 시험 1개를 넣었습니다. 기존 초안 시험의 카드 칸은 DONCHIAN 규칙과 맞게 고쳤습니다.
- **남은 위험:**
  - 정답 카드에는 글로만 적힌 조건이 많습니다. 모델이 뽑은 카드에서 칸에 들어가는 비율은 재지 않았습니다.
  - 엔진 기본 길이(sma 9 등)는 강의에서 흔히 쓰는 값과 다를 수 있어, 확인 체크로만 막습니다.
  - 청산 조건 여러 개를 "하나라도"로 묶는 것은 카드 구조에서 읽은 해석입니다.
  - 실제 모델(Argon)로 섞어 만든 초안은 아직 돌려 보지 않았습니다. 저장된 Argon 답을 넣어 고정 검사를 통과하는 것만 확인했습니다.

## 기법 카드 목록에 모델·만든 날짜·판 표시 — 2026-11-15

- **요청:** "종목 선정" 세션의 `[요청 #종목선정-1]`입니다. 사용자가 "기법 카드에서 중복된 기법이 등록되기도 해"라고 물었습니다. 세이코타 자료 하나에 카드가 두 장 있습니다(Luna 7판 준비됨, Argon 1판 검토 필요). 목록은 제목만 보여 줘서 두 장을 구분할 수 없었습니다.
- **원인:** `POST /v1/technique-cards`는 같은 자료의 추출이 돌고 있을 때만 막습니다. 추출이 끝난 뒤 다시 누르면 새 카드가 생깁니다. ADR 0056에는 한 자료에 카드를 몇 장 둘지 규칙이 없습니다.
- **변경:** 카드 목록의 제목 아래에 "모델 · 만든 날짜(UTC) · 판"을 표시합니다. 값은 기존 요약의 `usage.models`, `created_at`, `version`을 씁니다. API는 바꾸지 않았습니다.
- **남은 사용자 결정:**
  - 이미 카드가 있는 자료를 다시 추출할 때 "새 카드 / 기존 카드의 새 판"을 물을지 정해야 합니다. 정하면 ADR 0056에 규칙을 적습니다.
  - 세이코타 카드 두 장 중 어느 쪽을 철회할지 정해야 합니다.

## 기법 카드에서 Fable 5.2 다시 사용 — 2026-11-15

- **요청:** 게이트웨이 세션의 `[요청 #LAG-SIW-3]`입니다. 사용자가 Collab 세션에서 "Fable 중지 풀어"라고 해서 임시 조치가 풀렸습니다(ai-collab f96fe3d, v0.79). 뺄 때 "중지가 풀리면 되돌린다"고 정해 두었습니다(#LAG-SIW-2).
- **변경:**
  - `extract.PAUSED_MODELS`를 비웠습니다.
  - Fable을 기본 모델 선택지(`DEFAULT_CHOICES`), 실행마다 고르는 목록, API Literal(`ModelChoice`, `DefaultChoice`), 화면 `CHOOSABLE_MODELS`에 되돌렸습니다.
  - 기본값은 Argon 그대로입니다.
  - 목록에 없는 저장 기본값을 Argon으로 되돌리고 기록하는 장치(`default_model_reset`)는 다음 중지 때 쓰도록 남겼습니다.
- **주의:** 게이트웨이 회신에 따르면 Fable은 지금 API 한도가 다 찼습니다. 골라도 한도 오류가 날 수 있습니다.

## 기법 카드 추출: 한도에 걸린 모델은 다른 회사 모델로 대체 — 2026-11-15

- **요청:** 게이트웨이 세션의 `[요청 #LAG-SIW-4]`입니다. 사용자 지시는 "fable의 한도가 차는 경우에 대비하여 대체 모델을 상정하는 프로세스"였습니다. Fable은 지금 API 한도가 다 찼습니다.
- **한도 판정(`extract.http_failure`):** 다음 셋 중 하나면 한도로 봅니다.
  - HTTP 429 또는 402
  - 오류 본문(`error.message`·`type`·`metadata.raw`)에 rate limit, quota, credit, too many requests, usage limit, insufficient funds/balance 중 하나가 있음. "limit" 한 단어만으로는 판정하지 않습니다. 컨텍스트 길이 오류도 "limit"이라고 쓰기 때문입니다.
  - OpenRouter가 200 응답 안에 `error`를 담아 보냈고, 그 code가 429·402이거나 같은 단어가 있음
- **대체 순서(`extract.chain`):** 고른 모델 다음에 다른 회사 모델을 씁니다. 기본 설정 모델이 다른 회사면 그 모델을, 아니면 Argon을 쓰고, 마지막은 luna입니다.
  - Fable → Argon → luna
  - Argon → luna
  - Sonnet → Argon → luna (Fable과 같은 Anthropic이라 한도를 함께 맞을 수 있음)
  - Astra → 기본 설정 모델 → luna
- **사다리:** 한도면 같은 모델로 다시 시도하지 않고 바로 다음 모델로 넘어갑니다. 일시 오류(5xx·시간 초과)와 답 오류(길이·거절·스키마)는 이전과 같이 고른 모델 2회 → luna 1회입니다.
- **기억:** 한도 응답에 다시 시도할 시각이 있으면(`Retry-After` 초·날짜, OpenRouter `X-RateLimit-Reset` ms) `technique_settings`의 `limit:<모델>`에 적어 둡니다. 그 시각 전에는 그 모델을 부르지 않고 바로 대체합니다. 시도 기록에는 `skipped: true`로 남깁니다. 7일보다 먼 시각은 믿지 않습니다.
- **기록과 화면:**
  - 카드 `usage`에 `requested_model`과 `switches`(구간, from, to, reason: limit|failed)를 남깁니다.
  - 카드 화면에 "1구간: Fable 5.2이(가) 한도에 걸려 Gemini 4 Argon(으)로 대체함"을 보입니다.
  - 미리보기에 "(한도일 때: Gemini 4 Argon → GPT-6 Luna)"를 보입니다.
- **같은 조건:** 대체 모델도 같은 호출 함수를 씁니다. data_collection deny, strict json_schema(카드 스키마), max_tokens 16000, 같은 스크립트 검사가 그대로 적용됩니다.
- **범위 밖:** 전략 초안(`strategy_draft.model_call`)에는 아직 대체가 없습니다. 한도면 초안이 실패로 끝납니다.
- **확인 못 한 것:** 실제 Fable 한도 응답의 모양(상태 코드·헤더)은 보지 못했고, 시험은 가짜 응답으로만 했습니다.

## 기법 카드: PDF와 직접 쓴 글에서도 추출 — 2026-11-15

- **요청:** 사용자가 "PDF와 직접 쓴 글에서도 가져올 수 있도록 해"라고 했습니다. 그전에는 `[mm:ss]` 자막이 없는 자료가 "no timed transcript layer"로 실패했습니다.
- **변경:** 자세한 내용은 ADR 0056 "PDF와 직접 쓴 글" 절에 있습니다.
  - `citations.py`: 줄에 위치 단위(`time`/`page`/`para`)를 두었습니다. `parse_source`가 글을 보고 단위를 정합니다. `p. N`·`¶N` 위치를 읽고, 앞뒤 한 쪽·한 문단 범위에서 인용을 대조합니다.
  - `library.fetch`: 자막 → PDF 글자 → observed 글(`archive get`) 순으로 고릅니다. 요약·해석·JSON·PDF 바이트는 쓰지 않습니다.
  - `evalset.split_parts`: 문서는 글자 수로 나눕니다.
  - `prompt.structured_prompt(unit=…)`: 인용 규칙과 원문 설명을 단위별로 씁니다. 자막용 문구는 바이트 그대로입니다.
  - `checks.timeline`: 쪽·문단 인용은 그 쪽·문단의 모든 줄에 표시합니다.
  - 미리보기와 카드 `versions`에 `source_unit`을 남깁니다. 화면 문구 "자막"은 "원문"으로 바꿨습니다.
- **시험:** `tests/technique_cards/test_document_sources.py` 9개를 넣었습니다(쪽·문단 인용, 구간 나누기, 프롬프트, 검사·타임라인, 도서관 층 고르기).
- **남은 위험:**
  - 문서용 프롬프트와 모델은 평가하지 않았습니다.
  - 실제 PDF·마크다운 자료로 돌려 보지 않았습니다. 도서관에 `매매기법` 태그가 붙은 문서가 아직 없습니다.
  - 스캔본 PDF는 가져오지 못합니다.

## Pine 긴 차트 속도 측정과 변환 방향(ADR 0058) — 2026-11-15

- **요청:** 지표 개발 후속 작업으로 "긴 차트 속도 측정"을 골랐다.
- **측정:** `apps/desktop/src/pine.perf.test.ts`를 추가했다(`SIW_PINE_PERF=1`일 때만 실행, 속도는 검사하지 않고 표만 출력).
  - 13,200봉(기본 1,200봉 + 이전 봉 최대 12,000봉)에서 `runPine` 한 번에 0.15~1.7초 걸렸다. 내장 EMA 2개 + RSI는 6ms였다. 표는 [ADR 0058](decisions/0058-pine-import-to-native-indicators.md)에 있다.
  - 봉마다 50번 반복하는 스크립트는 약 4만 봉에서 반복 한도(실행 전체 200만 번)에 걸려 실패한다.
  - 지표는 메인 스레드에서 봉이 바뀔 때마다 처음부터 다시 계산한다. 리플레이 한 칸마다 다시 계산한다.
- **사용자 결정:** Pine은 TradingView 스크립트를 받아들이는 입력 통로이고, 지표가 Pine일 필요는 없다. 그래서 가져올 때 수식 지표로 바꾸는 안을 ADR 0058로 썼고, 같은 날 사용자가 승인했다. 1단계(반복 한도)부터 진행하고, 2~4단계는 단계마다 승인 뒤에 한다.
- **확인 못 한 것:** 앱 안(브라우저·Tauri)에서의 시간, 차트 그리기 시간, 실시간 시세 경로의 재계산 여부.

## ADR 0058 1단계: Pine 반복 한도를 봉 하나 기준으로 — 2026-11-15

- **사용자 결정:** ADR 0058 승인("승인"), 같은 승인으로 1단계를 진행한다.
- **변경(`pine.ts`):**
  - 반복 한도를 봉 하나에 100,000번, 실행 전체에 2,000,000 + 봉 수 × 200번으로 바꿨다(`loopBudget`). 이전에는 실행 전체 2,000,000번뿐이라, 봉마다 50번 도는 스크립트가 약 4만 봉에서 실패했다.
  - 오류는 어느 한도인지 알린다. 봉 하나: "…100,000 times on one bar (bar 3)". 전체: "…over 13,200 bars".
  - 지표 도우미가 Claude에게 알리는 한도 문구(`pine-assistant.ts`)와 ADR 0040의 한도를 같이 고쳤다.
- **검증:**
  - `pine.test.ts`에 1개 추가: 한도 값, 10,500봉 × 200번(210만 번, 이전 한도 초과)이 끝까지 계산됨, 봉 하나 초과는 그 봉 번호로 실패.
  - 데스크톱 테스트 429개 통과(측정 파일 1개 건너뜀), `tsc --noEmit`, prettier, ESLint 통과.
  - 측정 파일: 봉마다 50번 반복이 50,000봉에서 오류 대신 2.4초에 끝났다.
- **남은 위험:** 계산 속도는 그대로다(변환은 2·3단계). 13,200봉에서 전체 한도까지 도는 스크립트는 수 초 동안 화면을 멈출 수 있다.

## ADR 0058 2단계: 수식 언어 확장 — 2026-11-15

- **사용자 결정:** "2단계 시작".
- **변경:**
  - **`formula.ts`:** 여러 줄 문장(`이름 = 값`, `input`, `plot`, `hline`), 참/거짓·색·`na`, 비교·`and`·`or`·`not`·삼항·`%`·`x[n]`, 설정값 길이를 넣었다. 함수는 `crossover`·`crossunder`·`cum`·`tr`·`macd`(3종)·`bb_upper`·`bb_lower`·`stoch`·`cci`·`mfi`·`nz`·`na`를 더했다. 오류는 줄·칸으로 알리고, 한도는 4,000자다. 자세한 문법은 ADR 0058 "2단계 구현"과 ADR 0026 개정에 있다.
  - **차트:**
    - 수식의 설정값이 지표 설정값(`params`)이 된다. 저장할 때 범위를 벗어난 값은 기본값으로 돌린다. 워밍업은 설정값을 쓴다.
    - `plot`마다 출력이 하나씩 생긴다(`plot0`…). 봉마다 다른 색, 두께(새 지표의 스타일), 히스토그램, 기준선을 그린다.
  - **화면:** 수식 설정 창에 설정값 칸이 생겼다. 수식을 고치면 없어진 설정값은 빠지고 새 설정값은 기본값이 된다. 도움말에 여러 줄 예시를 넣었다.
  - 한 줄 수식은 이전과 같다(출력 `value`, 기존 테스트 그대로 통과).
- **검증:**
  - `formula.test.ts`가 17개에서 77개로 늘었다.
    - 문장·설정값·출력·색·기준선, 오류 19종, 줄·칸 위치
    - 모든 함수의 미래 데이터 미사용(뒤 봉이 와도 앞 값 불변)
    - 33개 식과 `ta.macd`·`ta.bb`가 Pine 해석기와 1e-9 안에서 같음
  - 화면 테스트 1개 추가: 여러 줄 수식의 오류 줄 표시, 추가, 두께 스타일, 설정값 변경 저장.
  - 데스크톱 테스트 전체 통과, `tsc --noEmit`, ESLint, prettier 통과.
  - 속도: 출력 3개 MACD를 13,200봉에서 수식 5.0ms, 같은 Pine 70.9ms.
- **확인 못 한 것:**
  - 브라우저 화면 확인. 미리보기 도구가 메인 체크아웃(다른 세션 작업 중)의 dev 서버를 띄워서, 이 브랜치 화면은 보지 못했다.
  - 계열 중간에 빈 값이 있을 때 Pine과 같은지.
- **다음:** 3단계(Pine → 수식 변환기, 저장 전 비교, 출처 저장, 화면 표시)는 승인 뒤에 한다.

## 5단계 가격대 규칙·6단계 전략 틀 결정(ADR 0057) — 2026-11-15

- **사용자 결정:** 전략 틀은 눌림(현재가 아래 가장 가까운 장외 체결 봉우리 + 2호가 지정가)과 추격(3단계 통과 봉 종가 부근) 두 개. 보통이면 둘 다 걸고 한쪽이 체결되면 다른 쪽 매수를 바로 취소, 보수적이면 눌림만. 목표는 위쪽 첫 매도 압력(희석 공급 가격·장외 봉우리) − 2호가, 없으면 +20%. 손절은 매수 근거(봉우리, 통과 봉 저가) × 0.92, 근거를 못 읽으면 매수가 −7%. 보수적: 목표는 매수가~보통 목표 거리의 40%, 수량은 보통의 50%.
- **변경:** 문서만([ADR 0057](decisions/0057-selection-flow-seven-stages.md) 5·6단계, 구현 단위, 사용자가 정할 것). 코드 없음.
- **남은 결정:** 보통 수량 규칙, 체결되지 않은 매수의 유효 시간, 목표가 ≤ 매수가일 때의 처리.
- **구현 때 필요한 것:** SIW Agent에 종목별 가격 지정(지정가 매수·목표·손절)과 한 틀 체결 시 다른 틀 매수 취소. 지금 보호 주문(ADR 0044)은 %·ATR·트레일링뿐.

## ADR 0058 3단계: Pine → 수식 변환기 — 2026-11-15

- **사용자 결정:** "3단계 시작".
- **변경:**
  - **`pine-convert.ts`:** Pine 지표를 수식으로 변환(`convertPine`), 같은 봉에서 값·색 비교(`compareConversion`), 인스턴스 변환·되돌리기(`convertInstance`·`revertInstance`·`pineParamsFor`). 범위와 거부 목록은 ADR 0058 "3단계 구현"에 있다.
  - **`sha256.ts`:** 동기 SHA-256(원본 코드 해시).
  - **`indicators.ts`:** 수식 지표의 `converted`(원본·해시·변환기 버전·비교한 봉 수·`edited`)를 저장하고 검사해 읽는다.
  - **화면:**
    - Pine 편집기로 추가한 지표는 변환되고 비교를 통과하면 수식으로 저장된다. 전략과 지표 도우미의 스크립트는 그대로 Pine이다.
    - 설정 창에 변환 상태를 넣었다. Pine 지표는 사유 또는 "수식으로 변환", 변환된 지표는 출처·원본·"Pine Script로 되돌리기"를 보인다.
- **검증:**
  - `pine-convert.test.ts` 23개
    - SHA-256 알려진 값
    - 예제 변환 글과 비교 통과(900봉), 설정값·다른 가격 선택에서도 같음
    - 튜플·색·호출 안 입력·여러 함수 변환과 비교 통과
    - 거부 14종
    - v5 `and`는 변환
    - 틀린 수식은 비교가 차이를 잡음
    - 인스턴스 변환·저장·읽기·되돌리기 왕복, 형식이 틀린 출처는 버림
  - 화면 테스트:
    - 기존 Pine 테스트를 변환되지 않는 스크립트로 바꾸고 사유 표시를 확인했다.
    - 새 테스트로 추가 → 수식 저장 → 되돌리기 → 다시 변환을 확인했다.
  - 데스크톱 테스트 전체 통과, `tsc --noEmit`, ESLint, prettier 통과.
- **확인 못 한 것:** 브라우저 화면(2단계와 같은 이유), 실제 TradingView 스크립트의 변환율(4단계).
- **다음:** 4단계(실제 스크립트로 변환율·막힌 기능 순위)는 승인 뒤에 한다. 사용자가 쓰는 TradingView 스크립트가 필요하다.

## 기법 카드 인용 검사: 한국어 큰 단위 숫자, 다시 확인 때 검사 재실행 — 2026-11-16

- **발견:** 원펀치매매 1권 카드(4ad00151)의 조건 "거래대금 300억 이상"이 근거 없음으로 표시됐습니다. 원문(p. 93)에 "300억"이 있었지만, `grounding.numbers`가 만·억·조를 읽지 못해 value citation 30000000000을 찾지 못했습니다. 사용자가 "고치기"로 정했습니다.
- **변경:**
  - `grounding._unit_numbers`: 숫자 + (십·백·천) + 만·억·조를 읽습니다("300억", "5천만", "1,000만", "2.5조").
  - 이어 쓴 금액("1억 5천만")은 합계와 각 부분을 모두 숫자로 봅니다. 단위가 내려가지 않는 줄("5만 3억")은 합치지 않습니다.
  - `TechniqueCards.recheck`: 도서관이 계속 써도 된다고 하고 캐시 원문이 카드를 만들 때와 같으면(sha256), 스크립트 검사를 다시 돌립니다. 결과가 바뀌었으면 `store.update_checks`로 checks와 usage.flags만 고칩니다. 카드 내용·판·사용자 결정은 그대로입니다.
- **시험:** `test_document_sources.py`에 큰 단위 숫자와 다시 확인 시 검사 재실행 시험을 넣었습니다.

## ADR 0058 4단계: 변환율 조사 — 2026-11-16

- **사용자 결정:** "잔여 작업을 모두 진행해줘. 사용자 선택이 필요한 사안들에 대해서는 권장대로 진행해줘." 같은 결정으로 PR #193(3단계)을 병합했다.
- **변경:**
  - `scripts/pine_samples_from_conversations.py`: 로컬 대화 DB에서 Pine 스크립트를 꺼내 `data/` 아래에 파일로 둔다(커밋하지 않음).
  - `pine-convert.ts`의 `pineBlockers`: 변환을 막는 기능을 모두 나열한다.
  - `pine-convert.survey.test.ts`: `SIW_PINE_SAMPLES=폴더`일 때만 변환율과 막는 기능 순위를 출력한다.
- **결과:** 로컬 표본(지표 도우미·전략 연구 대화의 스크립트, 지표 14개)에서 1개가 변환됐다. 막는 기능은 `plotshape`(8) > `if` 블록·`ta.lowestbars`·`bar_index`(각 5) > `var`·`:=`·`bgcolor`(각 3) 순이다. 표와 판단은 ADR 0058 "4단계 결과"에 있다.
- **판단:** 표본이 사용자의 TradingView 스크립트가 아니라서 "변환율 절반 미만이면 해석기 최적화·Worker 재검토" 조건은 아직 성립했다고 보지 않는다.
- **검증:** `pine-convert.test.ts` 24개(`pineBlockers` 1개 추가) 통과, 데스크톱 테스트 전체 통과, `tsc --noEmit`, ESLint, prettier, ruff 통과.
- **남은 일:**
  - 사용자가 평소 쓰는 TradingView 스크립트를 `data/pine-samples/<이름>/`에 넣으면 같은 명령으로 다시 잰다.
  - 그 결과에 따라 `plotshape`·`bgcolor` 변환부터 할지, Worker·해석기 최적화를 할지 정한다.

## 미확인 항목 정리: 실제 API·화면·외부 자료로 확인 — 2026-11-16

- **사용자 지시:** "수행 가능한 작업들 모두 진행해줘"(대시보드의 '확인 못 함' 14건). 시점은 일요일(장 닫힘)이었다.
- **확인됨:**
  - 후보 패널(PR #153·#156): SIW API(4fbaa85 배포)에서 `/v1/screening/candidates?as_of=2026-11-13T21:00Z` 확인. 62종목, `first_seen_how`(enter_event 59, first_list 3), `enter_count`·`seconds_in_list`, `watch_coverage.gaps`, `selection_noon_utc` 값 있음. MRLN에 편입 시점·희석·구조·뉴스 검사를 실제로 돌렸다. 편입 시점 +37.91%(편입 09:01:40Z 전에 닫힌 1분봉), 구조 완료, 뉴스 `material`, 희석 `incomplete`(규칙만). 웹 미리보기에서 열 12개 표시와 구조선 6개가 MRLN 차트에 그려지는 것을 확인했다.
  - 전략 연구 코드 검사: 실제 Alpaca 봉(MRLN 1d)에서 TradingView 코드 시작점에 `matrix.new<float>`를 넣으면 "line 3, column 5: matrix.new_float() is not supported"가 표시되고 미리보기·추가 버튼이 꺼진다. Claude 전송은 하지 않았다(웹 빌드로 확인, Electron 창은 아님).
  - XKRX 달력: 키움 일봉에 2026-06-03·07-17이 없다(둘 다 휴장). `exchange_calendars` 4.13.2는 둘 다 개장일로 봄(4.13.3은 06-03만 고침) → PR #198.
  - Alpaca 1분봉·일봉 거래량 차이: 일봉에 장전·장후 포함(ADR 0050에 기록).
  - Toss 발행주식수(10종목, SEC 공시와 대조): 출처가 섞여 있다. 10-Q 표지값은 한 분기 늦을 수 있다(MRLN·SNAL은 11-12 새 10-Q가 11-15에 반영 안 됨). 역분할 종목은 8-K의 "분할 후 약 N주"를 쓰고 그 뒤 발행을 놓친다(VIVK는 실제보다 8배 이상 작음). 해외 발행사(OMH·AIXI·INLF)는 대응하는 공시를 찾지 못했다. 시가총액 추정 입력으로는 믿기 어렵다.
- **찾아서 고친 결함(별도 PR):**
  - 가격 구조 검사의 일봉 읽기가 항상 `InvalidBarsQueryError`(Alpaca 어댑터 `get_bars`는 1분봉만) → PR #196.
  - 스크립트+Argon 혼합 초안을 실제로 돌리니(카드 f53fc30c, \$0.017942) 모델이 `"    /entry"`처럼 들여쓴 경로를 줘서 맞는 규칙이 차단됨 → PR #197.
- **확인 못 함:** 장중 항목(시가총액 context 뉴스 검사, 4단계 자동 실행, G3 모의 전체 경로)은 장이 열려야 한다. 매매기법 태그 문서와 실시간·국내 조건검색은 조건(사용자 태그, 사용자 요청)이 아직 없다. 분할 조정 차트의 희석 가격선 위치는 증권이 있는 분할 종목이 필요하다. Alpaca 약관은 같은 컴퓨터 안 공유를 직접 다루지 않아 지원팀 문의가 필요하다(ADR 0046).

## 장외 체결 가격 구조: close_hold_rate 고침 — 2026-11-20

- **사용자 지시:** "여기서 고치기"(2026-11-16 배포 뒤 확인에서 찾은 문제).
- **문제:** `_path_features`가 교차마다 `holds`와 `crossings`를 같이 올려 `close_hold_rate`가 교차가 있으면 늘 1이었다.
- **변경:** 교차 다음 종가가 새 쪽에 남으면 유지로 센다. 마지막 종가의 교차는 분모에서 뺀다. 피처 버전 2.0.1. ADR 0053에 정의를 적었다(원본 정의는 미확인).
- **영향:** 점수 계산에는 쓰이지 않는다. 이미 저장된 검사 결과는 옛 값(2.0.0) 그대로다.
- **시험:** `tests/screening/test_structure_path.py` 4개(고치기 전 2개 실패 확인). `pytest tests/screening tests/contracts`, ruff, mypy 통과.

## 희석 가격선: 공시 뒤 Alpaca 분할로 환산 — 2026-11-20

- **사용자 결정:** "분할로 환산"(stock-intelligence-104 확인 중 찾은 결함).
- **결함:** XXII 워런트 71.40(10-Q 2026-08-14)을 분할 조정 차트에 그대로 그렸다. 그 뒤 2026-11-05 1:58 역분할이 있어 선이 58배 낮은 자리에 있었다.
- **변경:** 희석 검사 요약 값에 `as_of`(공시일)를 넣었다. 차트(`price-level-splits.ts`)는 분할 조정일 때 그 날짜 뒤 Alpaca 분할의 비율을 곱한다(선 이름에 "×58, 공시 뒤 Alpaca 분할 환산"). Alpaca 분할을 못 읽으면 "공시 뒤 분할 모름". ADR 0052에 규칙을 적었다.
- **한계:** 공시가 그 전 분할을 이미 반영했다고 가정한다. 11-20 전에 저장된 검사는 `as_of`가 없어 환산되지 않는다.
- **시험:** Vitest `price-level-splits.test.ts` 5개, 데스크톱 전체 521개 통과. `test_dilution.py` 갱신, `pytest tests/screening tests/contracts tests/api`, ruff, mypy, tsc, eslint 통과.

## Alpaca 약관·뉴스 문의 — 2026-11-20

- **사용자 결정:** 같은 컴퓨터 안 시세 공유(ADR 0046 3단계 전제)와 Alpaca News 미확인 점(ADR 0052 §3)을 Alpaca 지원팀에 각각 문의했다. 답을 기다리는 동안 약관 문제로 기능을 막지 않는다("우선 약관 위배 관계없이 사용해보도록 하자").
- **남은 일:** 답이 오면 ADR 0046 "Data rights"·ADR 0052 §3에 적는다. 금지하는 답이면 3단계를 되돌리거나 바꾼다.

## ADR 0046 3단계: 시세 저장소를 공용 공간으로 — 2026-11-20

- **사용자 지시:** "ADR 0046 3단계 시작해줘", PR #207 뒤 "병합·이동".
- **코드:** `SIW_MARKET_DATA_DIR`, `services/market_data/locations.py`(저장소를 여는 다섯 곳이 함께 씀), 남은 저장소가 있으면 열지 않음, `CONTRACT.json`에 `market/`(PR #207, 8db663b).
- **이동:** API를 멈추고 `data/backups/market-before-move-20261120-1640/`에 백업(`metadata.sqlite3` `.backup` 무결성 ok, `bars-ticks.tar.gz` 4,040개) → `metadata.sqlite3`·`bars/`·`ticks/`를 `~/Trading/stock-data/market`으로 옮김 → `.env`에 설정 → 8db663b로 재시작.
- **확인:** 표별 행 수와 4,040개 파일 sha256이 이동 전과 같다. API의 owner lock이 새 폴더에 생겼다. AAPL 일봉 32개, XXII 1분봉 330개(complete)가 새 쓰기 없이 캐시에서 나왔다. `data/`에는 저장소가 남지 않았다.
- **남은 것:** 읽는 프로그램은 아직 없다(읽는 쪽 계약은 처음 읽는 프로그램이 정해질 때 쓴다). 백업은 이동이 안정되면 지울지 사용자가 정한다. `data/owners/`·`data/maintenance.lock`(옛 저장소의 빈 잠금 파일)은 남아 있으나 쓰이지 않는다.

## SIW Agent 미니PC 설치 런북 — 2026-11-20

- **사용자 결정:** SIW Agent용 미니PC(GMKtec K12, 512GB SSD·16GB RAM)를 구입했다. OS는 아직 설치하지 않았고, iMac과 같은 사설 LAN에 둔다. 2TB SSD와 16GB RAM은 2026-12에 더한다. 설치 순서를 런북으로 남기기로 했다.
- **변경:** [docs/runbooks/agent-mini-pc.md](runbooks/agent-mini-pc.md)를 추가했다. Ubuntu 24.04 데스크톱 설치, LAN·SSH·방화벽, CI와 같은 도구 구성의 빌드, 첫 실행, ADR 0045 미검증 항목의 실기기 확인표, 12월 증설 절차, 실계좌 전에 남은 일을 담았다. ADR 0045 Consequences에 링크를 걸었다.
- **미검증:** 런북의 모든 단계(실제 기기에서 아직 실행하지 않음). K12의 출고 램 슬롯 구성.
- **남은 위험:** ADR 0047로 ADR 0045의 재검토 조건(실계좌 단계)이 충족됐다. 전략 이전 경로와 원격 킬 스위치가 없다.

## 기법 자료 캐시: 동시에 받을 때 서로 지우던 결함·목록 병렬 조회 — 2026-11-22

- **증상:** '원펀치매매 0.875의 비밀 2권' 미리보기가 500·502로 실패했고, 성공한 뒤에도 본문 대신 1.4KB 메타데이터 노트를 원문으로 썼다(1줄, 문단 단위). 도서관에는 197쪽 PDF 본문 층이 있었다.
- **원인:** 같은 자료의 미리보기 요청이 겹치면 `Library.fetch`가 다른 요청이 아직 쓰고 있는 캐시 폴더를 지우고 다시 만들었다. 먼저 온 요청은 받다 만 폴더에서 층을 골라 메타데이터 노트를 원문으로 저장했고, 다른 요청은 폴더가 사라져 실패했다. 잘못 저장된 캐시는 해시가 맞아 계속 다시 쓰였다.
- **변경:** 자료마다 잠금(`Library.lock`)을 둔다. 받기와 캐시 재사용 판단(`TechniqueCards._usable`)을 같은 잠금 안에서 하므로, 겹친 요청은 기다렸다가 받아 둔 캐시를 쓴다. 층은 임시 폴더(`.fetch-*`, 0700)에 받아 다 된 뒤에만 제자리로 옮긴다. 받기에 실패하면 이전 캐시를 그대로 둔다. 자료 목록의 `item get`은 6개씩 함께 돌린다.
- **실측(실제 도서관):** 목록(20건) 22.8초 → 7.2초. 2권은 잘못된 캐시를 지운 뒤 2,374줄(쪽 단위, 2구간)로 읽힘. 캐시가 없는 미리보기는 약 19초(그중 `context hydrate`가 18.6초로, 28MB PDF 원본까지 함께 받는다).
- **시험:** 동시 미리보기 2건이 한 번만 받고 원문이 맞는지, 받기 실패 때 이전 캐시가 남는지(둘 다 고치기 전 코드에서 실패). `tests/technique_cards` 97개 통과.
- **남은 것:** 배포(collector-app)와 API 재시작 전에는 실행 중인 API가 옛 코드다. 미리보기마다 도서관 CLI를 2~4번 새 프로세스로 부르고(한 번에 1~2초), 받기에 PDF 원본까지 들어오는 것은 그대로다.

## 기법 카드: 시리즈를 한 자료로 — 2026-11-22

- **사용자 요청:** "시리즈물의 경우 시리즈 내 내용물 각각이 아닌 시리즈 하나로 인식하게". 원펀치매매 0.875의 비밀 1권·2권은 Commonplace 노트에 `series`·`series_index`로 묶여 있지만, 도서관 item(11-15 수용분)과 `src/kl`에는 시리즈 칸이 없다. 도서관에 칸 추가와 두 권 재반영을 요청했다([요청 #SIW-lib-23], 세션이 메시지를 보류해 knowledge-library `docs/inbox/2026-11-22-2359-stock-intelligence-speed-and-series.md`에도 남김).
- **변경(SIW, 제안 모양 `item.series = {"name", "index"}` 기준):** 같은 시리즈의 권이 둘 이상이면 자료 목록에 `kl-series:<이름>` 하나로 보인다(`series.volumes`에 권 목록). 미리보기·추출은 권 순서대로 이어 읽고, 2권의 쪽(문단·시각)은 1권 마지막 다음부터 번호를 이어 매겨 `p. N`이 시리즈 안 한 곳을 가리킨다. 모델에는 제목에 권별 범위를 붙여 보낸다(`원펀치 (시리즈 2권: 1권 p. 1–p. 197, …)`). 이은 원문은 시리즈 캐시에 두고, 카드에는 권마다 context·revision을 `members` 칸(새 열, 기존 DB에 자동 추가)으로 남긴다. 재확인은 권마다 하고, 한 권이라도 쓰지 말라고 하면 카드 근거를 철회하고 캐시를 지운다. 종류가 다른 권(PDF와 자막)은 잇지 않는다(오류).
- **시험:** 쪽·문단·시각 잇기와 종류가 다른 권 거절, 목록에 시리즈 한 번(권 순서), 미리보기(줄 수·권 범위·재확인 결과), 한 권 철회 시 카드 철회. `tests/technique_cards` 101개 통과.
- **미확인:** 도서관이 시리즈 칸을 주기 전에는 실제 목록에 묶인 자료가 없다(실제 목록 20건, 시리즈 0). 칸 모양이 제안과 다르면 `Library.source`를 맞춘다. 화면은 바꾸지 않았다(시리즈는 이름으로 한 줄, 미리보기의 `volumes`는 아직 표시 안 함).

## 기법 카드 남은 작업 정리: 스크립트 변환 보완, 키 거절, Pine 템플릿 — 2026-11-23

- **요청:** 사용자가 "모두 진행하자"라고 했습니다(대시보드 254·202·228·207).
- **254 스크립트 우선 변환:**
  - 이름 칸이 `other`인 조건은 스크립트가 옮기지 않습니다. 원펀치매매 2권의 "피보나치 0.5 구간"이 "저가 ≥ 0.5"로 옮겨졌던 문제입니다.
  - 고정 규칙이 원문의 일부만 담았으면 모델이 그 항목을 이유와 함께 "못 옮김"으로 뺄 수 있습니다. 고정 규칙을 바꾸는 것은 여전히 막고, 이유 없이 빼면 문제로 남깁니다. 뺀 항목의 해석은 확인 목록에 올리지 않습니다. `DRAFT_VERSION = 4`.
- **202 키 거절:** HTTP 401·403이나 키 없음은 같은 모델로 다시 시도하지 않고, 다음 회사 모델로 바로 넘깁니다(대체 사유 `key`). 화면에는 "키가 거절돼(키 화면 확인)"로 보입니다.
- **228 백테스트 화면 시험:** 실행 상태를 묻는 간격을 `pollMs` 속성으로 뺐습니다(기본 1.5초). 시험에서는 20ms를 써서 2초 걸리던 시험이 0.35초가 됐습니다.
- **207 Pine 템플릿:**
  - `services/backtest/pine_template.py`가 규칙 전략을 Pine v6 전략으로 씁니다. 모델은 쓰지 않습니다. 지표는 엔진 공식과 맞는 Pine 식으로 옮깁니다(bb는 모집단 표준편차, kc는 ema ± ATR, dmi는 튜플).
  - 손절 %·ATR(체결 직전 봉의 ATR)·추적 손절·목표 %, 지정가·역지정가 주문과 만료, 시간 조건을 옮깁니다.
  - 옮기지 못하는 지표(supertrend, ichimoku, trix, uo, aroon, bbw, bbpb, hv, cmf, stochrsi, Python 지표)는 `false`로 쓰고 목록으로 보여 줍니다.
  - API는 `GET /v1/backtests/strategies/{id}/pine?version=`이고, 계약 kind는 `backtest_strategy_pine`입니다. 초안을 저장한 뒤 "Pine 템플릿" 버튼으로 보고 복사합니다.
  - ADR 0056 단계표에 L0~L4 상태를 적었습니다.
- **남은 위험:**
  - Pine 템플릿은 TradingView에서 실행해 보지 않았습니다. 문법과 엔진 일치는 코드 검토와 시험 문자열로만 확인했습니다.
  - 체결 봉의 보호 청산과 한 봉 안의 손절·목표 순서는 엔진과 다를 수 있습니다(문서와 화면에 적음).

## SIW Agent 키 탭 — 2026-11-20

- **사용자 결정:** "지금 시작". 미니PC에 첫 키를 넣으려다 SIW Agent에 키 화면이 없다는 것을 알았다(키 화면은 Research에만 있음). 공통 저장소로 키를 공유하는 안 대신 Agent에 키 화면을 넣는다([ADR 0036](decisions/0036-desktop-app-roles.md) 2026-11-20 개정).
- **변경:**
  - `agent/AgentApp.tsx`: 모의투자·실계좌 옆에 "키" 탭. Research와 같은 `KeysPanel`을 같은 로컬 API로 쓴다. 탭을 열 때만 목록을 부른다. 안내문: 키는 이 컴퓨터의 키체인에만 있고 다른 컴퓨터와 옮겨지지 않는다.
  - `i18n.ts`: `liveacct.tab.keys`, `keys.agentTitle`, `keys.agentNote`(영·한).
  - ADR 0036 개정 절, ADR 0045 키 등록 문장.
- **시험:** `AgentApp.test.tsx`에 키 탭 시험 1개(탭을 고르기 전에는 목록 호출 없음, 패널·안내문 표시).
- **바꾸지 않음:** `/v1/credentials` 쓰기의 출처 제한. Research도 같은 엔드포인트를 쓴다.
- **미검증:** 미니PC의 새 `.deb`에서 키 탭으로 실제 등록(병합 뒤 확인).

## SIW Agent 미니PC 원격 로그인 — 2026-11-23

- **사용자 결정:** "원격 로그인을 할게"(2026-11-22). 재부팅 뒤 기기 앞에 가지 않고 로그인하기 위해서다.
- **기기 설정:** GNOME 원격 로그인 3389, 데스크톱 공유 3390, ufw는 두 포트 모두 LAN에만. iMac에는 MacPorts로 FreeRDP 3.33.1을 설치했다(Mac용 Windows App은 연결 넘김 뒤 NTLM MIC 실패로 쓸 수 없음, Homebrew는 Intel Mac 완성본 없음).
- **확인:** 새 `.deb`(키 탭) 설치 뒤 재부팅 → 로컬 세션 없이 3389로 GDM 로그인 → 원격 Wayland 세션, 키링 `Locked=false` → 창을 닫아도 세션 유지 → 재접속 때 같은 세션.
- **문서:** [런북](runbooks/agent-mini-pc.md) 2a절·확인표, [ADR 0045](decisions/0045-agent-on-linux.md) 2026-11-23 개정.
- **미검증:** 실행기 설치 뒤 재부팅 → 원격 로그인으로 실행기 재기동. 키 탭으로 실제 키 등록, 키움 모의 호출.

## 운영 결정: 장중 수집기 미니PC 이전·Agent 키 탭 — 2026-11-23

- **배경:** 미국 장 시간에 이 Mac이 꺼져 있었다(11-18·11-19 장 기록 없음, 11-17은 00:57 KST에 끊김). `pmset`: `autorestart 0`, `sleep 1`. 수집기 두 개(`watch-condition`·`watch-halts`)는 macOS LaunchAgent뿐이다.
- **사용자 결정(261):** "지금 미니PC로 이전 착수". [ADR 0059](decisions/0059-market-hours-collectors-on-mini-pc.md)에 방향과 3단계(Linux 수집기 서비스 → Mac으로 사본 가져오기 → 흐름·Agent 실행)를 적었다. 구현은 단계마다 승인을 받는다.
- **사용자 결정(269):** SIW Agent 키 탭 PR #209를 병합했다(bec1bca). 미니PC 키 등록은 키 탭으로 하고, 임시 Research vite는 쓰지 않는다.
- **미검증:** 미니PC에서 키움 호출(IP), 미니PC 수집기 실행. 이전을 마칠 때까지 Mac이 꺼진 장은 계속 비어 있다.

## ADR 0059 1단계: 장중 수집기 systemd 사용자 서비스 — 2026-11-23

- **사용자 승인:** "ADR 0059 1단계 착수해줘".
- **변경:**
  - `services/collector/systemd.py`: `python -m services.collector.systemd install|start|stop|uninstall|status|print [--only condition|halts]`. `watch-condition`·`watch-halts`의 systemd 사용자 유닛을 쓴다.
    - 유닛에는 uv, 저장소, `--data-dir`만 들어가고 키는 없다. 데이터 폴더는 `--data-dir`, 없으면 `.env`의 `SIW_DATA_DIR`이다.
    - `Restart=always`(60초). linger는 쓰지 않는다. 로그는 `~/.local/state/siw-collector/`다.
    - `install`은 Linux에서만 돈다. `print`는 어디서나 유닛을 보여 준다.
  - 런북 4a절에 순서(키 등록 → Mac 수집기 정지 → 설치 → 첫 장 확인 → Mac plist 삭제)와 되돌리기를 적었다. 확인표에 두 줄을 더했다.
  - ADR 0059 1단계에 구현 내용을 적었다.
- **시험:** `tests/collector/test_systemd_units.py` 8개(데이터 폴더 결정, 유닛에 키 없음, `%`·`$` 이스케이프와 줄바꿈 거절, 설치·시작 순서, 실패 보고, 제거, Linux 밖 설치 거절). `tests/collector` 41개 통과.
- **미검증:** 미니PC에서 실제 설치와 systemd 동작, 미니PC 공인 IP에서 키움 실계좌 조건검색, 첫 장 세션 기록. 키움 실계좌 키는 사용자가 키 탭에서 등록해야 한다.
- **남은 위험:** 실계좌 실행기(ADR 0047)와 조건검색 수집기가 같은 키움 키를 함께 쓸 때 서로 연결을 끊는지는 확인하지 않았다.

## 기법 카드: 시리즈 참조를 경로가 거절하던 결함 — 2026-11-23

- **증상:** PR #215 배포 뒤 목록에는 `kl-series:원펀치매매0.875의비밀`(1·2권)이 한 줄로 보였으나, 미리보기·추출 요청이 422(요청 검사)로 거절됐다. 경로의 `ITEM_REF` 패턴이 `kl://…/item/<ULID>`만 받았다. #215 시험은 서비스까지만 확인했다.
- **변경:** `ITEM_REF`가 `kl-series:<이름>`(1~256자, 제어 문자 제외)도 받는다. 시리즈 이름 길이를 도서관 계약 0.5.1(1~256자)에 맞췄다(120자에서). 경로로 목록·미리보기·추출·없는 시리즈 404·빈 이름 422를 확인하는 시험을 더했다.
- **도서관 0.5.1 실측(CLI, 2026-11-23):** 원펀치 두 권 `item.series` index 1·2, members[].layers 기록됨. `pdf_text` 층만 assemble → hydrate 1.7~1.8초, 파일 1개 130~146KB(전에는 18.6초·28MB 원본 포함). `item_refs` 20건 일괄 조회 0.84초. SIW는 아직 둘 다 쓰지 않는다(다음 작업).

## 기법 카드: 같은 자료의 카드 여럿 — 사용자 철회, 재추출 시 새 판/새 카드 묻기 — 2026-11-23

- **사용자 결정(2026-11-23, 대시보드 221·205·253·255):** 세이코타 두 장 중 Argon `0c9f8ec6` 철회·luna `f53fc30c` 유지(205는 필요 없어짐). 재추출은 누를 때 묻기. 원펀치 1권 초안 `e6f2111b`은 저장하지 않음(1권은 자금관리·장세 참고, 전략은 2권 카드에서). 원펀치 1·2권 모호한 점 16개에 답함(API로 저장, 카드 `4ad00151` v3·`da4ba5c5` v3, 기존 조건 확인 유지).
- **변경:** 카드에 사용자 철회 칸(`user_withdrawn_at`·`user_withdrawn_note`, 근거 철회와 별개)과 `POST /v1/technique-cards/{id}/withdraw`. `POST /v1/technique-cards`는 철회되지 않은 카드가 있는 자료에 `mode`(`new_version`+`card_id` / `new_card`)를 요구하고 없으면 409 `technique_card_exists`. 새 판은 이전 추출과 확인을 `technique_card_extractions`에 남기고 확인을 비운 채 판을 올린다. 화면: 미리보기에서 새 판/새 카드 고르기(고르기 전 추출 버튼 꺼짐), 카드 화면 "카드 철회"(확인 대화상자), 목록 "사용자 철회".
- **결함 수정:** 저장된 '수정' 조건(basis `user`)을 그대로 다시 보내면 스키마 검사가 422로 거절했다(화면도 이전 수정을 다시 보냄 — 수정이 있는 카드를 다시 저장하면 실패). 검사 때만 basis를 `source`로 보고, 저장은 전처럼 `user`.
- **확인:** `pytest tests/technique_cards tests/api`, `mypy`, `ruff check`, 데스크톱 `tsc --noEmit`·`vitest run` 통과. 실제 앱 화면에서 누르는 것은 미실행(배포 뒤 Argon 카드 철회 때 확인).

## 종목 선정 흐름 남은 결정 6건 — 2026-11-23

- **사용자 결정(ADR 0057 "2026-11-23 사용자 결정", ADR 0052 §3, ADR 0046):**
  - 3단계 "장 마감" = 세션 끝 20:00 ET 유지(조기 폐장일 17:00). 주문은 6단계 16:00 취소 규칙이 따로 막는다. (mondash 143)
  - 3단계 판정 시점 20초 유지. (286)
  - 2단계 뉴스 검사를 후보마다 자동 실행한다. (184, 구현 필요)
  - 시가총액 추정의 발행주식수는 주식 희석 분석기 값을 쓰고, 없으면 Toss 값 + 경고. (251, 구현 필요)
  - 분석기 `splits.sqlite`의 `listing_changes`는 SIW에 표시하지 않는다. 병합 리더는 영향 없음(`user_version` 1, 별도 표). (211)
  - 뉴스 검사 호출은 HTTP 유지, news-analysis CLI로 바꾸지 않는다. (247)
- **코드 변경:** 없음(문서만). 184·251 구현은 종목 선정 세션 몫이다.

## 6단계 남은 결정(ADR 0057) — 2026-11-23

- **사용자 결정:** 11-16 전략 틀 변경(틀 8개)에서 남은 여섯 가지. 트레일링은 첫 익절 직후 최고가 − 1분봉 ATR(14) × 3. 고정 손절은 11-15 규칙(매수 근거 × 0.92, 못 읽으면 −7%)을 유지하고 첫 익절 뒤 본전으로 옮긴다. 돌파 매수는 현재가 위 가장 가까운 매도 압력 + 2호가. 당일 틀은 19:55 ET에 청산, 여러 날 틀은 최대 5거래일 보유, 한 종목에 둘 다 건다. 당일·여러 날은 따로 체결되고 각자 진입(눌림·돌파)은 먼저 체결된 하나만 남긴다. 수량($1,000, 보수적 $500)과 미체결 60분 취소는 8개 틀 모두에 적용.
- **변경:** 문서만([ADR 0057](decisions/0057-selection-flow-seven-stages.md) 6단계 "남은 것 결정", 사용자가 정할 것). 코드 없음.
- **구현 때 확인:** 키움 해외 모의투자가 19:55 ET 청산(정규장 밖 매도)을 받는지. 받지 않으면 청산 시각을 다시 정한다.

## 조건부 항목 점검·ADR 0047 L3 준비 — 2026-11-23

- **요청:** 대시보드의 '조건이 되면 하는 것' 6건(57·7·61·44·73·276)을 하위 세션에서 확인하고 진행(2026-11-23 사용자 지시).
- **7 메리츠 체결 시각:** 키 아직 안 옴(사용자). 확인 전까지 KST로 읽고 세션 밖은 `time_unresolved`인 지금 규칙(ADR 0043) 그대로.
- **276 시세 저장소 백업:** 이동은 안정적이다. 11-20 뒤 새 위치(`~/Trading/stock-data/market`)에만 쓰고(metadata 1.4 GB, `write_journal` 27,990행, `quick_check` ok), `data/`에 옛 저장소가 없다. 백업(96 MB) 삭제는 기한(12-04) 뒤 사용자 확인을 받고 한다.
- **44·73 Alpaca:** 공개 문서(뉴스 REST·스트림, 요금제 표, 지원 페이지)를 다시 읽었다. 11-16 확인 뒤 달라진 점이 없다: 뉴스 포함 요금제, `created_at`의 기준, 수정 기사 재전송, Benzinga 조건, 같은 컴퓨터의 다른 프로그램 사용은 여전히 문서에 없다. 요금 페이지("Unlimited API calls")와 문서 표(10,000/분)가 서로 다르다. 지원팀 답은 아직 없어 보류한다(사용자, 2026-11-23). 답이 오면 ADR 0046·0052 §3에 적는다.
- **61 L3:** 사용자가 오늘 밤 주문마다 승인으로 진행하기로 했다. 점검표와 정리한 것은 [ADR 0047 "L3 사전 점검표"](decisions/0047-live-orders-per-order-confirmation.md):
  - 조건검색 수집기가 같은 실전 키(Kiwoom1)를 써 토큰이 서로 바뀌는 문제를 찾았다 → 이번 L3는 kiwoom2로(사용자 결정).
  - 상주 실행기는 앱 설정 `repo_dir`로 배포본(`~/.local/share/siw/collector-app`)에서 돌고, 배포본에 키 없는 `.env`를 두었다.
  - main e61c15e로 SIW Agent를 다시 빌드해 설치했다(11-04 설치본은 휴지통).
  - 같은 날 모의 확인(60)이 먼저다. 실행 승인·무장·주문 승인은 사용자가 하고, 코딩 Agent는 끝난 뒤 원장·로그만 읽는다.
- **미확인:** 새 SIW Agent 실행 화면, 실행기 설치, kiwoom2 계좌의 미국주식 권한·예수금.

## 기법 카드: 시리즈 이름을 NFC로 — 2026-11-23

- **증상:** 도서관이 주는 원펀치 시리즈 이름이 분해형(NFD, macOS 파일 이름에서 옴)이라, 조합형(NFC)으로 친 `kl-series:` 참조는 404였다. 앱은 목록 값을 그대로 보내 영향이 없었다.
- **변경:** `Library.source`가 시리즈 이름을 NFC로 바꿔 둔다. `TechniqueCards.source`는 들어온 `kl-series:` 참조도 NFC로 바꿔 찾으므로, 분해형 참조(배포 전 목록 값)도 계속 맞는다.
- **시험:** NFD 이름이 목록에 NFC로 나오고, NFC·NFD 참조 둘 다 시리즈를 찾는지(고치기 전 코드에서 실패). `tests/technique_cards` 통과.

## 6단계 남은 결정·실계좌 무인 실행 초안(ADR 0057·0060) — 2026-11-23

- **사용자 결정(258, ADR 0057 6단계 "2026-11-23 사용자 결정"):** 트레일링은 첫 익절 직후 시작, 고점 −8%. 고정 손절은 11-15 규칙(매수 근거 × 0.92, 못 읽으면 −7%), 첫 익절 뒤에는 트레일링이 손절을 대신한다. 돌파 매수가는 현재가 위 가장 가까운 매도 압력 + 2호가, 없으면 당일 고가 + 2호가(11-15 추격 틀 대체). 눌림·돌파 매수를 종목당 각 1건 걸고 서로 취소하지 않는다(종목당 최대 $2,000, 보수적 $1,000). 당일·여러 날은 첫 익절 여부로 고른다(당일 청산 시각에 첫 익절을 마쳤으면 남은 수량을 넘김). 당일 청산은 애프터마켓 19:50 ET, 여러 날 보유 상한 5거래일. 보수적 수량 $500 유지. 미체결 매수 취소(60분 또는 16:00 ET)는 여러 날 틀에도 같다. "목표가 ≤ 매수가" 규칙은 지웠다.
- **사용자 결정(133):** ADR 0047은 그대로 두고 [ADR 0060](decisions/0060-live-unattended-execution-stage3.md) 초안(proposed)을 썼다. 열기 조건은 모의 무인 5거래일(대조 불일치·보호 청산 누락 0건), 실계좌 승인 체결 10건 이상, 앱 안 무장 경로, 장중 상주 장비. 초안 한도는 하루 손실 $100·주 $300(자동 킬 스위치, 보호 청산은 계속), 동시 3종목·$5,000, 처음 10거래일 25% 규모.
- **PR #220과의 관계:** 같은 날 다른 세션이 같은 6단계 항목을 기록했다(위 절). 트레일링(ATR×3 ↔ 고점 −8%), 첫 익절 뒤 손절(본전 ↔ 트레일링이 대신), 당일 청산(19:55 ↔ 19:50 ET), 당일·여러 날(둘 다 ↔ 첫 익절 여부), 동시 주문(보유 기간별 진입 하나 ↔ 눌림·돌파 각 1건 취소 없음)이 달라 사용자에게 물었고, "이 세션 답으로"를 골랐다. ADR 0057에는 #220 표를 "바뀜"으로 남겼다.
- **변경:** 문서만(ADR 0057 5·6·7단계와 "사용자가 정할 것", 새 ADR 0060, ADR 0036·0047 다시 볼 조건 연결, ADR 목록). 코드 없음.
- **구현 때 확인:** 키움 해외 모의투자가 정규장 밖(19:50 ET) 매도를 받는지(받지 않으면 사용자에게 다시 묻기). 여러 날 보유를 위해 보호 상태(트레일링 고점)가 날을 넘겨 유지되는지와 장 시작 갭 처리. 트레일링 고점을 봉 안 고가로 볼지 종가로 볼지 백테스트와 맞추기.
- **남은 결정:** ADR 0060을 열 때 하루 주문 수 한도, heartbeat 끊김·대조 불일치 때 자동 킬 스위치, 실계좌 장외 주문, 평가 손실 계산 가격.

## 기법 자료: 도서관 0.5.1 일괄 조회·PDF 글자 층만 받기 — 2026-11-23

- **사용자 지시:** "일괄 조회·pdf_text 층 반영도 진행해"(도서관 회신 #SIW-lib-23, 계약 0.5.1).
- **변경:** 자료 목록은 `item get`에 `item_refs`(한 번에 50개까지)로 한 번에 묻는다. 0.5.1 전 도서관(`INVALID_REQUEST`)이면 예전처럼 6개씩 한 건씩 묻는다. 일괄 조회는 members를 주지 않아 목록의 `eligibility`는 비어 있다(화면은 쓰지 않음, 미리보기·추출은 단건 조회로 그대로 받는다). 원문 받기는 단건 `item get`의 `members[].layers`에 `pdf_text`가 있으면 그 층만 assemble·hydrate한다. 층 이름이 없는 자료(영상·옛 수용분)는 전처럼 모든 층을 받는다.
- **실측(실제 도서관, CLI):** 목록 20건 7.5초 → 2.6초. 원펀치 1·2권 받기 약 19초 → 6.6·5.1초(145,904·129,440바이트, PDF 원본 안 받음). 영상(xaQbzSl7Z1U)은 9.4초로 그대로.
- **시험:** 일괄 조회 한 번(null 항목 건너뜀), 0.5.1 전 도서관에서 한 건씩, `pdf_text` 층만 assemble. `tests/technique_cards` 통과.

## 뉴스 검사 자동 실행·시가총액 주식 수(ADR 0057 184·251) — 2026-11-23

- **추가:** `services/api/screening_news_auto.py`(`NewsAutoRunner`). 미국 세션 동안 30초마다 그날 후보 중 뉴스 검사가 없는 종목에 한 번씩(틱마다 한 개, 처음 보인 순서) check B를 요청한다. 패널 검사가 있으면 건너뛰고, 오류는 다시 돌리지 않으며, 기다리는 검사가 남으면 새로 요청하지 않는다. `result.news_auto.requested_by: "news_auto"`로 구별. NIR 월 상한 도달(`nir.state: stopped`)의 첫 시각을 로그·보고에 남긴다. `SIW_SCREENING_NEWS_AUTO=0`이면 끔.
- **변경:** 뉴스 검사 코드를 `NewsChecks`(`services/api/screening_news_routes.py`)로 빼서 라우트와 실행기가 같이 쓴다. 시가총액 주식 수는 cutoff 뉴욕 날짜보다 앞선 세션에 저장된 희석 검사의 분석기 `shares_outstanding.as_of`를 먼저 쓴다(`shares_from_dilution`; 근거 공시 날짜도 그날보다 앞서야 함). 없으면 진행 중인 세션은 Toss 값과 경고(`result.shares_note`), 끝난 세션은 보내지 않는다. 출처 `siw:dilution-shares_x_1m-close:…`.
- **시험:** `tests/screening/test_news_auto.py` 6개, `tests/screening/test_material.py`에 2개 추가·1개 수정. `./scripts/verify.sh` 결과는 PR에 적는다.
- **미확인:** 실제 장중 자동 실행, NIR 비용과 상한 도달 시점, 분석기 주식 수가 실제로 쓰인 비율(그날 처음 후보가 된 종목은 Toss로 내려갈 수 있음).

## 규칙 빌더 확장: 기준봉 피보나치 셋업(ADR 0061) — 2026-11-23

- **사용자 결정(대시보드 317):** 원펀치 2권 카드(`da4ba5c5` v3)의 세 진입 방식(원펀치 0.75 / 투펀치 0.5·0.75 각 50% / 0.875)을 초안으로 만들기 전에 엔진을 먼저 확장한다("엔진 확장 먼저"). 범위는 ADR 0061 전부, 2차 상승 고점은 첫 체결 때 고정, 위험 비중 `risk_pct` 포함, 항목 선택은 API와 데스크톱 체크박스.
- **엔진(`services/backtest/strategy.py`·`setup.py`·`engine.py`):**
  - 규칙 전략의 선택 필드 `setup`(`kind: base_fib`): 기준봉 조건 `base`, 2차 상승 봉 조건 `breakout`(`{"base": ...}`로 기준봉 값), 기다릴 봉 수, 다리 1~4개(선 비율·몫·매도 사다리), 손절선, 첫 목표 뒤 본전 손절. 있으면 `entry`·`exit`·주문·손절 필드는 받지 않는다. 기존 전략의 지문은 그대로다.
  - 상태: 대기 → 기준봉 → 무장 → 보유. 모두 확정 봉의 종가 뒤에 움직인다. 고점은 돌파 봉부터 직전 확정 봉까지의 최고가이고 첫 체결 때 고정한다(체결된 봉의 고가는 쓰지 않음). 매수는 다리마다 지정가(뚫고 지나가야 체결), 손절은 저가 ≤ 선, 목표는 고가 > 선. 봉 안에서 다리가 체결된 봉에서는 목표를 보지 않고, 본전 손절은 다음 봉부터.
  - 분할 진입은 거래 한 건(평균 진입가, 수량 합)이고 체결은 다리마다 남는다. 새 청산 사유 `breakeven_stop`, 새 주문 상태 `cancelled`(계약 스키마 갱신).
  - `sizing.mode: risk_pct`(셋업에서만): 다리 수량 = 자산 × % × 몫 ÷ (다리 가격 − 손절선).
  - 새 지표 `tv`(거래대금 근사 = 종가 × 거래량, 차트에도 추가, parity 픽스처 포함).
- **막은 곳:** 모의 실행 승인(`RunPlan`)·실행기 신호는 셋업 전략을 거절한다. 매매 복기 신호 도구·what-if는 셋업 전략을 평가하지 않는다. Pine 템플릿은 `unsupported`로 알린다. 데스크톱 규칙 편집기는 셋업 전략을 폼으로 열지 않고 저장된 정의를 그대로 둔다.
- **초안(`strategy_draft.py`, `DRAFT_VERSION` 5):** 요청에 `items`(카드 항목 번호)와 `label`. 고르지 않은 항목은 모델에 보내지 않고 `excluded`로 남으며 못 옮김에 세지 않는다. 모델 안내에 셋업 형식을 넣었다. 셋업의 기다릴 봉 수와 `tv` 사용은 "원문에 없는 읽기"로 저장 전 체크를 받는다. `GET /v1/technique-cards/{id}/draft-items`. 스크립트 변환은 "종가가 전일 종가 대비 N% 이상"을 `roc`(길이 1) ≥ N으로 옮긴다.
- **화면:** 초안 패널에 "이 초안에 쓸 항목" 체크 목록과 "방식" 이름 칸, 지난 초안 목록에 방식 이름.
- **254:** 이미 PR #216으로 닫혀 있었다(피보나치 비율이 든 `other` 칸은 스크립트가 옮기지 않음). 이번에 따로 고칠 것은 없다.
- **확인:** `pytest`(새 `tests/backtest/test_setup.py` 20개, 초안 선택·셋업 초안 시험 포함), `ruff`, `mypy`, 데스크톱 `vitest`(초안 패널·지표 parity). 실제 Argon 초안 3개는 배포 뒤 사용자 비용 승인을 받고 만든다(미실행).
- **남은 위험:** 카드의 "300억"은 원화 기준이라 미국 주식에는 맞지 않는다. 초안은 카드 숫자를 그대로 쓰고 바꾸는 것은 사용자가 정한다. 지정가를 매일 옮기는 체결이 책과 얼마나 다른지는 첫 백테스트에서 본다.

## 기법 카드 검사: '기준 없음' 오탐과 '계산 못 하는 값' 표시 — 2026-11-23

- **증상:** 카드 841c304b('(최종)프로그램(국내+ETF용)')에서 숫자 기준이 있는 조건(거래대금 50억 이상, 5일 상승률 +20%, 5일 변동폭 10%, NAV 괴리율 ±0.5%)이 "기준 없음"으로 표시됐다. 원인은 왼쪽 값의 종류가 `other`이면 "비교 대상 없음"으로 본 판정이다. 거래대금은 이름(`trading_value`)이 있는데 종류 칸에 맞는 값이 없었다.
- **사용자 결정:** "오탐+표시 이름 고치기"(어휘 추가는 하지 않음).
- **변경:** `checks.not_computable` 추가(검사 판 2). 비교 기준은 있으나 SIW가 모르는 값을 비교하면 `not_computable`("계산 못 하는 값"), 이름이 알려진 값은 종류가 `other`여도 표시하지 않는다. 화면에 새 표시와 사용 요약의 개수를 더했다. 준비됨 조건은 그대로(어떤 표시든 사용자가 처리해야 함).
- **실제 카드 재검사:** #6 표시 없음, #7·#9·#11 계산 못 하는 값, #10·#12·#13 기준 없음(그대로). 저장된 카드는 다음 재확인 때 새 검사로 바뀐다(같은 원문일 때).
- **시험:** `tests/technique_cards` 통과(새 시험: 알려진 이름·모르는 값·비교 없음 구분), 화면 `TechniqueCardsScreen.test.tsx` 13개·`i18n.test.ts` 통과, 타입 검사 통과.

## 7단계 실행 승인과 한도(ADR 0057·0037) — 2026-11-23

- **사용자 결정(320):** 원문 "1. 가 2. 별도 논의 3. 한도 올림 4. 별도 논의", 확인 "1-1 가 3-1 200만 원 3-2 별도 논의". 전략(8개 틀)과 한도만 한 번 승인하고, 종목은 "그날 선정 흐름을 지난 종목" 규칙으로 승인한 것으로 본다. 무장은 사용자가 끄거나 킬 스위치가 켜질 때까지 유지. 1건 주문 한도 100만 원 → 200만 원.
- **별도 논의:** 장중 가격대 수정 반영, 결과 보기, 빈 한도(일 주문 수·일 손실·하루 종목 수·종목별 보유).
- **변경:** 문서만(ADR 0057 7단계 "실행 승인과 한도"와 "사용자가 정할 것", ADR 0037 "Changed (2026-11-23)" 줄). 코드 없음. 실행기의 종목 허용목록·한도 코드는 구현 때 바꾼다.

## 뉴스 검사: 다른 회사 기사 걸러내기(회사명 보내기) — 2026-11-23

- **증상:** MRLN 뉴스 검사 결과에 MERLIN Properties 어닝콜 자료와 Satellogic 기사가 섞였다. 뉴스 공급자(MarketNewsAPI, Finnhub)가 다른 회사 기사에 MRLN 태그를 붙인 것이 원인이다.
- **뉴스 분석기 쪽 수정(회신 #SIW-news-1):** news-analysis PR #15(`a43921d`), news_check 1.3. 기사마다 `ticker_match`(confirmed·assumed·mismatch)를 매기고, mismatch 기사는 `articles`에 남기되 범주·결론에서 빼 `ticker_mismatch`에 모은다. 요청 `context.company_name`(1~120자)을 받으면 여러 종목 태그 기사도 판정한다.
- **SIW 변경:** 검사 B 요청 `context`에 종목 디렉터리의 회사명(`company_name`)을 시가총액과 별개로 넣는다(디렉터리가 없거나 이름이 없으면 보내지 않음, 공급자 호출 없음). 카드 요약에 `ticker_mismatch`를 두고, 다른 회사 기사는 "최근 기사"로 보이지 않으며 걸러낸 건수를 표시한다. `versions.ticker_match_version`을 기록한다. 검사 판 `screening-news-5`.
- **시험:** `tests/screening`·`tests/api` 219개 통과(새 시험: 회사명 전송·공백 정리, 이름 없음·조회 실패 시 context 없음, mismatch 기사 제외 요약), 화면 vitest 535개, 타입 검사·prettier·ruff·mypy 통과.
- **미확인:** 실제 서비스로 회사명을 넣은 검사(장중 확인 — mondash 182·325와 함께). 디렉터리 이름은 Alpaca 종목 목록의 법인명이라 뉴스 표기와 다를 수 있다(분석기 판정은 문자열 기준).

## 2026-11-23 후보 패널: 지난 세션을 '지금 기록 중'으로 표시하던 문제

- 원인: `read_watched`는 기준 시각(장 마감 또는 `as_of`)까지만 본다. 감시가 그 시각 뒤에 끝났으면(11-13은 다음 날까지 이어짐) `open_now`가 참이 되어, 지난 세션도 "기록 중"으로 보였다.
- 고침: `read_watched(..., now=)`를 받는다. 기준 시각이 `now`보다 앞이면 `open_now`는 항상 거짓이다. 후보 문서와 흐름 API가 `now`를 넘긴다.
- 검사: `tests/screening/test_screening.py::test_a_read_cut_before_now_is_not_recording_now`, `pytest tests/screening` 통과, ruff·mypy 통과.

## 2026-11-23 SEC 공유 잠금 동시 시험(ADR 0046, mondash #321)과 SIW 쪽 양보

- 시험: SIW `SharedSecFiles.request_turn`과 분석기 `SecClient`(분석기 1a10906, `rate_lock=default_rate_lock()`)가 같은 `~/Trading/stock-data/sec.lock`으로 각각 30회 실제 SEC 요청을 동시에 보냈다(스크립트는 세션 scratchpad, 저장소 밖).
- 결과(고치기 전): 60회 모두 200, 15.1초, 어느 1초 구간이든 최대 5회(한도 10/s 이하), 전송 겹침 0, 최소 간격 0.227초. 그러나 잠금에 대기열이 없어 SIW 30회가 연달아 잠금을 다시 잡았고, 분석기는 7.5초 동안 들어오지 못했다(순서 `aa s×30 a×28`).
- 고침: SIW는 자기 차례 직후 다음 차례 전에 잠금 없이 `YIELD_SECONDS`(0.1초, 분석기 시도 간격 0.05초의 두 배)를 쉰다. 고친 뒤 같은 시험: 최대 5회/초, 겹침 0, 분석기의 최대 대기 0.9초.
- 분석기도 연달아 잡으면 SIW가 7.5초 기다렸다(SIW 잠금 대기 상한 60초). "주식 희석 분석기" 세션에 요청(#SIW-dil-4)해 분석기 7082b90에 `HOST_YIELD_SECONDS = 0.1`이 들어갔다.
- 3차(양쪽 양보): 60회 모두 200, 최대 5회/초, 겹침 0. 차례가 번갈아 돌고(`aa (sa)×28 ss`) 자기 요청 사이 최대 대기는 SIW 0.93초, 분석기 0.92초.

## 뉴스 검사 장중 확인(ADR 0057 182·325·98) — 2026-11-25

- **확인:** 11-23·11-24 저장 결과와 11-25 프리마켓 첫 검사로 뉴스 자동 실행(후보마다 한 번, 오류 0), 시가총액 context(분석기 주식 수 19%·32%), NIR 블록(추론, `status` 불변), NIR 비용(하루 약 $0.08, 월 상한 $15에 닿지 않음), 회사명 전송(7/7)을 확인했다. 숫자는 ADR 0057 "장중 확인".
- **코드 변경:** 없음(문서만).
- **`ticker_mismatch`(11-26 확인):** 11-25 세션 97종목에서 기사 12건을 걸러냈다(검사 7개).

## 2026-11-25 API 재시작 원인(mondash 323)과 Toss 무체결 종목 시세(mondash 322)

- **323 원인:** 11-23 오후의 API 재시작은 충돌이 아니라 배포였다. 세션들이 PR을 병합할 때마다 배포본(`~/.local/share/siw/collector-app`)을 `origin/main`으로 옮기고 `launchctl kickstart -k`로 다시 띄웠다. 근거: 배포본 reflog의 checkout 시각(15:30·15:37·16:07·16:19·16:33·16:48·22:52·23:03 KST)과 세션 기록의 `kickstart` 명령 시각이 맞고, `api.err.log`에는 예외 없이 모두 정상 종료(`Shutting down` → `Finished server process`)만 있다. 16:33 프로세스(PID 26000)는 시작이 끝나기 전(17초)에 또 다시 띄워져 launchd가 강제 종료(-9)했고, 다음 프로세스가 응답하기까지 1분 가까이 걸렸다. 시스템 로그(`log show`)에는 11-23 기록이 남아 있지 않았다(11-25 16:09 배포는 `service inactive: com.siw.api.serve`로 남음). 모듈 읽기는 지금 3.7~4.5초다.
- **323 조치:** 코드 수정 없음. README "상시 실행"에 다시 띄우는 동안 요청이 실패한다는 점과, 연달아 병합할 때는 마지막에 한 번만 다시 띄우고 `/health`를 확인한 뒤 다음을 띄우라는 줄을 넣었다. 흐름 API 느림(mondash 187)과는 관계없다.
- **322 원인:** 데이마켓에서 아직 체결이 없는 종목(11-23 16:37 KST PARA)은 Toss가 시세 시각을 비워 보낸다. `toss_quotes._utc`가 이를 잘못된 자료로 보고 `502 provider_data_invalid`("Toss returned a quote without a valid timestamp")를 냈다. 같은 시각 AAPL은 정상.
- **322 고침:** 시각이 비었거나 null이면 "체결 없음"으로 본다: `last: null`(시각 없는 가격은 현재가로 쓰지 않음), 호가·체결·가격 제한도 시각 없는 항목은 빼거나 null. 시각이 있는데 못 읽으면 여전히 502이고, 메시지가 어느 값인지(last trade·order book·trade·price limit)와 받은 값을 말한다. 화면 `실시간 시세` 패널은 현재가와 체결이 모두 없으면 "이 출처에서 이번 세션에 아직 체결이 없어 현재가가 없습니다"를 보인다. 실시간 스트림(`toss_stream`)은 원래 시각 없는 프레임을 건너뛰어 바꾸지 않았다.
- **시험:** `tests/market_data/test_toss_session.py` 9개 통과(새 3개: 무체결·시각 없는 가격·못 읽는 시각 메시지), 화면 `QuotePanel.test.tsx` 2개(새)·`i18n.test.ts` 통과, `tsc` 통과.
- **미확인:** 실제 무체결 종목의 Toss 원래 응답 모양(어느 필드가 비는지). 11-25 17:06 KST에는 PARA도 체결이 있어 재현하지 못했다. 시험은 `timestamp`가 null·빈 문자열인 경우를 가정한다.

## 2026-11-25 조건검색 미확인 항목 정리(ADR 0048·0051, mondash #59)

- **한 일:** 수집기 기록(`data/screeners/kiwoom_condition_watch.sqlite3`, 읽기 전용)으로 남은 미확인을 확인했다. 코드 변경 없음. 결과는 ADR 0051 "Record check on 2026-11-25"와 ADR 0055 미확인에 적었다.
- **확인:** 실시간 편입·이탈(usa20290)은 11-09~11-24 열 세션, 구독 312개, 이벤트 12,702건으로 동작한다. 새 날의 첫 구독과 정규장 개장 뒤에도 이벤트가 온다. 갱신 276번 중 경계 차이 9번은 1종목씩이고 8번은 경계 26초 안의 깜빡임, 1번(AIXI 11-13)은 알림 없는 이탈 하나. 목록 최대 68종목(100 상한 미도달). 필드 `907`은 모두 `2`라 HRTX·CDT·SDA 편입 이유를 설명하지 못한다.
- **남은 미확인:** `907`의 뜻, 100종목 상한이 실시간 목록에도 걸리는지, 1회 검색 20쪽 초과(목록이 최대 68종목이라 일어난 적 없음; 넘으면 잘림 표시), 국내 조건식(`ka10171`~`ka10174`, 사용자 요청 없음), SIW_당일급등주의 실제 조건(사용자 대기, mondash #118).

## 2026-11-25 흐름 API 속도(ADR 0057 U-a, mondash #187)

- 원인: 장중 매분 후보마다 하루치 1분봉을 Alpaca에서 다시 받아 캐시에 쓰고 다시 읽으며 계약 검증을 세 번 했다(마지막 15분이 미확정이라 캐시 재사용 불가). 한 종목 1.71초 중 1.46초가 jsonschema 검증. 판정 계산(`timeline`)은 11-14에 이미 선형으로 고쳐져 있었다.
- 고침: `services/screening/flow_bars.py` `SettledBarsMemo` — 확정된 앞쪽은 메모리에 두고 첫 미확정 분부터만 읽는다. 출처·리비전이 다르면 잇지 않는다. 판정·계약 변경 없음.
- 전후(가짜 Alpaca + 임시 캐시, 후보 10개, 매분): 6.7~6.9초 → 1.0~1.2초, 매분 받은 봉 5,600 → 120~130개, 판정 동일. 실제 API 기준값: 지난 세션(11-24, 86개) 첫 호출 145초·다시 5.2초.
- 검사: `tests/screening/test_flow_bars.py` 6개, `tests/screening/test_flow_watch.py`, ruff·mypy, 전체 pytest.
- 미확인: 장중 실제 API 전후 수치(배포 뒤), 앱 화면의 "지금 수급(3단계)" 열(#144).
- **장중 실측(2026-11-27 단축장, 배포본 5894822·pid 20719, 재시작 없음):** 10:00~10:11 ET(15:00~15:11 UTC) 매분 25초에 `/v1/screening/flow`를 12번 불렀다(읽기만).
  - 후보 29~30개(`ok` 28~29, `unsupported` 1). 첫 호출 9.2초, 이후 11번 3.1~3.6초. 모두 HTTP 200. 앱이 꺼져 있어 그 세션의 첫 호출로 보인다(다른 호출이 있었는지는 확인하지 않음).
  - 같은 분에 메모를 끈 이전 방식(같은 코드·데이터, 별도 프로세스)은 21.0초. 후보 30개의 응답이 필드까지 모두 같았다(판정 18 `eligible`, 10 `excluded`, 1 `halted`).
  - 기준값과 비교: 11-20 이전 코드 27~30개 9~14초 → 3.1~3.6초. 11-24 86개(첫 145초·다시 5.2초)와 같은 규모는 이날 후보가 적어 재지 못했다.
  - 휴장일(11-27 KST 오전) 11-25 세션 사전 시험: 99개, 메모 있는 API와 이전 방식의 응답이 모두 같음.
- **#144(앱 화면):** 미확인. 측정 시각에 SIW Research가 꺼져 있었고 화면 접근 요청은 사용자가 거부했다. API 응답은 매번 60초 안(최대 9.2초)에 왔고 후보마다 3단계 상태가 있어, 패널 열이 비는 원인이던 시간 초과는 이 규모에서 일어나지 않는다. 화면에 열이 채워지는지는 사용자가 장중에 앱을 열어 봐야 한다.

## 2026-11-25 실계좌 런북: L3 순서와 ADR 0060 열기 조건 표

- **배경:** SIW 세션 재편(2026-11-25)으로 "SIW 실계좌" 하위 세션이 대시보드 61(L3 첫 실주문)·7(메리츠 체결 시각)·315(ADR 0060 재확정)를 맡았다.
- **확인(읽기만):** `data/live_orders.sqlite3`·실계좌 실행기 로그·launchd 서비스 모두 없음 → L3 미실행. `data/paper_orders.sqlite3`는 승인·의도·제출·체결 0건. 무장 경로는 여전히 출처 헤더만 본다.
- **변경:** [docs/runbooks/live-orders.md](runbooks/live-orders.md)를 추가했다. 현재 상태, L3 당일 사용자 순서(모의 먼저), 사후 확인(Agent 읽기만), 메리츠 체결 시각 조건, ADR 0060 열기 조건 충족 표(네 조건 모두 미충족). ADR 0047 점검표와 ADR 0060 "Revisit when"에서 링크했다. 코드 변경 없음.
- **미실행:** 시험(문서만 바꿈).
- **추가(같은 날):** 상위 세션 배정으로 ADR 0060 §5 '열기 조건 3 설계안'(앱 안 확인 경로 A~E, 추천 B 보안 키+하루 만료)을 적었다. 사용자 선택 대기, 코드 없음.

## Pine 확인 안내: TradingView 대조와 실제 스크립트 표본 — 2026-11-25

- **배경:** 대시보드 248(실제 TradingView 스크립트로 변환율 재측정)과 298(Pine 템플릿을 TradingView에서 돌려 백테스트와 비교)은 사용자가 TradingView에서 해야 한다.
- **추가 `docs/runbooks/pine-tradingview-check.md`:**
  - 298: 로컬 실행 `run-98194b2769bd`(042700 일봉, 돈치안 20/10, 거래 3건, +8.32%)의 Pine 템플릿(v1)에 기간 조건 두 줄을 더한 스크립트, TradingView 설정, 엔진 거래 3건 표, 비교 순서와 미리 아는 차이(KRX·NXT 통합 봉, 정수 수량, 기간 끝)를 적었다.
  - 248: 스크립트를 `data/pine-samples/<이름>/*.pine`(커밋 안 됨)에 넣는 형식과 측정 명령. 명령은 `local-assistant`로 다시 돌려 같은 결과(지표 14개 중 1개 변환)를 확인했다.
- **미검증:** 템플릿은 여전히 TradingView에서 실행되지 않았다. 사용자 결과를 받으면 차이를 분석해 여기에 더한다.

## 7단계 장중 수정·결과 보기·빈 한도(ADR 0057) — 2026-11-25

- **사용자 결정(320):** 원문 "바로 정정, 새 승인 없음 (추천)", "손절 위아래 모두 따라감", "SIW Agent 주문·체결 기록 (추천), 장 마감 뒤 하루 요약 (추천), 틀 8개별 누적 성과, 주 1회 검수 때 함께", "3종목·$300·20건·$2,000". 장중 가격대를 고치면 걸린 매수는 새 승인 없이 바로 정정(60분 시계는 처음 건 시각), 첫 익절 전 보유 수량의 손절은 고친 근거 × 0.92로 위아래 모두 옮김, 익절은 그대로. 결과는 원장 화면·하루 요약·틀별 누적·주 1회 검수 네 곳. 모의 한도: 하루 새 종목 3, 일 손실 $300(킬 스위치), 일 주문 20건, 종목별 보유 $2,000. ADR 0060 실계좌 한도와 별개.
- **해석으로 채운 것:** 킬 스위치·주문 수 한도는 새 진입만 막고 보호 청산은 계속 낸다. 정정은 새 주문 1건. 여러 날 틀로 넘어온 수량은 하루 종목 수에 넣지 않는다.
- **변경:** 문서만(ADR 0057 7단계 "장중 수정·결과·한도"와 "사용자가 정할 것"). 코드 없음. 구현은 따로 승인.

## 2026-11-26 키움 해외 모의 장외 매도·STOP 점검 명령(ADR 0044, mondash #316)

- 추가: `python -m services.paper_trading.probe`(`orders`·`order`·`cancel`)와 `KiwoomPaperBroker.probe_order`. 주문당 1주, $1,000 이하, `--yes` 필수. 모의 실행기가 무장 중이거나 킬 스위치 중이면 거절한다. 모의 원장에 쓰지 않는다. 실행기는 계속 지정가만 낸다.
- 확인: `tests/paper_trading/test_probe.py`(가짜 키움 서버). 실제 모의 서버에는 `orders` 조회만 보냈다(휴장, 0건).
- 남은 일: 실제 장외 매도·STOP 접수 시험. 계획과 결과는 ADR 0044 "장외 매도·STOP 점검 준비". 같은 날 모의 실행기 확인(#60)과 겹치지 않게 날을 나눈다.

## 기법 카드 결정 반영과 윗꼬리 지표 — 2026-11-26

- **사용자 결정("추천대로", 대시보드 326·334·175):**
  - 카드 841c304b('(최종)프로그램(국내+ETF용)'): #7은 "5봉 전 종가 대비 상승률 < 20%"로 고쳤다(초안에서 `roc` 길이 5). #9(5일 변동폭)·#10(상한가 뒤 3일 하락)·#11(NAV 괴리율)·#12(15:20~15:30 매수)·#13(16~18시 매도)은 원문 그대로 확인했다. API로 저장했고 카드는 v2 준비됨이다. 모호한 점 10개는 사용자 답을 기다린다(초안은 답 없이도 만들 수 있지만, 그 항목은 "옮기지 못함"으로 남는다).
  - 원펀치 2권 세 전략에 윗꼬리 30% 이하 조건을 넣기로 했다. 원본(`strategy-398dc6bfc8c5` 원펀치 0.75, `strategy-fa2cee4fc3de` 투펀치, `strategy-f831e5901c64` 0.875)은 그대로 두고, 배포 뒤 기준봉 조건에 `upper_wick_pct ≤ 30`을 더한 v2 세 개를 따로 저장한다.
  - 영상 ZZ63LNy4r6M(RSI 3중 확인)·DQ84IeyzntQ(볼린저 밴드 타기)는 자막이 영어 자동 번역이었다. 한국어 자막으로 다시 받기를 도서관에 요청한다. "v2 확인 평가 뒤" 조건은 11-14 모델 배정 확정 때 평가가 끝나 이미 지났다.
- **확인:** 원펀치 2권 Argon 초안 세 개는 11-23에 만들었고, 11-25에 전략으로 저장됐다(위 11-23 절의 "미실행"은 그 뒤 실행됨).
- **변경:** 지표 `upper_wick_pct` 추가([ADR 0061](decisions/0061-base-bar-fibonacci-setup.md) §2-1). 엔진(`indicators.py`)과 차트(`indicators.ts`)에 넣고 parity 픽스처에 사례를 추가했다. 초안 안내에 이름을 넣고 `DRAFT_VERSION`을 6으로 올렸다.
- **시험:** `pytest tests/backtest tests/technique_cards tests/custom_indicators` 통과(새 시험: 봉 길이 대비 값·봉 길이 0, 기준봉 윗꼬리 조건으로 걸러짐). `ruff`·`mypy` 통과. 데스크톱 `tsc`, `vitest` 536개 통과(백테스트 지표 개수 35 → 36).
- **다른 세션 안내(11-25):** KDI "외국인 투자자 주식매매행태 분석 및 시사점"(`kl://kl-lib/item/01M83GGWHTV44HABEXFAWN25D1`)은 글자가 깨져 있어 도서관의 다음 수용 전까지 카드 근거로 쓰지 않는다(대시보드 344).

## 2026-11-26 5단계 가격대 계산(ADR 0057 5단계, mondash #358)

- **한 일:** `services/screening/price_levels.py` 순수 계산 모듈. 4단계 사실(희석 공급 가격, 장외 체결 봉우리)·1분봉·2단계 전략·기준 시각으로 눌림·돌파 틀의 매수가·첫 익절·손절·트레일링·수량과 근거·'근거 없음' 사유를 낸다. Decimal, 미래 자료 차단. 규칙과 해석은 ADR 0057 "5단계 계산 구현".
- **하지 않은 것:** API·패널 표시, 6단계 스크립트, 주문.
- **검사:** `pytest tests/screening/test_price_levels.py` 10개 통과, ruff·mypy 통과.
- **확인 필요(종목 선정 세션):** 보수적 전략의 돌파 틀을 켜 둔 해석, 장외 봉우리 가격을 칸 가운데로 쓴 점, 희석 값 중 사실 상태만 쓰는 점, 분할 미보정.

## 7단계 구현 1: 모의 한도 4개·하루 요약(ADR 0057) — 2026-11-27

- **사용자 승인:** "남은 것 진행하자" → 범위 "모의 한도 4개 + 하루 요약 (추천)". 장중 정정·손절 이동·틀별 누적은 6단계 스크립트(대시보드 359) 뒤로 미룸.
- **변경:** `services/paper_trading/limits.py`(새 한도 3개, 이유 `daily_new_instrument_limit_exceeded`·`daily_loss_exceeded`/`daily_loss_unknown`·`position_amount_exceeded`), 새 `services/paper_trading/daily.py`(평균 원가 손익·하루 요약), `runner.py`(사실 계산, 하루 손실 도달 시 킬 스위치), `store.py`(계좌 체결·당일 매수 종목·미체결 매수 금액), `__main__.py`(`summary`), `services/api/paper_routes.py`(승인 필드, `GET /v1/paper/day-summary`), 계약 `PaperOrderLimits` 선택 필드 3개·`PaperDaySummary`, SIW Agent 승인 마법사 한도 칸(기본 20건·3종목·$300·$2,000, 1건 200만 원).
- **시험:** `scripts/verify.sh` 통과(ruff·mypy, pytest 1,586개, 계약 생성 일치, 화면 vitest 542개). 새 시험 `tests/paper_trading/test_stage7_limits.py`, API 시험 2개, 화면 vitest 승인 마법사 시험 갱신.
- **미확인:** 실제 키움 모의 체결로 하루 손실·킬 스위치를 확인하지 않았다(모의 무장 운영 때 확인). 하루 요약 화면은 없다(API·CLI만).

## ADR 0057 구현 단위 착수 순서 확정 — 2026-11-28

- **사용자 결정("이대로 확정", 대시보드 139):** (a) U-a·U-b·U-c 장중 확인 → (b) 5단계 가격대·6단계 스크립트(SIW 종목 선정)와 보호 주문 확장(SIW 주문 실행) → (c) 7단계(SIW 주문 실행) → (d) 주 1회 희석 검수 → (e) 조건 시뮬레이터·외부 검토. 자세한 내용은 [ADR 0057](decisions/0057-selection-flow-seven-stages.md) "구현 단위"의 "착수 순서"에 있다.
- **확정 시점 상태:** 5단계 계산 모듈(358)과 7단계 구현 1은 이미 들어갔다. 6단계 스크립트·계약 승인 요청(359)은 3단계 장중 확인 뒤에 한다.
- **변경:** 문서만 바꿨다(ADR 0057, 이 파일). 기능 시험은 미실행.

## 카드 1b7a80be 한국어 자막 2판과 새 판의 근거 철회 이어받기 고침 — 2026-11-28

- **한 일:** 도서관 [회신 #SIW-lib-24]로 DQ84IeyzntQ 자막이 한국어 원어 자막(ko-orig)으로 바뀌었다(옛 층 superseded). 사용자 승인("Re-extract")으로 카드 1b7a80be를 2판으로 다시 뽑았다. `google/gemini-4-argon` 1회, 입력 10,425·출력 2,399 토큰, $0.04484. 조건 4개(진입 2·청산 1·손절 1), 인용은 한국어, 모호함 3개(상단 근처 범위·중심선 거리·스퀴즈 폭 기준). 1판은 `technique_card_extractions`에 남는다. 첫 시도(job c5c9a611…)는 API가 다른 세션 시험으로 멈춰 "app closed during the extraction"으로 끝났고 카드는 바뀌지 않았다.
- **발견한 결함:** 새 판을 넣는 `CardStore.replace`가 `withdrawn`을 그대로 두어, 옛 층 재확인(`unknown`)으로 켜진 "evidence withdrawn"이 새 자료(재확인 `conditional`)에서 뽑은 2판에도 남아 카드가 영영 준비되지 못했다.
- **고침:** `replace`가 `withdrawn = 0`으로 시작하고, 이전 판의 값은 추출 기록에 남긴다. ADR 0056 §3 "새 판"에 한 줄을 더했다.
- **시험:** `tests/technique_cards` 전부 통과(새 시험 `test_a_new_version_from_usable_evidence_clears_the_old_withdrawal`, 고치기 전에는 실패 확인), ruff·mypy 통과.
- **남은 것:** 배포 전까지 실행 중인 API의 카드 1b7a80be는 여전히 "evidence withdrawn"으로 막혀 있다. 배포 뒤 이미 저장된 행은 이 고침으로 바뀌지 않으므로, 한 번 더 새 판을 뽑거나 저장소 행을 고쳐야 한다(사용자 결정).

## 희석 스트레스 모델 입력 결정 — 2026-11-28

- 사용자 결정(대시보드 -91): 희석 스트레스 모델의 희석 축은 주 1회 검수의 희석 LLM 결과를 입력으로 쓴다. 흐름 안(4·5단계)은 규칙만 결과 그대로. ADR 0057 "주 1회 검수 (흐름 밖)"에 기록.
- 코드 변경 없음. 계산 엔진은 구현 순서 (d)에서 착수.

## 원펀치 2권 3전략 1판·2판 백테스트 비교 — 2026-11-28

- **요청:** 사용자 "원펀치 2권 v2 전략 백테스트 돌려줘", Toss 일봉 외부 호출 승인("Run it"·"Toss로 실행"). 2판은 기준봉 조건에 `upper_wick_pct ≤ 30`(윗꼬리 30% 이하, ADR 0061 §2-1)만 더한 판이고 1판은 그대로다.
- **설정(1판 기존 실행과 같음):** 국내 20종목(115310·311390·051980·053950·322000·009540·475460·417180·052400·032820·114840·014970·026040·249420·278470·077970·114190·064350·039830·205470), 2025-11-25~2026-11-24 일봉, 분할 수정주가, 시작 1,000만 원, 수수료 0.1%, 슬리피지 0, 다음 봉 시가 체결. 데이터 `toss-kr`(KRX+NXT 통합), 리비전 `toss-kr-adjusted-r1:1d:split:asof-2026-11-28`, 4,880봉, 빠진 구간 0. 경고 21개는 모두 "수정주가는 11-28 기준 기업 행위로 조정됨".
- **결과(1판 = 2판, 모든 지표 같음):**

  | 전략                                    | 판    | 실행                                | 거래  | 승률        | 순손익          | 최대 낙폭     |
  | --------------------------------------- | ----- | ----------------------------------- | ----- | ----------- | --------------- | ------------- |
  | 원펀치 0.75 `strategy-398dc6bfc8c5`     | 1 / 2 | run-ee6b44dae4e3 / run-96c2b14c979c | 0 / 0 | —           | 0% / 0%         | 0% / 0%       |
  | 투펀치 0.5·0.75 `strategy-fa2cee4fc3de` | 1 / 2 | run-56f3920e439b / run-6680c28e5ae5 | 2 / 2 | 100% / 100% | +0.83% / +0.83% | 0.13% / 0.13% |
  | 0.875 `strategy-f831e5901c64`           | 1 / 2 | run-9e0903a9d9ae / run-0210f6de982a | 0 / 0 | —           | 0% / 0%         | 0% / 0%       |

  투펀치 거래 두 건(032820 01-22 진입 +42.3%, 322000 03-03 진입 +39.6%, 둘 다 목표가 청산)은 두 판에 똑같이 나왔다. 같은 기간 동일 비중 보유는 -36.2%.

- **해석:** 이 20종목·1년에서는 윗꼬리 조건이 걸러 낸 진입이 없다. 거래가 0~2건이라 두 판의 차이를 판단할 근거가 되지 못한다. 걸러 낸 기준봉 후보 수는 따로 세지 않았다(미확인).
- **중간 사고:** 15:12경 다른 세션의 #342 시험으로 API가 수십 초 멈춰 첫 실행 `run-460634b1eff3`이 failed("the app stopped while this run was in progress")로 남았다. API가 다시 뜬 뒤 6회를 처음부터 다시 돌렸다.
- **변경:** 문서만(이 파일). 코드·시험 변경 없음.

## 2026-11-28 API 시작이 몇 분 걸리던 원인(mondash 390)

- **원인:** API가 시작할 때(lifespan의 `provider.get()`) 시세 저장소를 열면서 죽은 프로세스가 남긴 쓰기·작업을 찾는다(`_recover_interrupted_writes`·`_recover_interrupted_jobs`). 그 조회 `WHERE state IN ('pending','renamed')`에 인덱스가 없어 `write_journal` 전체를 읽었다. 이 표에는 끝난 행 28,905개(manifest·파일 목록 약 532MB)가 쌓여 있다. 디스크 캐시가 비면 이 전체 읽기가 몇 분 걸렸다(11-28 17:01쯤 재시작 뒤 17:03:28에야 200, 앱 빌드 세션의 `sample`에 오버플로 페이지 읽기. 같은 날 다른 재시작은 약 50초).
- **고침:** 마이그레이션 `0003_open_work_indexes.sql`로 끝나지 않은 행만 담는 부분 인덱스 2개를 만든다. 실제 저장소 복제본에서 그 조회는 22.3초 → 0.02초. 인덱스는 배포 뒤 첫 시작에서 한 번 만들고, 복제본에서 19초 걸렸다(그 한 번은 시작이 그만큼 늦다).
- **검증:** `tests/market_data/test_storage.py`(조회가 인덱스를 쓰는지 `EXPLAIN QUERY PLAN`으로 확인). 실제 API 재시작 시간은 배포 때 확인한다.

## 2026-11-28 ADR 0060 열기 조건 3: Mac 서명·미니PC 검증(C)·끌 때까지 선택

- **사용자 결정:** 질문 카드 "C Mac 서명·미니PC 검증", "끌 때까지", 보안 키 "아직 안 삼", 단계 2 "무인 무장에만". 같은 날 먼저 낸 "B로 하고 만료는 하루"는 다시 물어 "C·끌 때까지"로 확정했다. ADR 0060 §5에 기록했고, ADR은 proposed 그대로, 코드 없음.
- **남은 구현 단위(0060 accepted 뒤 별도 승인):** Mac Secure Enclave 서명, 미니PC 공개키 등록·매 주기 검증, Mac → 미니PC 전달 경로(끄기·킬 포함).

## 카드 1b7a80be 2판(볼린저 밴드 워킹) 첫 백테스트 — 2026-11-28

- **요청:** 사용자 "Run v2 backtest on 1b7a80be", 종목·기간은 "원펀치 시험과 같게".
- **초안:** 스크립트 변환(`model: script`, 비용 0, 모델 호출 없음). 카드 항목 4개 중 0·1·3만 썼다. 항목 2("상단에서 떨어져도 중심선 위면 팔지 않는다")는 스크립트가 "종가가 상단 아래로 내려가면 청산"으로 바꿔 원문과 반대가 되어 뺐다(첫 초안 `d9daf65a…`은 저장하지 않음). 저장한 초안 `c347469d…` → 전략 `strategy-b87c113d9378` "볼린저 밴드 워킹 (1b7a80be 2판)" 1판.
- **규칙:** 진입 = 20일 중심선이 전날보다 높고 AND 종가가 중심선을 위로 돌파. 청산 = 종가 < 중심선. 비중 자산의 10%, 최대 10종목, 손절·목표가 없음. 모호함 3개(상단 근처 범위·중심선 거리·스퀴즈 폭)는 답하지 않은 채.
- **설정:** 원펀치 2권 비교와 같음(국내 20종목, 2025-11-25~2026-11-24 일봉, 분할 수정, 1,000만 원, 수수료 0.1%, 슬리피지 0, 다음 봉 시가). `toss-kr` 리비전 `toss-kr-adjusted-r1:1d:split:asof-2026-11-28`, 4,880봉, 빠진 구간 0.
- **결과(`run-9b1ffcc1d448`):** 거래 102건, 승률 24.5%, 순손익 -14.6%(수수료 18.6만 원 포함), 최대 낙폭 16.4%, 손익비 0.69, 노출 73%. 같은 기간 동일 비중 보유는 -36.2%. 이익은 322000(+75.6만)·032820(+22.6만)·115310(+16.1만)에 몰렸고 20종목 중 15종목이 손실. 끝에 열린 포지션 2개(417180·039830).
- **해석:** 중심선 돌파마다 들어가고 중심선 아래 종가마다 나가 잦은 속임 돌파에 잘린다. 원문이 거르는 "멀리 달아난 자리·스퀴즈 뒤 첫 확장" 같은 조건이 모호함으로 빠져 있어 원문 기법의 검증으로 보기 어렵다.
- **변경:** 문서만(이 파일).

## 카드 1b7a80be 3판(모호함 답 반영) 전략 2판 백테스트 — 2026-11-28

- **앞 절과의 관계:** 앞 절의 1판 결과는 원문과 반대로 옮겨진 항목 2("상단에서 떨어져도 중심선 위면 팔지 않는다")를 **뺀** 규칙으로 냈으므로 청산 규칙(종가 < 중심선)은 원문대로다. 항목 2를 반대로 옮기던 스크립트 결함은 PR #264로 고쳐 배포했다(64679a7). 고친 변환으로 스크립트 초안을 다시 만들면 항목 2는 "못 옮김"이 되어 1판과 같은 규칙이 나오므로 다시 돌리지 않았다.
- **모호함 답(사용자 지시 "Answer the 3 ambiguities"로 이 세션이 정함, 원문에 숫자가 없어 원문 예시 기준 추정값):** ① 상단 근처 = %B(`bbpb` 20, 2) ≥ 0.8인 날이 이틀 연속 ② 종가가 중심선(SMA20)보다 10% 넘게 위면 진입하지 않음(원문 예시 14%가 "멀리 달아난 자리") ③ 스퀴즈 = 밴드 폭(`bbw`) ≤ 15%(원문 예시 돌파 직전 13.4%), 출발 힌트일 뿐 진입 조건에는 넣지 않음. 카드 3판에 저장했다.
- **초안:** Argon 초안 `646cd6ca…`($0.0131)은 진입·청산을 조건 하나씩으로 줄이고 답을 쓰지 않아 저장이 막혔다(7개). 다시 부르지 않고 답 그대로 규칙을 직접 써서 같은 전략 `strategy-b87c113d9378`의 **2판**으로 저장했다(같은 카드·같은 기법의 다음 판이라 새 전략으로 나누지 않음). 1판은 그대로 남는다.
- **2판 규칙:** 진입 = 중심선 상승 AND 종가 ≤ 중심선 +10%(`env` 20, 10 상단) AND (%B ≥ 0.8 이틀 연속 OR 종가가 중심선 위로 돌파). 청산 = 종가 < 중심선. 비중 10%, 최대 10종목.
- **결과(`run-25ed2a6fead6`, 앞 절과 같은 20종목·1년·Toss 일봉 asof 2026-11-28, 빠진 구간 0):**

  | 판  | 실행             | 거래 | 승률  | 순손익 | 최대 낙폭 | 손익비 |
  | --- | ---------------- | ---- | ----- | ------ | --------- | ------ |
  | 1   | run-9b1ffcc1d448 | 102  | 24.5% | -14.6% | 16.4%     | 0.69   |
  | 2   | run-25ed2a6fead6 | 124  | 22.6% | -1.2%  | 23.0%     | 0.98   |

- **해석:** 2판 개선은 거의 032820 한 건(01-08 4,000원 → 03-05 15,690원, +291%, +281만 원) 덕분이다. 빼면 약 -29%이고 20종목 중 14종목이 손실이다. 답이 추정값이고 결과가 한 건에 달려 있어 기법이 통한다는 근거로 보지 않는다.

## 2026-11-28 SIW_당일급등주 조건식 기록(ADR 0055, mondash #118)

- **한 일:** 사용자가 보낸 조건식 화면과 답으로 ADR 0055에 "SIW_당일급등주 조건식"을 적었다. `A and B and C and (R or S) and (T or U)`: 주식(ETF 제외), 시가총액 10억 달러 이하, 당일 거래량 100만 주 이상, (전일 종가 대비 당일 고가 +30% 또는 당일 저가 대비 고가 +30%), (현재가 > 당일 시가 또는 > 전일 종가). 일봉은 프리마켓·애프터마켓 포함, OTC 제외, 종목 범위로 warrant·unit·우선주·pipe 등 제외. 코드 변경 없음.
- **확인:** 하락 종목(HRTX·CDT·SDA) 편입은 S·T 경로로 설명된다.
- **미확인:** 세 종목이 실제로 S·T로 통과했는지(봉으로 재계산 안 함), 종목 범위에서 빠지는 유형 전체, "(중)"의 뜻(사용자 결정으로 무시).

## Finnhub 구독 종료 때 SIW 저장본 — 2026-11-28

- **사용자 결정("지우지마", 대시보드 86):** 구독이 끝나도 `screening.sqlite3` 뉴스 검사 문서 안의 Finnhub 기사 글과 판정은 지우지 않는다. 앞으로 들어오는 검사도 지금처럼 복사해 둔다. 약관의 삭제 조항과 어긋난다는 점을 사용자에게 보인 뒤 받은 답이다. 기록은 [ADR 0052](decisions/0052-daily-candidate-screening.md) "삭제"에 있다.
- **당시 범위:** 뉴스 검사 544건 가운데 354건(세션 11-13~11-27)에 Finnhub 기사가 들어 있다. `public_sources.sqlite3`에는 Finnhub 기록이 0건이다. 원본 저장본은 news-analysis가 맡는다.
- **변경:** 문서만 바꿨다. 기능 시험은 미실행.

## 스크립트 변환이 "하지 않는다" 규칙을 반대로 옮기던 결함 고침 — 2026-11-28

- **발견:** 카드 1b7a80be 2판 항목 2 "상단에서 떨어져도 중심선 위에 머무는 한 팔지 않는다"의 칸이 `close cross_below bollinger_upper`(청산)로 뽑혀, 스크립트 초안이 "종가가 상단 아래로 내려가면 청산"을 넣었다. 원문과 반대다. 그 백테스트에서는 이 항목을 빼고 돌렸다.
- **고침:** `script_rules.convert`가 진입·청산 규칙이 될 항목의 문장에 부정("지 않/지 말/안 사·팔", do not·don't·never)이 있으면 옮기지 않고 이유("the text says when not to act; the slots read as when to act")를 남긴다. 그런 항목은 모델 초안으로 가거나 "못 옮김"이 된다. "목표가는 두지 않는다" 같은 쓰지 않음(absent) 항목은 그대로 옮긴다.
- **영향 확인:** 저장된 카드 조건 54개를 옛 코드·새 코드로 옮겨 보니 바뀌는 것은 1b7a80be 항목 2 하나뿐이다. 부정이 들어간 나머지 6개는 원래 못 옮기던 것이거나 absent다. 이미 저장한 초안·전략은 바뀌지 않는다.
- **시험:** `tests/technique_cards/test_script_rules.py`에 3개(부정 규칙 3문장은 남김, 평범한 규칙은 옮김, absent는 옮김), `tests/technique_cards` 전부 통과, ruff·mypy 통과. `docs/FEATURES.md` L3 줄에 한 문장 더함.

## 2026-11-28 SIW_당일급등주 편입을 Alpaca 봉으로 재계산(ADR 0055, mondash #382)

- **한 일:** HRTX·CDT·SDA(11-09) 첫 편입 시각 직전까지의 Alpaca SIP 1분봉(04:00부터, 가격 그대로)으로 A·B·C·R·S·T·U를 다시 계산했다. 같은 방식으로 11-09·11-10·11-24 프리마켓 첫 편입 60건도 보았다. 코드 변경 없음. 결과 표는 ADR 0055 "봉으로 다시 계산".
- **결과:** 닫힌 봉으로는 세 종목 모두 재현되지 않는다(HRTX·CDT는 C, CDT·SDA는 R·S). 60건 중 가격 조건은 46건이 맞지만 거래량 조건(04:00부터 100만 주)은 17건만 맞는다. 키움 일봉의 프리마켓 값(특히 거래량)이 SIP와 다르다. 시가총액(B)은 UNKNOWN.
- **미확인:** 차이의 원인. 키움 미국주식 일봉·분봉 조회(읽기 전용)로 가를 수 있다.

## 2026-11-28 systemd 정지 때 신호 처리기 교착 수정

- **증상(미니PC 실측):** SIW Agent "설치하고 시작"이 `systemctl --user restart com.pensivetraveler.siw.agent.runner.service`를 부를 때 90초 동안 `stop-sigterm`에 머물다 SIGKILL로 끝났다. `paper runner stopped` 로그가 없었고 uv·python 둘 다 `futex_do_wait`였다. 그동안 앱이 systemctl을 기다려 "응답 없음" 창이 떴다.
- **원인:** `signal.signal(SIGTERM, lambda *_: stop.set())`. `Event.set()`은 내부 잠금을 잡는다. 처리기는 주 스레드에서 돌므로, 그 잠금을 주 스레드가 쥔 사이(처리기 안이나 `Event.wait()` 안)에 신호가 오면 같은 스레드가 자기 잠금을 기다려 멈춘다. systemd 기본 `KillMode=control-group`은 uv와 python 모두에 SIGTERM을 보내고 uv가 자기 몫을 python에 넘겨 python이 두 번 받는다. Mac 재현: SIGTERM 세 번에 100회 중 1회 멈춤(작업 지시의 측정은 200회 중 15회). 잠금을 쥔 채 신호를 받으면 매번 멈춘다.
- **변경:**
  - `services/stop_signal.py`(새 파일) `stop_on_signals()`: `signal.set_wakeup_fd`로 CPython의 C 처리기가 신호 번호를 파이프에 쓰고, 파이프를 기다리는 데몬 스레드가 Event를 설정한다. Python 처리기는 아무것도 하지 않는다(잠금 없음). 처음 시도한 "Python 처리기가 파이프에 쓰기"는 OS가 신호를 주 스레드가 아닌 스레드에 주면 주 스레드가 `wait()` 시간 초과까지 깨지 않아 300회 중 2회 5초를 넘겼다. 이 방식으로 300회 중 0회.
  - 적용: `services/paper_trading/service.py`, `services/live_trading/service.py`, `services/collector/cli.py`(`run`·`backfill`·`watch-condition`·`watch-halts`).
  - 유닛에 `KillMode=mixed`: 실행기(`apps/desktop/src-tauri/src/systemd.rs`)·수집기(`services/collector/systemd.py`). SIGTERM은 uv에만 가고 uv가 python에 한 번 넘긴다(Mac에서 uv 0.12.23으로 확인). 정지 시간 초과 뒤에는 전처럼 모두 SIGKILL. 이미 설치된 유닛은 다시 설치해야 바뀐다. ADR 0045 표에 "정지" 행을 더했다.
- **시험:** `tests/test_stop_signal.py` 3개(실행기 모양 루프에 SIGTERM 5번씩 40회 모두 5초 안 종료, Event 잠금을 쥔 채 신호 3번에도 설정됨(옛 처리기는 여기서 매번 멈춤), `siw-collector run`이 SIGTERM 3번에 `stopped`로 끝남). 유닛 시험 두 개에 `KillMode=mixed` 확인 추가.
- **미검증:** 미니PC에서 수정본으로 `systemctl --user restart` 반복(PR 본문의 명령).

## 2026-11-28 SIW_당일급등주 편입: 키움 봉으로 원인 확인(ADR 0055, mondash #393)

- **한 일:** 키움 미국주식 일봉·분봉(usa06012·usa06011)을 읽기 전용으로 조회해 Alpaca SIP와 비교했다. 코드 변경 없음. 결과는 ADR 0055 "키움 봉으로 원인 확인".
- **확인:** 키움 영업일은 뉴욕 04:00–17:59이고, 야간 거래(20:00–03:59)는 앞 영업일에 붙는다. 키움 분봉에는 SIP 1분봉에 없는 체결가가 있다(SDA 11-09 08시대 저가 0.2447). 이것으로 SDA·HRTX의 가격 조건이 설명된다. 키움 분봉 거래량은 SIP보다 적고, 일봉 거래량은 SIP 하루 합과 같다.
- **미확인:** 조건식이 프리마켓에 쓰는 "[일]거래량"(당일 누적으로는 HRTX 07:01 편입이 안 됨). 편입 순간의 키움 실시간 값을 기록해야 가를 수 있다(기록기 변경 필요, 범위 밖).

## 2026-11-28 정지 신호 헬퍼: 종료 중에 늦게 온 신호로 -15 종료 수정

- **요청:** SIW 총괄 [요청 #SIW-main-2]. main CI(@80b8405, run 46136853321)에서 `test_repeated_sigterm_always_stops_the_runner_loop`가 `-15 == 0`으로 가끔 실패.
- **원인(Mac에서 확인):** CPython은 인터프리터 종료(finalize) 때 Python 처리기가 달린 신호를 SIG_DFL로 되돌린다. 루프가 끝난 뒤 이 구간에 늦게 온 SIGTERM이 프로세스를 기본 동작으로 죽였다. 끝날 때까지 SIGTERM을 계속 보내면 수정 전 코드는 400회 모두 -15였다.
- **변경:** `services/stop_signal.py`가 atexit에서 그 신호들을 SIG_IGN으로 바꾼다(종료 처리는 SIG_IGN을 되돌리지 않는다). 바꾸는 순간 이미 잡힌 신호에 CPython이 찍는 "ignored due to race condition"은 그 순간에만 건 `sys.unraisablehook`으로 숨기고 바로 되돌린다. hook을 계속 걸어 두면 600회 중 3회 SIGSEGV가 나서 그렇게 하지 않았다. 수정 뒤 같은 시험 600회 모두 종료 코드 0, stderr 없음.
- **실제 운영 영향:** `KillMode=mixed` 유닛에서는 python이 SIGTERM을 한 번만 받으므로 이 구간에 늦게 오는 신호가 없다. 옛 유닛(control-group)에서도 SIGTERM에 의한 종료는 systemd가 정상 종료로 보고, `... runner stopped` 로그는 그 전에 남는다. 이번 수정은 그 경우도 종료 코드 0으로 만든다.
- **시험:** `tests/test_stop_signal.py::test_signals_until_exit_do_not_kill_a_stopped_process`(종료할 때까지 SIGTERM을 퍼부어도 0·stderr 없음, 10회). 수정 전 코드로 돌리면 -15로 실패함을 확인했다.

## 2026-11-28 미니PC 장중 수집기 설치(ADR 0059 1단계, mondash #304·#270·#26)

- **한 일:** 사용자가 미니PC SIW Agent 키 탭에 키움 모의·실계좌, Alpaca 키를 등록했다. Mac LaunchAgent 두 개를 `bootout`·`disable`(plist 유지)한 뒤, 미니PC에 `services.collector.systemd install`로 수집기 두 유닛을 켰다(뉴욕 2026-11-30 04:00부터 기록 대기). 모의 실행기를 "설치하고 시작"으로 등록했다. PR #268 병합 뒤 미니PC에서 앱을 다시 빌드(`tauri build --bundles deb` 19초)·설치해 실행기·수집기 유닛에 `KillMode=mixed`를 넣었다.
- **확인:** 키링의 모의 키로 `mockapi.kiwoom.com` 토큰 발급(공인 IP는 iMac과 같음). SSH `systemctl --user stop` 1초, 화면 킬 스위치 `halted=true` 저장. 수정본에서 실행기 restart 20회 모두 0.1초 안, SIGKILL 없음.
- **새로 안 것:** `uv run --env-file`은 따옴표 없는 공백 값에서 그 줄부터 끝까지 변수를 버린다. `bootout`만 한 LaunchAgent는 Mac 재로그인 때 다시 뜬다. systemd는 10초에 5번 넘게 시작하면 `start-limit-hit`. 모두 런북에 적었다.
- **미검증:** 미니PC 공인 IP에서 키움 실계좌 조건검색 구독과 첫 장 세션 기록(12-01 확인 뒤 Mac plist 삭제), 로그인 직후 실행기·키링 순서, 키링 잠김 창, 재부팅 뒤 재기동(2026-12 증설 재부팅 때).

## 비교값 배수 `mult`와 카드 841c304b(국내 ETF 종가 단일가) 첫 백테스트 — 2026-11-28

- **발견:** 카드 841c304b 4판에서 스크립트 초안(`2aca5fbe…`, 비용 0)을 만들었더니 "20일 평균 거래량의 1.3배 이상"이 `volume ≥ volma(20)`으로, "0.7배 이하는 제외"가 `volume > volma(20)`으로 바뀌었다. 변환이 조건 칸의 숫자를 버렸고, 규칙 엔진에는 곱셈이 없었다. 이 초안은 청산 규칙도 없어 저장하지 않았다.
- **고침(PR #271, 6f742d2, 배포함):** 규칙 엔진의 지표·가격 비교값에 선택 칸 `mult`(0.0001~1000)를 더했다. `offset`과 함께 쓸 수 있고, 쓰지 않으면 기존 지문은 그대로다. 스크립트 변환은 칸의 숫자를 `mult`로 옮기고, 볼린저 밴드(bb·bbw)에서는 표준편차 배수로 본다. 화면 규칙 편집기에는 아직 `mult` 칸이 없다.
- **배포 중 일:** API를 다시 시작하는 2초 사이에 SIW Research 앱이 main 체크아웃(293a76b, #271 없음)으로 자체 API를 띄워 8765를 잡았다. 상주 API는 bind 실패(종료 코드 3)로 재시작을 반복했다. 사용자 승인("멈추고 진행")을 받았을 때는 그 API가 이미 내려가 있었고, 상주 API가 포트를 잡았다. 앱이 API가 내려간 틈에 옛 코드로 자체 API를 띄우는 동작은 남은 위험이다.
- **전략:** `strategy-6110ad6c389d` "841c304b 국내 ETF 종가 단일가 (카드 조건)". 규칙은 직접 썼다.
  - **1판(카드 조건):** 진입 조건은 아래 8개다.
    - 20일선 > 60일선, 종가 > 20일선
    - 거래량 ≥ 20일 평균 × 1.3, 그리고 > × 0.7
    - 종가 > 252봉 최고가 × 0.65, 그리고 > 252봉 최저가 × 1.15
    - 거래대금(`tv`, 종가×거래량) ≥ 50억
    - 5일 상승률(`roc` 5) < 20%
  - **2판:** 1판에 카드 모호함 답(원문 기준 추정값) 둘을 더했다.
    - 뒤 5봉 최고가·최저가가 앞 5봉보다 모두 높다(`dc` 5, `offset` 5).
    - 최근 5봉 중 하루라도 거래량 ≥ 20일 평균 × 1.5.
  - **공통:** 청산 = 항상(하루 보유 뒤 다음 시가에 판다). 원문의 "종가 단일가 매수 → 당일 16시 시간외 매도"를 일봉 엔진에서 근사한 것이라 원문보다 하룻밤 더 보유한다. 동시 보유 3종목(사용자 답 "상위 3종목"), 종목당 자산의 33%.
  - **표현 못 한 조건(카드 결정대로 뺌):** 5일 변동폭, 상한가 뒤 하락, NAV 괴리율, 시장 동조성, 갭 뒤 급등, 시가총액, 변동폭 반복, AI SCORE 순위. 신호가 3개를 넘는 날은 AI SCORE가 아니라 종목 코드 순서로 들어간다.
- **설정:** 국내 ETF 20종목, 2024-11-25~2026-11-24 Toss 일봉, 분할 수정, 1,000만 원, 수수료 0.1%, 슬리피지 0, 다음 봉 시가.
  - 종목: 069500 229200 122630 233740 102110 360750 133690 305720 091160 091170 117700 139260 381170 364980 278530 396500 449450 466920 091230 252670
  - 엔진에 지표 워밍업이 없어 252봉 필터가 첫 1년을 막는다. 실제 진입은 2025-12-08부터다.
- **결과:**

  | 판  | 실행             | 거래 | 승률  | 순손익 | 최대 낙폭 | 손익비 | 노출  |
  | --- | ---------------- | ---- | ----- | ------ | --------- | ------ | ----- |
  | 1   | run-d5efaccb6419 | 165  | 55.2% | +33.2% | 14.0%     | 1.51   | 22.6% |
  | 2   | run-c96d10d6a809 | 121  | 59.5% | +53.8% | 12.1%     | 2.59   | 15.6% |

- **집중도:** 한두 건에 몰리지 않았다.
  - 1판: 가장 큰 거래 5건이 순이익의 57%이고, 가장 큰 1건(139260, +42.5만)을 빼도 +29%다. 손실 종목은 6개다.
  - 2판: 가장 큰 5건이 38%이고, 1건(139260, +53.7만)을 빼도 +48%다. 손실 종목은 4개다.
  - 이익은 반도체·IT·건설 섹터 ETF(091230·091160·139260·117700)에서 났다.
  - 레버리지·인버스(122630·233740·252670)는 거래가 없다.
- **해석의 한계:**
  - 벤치마크 +81.1%는 2년 동일 비중 보유라 매매가 있던 뒤 1년과 기간이 다르다.
  - 종목은 오늘 고른 목록이라 생존 편향 경고가 있다.
  - 2판 답은 추정값이다. 청산은 근사다.
  - 원문의 핵심인 오후 체결강도와 AI SCORE를 쓰지 않았다.
  - 그래서 원문 기법의 검증이 아니라 "원문의 일봉 거름 조건 + 하루 보유"의 결과로 본다.
- **변경:** 문서만(이 파일). 코드는 PR #271.

## 2026-11-28 조건 기록기: 편입 순간 키움 시세 기록(ADR 0051·0055, mondash #393)

- **한 일:** 사용자 지시("#393 기록기 변경 진행해줘")로 `watch-condition`이 편입(`enter`)마다 키움 usa20100(미국주식 현재가 종목정보)을 작업 스레드에서 조회해 `kiwoom_condition_watch.sqlite3`의 새 표 `entry_quotes`에 원본 그대로 남긴다. 요청·응답 시각을 함께 남기고, 실패하거나 대기열(500)이 차면 `error` 행으로 남긴다. 이탈·목록은 조회하지 않는다. `export-condition`은 이벤트에 `entry_quote`를 붙인다.
- **변경:** `services/market_data/kiwoom_quotes.py`(새 파일, usa20100만 부르는 REST 클라이언트), `services/collector/condition_watch.py`(`EntryQuoter`, 표·내보내기), `services/collector/cli.py`.
- **시험:** `tests/market_data/test_kiwoom_quotes.py` 4개, `tests/collector/test_condition_watch.py` 2개 추가. 전체 pytest 통과, ruff·mypy 통과(시험 파일의 기존 mypy 오류 4개는 main에도 있다).
- **실확인:** 2026-11-28 kwcli로 SDA usa20100 응답 필드 확인(`acc_trde_qty`, `mac` 천USD 등). 수정본 기록기로 실제 편입을 받은 기록은 아직 없다.
- **할 일:** 돌고 있는 기록기(미니PC 또는 Mac)를 수정본으로 다시 배포·재시작해야 반영된다. 그 뒤 프리마켓 편입 몇 세션으로 "[일]거래량"을 가린다.

## 2026-11-28 SIW Research: 상주 API가 재시작 중이면 API를 띄우지 않고 기다림(mondash #423)

- **요청:** SIW 기법 카드·원펀치 [요청 #SIW-card-1]. 20:36:42 PR #271 배포로 `launchctl kickstart -k`를 실행했다. 2초 뒤 막 켠 SIW Research(pid 91678)가 `/health` 무응답을 보고 main 체크아웃(293a76b, #271 없음)에서 `uv run uvicorn`으로 8765를 잡았다. 상주 API는 `[Errno 48]`로 재시작을 반복했고, 그동안 `mult` 전략은 거절됐다.
- **원인:** 앱은 켜질 때 한 번 `/health`를 보고, 응답이 없으면 패키징 때 기록한 저장소에서 API를 띄운다. 상주 API는 재시작할 때 시작 처리(lifespan)가 끝나야 포트를 잡으므로 50초~5분 동안 포트가 빈다.
- **변경:** `apps/electron/api-process.cjs`에 `residentService()`·`waitForApi()`를 추가했다. `main.cjs`는 상주 서비스 plist가 있으면 API를 띄우지 않고, 창을 연 채 최대 6분 기다린다. 그래도 응답이 없으면 `launchctl print`·로그 위치를 담은 오류 창을 띄운다. plist가 없는 Mac에서는 예전처럼 저장소에서 띄운다. ADR 0028을 고쳤다.
- **시험:** `apps/electron/test/api-process.test.cjs` 3개를 추가해 `npm test` 17개가 통과했다. 설치된 앱으로 배포 중 재현하는 시험은 미실행이다(새 빌드 설치 필요).
- **남은 것:** 앱의 API를 누가 껐는지는 확인하지 못했다. API가 돌아온 뒤 화면이 저절로 회복되는지는 확인하지 않았다(화면 곳곳에 "다시 시도"는 있다).
- **설치(2026-11-28 21:06, 사용자 지시 "Rebuild and install Research after #275 merges"):** main 467a05a로 다시 빌드해 `/Applications/SIW Research.app`에 설치했다. 예전 앱은 휴지통으로 옮겼다.
  - `repoDir`는 예전과 같이 메인 체크아웃이다.
  - app.asar sha256은 `2e16d016…`이고, 서명은 하지 않았다.
- **배포 중 재현 시험(설치본, 사용자 지시 "Test Research during an API restart"):**
  - **방법:** 진행 중인 백테스트가 없는지 확인하고 Research를 종료했다. 21:10:57에 `launchctl kickstart -k gui/$(id -u)/com.siw.api.serve`를 실행하고, 3초 뒤 Research를 켰다. 5초마다 8765를 잡은 프로세스, collector-app이 아닌 uvicorn, `/health`, Research 프로세스를 기록했다.
  - **결과(통과):**
    - 21:11:07에는 포트가 비었고 `/health`는 응답이 없었으며, 다른 uvicorn도 없었다.
    - 21:11:14에 상주 API(pid 90976, collector-app)가 포트를 잡아 `/health` 200이 됐다.
    - 21:11:51까지 collector-app이 아닌 uvicorn은 끝내 뜨지 않았다. Research(pid 91029)는 계속 살아 있었다.
    - API 로그에서 Research가 봉·세션·스크리닝 후보·흐름을 200으로 받았다. API가 돌아온 뒤 화면 데이터도 이어서 받은 것이다.
  - **미확인(mondash #427):** 이번에는 API가 약 14초 만에 떴다. 그래서 상주 API가 6분 안에 뜨지 않을 때의 오류 창은 시험하지 못했다. API 시작이 1분 넘게 걸리는 다음 배포에서 확인한다.

## 규칙 편집기에 비교값 배수(`mult`) 칸 — 2026-11-28

- **요청:** 사용자 "Add mult field to the rule editor UI".
- **발견:** 편집기는 저장된 규칙 전략을 다시 불러온다(`rulesDraftOf`). 그런데 `mult`를 몰라서, PR #271 뒤에 `mult`가 든 전략을 열고 다시 저장하면 배수가 말없이 빠졌다. 예를 들어 `strategy-6110ad6c389d` 1판이 그렇다. 2판은 중첩 any라 편집기가 열지 않는다.
- **변경:**
  - `OperandDraft`의 지표·가격에 `mult?: string`을 더했다. 저장 JSON에는 값이 있을 때만 넣으므로 기존 지문은 그대로다. 불러올 때는 문자열이나 숫자를 문자열로 받는다.
  - `RuleBuilder`의 지표·가격 비교값마다 "몇 봉 전" 옆에 배수 칸을 두었다. 자리표시는 "× 1"이고, 비우면 1이다.
  - 지표를 바꿔도 배수는 유지된다.
  - i18n 한국어·영어 키 3개를 더했다(`bt.mult`·`bt.multShort`·`bt.multHint`).
- **시험:**
  - `backtest-model.test.ts`: 왕복 시험에 `mult`(지표 1.3·가격 0.65)를 넣었고, 쓰지 않으면 빠지는지 본다.
  - `BacktestScreen.test.tsx`: 배수 칸 입력이 저장 정의의 `mult`로 가는지 본다.
  - desktop vitest 542개 통과, `tsc --noEmit`·eslint 통과.
  - 브라우저 미리보기(`web`, 상주 API 사용)에서 전략 연구 화면에 칸이 보이고 값이 들어가는 것을 확인했다. 저장은 하지 않았다.
- **설치(2026-11-28, 사용자 지시 "병합하고 설치"):** PR #277을 병합(8fc14bb)했다. 그 커밋으로 SIW Research를 다시 빌드해 `/Applications/SIW Research.app`에 설치했고, 예전 앱은 휴지통으로 옮겼다.
  - `repoDir`는 메인 체크아웃이고, app.asar sha256은 `7d699512…`이다. 서명은 하지 않았다. 설치본 app.asar에 `bt.multHint` 문구가 들어 있는 것을 확인했다.
  - 실행 확인: 앱을 연 뒤에도 8765는 상주 API(pid 90976, collector-app) 그대로였다. Research가 봉·스크리닝 흐름을 200으로 받았다.
  - 미확인: 설치본 화면에서 배수 칸을 직접 열어 보지는 않았다(같은 코드의 브라우저 미리보기에서는 확인했다).

## ADR 0059 2단계: 미니PC 기록을 Mac으로 받기 — 2026-12-01 (mondash #446)

- **요청:** SIW 조건검색·당일급등주 세션 [요청 #sel-cond-1]. 12-01 '오늘의 후보'가 비었다(`watch_coverage.watches` 0, `no_record`). Mac 기록은 2026-11-27에서 멈췄고, 미니PC는 11-30부터 기록한다. 사용자 승인: "시작해"(SIW 운영 인프라 세션).
- **변경:**
  - `python -m services.collector.pull_records --host <미니PC>`: SSH로 미니PC의 기록 두 개를 읽기 전용으로 열어 SQLite 백업을 만들고, Mac의 `SIW_DATA_DIR/screeners/pulled/mini-pc/`로 받는다. sha256·`integrity_check`가 맞을 때만 바꿔 넣고 `pull.json`에 백업 시각·받은 시각·원본 기기를 남긴다. Mac의 원래 파일은 건드리지 않는다.
  - `services/screening/record_copies.py`: 세션마다 기록이 있는 파일 하나만 고른다(둘 다면 새 사본, 다른 쪽은 `also_recorded_in`). 사본은 백업 시각까지만 읽고, 그 뒤는 빈틈 `not_pulled`.
  - 후보·흐름·4단계·장 전 불러오기가 모두 이 선택을 쓴다. 거래정지 기록(`recorded_halts_in`)도 같다.
  - 계약: `ScreeningCandidates.record_source`(필수), 빈틈 사유 `not_pulled`. 후보 패널에 출처·신선도 줄과 "다른 파일에도 기록 있음" 경고.
- **시험:** `tests/screening/test_record_copies.py`(7개), `tests/collector/test_pull_records.py`(원격 스크립트를 가짜 홈에서 실제로 돌림, 4개), 후보 패널 vitest 1개. `scripts/verify.sh` 결과는 PR에 적는다.
- **실기기(2026-12-01 14:18Z):** 미니PC에서 두 파일을 받았다(조건검색 1.5MB, SIP 2.7MB, 미니PC 임시 파일 지워짐). 새 코드로 Mac 데이터를 읽으면 11-20은 Mac 파일(구독 33·종목 55), 11-30은 사본(구독 33·종목 96), 12-01은 사본(구독 11·종목 21, 14:18Z 뒤 `not_pulled`)이다.
- **남은 것:** 상주 API(collector-app)와 Research 설치본은 병합·배포 전까지 옛 코드다. 주기적으로 받는 설정은 없다(넣기 전 사용자 확인).

## 2026-12-01 SIW_당일급등주 C(거래량): 편입 순간 키움 시세로 확인(ADR 0055, mondash #393)

- **한 일:** 미니PC 기록 사본(`data/screeners/pulled/mini-pc/kiwoom_condition_watch.sqlite3`, 2026-12-01 14:18Z)의 `entry_quotes` 810건을 읽기 전용으로 읽었다. 같은 편입을 Alpaca SIP 1분봉·일봉(상주 API 경유)과 비교했다. 코드 변경 없음. 결과는 ADR 0055 "편입 순간 키움 시세로 확인".
- **결과:**
  - 810건 모두 키움 당일 누적 거래량 `acc_trde_qty`가 10만 주 이상이고, 10만 주 바로 위에 몰려 있다. C의 실제 문턱은 화면 값 100만이 아니라 10만 주로 보인다. 프리마켓 편입 480건 중 122건은 100만 주 미만이었다.
  - `acc_trde_qty`는 당일 04:00 ET부터의 누적이고, SIP보다 적게 센다.
  - `base_close_pric`은 전일 정규장 공식 종가다(49건 중 46건 일치, 2건은 병합 반영으로 보임).
  - `mac`은 현재가 × 주식 수(천 달러)이고, 모두 10억 달러 이하다.
- **남은 것:** 화면 값과 열 배 다른 이유(사용자가 영웅문Global 화면으로 확인), 키움이 SIP보다 적게 세는 체결의 종류.

## 미니PC 기록 주기 받기 LaunchAgent — 2026-12-01 (mondash #448)

- **사용자 결정:** "설치해"(SIW 운영 인프라 세션). ADR 0059 2단계의 받기를 주기 실행으로 바꾼다.
- **변경:** `python -m services.collector.launchd install|uninstall|status|print --host <미니PC> --data-dir <절대 경로>`. LaunchAgent `com.siw.collector.pull-records`가 `services.collector.pull_records`를 로그인 때와 `StartInterval`(기본 300초, 최소 60초)마다 실행한다. `KeepAlive`와 환경 변수는 없다. 로그는 `~/Library/Logs/siw/pull-records.log`. 런북 4b절·ADR 0059에 적었다.
- **시험:** `tests/collector/test_launchd.py`(plist 내용, 설치·해제·상태, 인자 검사; launchctl은 가짜).

## 날짜별 '오늘의 후보' 페이지 — 2026-12-02 (mondash #451)

- **요청:** SIW 종목 선정 세션 [요청 #sel-hub-6]. 사용자 원문 "오늘의 후보는 각 날짜별로 확인할 수 있는 기능이 필요해. 종목 발굴과 별개로 페이지를 구성해도 좋아." 계획 승인 12-01 "계획대로 진행".
- **변경:**
  - API `GET /v1/screening/sessions?limit=`(기본 120, 최대 500): 기록 있는 세션을 최신순으로 준다. 기록 = 조건 기록(Mac 파일·미니PC 사본, 사본은 백업 시각까지, 닫히지 않은 구독은 마지막 이벤트 또는 32분), 직접 추가, 저장된 검사. 오늘(뉴욕) 세션 뒤와 세션 아닌 날은 빼고, 날마다 어느 기록인지(`sources`) 적는다. `services/screening/session_dates.py`, `ScreeningStore.manual_dates()`·`check_dates()`.
  - 계약 `ScreeningSessions`(`kind: screening_sessions`), fixture valid 1·invalid 1.
  - 앱: 작업 화면 "날짜별 후보"(`CandidateDaysScreen.tsx`, 사이드바 발굴 묶음). 왼쪽 날짜 목록(오늘 세션·기록 있는 날·다른 거래일 입력), 오른쪽 `CandidatesPanel`(`sessionDate`·`readOnly`·`title` 속성 추가).
  - 지난 날짜(`readOnly`): 모두 검사·새로 고침·종목 추가·행별 "검사"·다시 보기·LLM 버튼이 없다. 대기 중 검사는 저장된 결과만 연다. 3단계는 한 번만 읽는다(흐름 API가 post_close에서 자름). `as_of`는 정오 전환 때만 보낸다 — 없으면 API가 cutoff를 `min(now, post_close)`로 잡는다.
- **시험:** `tests/screening/test_session_dates.py`(5개), `CandidateDaysScreen.test.tsx`(3개). `scripts/verify.sh` 결과는 PR에 적는다.
- **안 한 것:** 5단계 가격대 표시 — 계산 모듈(`price_levels.py`)만 있고 API·계약이 없다. 요청 세션 회신(12-02): 이번 PR에서 빼고 "5단계 가격대: 아직 표시 없음(후속)" 한 줄만 둔다. 5단계 API·계약은 6단계 계약(대시보드 359)과 함께 따로 설계한다.
- **남은 것:** 상주 API·Research 설치본은 병합·배포 전까지 옛 코드다(배포는 운영 인프라 세션).

## 미니PC 로컬 LLM 검토·설치 계획 — 2026-12-02 (ADR 0062, mondash #447)

- **요청:** SIW 운영 인프라 세션(사용자 12-01 지시). 사용자 후보 문서(Gemma 4 26B-A4B / gpt-oss-20b / Qwen3.6-35B-A3B, 실측 없음)를 미니PC 실제 상태와 대조하고 설치 계획을 세운다. 코드 변경 없음.
- **실측(읽기 전용, 뉴욕 장중이라 가벼운 조회만):** OS가 보는 RAM 9.5GiB(BIOS가 780M에 6GB 고정 배정), 사용 가능 3.7GiB, SIW 서비스 셋 합 약 250MiB, 남은 gdm 로그인 화면 세션 6개(gnome-shell 합 2.9GiB 중 일부), `/data` 없음, Ollama·ROCm 없음, Mesa Vulkan 25.2.8 있음.
- **변경:** ADR 0062(proposed), 런북 8절(설치·상한·시간 창·측정·되돌리기 명령), 6절에 BIOS 고정 배정 확인 한 줄.
- **시험:** 런북의 유닛 다섯 개를 미니PC `systemd-analyze verify`(systemd 255)로 검사 — 경고 없음. 시간 창 스크립트의 경계(월 03:29 허용·03:30 거부, 금 20:14 거부·20:15 허용, 토 허용)를 미니PC `sh`로 확인. 설치·측정은 미실행(조건 미충족).
- **모델 배정 회신(`[회신 #siw-infra-1]`, 12-02):** 클라우드 배정 유지(NIR luna 월 약 $1.2라 절감 폭이 작고 로컬 품질 근거 없음). 로컬은 증설·GPU 실측 뒤 오프라인 대체 후보로만 평가, `models eval`에 `local:` 경로는 실측 뒤 요청. ③ 한국어 요약은 클라우드 배정을 따로 요청.
- **사용자 확정(12-02, "그렇게 확정"):** 클라우드 유지, 로컬은 32GB 증설 뒤 오프라인 대체 후보로 측정만, 측정 전 OpenRouter 후보 평가 먼저. 런타임 선설치 안 함. ADR 0062 accepted(방향).
- **OpenRouter 후보 평가(`[회신 #siw-infra-2]`, 12-02):** `nir-judge-6` 33건, 기준 luna 1.0. gemma-4-26b-a4b 0.985(2000토큰, 5.0초), gpt-oss-20b 0.987(8000토큰 필요, 24.4초), qwen3.6-35b-a3b 0.994(public만, 8000토큰, 35.8초). 로컬 측정 순서: gemma4:26b → gpt-oss:20b, qwen 제외(ADR 0062).
- **남은 것:** 32GB·2TB 증설(#263), 증설 뒤 측정(#455).

## 2026-12-02 SIW_당일급등주 C 값 정정과 조건검색 미확인 갱신(ADR 0055·0051, mondash #393·#59)

- **C 정정:** 사용자가 "[일]거래량"이 100000 이상이라고 확인했다(2026-12-02). ADR 0055 조건식 표의 C를 1000000(100만 주)에서 100000(10만 주)으로 고쳤다. 편입 순간 기록 810건이 보인 10만 주 문턱과 맞는다. 11-28 재계산의 C 판정은 틀린 기준(100만)으로 본 것이라고 적었다.
- **#59:** 미니PC 기록(11-30~12-02 14:31Z)에서 구독 시작 목록 최대 78종목(100 미만, 상한 확인 안 됨), 필드 `907`은 편입·이탈 3,154건 모두 `2`.

## 2026-12-02 3단계 조건 시뮬레이터(ADR 0057 구현 단위 8, mondash #135)

- **한 일:** 사용자 지시("59, 135 시작")로 `services/screening/flow_simulator.py`를 만들었다. 지난 세션의 U0 후보에 3단계 판정을 다른 숫자로 되돌려, 조건 묶음마다 대상이 된 후보 수와 분 수를 낸다. 실시간 판정 코드는 바꾸지 않았다. 확정값으로 돌리면 `flow_watch.timeline`과 같다(시험).
- **실행한 것:**
  - `uv run pytest -q tests/screening/test_flow_simulator.py tests/screening/test_flow_watch.py`: 48개 통과.
  - `ruff check`·`ruff format --check`·`mypy`: 문제 없음.
  - 12-01 세션(미니PC 사본) 후보 97개를 묶음 12개로 돌렸다(34초). 확정값 결과가 `/v1/screening/flow`와 15종목 모두 같았다. 결과는 ADR 0057 "조건 시뮬레이터 구현".
- **숫자 변경 제안(같은 날):** 사용자가 외부 검토 대상으로 "숫자 변경 제안"을 골랐다. `services/screening/flow_proposal.py`가 확정값과 제안 숫자를 여러 세션에 돌려 스크립트 점검(표본·방향·쏠림·빈틈)을 하고 제안 파일과 검토 브리프를 쓴다. 시험 실행: 5세션 후보 451개. `tests/screening/test_flow_proposal.py` 7개 통과.
- **모델 배정 회신·관문(같은 날):** [회신 #sel-cond-2] 스크립트 관문 → 통과한 제안만 Codex(audit.sh) 검토, 대체 OpenRouter gemini-4-argon, private. 관문(세션·후보 하한, 방향, 하나 빼기, 한 칸 민감도, 쏠림)을 `flow_proposal.gate`로 넣었다. `test_flow_proposal.py` 11개 통과. ADR 0057에 적음.
- **확정과 검토 보내기(12-02~03):** 사용자가 배정과 관문 숫자를 "Confirm as proposed"로 확정했다. `flow_review.py`가 관문 통과 제안을 Codex(audit.sh)로 보내고, 실패하면 argon으로 넘어가며, 답을 `review.json`에 남긴다. `flow_review_pilot.py`로 파일럿을 돌렸다(심은 결함 3 + 정상 1, 두 검토자, 8회, 모두 0). 두 검토자 모두 결함 셋을 잡았고 정상 제안에는 반대하지 않았다. argon 합계 약 $0.077. `test_flow_review.py` 5개 통과.
- **배정 확정 기록(12-03):** Gateway `docs/model-assignments.md`(dbb30a3). 첫 실제 제안 때 Codex 시간·한도 소모를 재서 알린다(대시보드 474).
- **결과 지표·짝지은 비교(12-03, 사용자 "Yes, add them"):** 시뮬레이터가 첫 대상 분 종가 기준으로 15·30·60분 뒤 수익률, 최대 상승·하락, +20%/−8% 중 먼저 닿은 쪽을 낸다. 판정에는 쓰지 않는다. 제안은 현재·공통·새로 대상·빠짐 네 묶음과 같은 종목 첫 대상 시각 비교를 브리프에 넣는다. 5세션 시험: 현재 규칙의 대상 329건 중 209건이 −8%에 먼저 닿았다. 첫 대상 순간 추격 기준이라 전략 결과가 아니다(ADR 0057). `tests/screening -k flow` 모두 통과.
- **남은 것:** 2단계 반영, 5단계 가격 규칙으로 진입가를 잡은 결과 지표, 화면.

## Alpaca SIP 스트림으로 차트 마지막 캔들 실시간 갱신 — 2026-12-02 (ADR 0063, 요청 #siw-mgmt-2, mondash stock-intelligence-475)

- **요청:** SIW 총괄 세션. 사용자가 2026-12-03(서울) 세 방식 가운데 Alpaca SIP 스트림을 골랐다. 설계 승인 12-02(뉴욕) "승인, 구현".
- **권한 확인(12-02 10:15 ET, 사용자 승인 뒤 한 번):** Keys 화면의 Alpaca 키로 `wss://stream.data.alpaca.markets/v2/sip`에 연결해 `connected`·`authenticated`·`subscription`(SPY trades·bars·updatedBars)을 받고 8초에 체결 150건을 받았다. 키는 출력하지 않았다. 분봉 `b`·수정봉 `u` 수신, 계정 연결 한도 값, BOATS 스트림은 미확인.
- **변경:**
  - 서버 `services/market_data/alpaca_stream.py`(`AlpacaRealtimeHub`), `services/api/main.py`(`?source=alpaca`, 키는 첫 사용 중 Alpaca 키, 시험용 `alpaca_stream_keys` 주입).
  - 계약 `RealtimeEvent`에 `live_bar`(스키마·생성 타입).
  - 앱: `live-bars.ts`(병합·끊김 처리·오버레이), `market-api.ts`(`openLiveBars`), `Workspace.tsx`(별도 소켓, 차트별 구독 의사, 리플레이 때 비움), `ChartPanel.tsx`(그릴 수 있는 차트 판정, 60초·재연결 뒤 REST 다시 조회, 범례), `PriceChart.tsx`(live 캔들·거래량 시리즈), 색·문구(영·한).
- **데이터 규칙:** 실시간 봉은 저장하지 않고(bar cache·tick store 모두) REST 봉 배열에 넣지 않는다. final REST 봉이 이기고 provisional REST 캔들만 화면에서 대신한다. 토스·메리츠 체결은 차트에 들어가지 않는다. 리플레이·지난 날짜에는 구독하지 않는다.
- **시험:** `tests/market_data/test_alpaca_stream.py` 6개, `apps/desktop/src/live-bars.test.ts` 8개, `Workspace.test.tsx` 2개 추가. 전체 결과는 PR에 적는다.
- **연결 한도(12-03):** 권한 확인 시각에 미니PC `watch-halts`도 연결 중이었고(운영 인프라 회신), 사용자가 두 키가 같은 Alpaca 계정이라고 확인했다. 이 계정은 SIP 스트림 동시 연결 2개 이상을 허용한다. 정확한 한도 값은 미확인.
- **확인 못 한 것:** 데스크톱 앱 장중 실제 표시(병합·배포 뒤), `b`·`u` 실수신과 형성 봉 대 공식 분봉 차이, 계정 연결 한도의 정확한 값.

## 2026-12-03 6단계 스크립트 계약과 생성기(ADR 0057 6단계, 대시보드 359)

- **한 일:** 사용자 승인("359 시작", 12-02)으로 계약 `ScreeningScript`(`kind: screening_script`)와 순수 생성기 `services/screening/stage6_script.py`를 만들었다. 종목·세션·리비전 하나의 문서에 출처(5·4·3단계), 2단계 전략, 진입 2개(눌림 `rest_now` 지정가, 돌파 `on_trigger` 발동 가격 + 지정가 — STOP 아님), 진입마다 손절·첫 익절·수량·틀 id, 공통 policy(60분/16:00 ET 취소, 트레일링 −8%, 첫 익절 여부로 보유 선택, 여러 날 5거래일, 3단계 빠짐 = 그대로 두기)를 담는다. 당일 청산 시각은 실행기 설정(스크립트에는 ADR 기본 19:50 ET와 모의 미확인 316만 기록). 진입마다 리비전과 무관한 `entry_id`, 첫 익절은 % 기준(실행기가 체결가로 재계산), 돌파 감시·트레일링 고점은 확정 1분봉. 장중 변경은 새 리비전(`previous_script_id`), fingerprint가 같으면 새 리비전 없음. 자세한 내용은 [ADR 0057](decisions/0057-selection-flow-seven-stages.md) "6단계 계약 구현".
- **하지 않은 것:** 스크립트 API·저장(5단계 API 453과 함께), 주문 쪽 실행(373, "SIW 주문 실행").
- **검사:** `uv run pytest -q tests/screening/test_stage6_script.py tests/contracts`, `ruff check`·`ruff format --check`·`mypy`, `pnpm contracts:generate`(생성 타입 갱신).
- **주문 실행 세션 합의:** `[회신 #sel-stage6-1]`의 다섯 가지 변경을 반영했다. 그 세션이 사용자에게 Q1(돌파 지정가 여유)·Q2(갭 하락 매도 지정가)·Q3(none이 된 걸린 매수 취소/유지)를 올린다.
- **사용자 결정 Q1·Q3 반영(2026-12-03):** 돌파 지정가 = 발동 가격 × 1.05(`policy.breakout_limit`, 호가 반올림은 실행기), 새 리비전에서 `none`이 된 진입의 미체결 매수는 취소·체결 보유는 유지(`policy.on_revision_entry_none`). 판 `stage6-script-2`. Q2 "시가−2%": 손절·트레일링선 아래에서 열린 봉은 시가 × 0.98 지정가로 매도(`policy.gap_down_exit`, 판 `stage6-script-3`).
- **남은 것:** 스크립트 API(리비전 목록 포함, 453과 함께), 실행기 쪽 받기·실행(373).

## 2026-12-03 5단계 가격대 API·6단계 스크립트 API와 저장(ADR 0057, 대시보드 453·486)

- **사용자 승인:** "승인"(12-03, 453과 486을 함께).
- **한 일:** `GET /v1/screening/levels`(계약 `ScreeningLevels`, 저장 안 함), `GET /v1/screening/script`(종목별 최신 리비전, 세션 중에는 다시 만들어 바뀐 것만 새 리비전으로 저장)와 `GET /v1/screening/script/revisions`(모든 리비전, 계약 `ScreeningScriptList`). 저장은 `screening.sqlite3` `scripts` 표, 덧붙이기만. 코드 `services/api/screening_script_routes.py`, `services/screening/store.py`. 자세한 내용은 [ADR 0057](decisions/0057-selection-flow-seven-stages.md) 5단계 "5단계 가격대 API"와 6단계 "스크립트 API와 저장".
- **하지 않은 것:** 패널 표시(날짜별 페이지 451에 붙이기), 사용자가 장중에 고친 매수가 입력, 실행기 쪽 받기(373).
- **검사:** `uv run pytest -q tests/screening/test_script_routes.py`(4개), `./scripts/verify.sh`.
- **남은 것:** 가격대·스크립트 패널 표시, 실제 세션에서 API 확인(장중, 외부 시세는 기존 Alpaca 설정 그대로).

## 2026-12-03 차트·백테스트 지표 일치 점검과 보강(SIW 지표 개발)

- **사용자 지시:** 지표 개발 세션 후보 1(차트·백테스트 지표 일치 점검), 이어서 "A 진행".
- **점검 결과:** 차트(`apps/desktop/src/indicators.ts`)와 엔진(`services/backtest/indicators.py`)이 같은 36종을 가지며 기본값·범위·출력 이름이 같다. 다른 점은 출력 순서(MACD·DMI)와, 일부러 뺀 일목 후행스팬뿐이다. 엔진 값은 fixture와 비트 단위로 같다.
- **한 일:**
  - 엔진 볼린저 밴드가 배수를 검사하지 않던 것을 차트와 같은 0.1~10으로 막았다.
  - TS 일치 테스트가 카탈로그 전체가 fixture에 있는지 확인한다(TS에만 지표가 추가되면 실패).
  - `scripts/indicator_parity_fixture.py`: 봉과 케이스는 두고 엔진으로 출력을 다시 계산하며, 빠진 지표는 기본 설정 케이스로 넣는다. `--check`는 쓰지 않고 비교만 한다. 지금 파일을 그대로 재현한다(Prettier 뒤 바이트 동일).
- **남은 것(결정 대기, mondash stock-intelligence-501):** 백테스트 규칙에서 가격 원천(source, ADR 0039)·수식 지표(ADR 0026)·다른 시간대 지표(ADR 0027·0034)를 쓸 수 없다. 차트에서 (H+L)/2로 본 RSI를 규칙으로 옮기면 종가 기준이 된다.

## 2026-12-03 백테스트 규칙의 지표 소스(ADR 0039 개정, mondash stock-intelligence-501 B1)

- **사용자 결정:** "B1 시작". 전략·기법 세션 회신 [회신 #ind-1]의 순서는 B1 → B3(큰 시간대만) → B2 보류다.
- **한 일:**
  - 엔진 `compute(..., source=)`에 `SOURCE_INDICATORS` 13개를 두었다. 차트의 `sourceInput`과 같은 목록이다.
  - 규칙 피연산자에 `source`를 받는다. 종가이거나 없으면 저장하지 않아 기존 SHA-256이 그대로다.
  - 규칙 편집기에 소스 칸을 넣었다.
  - Pine 템플릿이 `close` 자리에 소스를 쓴다.
  - fixture에 소스 케이스 6개와 `source_indicators`를 넣었다.
  - 자세한 내용은 [ADR 0039](decisions/0039-indicator-style-and-lower-timeframes.md) "Amendment 2026-12-03"에 있다.
- **반영 안 함:**
  - 기법 카드 스크립트 변환(`script_rules.py`)과 Pine → 규칙 변환 프롬프트(`conversion.py`)가 소스를 쓰지 않는다. 담당 세션이 후속으로 맞춘다.
  - 리뷰 도구와 Python `ctx.indicator`는 아직 종가로만 계산한다.
- **다음:** B3(규칙의 큰 시간대 지표). 금요일 마감 뒤 게시된 주봉이 다음 거래일부터 보이는지, 휴장일이 낀 주의 경계가 차트와 같은지 fixture로 맞춘다. 착수는 승인 뒤에 한다.

## 2026-12-04 백테스트 규칙의 큰 시간대 지표(ADR 0039 개정, mondash stock-intelligence-501 B3)

- **사용자 결정:** "B3 시작". 범위는 전략·기법 세션과 합의한 대로 큰 시간대만이다. 수식 지표(B2)는 보류로 남는다.
- **한 일:**
  - 규칙 피연산자에 `timeframe`(15m·30m·60m·120m·240m·1d·1w)을 받는다. 없으면 실행 봉 그대로이고 기존 SHA-256도 그대로다.
  - 실행 시간대보다 크지 않으면 실행이 실패한다.
  - 큰 봉은 차트와 같은 봉 서비스에서 받는다. 워밍업은 룩백의 3배 + 5개, 최대 1,000개다.
  - 주는 월~일 전체를 읽는다. 범위에 잘린 주를 완결로 착각하지 않게 하기 위해서다.
  - 큰 분봉은 세션 단위로 최대 120세션을 읽는다.
  - 결과 `inputs[].higher_timeframes`에 SHA-256과 함께 고정한다.
  - 각 실행 봉은 자기 끝 시각까지 발행된(max(끝, available_at)) 확정 큰 봉만 본다.
  - 규칙 편집기에 시간대 칸을 넣었다.
  - Pine 템플릿은 `request.security(..., lookahead_off)`로 쓴다.
- **검증(fixture):**
  - 금요일 마감 15분 뒤 발행된 주봉은 다음 월요일부터 보이고, 마감 때 발행되면 그 금요일부터 보인다.
  - 형성 중인 주봉은 보이지 않는다.
  - 성금요일(2026-04-03)이 낀 주는 목요일에 끝나고, 목요일 봉부터 보인다.
  - 60분 봉은 10:30에 끝나는 5분봉부터 보인다.
  - 전체 실행 결과는 계약 검증을 통과한다.
- **반영 안 함:**
  - 리뷰 도구·what-if·모의/실계좌 신호는 큰 봉을 불러오지 않는다. `timeframe` 규칙은 그곳에서 "bars were not loaded"로 실패하고, 틀린 값을 쓰지 않는다.
  - 기법 카드·Pine 변환은 `timeframe`을 쓰지 않는다.
- **발견(기존 문제, 이번 범위 밖, 코드로만 확인·화면 미확인):**
  - 차트의 큰 시간대 주봉은 마지막 차트 봉까지만 요청한다(`higherRange`).
  - 봉 서비스(`aggregate_weekly`)는 범위에 잘린 주를 세션 수만 보고 완결로 표시한다.
  - 그래서 수요일에 끝나는 일봉 차트에서는 월~수만 담긴 주봉이 확정으로 보일 수 있다.
  - 주봉 백테스트의 종료일이 주 중간일 때도 같다.

## 2026-12-03 키움 10호가를 실시간 시세 패널 출처로 추가(ADR 0013 덧붙임)

- **요청:** 사용자 "키움 10호가 붙여줘"(12-03, 다층 호가가 되는지 물은 뒤).
- **한 일:** `services/market_data/kiwoom_quotes.py`에 `usa20101` 조회(`KiwoomQuoteInfo.orderbook`)와 `market_quote` 변환(`source_id: kiwoom-us`)을 넣었다. `GET /v1/market/quote?source=kiwoom`이 이를 부른다(미국 종목만, 키당 클라이언트 하나). 앱 패널 출처에 "키움(10호가)"을 더했고, 키움을 고르면 토스 실시간 체결·호가를 덮어 보이지 않는다.
- **데이터 규칙:** 응답에 체결 시각이 없어 현재가·최근 체결은 비우고, 호가 시각은 조회 시각이다. 부호는 방향이라 떼고, 빈 단계·0 단계는 뺀다. 어느 거래소를 모은 값인지 문서에 없어 전체 시장 깊이(Lv2)가 아니라고 화면에 적는다.
- **시험:** `tests/market_data/test_kiwoom_quotes.py`에 3개 추가(변환, 거절, API). `./scripts/verify.sh` 결과는 PR에 적는다.
- **위험:** 조건검색 수집기와 같은 실전 키를 써서 동시에 돌면 토큰을 서로 바꿀 수 있다(ADR 0029·0047).
- **확인 못 한 것:** 사용자 키로 실제 조회(장중), `FT` 실시간 10호가는 만들지 않았다.

## 2026-12-04 Pine → 규칙 변환 프롬프트에 지표 소스 추가(ADR 0039 개정 후속)

- Pine 변환(`services/assistant/conversion.py`)과 기법 카드 초안이 함께 쓰는 규칙 형식 설명에 피연산자 `source`와 받는 지표 13개(`SOURCE_INDICATORS`)를 넣었다. `ta.rsi(hl2, 14)`는 `source: "hl2"`로 옮기고, 대상 밖 지표에 소스가 붙은 조건은 unconvertible이다(검증도 거절해 다시 묻는다). 시간대 문구(B3 미승인)는 그대로다. 시험: `tests/assistant/test_strategy_conversion_api.py` 4개 추가, `tests/assistant tests/technique_cards tests/backtest` 421 통과. 기법 카드 스크립트 변환(`script_rules.py`)은 아직 소스를 쓰지 않는다.

## 2026-12-04 기법 카드 스크립트 변환이 지표 가격 원천을 쓴다(ADR 0039 개정 후속)

- **한 일:** `script_rules._unscaled`가 조건 칸의 `source`(hl2 등)를 지표 피연산자 `source`로 넣는다. 종가이거나 없으면 넣지 않아 기존 카드의 변환 결과는 그대로다. `SOURCE_INDICATORS` 밖 지표·가격 칸에 원천이 있거나 엔진에 없는 원천이면 옮기지 않고(`NotScriptable`) 이유를 남긴다. `base_timeframe` 동작은 바꾸지 않았다(B3 미승인).
- **시험:** `tests/technique_cards/test_script_rules.py`에 2개(원천 반영·종가는 생략, 못 받는 원천 4가지). `tests/technique_cards`·`tests/backtest` 통과, ruff·mypy 통과.
- **반영 안 함(결정 대기):** 구조화 카드 스키마(v2) 피연산자에 `source` 칸이 없어 추출기가 채우지 않는다. 지금은 칸에 `source`가 있어야만 쓰인다. 칸 추가는 엄격 스키마 변경(필수 칸·버전 v3·기존 카드 검증·추출 프롬프트·평가 세트·haiku 엄격 호출 확인)이라 사용자 결정 뒤에 한다.

## 2026-12-04 급등 뒤 시세 유지 구간 지표(ADR 0057, mondash 351·530)

- **요청:** 351(ADR 0060 "모의 무인 5거래일" 셈 시작)을 지표로 추산하라는 사용자 지시로 시작했다. 미니PC 모의 원장(승인·의도·무장 0건, 킬 스위치 시험 기록만)을 읽은 뒤, 사용자가 "5거래일 지표보다는 먼저" 급등 뒤 시세 유지 구간을 정의하라고 했다. 정의는 ADR 0057 "급등 뒤 시세 유지 구간".
- **추가:** `services/screening/surge_hold.py`, `GET /v1/screening/surge-hold`, 계약 `surge_hold_windows`(fixture `surge-hold-windows.json`), 명령 `python -m services.screening.surge_hold`.
- **시험:** `tests/screening/test_surge_hold.py` 6개(정규장 편입만 D0·갱신 목록·애매한 편입, 늦게 시작한 감시의 빈틈, 구간 종료·재편입, 끝난 날 편입은 새 D0, 봉 없음, API·계약). `./scripts/verify.sh` 결과는 PR에 적는다.
- **실제 기록 1회:** 11-20~12-03 D0 339개(유지 261·끝남 49·봉 없음 29). 자세한 수치는 ADR 0057.
- **351:** 5거래일 지표는 만들지 않았다. 모의 원장에 7단계 무장 기록이 없어 지금 셀 수 있는 날은 0일이다.
- **배포:** 상주 API(8765)는 병합·재시작 전까지 이 엔드포인트가 없다(재시작은 SIW 운영 인프라 세션).
- **고침(같은 날, 요청 #surge-hold-1 회신):** 상주 API 배포 뒤 159종목 모두 봉 요청이 `end_utc must not have sub-second precision`으로 실패했다(windows 0). 앱 시계의 밀리초가 봉 요청 끝 시각에 그대로 들어갔다. 로컬 1회 확인은 스크립트가 초 단위로 잘라 보내 드러나지 않았다. 끝 시각을 초로 자르고, 시험의 가짜 봉 함수가 `validate_bars_query`를 거치게 했다.

## 2026-12-04 시세 유지선·피보나치 지표: API 시계열과 차트(ADR 0057, mondash 535)

- **사용자 결정:** 기준 저가 이름 "시세 유지선"(PR #313에서 계약 `hold_line`으로 바꿈). 지표: 양끝 유지선~구간 최고가, 일반 피보나치, 모든 구간·구간 안만, 차트와 백테스트.
- **추가:** `surge_hold.window_levels`·`surge_hold_series`, `GET /v1/screening/surge-hold/series?symbol=`, 계약 `surge_hold_series`(fixture `surge-hold-series.json`). 데스크톱 `surge-hold.ts`(지표 `surge_hold`, `DATA_INDICATORS`), `market-api.surgeHoldSeries`, `ChartPanel`이 미국 일봉에서 그 지표가 있을 때만 받아 `IndicatorContext.surgeHold`로 넘김.
- **시험:** `tests/screening/test_surge_hold.py` 8개(누적 고가·되돌림 값·이탈일까지, 종목 시계열 API·계약), `apps/desktop/src/surge-hold.test.ts` 2개. `./scripts/verify.sh` 결과는 PR에 적는다.
- **확인 못 한 것:** 실제 차트 화면(상주 API 재배포 전이라 새 엔드포인트 없음, 합성 공급자는 일봉 구간이 없음). 백테스트 피연산자는 다음 PR.

## 2026-12-04 매수·매도 내역에서 전략 후보 만들기 — ADR 0064

- **한 일:** 사용자가 정리한 전략 추출 세 갈래 중 빈 곳인 ①(내역 → 전략)을 ADR 0064로 정리했다. 입력은 엑셀·스크린샷·블로그 매매일지 구독이고, 남의 거래는 새 장부로 분리한다. 추론은 확정 봉 스냅숏과 대조 집합으로 스크립트가 규칙 후보를 만든다.
- **코드:** 없음.
- **모델 배정 회신(12-04, [회신 #SIW전략-1]):** 스크린샷은 로컬 OCR+화면 템플릿이 주 경로(시각 LLM은 대체), 블로그는 키워드 관문+인용 대조 strict json_schema, 이름 붙이기는 LLM 없음. 평가 전 가설.
- **사용자 결정(12-04, ADR §8):** 블로그는 네이버 블로그·도서관 경유, 스크린샷 대체는 잘라 낸 표 영역만 승인 뒤 외부 허용, 남의 거래 전략은 연구용만, 최소 표본 30건, 블로그는 처음 20행 행별 확인 뒤 검사 통과 행만 일괄, 단계 순서 기본안 확정, 모델 배정은 평가 뒤 확정하는 가설. ADR을 accepted로 올렸다.
- **남은 것:** 1단계(엑셀 가져오기) 구현, 2~4단계는 착수 전 승인, 첫 블로그 주소(4단계).

## 2026-12-04 엑셀(.xlsx) 거래내역 가져오기 — ADR 0064 1단계

- **한 일:** 증권사 거래내역 가져오기가 CSV와 함께 .xlsx를 받는다. ADR 0011의 미리보기·매핑·중복 검토·커밋 흐름과 `imported_execution`(statement_imported) 장부를 그대로 쓰고, 파서만 더했다. LLM 없음.
- **코드:** `services/journal/xlsx_import.py`(표준 라이브러리 zip·XML, 크기 상한·DTD 거부), `services/api/journal_routes.py`(`file_format`·`sheet`·`header_row`), 계약 `import_preview_response`에 선택 필드 4개, `ImportPanel.tsx`(시트·머리글 행 선택). 한국어 매수·매도 낱말과 연도 먼저 날짜는 CSV에도 적용.
- **검증:** `uv run pytest tests/journal`, 전체 pytest, `vitest`(ImportPanel·Workspace 가져오기), `tsc`, ruff·mypy. 실제 증권사 엑셀 파일로는 미검증(증권사별 프리셋은 실제 파일을 받은 뒤).
- **남은 것:** 실제 키움·토스·메리츠 엑셀로 확인, 2단계(내 장부로 규칙 추론)는 착수 전 승인.

## 2026-12-04 시세 유지선·피보나치: 백테스트 규칙 피연산자(ADR 0057, mondash 535)

- **추가:** `services/backtest/data_indicators.py`(`surge_hold`, 출력 7개, `data_indicators_used`). 규칙 검증 `_data_operand`(params·source·timeframe 없음). `InstrumentInput.data_levels`, `RuleSignals`가 세션 날짜로 시계열을 만들어 `custom_series`에 넣음(`mult`는 빼고 `offset`은 키에 둠). `BacktestRunner(data_levels=…)`: 일봉이 아니면 접수 거절, 로더 없으면 거절. 앱은 `surge_hold.backtest_levels`(첫날 120일 전부터, 기록 시작 2026-11-20, 실행과 같은 가격 조정)로 채움. 데스크톱 규칙 빌더 목록에 `surge_hold`(시간대 칸 숨김).
- **시험:** `tests/backtest/test_data_indicator_rules.py` 5개(검증, 날짜별 값·offset·mult, 안 불렀을 때 오류, 접수 거절 두 가지, 기록에서 값 만들기), `backtest-model.test.ts` 1개 추가·1개 갱신. `./scripts/verify.sh` 결과는 PR에 적는다.
- **확인 못 한 것:** 실제 기록으로 백테스트 실행(상주 API 재배포 뒤). 기록이 11-20부터라 지금은 약 2주 치만 값이 있다.

## 2026-12-04 내 거래에서 규칙 후보 — ADR 0064 2단계

- **한 일:** 매매 복기에 "내 거래에서 규칙"을 더했다. 한 장부·한 계좌의 거래에서 진입일을 모으고, 진입 전 확정 일봉으로 지표 8개를 계산한다. 같은 종목의 진입하지 않은 날과 비교해 스크립트가 규칙 후보(조건 3개 이하)를 만든다. LLM 없음.
- **코드:** `services/review/rule_inference.py`, `services/api/rule_candidate_routes.py`(`POST /v1/review/rule-candidates`, `/save`), 계약 `rule_candidates_response`·`rule_candidate_provenance`, `review.sqlite3` 표 `rule_candidate_provenance`, 화면 `RuleCandidatesPanel.tsx`.
- **지킨 규칙:** 전 거래일 종가까지만 사용(미래 누출 방지), 장부·계좌 섞기 거부, 30건 미만은 설명용·저장 거부, 20건 이상이면 앞 70%로 정하고 뒤 30%로 확인, 수치는 엔진 `RuleEvaluator`로 재계산.
- **검증:** `tests/review/test_rule_inference.py`(거래량 급증 찾기, 진입일 당일 봉 미사용, 30건 미만, 워밍업 제외), `tests/review/test_rule_candidates_api.py`(저장·출처, 30건 미만 거부, 계좌 섞기 거부), `TradeReviewScreen.test.tsx`. 실제 토스·키움 장부로는 미실행(외부 시세 호출이 생겨 사용자 승인이 필요).
- **좁힌 것(ADR §4 구현 메모):** 일봉만, 같은 종목 대조만, 청산은 익절·손절 중앙값. 분봉 스냅숏, 다른 종목 대조, 청산 조건은 다음.

## 2026-12-04 시세 유지선: 구간이 끝나는 날의 편입은 재편입(ADR 0057)

- **계기:** PR #316 배포 뒤 실제 백테스트(`run-df3ae8b4f234`, IMCC·ABTC 11-20~12-03, 검증 전략 `strategy-06742dd33287`)에서 IMCC 이탈 신호가 하루 늦었다. 12-02 10:27 ET 재편입을 새 D0로 봐서 새 시세 유지선(0.5135)이 옛 선(1.08)의 이탈을 가렸다.
- **사용자 결정:** 구간 유지 중 편입 후 그날 이탈은 "연장 후 종료, 새 D0 없음". 편입 전에 이미 이탈한 경우는 그대로 새 D0.
- **변경:** `surge_hold.hold_windows`가 끝나는 날의 편입을 그 구간의 재편입으로 둔다. 같은 세션에 두 구간이 겹치는 일이 없어진다. 시험 1개 바꿈.

## 2026-12-04 규칙 후보: 실제 장부 첫 실행 뒤 고침 — ADR 0064 2단계 후속

- **실행:** 사용자 승인 뒤 상주 API에서 실제 증권사 장부 2개 계좌로 한 번씩 실행했다(계좌별 거래가 많은 종목 40개, 외부 일봉 요청 종목당 1회). 결과 수치는 공개 저장소라 여기 적지 않고 세션 메모에 둔다.
- **찾은 것과 고친 것:**
  - 한국 종목 일부가 "daily data violates the contract: response bar must lie within the requested coverage range"로 빠졌다. 일봉을 UTC 자정 범위로 요청했기 때문이다. 일봉 백테스트와 같은 `load_instrument`(거래소 세션 창)로 바꿨다.
  - 상위 후보가 거의 같은 조건에 의미 없는 조건(RSI ≥ 8.99, 거래량 비율 ≥ 0.099 등)만 덧붙인 변형으로 채워졌다. 조건은 점수를 0.02 이상 올릴 때만 덧붙이고, 하위 집합보다 0.02 이상 낫지 않으면 뺀다.
- **검증:** `tests/review` 63건 통과. 고친 뒤 실제 장부 재실행은 상주 API 재배포 뒤.

## 2026-12-04 규칙 후보 5분봉 스냅숏 — ADR 0064 2단계 후속(mondash 550)

- **한 일:** 규칙 후보에 `timeframe: "5m"`을 더했다. 증권사 주문 시각 직전에 확정된 5분봉과, 같은 날 다른 순간을 비교한다. 요청 수를 미리 세는 `POST /v1/review/rule-candidates/estimate`를 두었고, 한 실행은 300번까지만 허용한다. 화면에 판단 시점 선택과 "요청 수 세기"를 더했다.
- **장부 시각 확인(12-04):** 키움 미국 체결은 `reported_fill_time`이다(주문당 체결 시각 1개, 처음인지 마지막인지 모름). 주문 시각이 초 단위로 있다. 키움 국내 1,423건은 시각이 없다(`not_reported`). 토스는 `reported_last_fill`(주문의 마지막 체결)이고 주문 시각이 있다. 그래서 판단 시점을 주문 시각으로 둔다.
- **검증:** `tests/review/test_rule_inference_intraday.py`(주문 직전 거래량 봉 찾기, 시각 없는 주문·장전 주문 수 보고, 형성 중 봉 미사용), API 테스트(요청 수 세기·5분봉 실행·수동 장부 거부), `TradeReviewScreen.test.tsx`.
- **남은 것:** 실제 장부 실행. 요청 수가 수백 번이라 범위를 사용자와 정한다.

## 2026-12-04 숏 커버링 창과 ADR 0060 열기 조건 1 개정(mondash 351·531)

- **사용자 결정:** "무인 5거래일"은 숏 커버링 관련 5거래일이다. 시세 유지 구간 안에서 최고가가 갱신된 날을 1일째로 5거래일(거래일), 갱신되면 다시 셈, 구간이 끝나면 함께 끝남. ADR 0060 열기 조건 1을 "7단계 흐름이 모의로 거래한 10종목 각각의 숏 커버링 창을 무인으로 끝까지, 대조 불일치·보호 청산 누락 0건"으로 바꿈.
- **변경:** `surge_hold.window_levels`에 `cover_start`·`cover_day`, `short_cover` 요약(start·day·status·ends_on·new_highs). 계약 `surge_hold_windows`·`surge_hold_series`에 필드 추가. 명령 표 `cover` 열. ADR 0060·0057, 실계좌 주문 런북 §5 표.
- **시험:** `tests/screening/test_surge_hold.py` 1개 추가(새 고가로 다시 셈·만료·구간과 함께 끝남), fixture 두 개 갱신. `./scripts/verify.sh` 결과는 PR에 적는다.
- **남은 것:** 모의 원장에서 10종목 셈 지표(무인 판정 기준 포함)는 7단계 흐름 기록이 생길 때. 창 하나에서 불일치가 나오면 리셋할지 미정.

## 2026-12-04 Webull L2 화면 캡처·OCR 한시 시험 스크립트(ADR 0065, 대시보드 572)

- **승인:** 사용자 "계획대로 승인. 결과물은 script 형태로. OCR 판독 역시도 script화 필요"(12-04). 시험 기간은 2026-12-07~12-18이다.
- **한 일:** `scripts/webull_l2/vision_ocr.swift`(창 목록과 Apple Vision OCR), `scripts/webull_l2/webull_l2.py`(windows·once·ocr·run·report·purge-images). 출처는 `webull_screen_ocr`, 시각은 캡처 근사, 저장은 저장소 밖 SQLite다. 시험일·정규장(공용 달력, 조기 마감 포함)에만 캡처하고, 끝나는 날 뒤에는 거절한다.
- **시험:** `tests/scripts/test_webull_l2.py` 8개(줄 묶기, 합쳐진 상자 나누기, 숫자, 가운데 분할·템플릿 판독, 기간 검사, 저장·이미지 삭제). 합성 이미지로 Swift OCR을 확인했다(한 장 약 0.5초).
- **확인 못 한 것:** 실제 Webull Level 2 화면의 모양(단계 수, MPID, 주문 수 표시). 첫 `once` 캡처로 보고 열 템플릿을 정한다.

## 2026-12-04 숏 커버링 창 차트 표시(ADR 0057)

- **요청:** 사용자 "숏 커버링 창도 차트에 표시해줘".
- **변경:** `apps/desktop/src/surge-hold.ts` 출력 `cover`("숏 커버링 창"): API `cover_day`가 있는 세션에만 구간 최고가를 그려 고점선을 강조. 창이 시작하는 봉은 투명이라 앞 창과 이어지지 않음.
- **시험:** `surge-hold.test.ts` 1개 추가(창 안만 그림, 창 사이 끊김). `./scripts/verify.sh` 결과는 PR에 적는다.
- **백테스트:** 같은 값을 규칙 피연산자 출력 `cover`로도 넣음(차트 지표 출력과 백테스트 출력 목록을 맞춤). `backtest_levels`가 창 안 세션에만 채움.
- **고침:** 차트가 이 지표의 값을 못 받는 경우가 있었다. `GET /v1/screening/surge-hold/series`가 기록 130세션과 캐시되지 않는 분할 조정 일봉을 읽어 차트 로딩과 겹치면 10초 넘게 걸리고, 데스크톱 API 호출 기본 제한(10초)에 끊겼다. 이 호출만 60초로 늘림.
- **확인(웹 미리보기, 상주 API 030a910):** ABTC 일봉에서 범례 마지막 값 '숏 커버링 창' 6.1750(12-02 새 고가, 12-03은 2일째). 선 모양은 미리보기 창이 작아 눈으로 가리기 어려웠다.
- **남은 것:** 한 번 열 때 같은 시계열 요청이 여러 번 나간다(개발 모드 이중 실행과 차트 다시 그리기). 무겁지만 결과는 같다.

## 2026-12-04 규칙 후보 5분봉: 시간외 포함 — ADR 0064 2단계 후속(mondash 576)

- **한 일:** 5분봉 규칙 후보에 `extended_hours`를 더했다. 장전·정규장·장후 5분봉을 세션당 요청 1번으로 읽고, 응답에 `session_scope`를 적는다. 화면에 "장전·장후 봉 포함" 선택을 더했고, 백테스트는 정규장 봉만 쓴다는 안내를 붙였다.
- **이유:** 키움 2026년 5분봉 실행에서 정규장 밖 주문이 진입의 약 1/3이라 빠졌다(사용자 결정: 포함).
- **검증:** API 테스트(장전 주문이 정규장만으로는 0건, 시간외로는 전부 들어감, 일봉에서 시간외 거부), `TradeReviewScreen.test.tsx`.

## 2026-12-07 날짜별 후보 날짜 목록 재디자인 — 디자인-siw-cand-1 r2

- **요청:** 사용자 12-04 "날짜별 후보는 날짜 목록에 대해 디자이닝이 더 필요해. 디자인 스튜디오에게 의뢰해서 작업 진행하도록 해". 디자인 스튜디오 시안 A·B·C 중 사용자 선택(12-06, 디자인 스튜디오 세션): "B와 C를 모두 선택하고, 달력과 목록 전환하면서 볼 수 있도록 버튼을 넣어줘. 요약형이 default야" → r2.
- **변경:** 스튜디오 `branch.patch`(design-studio c39d524, 기준 0790f2c)를 origin/main 위에 적용하고 Prettier만 맞췄다. `CandidateDaysScreen.tsx`(요약 표 ↔ 달력, 날짜로 이동 접힘, 출처 세 칸, 거르기, 키보드 이동), `CandidateDaysScreen.test.tsx`(6개), `styles.css` `.cd-*`, `i18n.ts` `candidateDays.*`. 동작(오늘만 검사·지난 날 읽기 전용, 주말·미래 거절, 휴장일은 API 거절)은 그대로.
- **안 한 것:** 날짜별 요약 값(`candidate_count`·`stage2_pass_count`·`gap_count`)의 API·계약 — 화면은 값이 없으면 그 칸을 숨긴다. 계산 비용(날마다 기록·뉴스 판정 읽기)을 재고 따로 정한다. 상주 API로 띄운 실제 앱 화면은 미확인.

## 2026-12-07 날짜별 후보 요약 값 API (mondash 600)

- **요청:** 디자인-siw-cand-1 r2 화면의 요약 칸. 사용자 "진행해"(12-07).
- **변경:** `GET /v1/screening/sessions`의 `sessions[]`에 `candidate_count`·`stage2_pass_count`·`gap_count`(계약 `ScreeningSessions`, 선택 필드). `services/screening/session_dates.py` `day_summary`가 후보 목록과 같은 cutoff로 조건 기록·직접 추가·뉴스 판정을 읽는다. 빈틈은 2분(`GAP_SUMMARY_SECONDS`) 넘는 것만 센다 — 실제 기록 11-09~12-04에서 매일 보이는 첫 구독 전 1분 대기와 5~40초 재연결을 빼면 11-17(4.5시간·9시간)과 12-04(장후 77분)만 남는다. 기록을 못 읽은 날(사본 교체 중 `sqlite3.Error` 등)은 요약을 비운다. 화면 `DaySummary`는 생성 타입을 쓴다.
- **비용:** 실제 data 폴더 17일에 하루 약 0.1초(합 1.4초, 이 Mac, 상주 API 밖에서 측정).
- **시험:** `tests/screening/test_session_dates.py` 7개(요약 2개 추가), 계약 fixture valid 갱신·invalid 1개(음수) 추가.

## 2026-12-07 날짜별 후보 빈틈 수: 진행 중 사본 꼬리 제외 (mondash 600 후속)

- **문제:** d954cf0 배포 뒤 오늘(12-07) `gap_count`가 1이었다. 미니PC 사본을 5분마다 받아 생기는 `not_pulled` 꼬리(13:34:54Z~13:39:39Z, 약 4.7분)가 2분 기준에 걸렸다. 장이 진행 중인 날은 늘 표시가 붙는다.
- **변경:** 세션이 끝나기 전(`now < post_close`)에는 `not_pulled` 빈틈을 세지 않는다. 마감 뒤에도 사본을 다시 받지 못했으면 그 꼬리는 그대로 센다(이 Mac에 없는 기록).
- **시험:** `tests/screening/test_session_dates.py` 8개(진행 중·마감 뒤 1개 추가).

## 2026-12-08 날짜별 후보 날짜 목록 다시 읽기 (mondash 600 후속)

- **문제:** 12-08 앱 화면 확인에서 요약 칸이 보이지 않았다. API는 값을 주고 있었다(12-07 68/68/0). 화면이 날짜 목록을 열 때 한 번만 읽어서, API 배포 전에 연 패널이 옛 목록(오늘 12-07, 요약 없음)을 계속 보였다.
- **변경:** 열린 패널은 5분마다, 그리고 창이 다시 보이거나 포커스를 받을 때 `GET /v1/screening/sessions`를 다시 읽는다. 다시 읽기가 실패하면 보이던 목록을 그대로 둔다. 고른 날짜는 바꾸지 않는다.
- **시험:** `apps/desktop/src/CandidateDaysScreen.test.tsx` 7개(포커스 뒤 요약 칸 등장·실패 시 목록 유지 1개 추가).

## 2026-12-08 원격 킬 스위치 켜기 전용 명령(ADR 0066, 요청 #mac-rdp-2, 대시보드 625)

- **사용자 결정:** "켜기 전용 만듦"(12-08).
- **한 일:** `services/control/remote_halt.py`와 `scripts/siw-kill-on`을 만들었다. 제한된 SSH 키의 강제 명령으로, `paper`·`live` 한 단어만 받아 그 킬 스위치를 켠다. 끄기는 없다. 결과는 engaged·already_on·refused·failed이고, 켠 기록은 `control_events`에 `ssh-forced from <IP>`로 남는다.
- **시험:** `tests/control/test_remote_halt.py` 13개(두 계좌 켜기와 기록, 다시 켜기, 다른 단어 거부, 끌 수 없음, 원장 없음, 모듈 실행 JSON과 종료 코드).
- **남은 것:** 미니PC 키 등록과 `authorized_keys` 설정(SIW 운영 인프라), mac-rdp 앱 연결. 실제 SSH 경로로는 아직 시험하지 않았다.

## 2026-12-09 Codex용 날짜별 후보 명령 — `scripts/siw-candidates` (ADR 0067)

- **요청:** 사용자 "오늘의 후보를 codex가 날짜별로 가져올 수 있도록 하게 하고 싶어. cli handoff를 만들어줄래"(12-09).
- **한 일:** `services/screening/candidates_cli.py`와 `scripts/siw-candidates`. `days [--limit N]`은 기록 있는 날과 요약 수, `day [--date D] [--as-of T]`는 그날 후보 압축 행, `--full`은 API 문서 전체를 JSON 하나로 낸다. 상주 API에 GET만 보내고 표준 라이브러리만 쓴다. 종료 0 답함·2 사용법/세션 없는 날·5 API 못 읽음.
- **핸드오프:** `docs/runbooks/codex-candidates.md`(지킬 것·명령·출력 필드·종료 코드·예). AGENTS.md 문서 목록에 한 줄.
- **시험:** `tests/screening/test_candidates_cli.py` 6개. 상주 API(f85b6b5)로 `days --limit 3`(12-08 53/53/0), `day --date 2026-12-04`(71/71), `day --date 2026-12-06`(종료 2) 실확인.

## 2026-12-20 전략 공통 프레임워크 초안 (ADR 0068, proposed)

- **요청:** 사용자 "전략에 대한 공통 프레임워크를 구성해보려고 해"(12-07), 필수 3칸·손절은 분석 단계 선택·최종 수립 필수(12-07), 선택 칸 "제안대로 9개"(12-20), "ADR 초안 써"(12-20).
- **한 일:** `docs/decisions/0068-strategy-common-framework.md`. 기법 카드 6장(상주 API 조회)에서 필수 3칸 밖 요소 14가지를 칸별로 정리하고, 규칙 빌더 정의 키와 대응을 맞췄다(코드 읽기만, 동작 시험 안 함).
- **남은 것:** 적용 순서·칸별 세부 항목·먼저 구현할 빠진 칸을 사용자가 정한다. 코드·스키마 변경 없음.

## 2026-12-20 기법 카드 스키마 v3 — 전략 프레임워크 칸 (ADR 0068 §7)

- **요청:** 사용자 "카드 스키마부터", 변경안에 "이 안대로 진행"(12-20).
- **한 일:**
  - 카드 스키마 v3: 조건 `selection`, 문장 칸 11개, 모호점 `field`.
  - 프롬프트 v4.
  - v2 카드는 읽을 때 v3 모양으로 바꿈(`to_framework`).
  - 추출마다 스키마 선택: API `schema_version`, 미리보기 체크. 기본은 v2.
  - 채점·평가 세트(`--framework`)·구간 병합·스크립트 변환·초안(버전 7)·카드 화면.
- **시험:**
  - `tests/technique_cards` 전부 통과. 새 시험은 스키마·변환·채점·병합·평가 세트·경로·스크립트 변환.
  - `TechniqueCardsScreen.test.tsx` 17개 통과.
  - `./scripts/verify.sh` 결과는 PR에 적는다.
- **확인 못 한 것:**
  - 엄격 호출 확인과 v3 평가 세트 실행(게이트웨이 요청).
  - 기존 카드 6장 재추출(사용자 결정).
  - 상주 앱 재배포 전에는 화면에 반영되지 않는다.

## 2026-12-20 카드 v3 평가 1차와 v3 정답 카드 (ADR 0068 §8)

- **요청:** 게이트웨이 회신 `[회신 #SIW-lib-18]`, 사용자 "v3 정답 만들고 재채점"(12-20).
- **한 일:**
  - 확인 세트 v3 정답(`data/technique_eval/confirm/answers_framework`, `manifest_framework.json`, `set_framework_gold/answers.json` sha256 `8f5d0cf7…`): 61개 중 9개 칸 변경.
  - 채점: 문장 칸 정답 항목은 그 칸의 문장이나 조건에서 찾는다. 정답의 `selection`은 entry로 본다.
- **결과(필드, v3 정답):** sonnet 0.836(v2 확인 0.738), argon 0.721(v2 없음), luna 0.377(v2 0.770). 기본값은 v2 유지.
- **시험:** `tests/technique_cards/test_structured_cards.py` 통과(새 시험 1개).
- **남은 것:** argon v2 기준값(게이트웨이), luna 퇴보 원인, 출력 상한 여유, 앱 직접 Anthropic 경로 1건.

## 2026-12-20 argon v2 기준값과 luna 퇴보 원인 (ADR 0068 §9)

- **argon v2 기준값:** v2 0.689, v3 0.721. 퇴보 없음.
- **결정:** 새 추출 기본값 v2 유지(사용자 입력을 총괄 세션이 전달).
- **luna 퇴보:** 대부분 자료 하나(ZZ63)에서 나왔다. luna가 가르친 방법 A·B 대신 지은이의 마지막 방법만 썼다. 프롬프트가 여러 방법을 다루는 법을 말하지 않는다.
- **다음 후보:** 프롬프트 v5 한 줄 추가와 재평가(비용 있음, 사용자 결정).

## 2026-12-21 프롬프트 v5 — 여러 방법 (ADR 0068 §10)

- **바뀐 것:** 카드 v3 프롬프트를 v5로 올렸다. 자료가 여러 방법을 가르치면 각각 조건으로 쓰게 하는 한 줄을 더했다. 기본값은 v2/프롬프트 v3 그대로다.
- **luna ZZ63 한 건:** 맞힌 조건 1/23 → 18/23, 지어낸 조건 0.
- **남은 것:** 확인 세트 전체를 v5로 평가(사용자 결정).

## 2026-12-21 v5 원인 확인과 프롬프트 v6 (ADR 0068 §11)

- **원인:** v5 새 줄이 argon jFF(이평 반올림)와 luna iDR·xaQb를 해쳤다. v4 재실행(argon·luna 5건, $0.687)이 1차 v4와 거의 같아 실행 편차가 아님을 확인했다.
- **바뀐 것:** 카드 v3 프롬프트 v6(따로 완결된 셋업만 나눠 쓰기), 카드 스키마 v3 출력 상한 32000. 기본값은 v2/프롬프트 v3 그대로다.
- **v6 결과(필드, v3 정답):** sonnet 0.836, argon 0.705, luna 0.639. 잘림 0, 비용 $2.33.
- **시험:** `tests/technique_cards` 통과, ruff·mypy 통과.
- **남은 것:** 숫자 반올림(argon)·기간 빠진 규칙(luna xaQb) 대응, 기본값 v3 전환 여부, 상주 앱 재배포.

## 2026-12-31 마감 뒤 후보 전체 1분봉 채우기 (ADR 0069)

- **요청:** `[요청 #SIW-main-4]`(continuum), 사용자 "소급 포함 진행"(12-31).
- **한 일:**
  - `python -m services.collector fill-candidates`: 끝난 세션의 후보 전체(장중 탈락·수동 추가 포함)의 04:00~20:00 ET `alpaca-sip` 1분봉을 기존 저장소에 채운다. 코드는 `services/collector/candidate_bars.py`.
  - 종목일별 결과 원장 `SIW_DATA_DIR/candidate_bars.sqlite3`.
  - `services.collector.launchd --job fill-candidates`: Mac에서 매일 10:30과 로그인 때 실행.
- **시험:** `tests/collector/test_candidate_bars.py`, `test_launchd.py`. 실제 실행은 2026-12-29 후보 59종목 모두 `filled`(95초).
- **남은 것:** 배포본 갱신과 LaunchAgent 설치(병합 뒤), 2026-12-30 세션.

## 2026-12-31 거래정지 구간 계산 정정 (ADR 0057 §3)

- 사용자 "거래정지 구간 계산 고쳐". 재연결 뒤 반복이 없다는 이유로 진행 중인 CTA 정지를 일찍 닫던 것과, 전날부터 이어진 정지를 빠뜨리던 것을 고쳤다. 재개를 놓쳤을 수 있는 정지는 첫 체결 봉이 끝날 때 닫고, 전날부터 이어진 정지는 직전 세션에 체결이 있었는지도 본다. 규칙과 근거는 [ADR 0057](decisions/0057-selection-flow-seven-stages.md)의 "2026-12-31 정정".
- 코드: `services/screening/halts.py`(`spans_from_listens`, `ended_by_trades`), `services/screening/flow_watch.py`(`settled_halts`), `services/screening/flow_simulator.py`.
- 실제 기록으로 전후 비교(읽기만): 후보 1,084종목일 중 9종목일의 상태가 바뀌고, 3건은 처음 통과하는 시각이 늦어진다.
- 상주 API(8765)는 배포본을 갱신해야 새 계산을 쓴다. 기록기(`watch-halts`)는 바뀌지 않아 미니PC 갱신은 필요 없다.

## 2026-12-31 3단계에 야간 세션 포함 (ADR 0057 §3, mondash 691)

- 사용자 "3단계에 넣어". 3단계 판정 격자를 그날에 속한 야간 세션 시작(전날 20:00 ET)부터 만든다. 야간 분은 Alpaca SIP 1분봉(`feed=sip`)이고, 세션 1분봉과 출처가 같을 때만 붙인다. 다르거나 읽기에 실패하면 04:00부터 판정하고 경고한다. 근거·효과·확인 못 한 것은 [ADR 0057](decisions/0057-selection-flow-seven-stages.md)의 "야간 세션 포함 구현".
- BOATS(ADR 0030)는 SIP 야간 거래량의 1–4%뿐이어서 쓰지 않았다(PMAX 12-16, ZTG 12-17, AMOD 12-15).
- 코드: `services/market_data/alpaca.py`(`get_overnight_bars`의 `feed`), `services/screening/flow_watch.py`(`flow-watch-3`, 규칙 `adr-0057-stage3-2`), `services/screening/flow_bars.py`(`OvernightMemo`), `services/api/screening_flow_routes.py`, `services/api/screening_script_routes.py`, `services/api/main.py`.
- 조건 시뮬레이터와 3단계 검수는 바꾸지 않았다(후보 1분봉 사본이 04:00–20:00뿐).
- 상주 API(8765)는 배포본을 갱신해야 새 판정을 쓴다.

## 2027-01-01 미니PC 기록 복사의 회차·시각 기록 (ADR 0059 §3-2, mondash 705)

- **바뀐 것:** `pull_records`가 받을 때마다 회차·시도 ID, 단계 시각, 두 기기 시계차의 범위, 실패를 `pulled/<기기>/attempts/YYYY-MM.jsonl`에 남긴다(`services/collector/pull_receipts.py`). `pull.json`은 0.2로 항목만 늘었다.
- **원칙:** 시계차는 한 값이 아니라 범위로 적고, 모르면 이유와 함께 미확인으로 둔다. 기록이 실패해도 복사는 계속한다.
- **시험:** `tests/collector/test_pull_receipts.py`. SSH를 열지 않고 가짜 원격과 이 기기의 `python3`로 돌린다.
- **미확인:** 배포 전이라 실제 미니PC와의 회차는 없다. 실제 시계차 범위의 폭, 늘어난 SSH 연결 두 개의 시간, 50ms 기준이 맞는지도 확인하지 못했다.

## 2027-01-01 Mac 시계를 5분마다 맞추는 시스템 작업 (mondash 709)

- **이유:** macOS 자동 시각 설정이 켜져 있어도 보정이 불규칙했다. 2027-01-01 08:17 KST에 5.219초를 한 번에 맞췄고, 10:24부터 16:06까지는 보정이 없어 약 0.38초 늦었다.
- **한 일:** `scripts/mac_clock/`의 LaunchDaemon `com.siw.clock-sync`가 부팅 때와 5분마다 `/usr/bin/sntp -sS`로 `time.apple.com`에 맞춘다. 50ms 미만은 천천히, 그보다 크면 한 번에 맞춘다. macOS 자동 시각 설정은 처음에 켜 두었다가 2027-01-02에 껐다(아래 충돌).
- **설치·제거:** 사용자가 `sudo sh scripts/mac_clock/install.sh`(제거는 `--remove`). 기록은 `/var/log/siw-clock-sync.log`. 설치 스크립트는 자동 시각 설정을 바꾸지 않으므로, 새로 설치하면 `sudo systemsetup -setusingnetworktime off`도 함께 실행한다. 작업을 제거할 때는 `on`으로 되돌린다.
- **확인(2027-01-01 19:05–19:16 KST, 이 Mac):** 3회 모두 종료 코드 0. 보정 전 오차는 +0.057초, +0.005초, +0.003초. 2·3회차에는 서버 무응답이 있었지만 같은 회차의 재시도로 맞췄다.
- **충돌(2027-01-01 저녁):** macOS `timed`가 맞던 시계를 여섯 번 뒤로 돌렸다. 19:48에 4.02초, 20:52에 2.39초였고 나머지 네 번은 0.05~0.09초였다. 다음 5분 회차가 되돌렸다(큰 두 번은 19:52, 20:53). 설치 직후 11분 확인에서는 나타나지 않았다.
- **조치(2027-01-02 01:12 KST):** 사용자가 `systemsetup`으로 자동 시각 설정을 껐고, `timed` 기록에서 꺼짐을 확인했다. 그 뒤 40분 동안 8회 모두 보정 전 오차가 0.003~0.005초였고 `timed`의 보정은 없었다. 이제 이 작업이 멈추면 시계를 맞출 것이 없다.
- **재부팅(2027-01-02 22:53 KST):** 자동으로 다시 돌았고 4회 모두 종료 코드 0. 부팅 직후 두 번은 +0.68초와 -0.40초를 고쳤고, 그다음 두 번은 약 0.015초였다. 시각이 중요한 관찰 직전에는 재부팅하지 않는다.
- **미확인:** 잠자기 뒤 동작. 서버가 답하지 않으면 기록이 길어지며 로그 자동 정리는 없다.
- **과거 기록:** 설치 전과 2027-01-01 19:48~19:52, 20:52~20:53에 Mac 시각으로 찍은 기록은 몇 초까지 어긋났을 수 있다. 소급해 고치지 않는다.

## 2027-01-02 Alpaca 장전 후보 찾기 (ADR 0071)

- **결정:** 사용자 "Alpaca 장전 후보 + 키움 문의"(mondash 615의 D).
- **한 일:** `services/screening/premarket_scan.py`와 `services/api/premarket_routes.py`. 상주 API가 뉴욕 04:01부터 정규장 개장까지 1분마다 전 종목 1분봉에 SIW_당일급등주 조건을 적용한다(`SIW_PREMARKET_SCAN=0`이면 끔). `GET /v1/screening/premarket`, `POST /v1/screening/premarket/scan`. 키움 후보 목록과 섞지 않고, 자동 검사도 돌리지 않는다.
- **실제 자료 확인(지난 세션, 읽기 전용):** 11-30~12-04 키움 장전 141종목일 중 125건을 찾았다. 못 찾은 16건 중 11건은 지금 Alpaca 상장 목록에 없는 종목이다. 키움이 빈 12-30·12-31에는 19종목씩 나왔다.
- **시험:** `tests/screening/test_premarket_scan.py`, `tests/market_data/test_alpaca.py`.
- **배포:** 2027-01-03 00:29 KST 상주 API(8765). 조회 응답만 확인했다.
- **남은 것:** 장중 실제 실행 확인(2027-01-04 18:00 KST부터), 화면 표시, 키움 문의([문의문](runbooks/kiwoom-premarket-inquiry.md))와 답.

## 2027-01-01 1분봉 수신 원장 (ADR 0070, 요청 LA-REG-0101-BUILD)

- **바뀐 것:** 시세 저장소에 없어 `alpaca-sip` 1분봉을 새로 받을 때마다 본문 수신·검증·저장 시각(UTC·monotonic ns), 본문 SHA-256, 분봉 판본(OHLCV·지문)과 `live`/`backfill`/`refetch`/`unknown`을 `bar_receipts.sqlite3`에 남긴다. 코드는 `services/market_data/bar_receipts.py`, 연결은 `storage.py`의 `CachedMarketDataProvider`와 `alpaca.py`의 `_fetch_pages`다. API, `backfill`, `fill-candidates`가 모두 이 길을 지난다.
- **원칙:** 추가만 한다. 이전 봉은 소급하지 않고, 증명할 수 없으면 `unknown`이다. `live`는 `origin`이 `api`일 때만 가능하고, 보강 작업은 공개 직후에도 `backfill`이다(LA-REG-0101-FIX). 수신 시각은 마지막 성공 페이지를 다 받은 시각, 곧 상한이다. 기록이 실패해도 수집 결과는 같다. 읽는 법은 [런북](runbooks/bar-receipts.md).
- **시험:** `tests/market_data/test_bar_receipts.py`, `tests/collector/test_candidate_bars.py`. HTTP와 시계는 가짜다.
- **배포:** 2027-01-01 19:19 KST부터 이 Mac의 상주 API(8765)에 병합 전 커밋으로 들어가 있다. 2027-01-03 00:29 KST에 장전 후보(ADR 0071)와 합쳐 다시 배포했다.
- **남은 것:** 실제 수신 확인(런북 "배포와 확인" 3~6).
