# Architecture Decision Records

결정에 중대한 변경 비용이 있을 때에만 `0001-의사결정-제목.md` 형식의 ADR을 작성한다.

```text
Status: proposed | accepted | superseded
Context: 어떤 제약/문제가 있었나
Decision: 무엇을 선택했나
Alternatives: 어떤 대안이 있었나
Trade-offs: 이점/비용/실패 모드
Evidence/verification: 확인한 코드/테스트/근거
Revisit when: 어느 조건에서 재검토하나
```

불필요한 자잘한 결정을 ADR로 남기지 않는다. 사용자와 합의된 `Alpaca + Massive 미선정` 상태를 구현 편의로 변경하지 않는다. 2026-10-17 사용자 결정에 따른 Alpaca 프로토타입(opt-in)은 정식 선정이 아니다(ADR 0012).

- `0001-phase-0-toolchain-and-contract-source.md`: Phase 0 toolchain과 canonical contract source
- `0002-local-market-data-storage.md`: SQLite metadata, immutable Parquet와 복구 journal
- `0003-us-equity-calendar-and-aggregation.md`: US equity calendar, 세션 정책과 1분봉 집계
- `0004-multi-process-store-and-point-in-time-contract.md`: 다중 프로세스 cache 소유권 복구와 point-in-time 응답 규칙
- `0005-calendar-fingerprint-query-boundary-and-job-lifecycle.md`: calendar 일정 fingerprint·고정 범위, cache 전 query 검증, job 종료 상태
- `0006-session-partitions-api-startup-and-single-version.md`: 세션 날짜 partition, 부작용 없는 API import, 단일 제품 버전
- `0007-aggregated-api-cache-composition-and-backfill.md`: 공개 집계 timeframe, cache 범위 조합, 재개 가능한 backfill
- `0008-chart-workspace-slice.md`: Phase 2A 차트 2개 workspace, 합성 SYNTH 데이터, 세션·종목 API
- `0009-manual-and-hypothetical-trade-ledgers.md`: 수동(실제)·가상 거래 원장, 멱등 기록, ET 시간 변환, 분리된 P&L
- `0010-named-workspaces-and-layout-templates.md`: 이름 붙인 workspace, Terminal/Review 템플릿, 되돌리기
- `0011-broker-statement-csv-import.md`: 증권사 거래내역 CSV 가져오기, 중복 검토, 별도 원장, 원본 미보관
- `0012-alpaca-prototype-provider.md`: Alpaca 시세 adapter 프로토타입(opt-in), 무료 요금제 15분 제한, 무체결 분 처리
- `0013-broker-market-data-adapters.md`: 한국투자·토스·키움 시세 adapter(공식 문서 기반, 실계정 확인 대기), 미래에셋 미지원
- `0014-provider-key-registry.md`: 화면에서 시세 키 등록, secret은 OS 키체인, 계좌별 여러 키와 호출 한도 시 다음 키로 전환
- `0015-daily-bar-cache-by-year.md`: 일봉 캐시를 확정된 연도 단위로 저장, 올해는 항상 새로 조회, 리비전 혼합 금지
- `0016-ticker-search-symbol-directory.md`: 미국 상장 전 종목 티커 검색(Alpaca 자산 목록, 하루 단위 로컬 사본), 검색한 종목 차트·관심종목 추가
- `0017-toss-direct-integration.md`: 토스 직접 연동(키 1개 공유 세션, 조회 전용 허용목록, 그룹별 호출 한도), 일봉·실시간 시세, 단계 계획
- `0018-broker-api-execution-ledger.md`: 증권사 API 체결 원장(토스, 주문 1건당 1행·평균가·마지막 체결 시각), 계좌 조회 전용, 계좌번호 끝 4자리
- `0019-toss-realtime-relay-and-tick-store.md`: 토스 실시간 중계(API 단일 연결, Origin 검사, 재연결·PING), 체결 시 원장 자동 동기화, 유실 표시 틱 저장소(봉과 분리)
- `0020-korean-market-foundation.md`: 국내 주식 기반(K1) — XKRX 캘린더·NXT 확장 시간, kr: 종목 ID, KRW, 시장별 라우팅(국내=토스), 하루 전체 일봉(all_day)
- `0021-backtest-engine.md`: 백테스트 엔진(B1) — 규칙·Python 전략(격리 프로세스), 차트와 같은 인과적 지표, 다종목 포트폴리오, 다음 봉 시가 체결·수수료·슬리피지, 입력 고정, 대기열 실행
- `0022-chart-trade-review-agent.md`: 차트·매매 복기 Agent(Phase 5) — 로컬 근거(사후 정보 표시, 시점 이후 차단) + 요청 시 Claude 해설(근거만 전송, 투자 조언 아님), 차트 시점·실제 체결·백테스트 복기, 조회 전용
- `0023-python-custom-indicators.md`: Python 사용자 지표(Phase 4) — update(ctx)를 봉마다 호출해 구조적으로 미래 차단, 전략 샌드박스 재사용, 버전 고정(py:id@버전), 차트 통합
- `0024-filings-and-dark-pool-agents.md`: 공시·다크풀 근거 Agent(Phase 6) — SEC EDGAR(Submissions·CompanyFacts, User-Agent 명시, 초당 5회 이하)와 FINRA 주간 ATS/비ATS 집계(지연·방향 없음 표시), 게시 시각과 최초 관측 시각 분리, 시점 이후 차단, 조회 전용
- `0025-broker-reconciliation.md`: 증권사 API 원장과 수동·거래내역서 체결의 대사(조회 전용 계산 보기, 원장 불변) — 시각 정밀도별 창, bp 가격 허용 오차, 1:1·여러 체결 합산·주문번호 연결, 일치·불일치·한쪽에만 분류와 사유
- `0026-formula-indicators.md`: 수식 지표(Phase 4) — 허용 목록 함수·사칙연산의 안전한 수식, eval 없는 파서, 상수 길이·과거만 참조, 차트별 저장, 입력 중 검증 2026-11-15 개정(ADR 0058 §2): 여러 줄 문장, `input` 설정값(숫자·참/거짓·가격), `plot` 여러 개와 색·두께·히스토그램, `hline`, 비교·논리·삼항·`%`·`x[n]`, 함수 추가(crossover·cum·tr·macd·bb·stoch·cci·mfi·nz·na), 4,000자.
- `0027-higher-timeframe-indicators.md`: 큰 시간대 지표 — 분봉 차트에 일봉·주봉 지표, 확정·공개된 큰 봉만 각 차트 봉 종료 시점 기준으로 반영(미래 차단), 요청별 캐시
- `0028-electron-desktop-shell.md`: Electron 데스크톱 셸 — siw://app 출처로 화면 제공, 로컬 API는 저장소에서 찾거나 실행(번들 안 함), 서명 없는 x64 .app/.dmg
- `0035-alpaca-default-us-provider.md`: Alpaca(SIP·BOATS)를 미국 시세·종목 검색·기업 행위의 기본 공급업체로 선정(사용자 결정, 코드 기본값은 합성 데이터 유지), Massive는 미검증 대체 후보
- `0036-desktop-app-roles.md`: 데스크톱 앱 역할 분리 — Tauri(SIW Agent)는 승인된 전략 실행·단계별 주문 Gate(첫 단계 KIS 모의투자만), Electron(SIW Research)은 사용자·AI 연구·백테스트(주문 없음)
- `0037-paper-order-execution.md`: (accepted) SIW Agent 단계 1 설계 — 모의투자 주문(키움 먼저, KIS 다음), 증권사 중립 의도 계약·adapter, 별도 모의 원장, 주문 의도 계약, 실계좌 도메인 코드 차단, 한도·킬 스위치, 별도 실행기 프로세스, 화면 빌드 분리
- `0038-price-level-strategies.md`: (proposed) 가격대 진입형 전략 — 미리 걸어 두는 지정가(증권사 체결)와 실시간 감시 돌파(키움 모의는 지정가만), `levels` 규칙, 백테스트 대응, 킬 스위치·실시간 출처 미결
- `0039-indicator-style-and-lower-timeframes.md`: (accepted) 보조지표 설정을 TradingView식 입력·스타일 탭으로(소스, 선별 색·굵기·선 모양·표시, 기준선), 더 작은 시간대 지표(각 차트 봉의 마지막 작은 봉 값, 미래 값 없음)
- `0040-pine-script-indicators.md`: (accepted, 보충 2026-10-25) Pine Script — 앱 안의 인터프리터(eval 없음, 봉 단위 실행, 미래 값 없음, 실행 한도). 입력·plot·plotshape·bgcolor·fill·그리기(line/label/box/table)·배열·문자열·switch·메서드, request.security(확정 시점 정렬, lookahead는 x[1]만), strategy는 차트 백테스트 체결만(주문·원장 없음, 봉 안 순서 가정 표시)
- `0041-premarket-high-on-daily-charts.md`: (accepted, 보충 2026-10-26) 미국 일봉 차트의 프리마켓 — 세션마다 장전 구간 `960m` 봉 하나를 따로 받아(최근 60세션, 일봉을 받은 뒤) 일봉에 섞지 않고 일봉 뒤 반투명 캔들로 표시, 최신 고가 가격선, 미확정은 회색·점선, 리플레이는 장전 봉이 닫힌 뒤에만
- `0043-meritz-open-api.md`: (accepted, 실계좌 확인 전) 메리츠증권 Open API 읽기 전용 연동 — 키별 공유 세션(MAC 주소는 키와 함께 저장, 허용 목록에 주문 경로 없음), 해외주식 체결내역 → 증권사 원장(체결 시각은 확인 전까지 한국 시간으로 보고 세션 밖은 제외), 계좌 잔고·현금·미체결, 일봉·현재가(시세 출처 선택), 실시간 시세 중계(토스와 섞지 않음)
- `0044-paper-protective-orders.md`: (proposed) SIW Agent 보호 주문 — 모의투자에서 손절·익절·트레일링을 확정 봉 감시로 시작, 킬 스위치·한도·세션 밖 처리는 사용자 결정 필요
- `0045-agent-on-linux.md`: (accepted) SIW Agent의 Linux 실행 — Ubuntu 24.04, systemd 사용자 서비스, 재부팅 뒤에는 로그인해야 키링이 열리고 실행기가 뜸(linger 없음), `agent-linux` CI, 2026-12-07 개정: Mac RDP 앱(mac-rdp)이 Mac 키체인 자격 증명으로 3389 로그인 가능(AI 요청 포함, 사람 없이 실행기 재개, GDM 자동 로그인·linger는 여전히 없음, AI 통로는 보기·킬 스위치 켜기만)
- `0046-shared-data-space.md`: (proposed) 주식 희석 분석기와 공동 데이터 공간 — 저장소 밖 폴더 하나(`STOCK_SHARED_DATA`), 데이터마다 쓰는 프로그램은 하나, SEC 원문과 분석기의 요청 잠금 공유, SIW는 병합 장부만 읽기, 시세는 SIW만 받고 쓰며 읽는 프로그램은 아직 없음(캐시 결함 결정 뒤), 아직 옮긴 것 없음
- `0047-live-orders-per-order-confirmation.md`: SIW Agent 단계 2 — 실계좌 주문, 모의 실행기 판단을 그대로 쓰고 제출 앞에 주문마다 사용자 승인(60초 만료, 보호 청산 포함), 별도 원장 `live_orders.sqlite3`, 실전 도메인은 `services/live_trading/`에만, 달러 한도·하루 주문 수 필수, 같은 키움 키의 조회 동기화 중지
- `0048-kiwoom-condition-search.md`: (accepted) 키움 미국주식 조건검색 연결 — 연결한 조건식 3개(`SIW_전일신고거래량`·`SIW_당일급등주`·`SIW_전일급등주`)를 이름으로 찾아 1회 검색(일련번호는 조건식을 추가하면 바뀌어 저장하지 않음)(`usa20280`·`usa20281`, WebSocket), 한 번 부를 때마다 로그인하고 닫음, 보낼 수 있는 메시지는 허용 목록으로 제한, 결과는 저장하지 않고 리플레이·백테스트·Agent에 쓰지 않음, 티커는 앱의 종목 조회로만 연결(키움 거래소 코드로 거래소를 추측하지 않음), 실시간 편입·이탈과 국내 조건식은 나중에
- `0049-toss-stock-rankings-panel.md`: (accepted, 실계좌 확인 전) 토스 주식 랭킹 패널 — `GET /v1/rankings`(`stock_rankings_response`), 거래대금·거래량·급상승·급하락·토스증권 기준과 국내 투자자별 순매수·순매도(1.2.28 신규 엔드포인트), 받은 값 그대로, 이미 아는 종목 목록으로만 listing을 붙여 클릭하면 활성 차트에 열기, 저장하지 않음
- `0050-quote-command-for-local-tools.md`: (accepted) 다른 로컬 도구용 읽기 전용 시세 명령 — `scripts/siw-quote quote --ticker`, Alpaca 분할 조정 값과 기준일(`split_basis`), 마지막 1분봉 종가·오늘 세션별 거래량·정규장 1분봉 합 ADV와 일봉 ADV, 캐시를 읽거나 쓰지 않음, 재배포 금지(약관 원문 미확인)
- `0051-kiwoom-realtime-condition-watch.md`: (accepted) SIW_당일급등주 실시간 기록 — 별도 collector 명령 `siw-collector watch-condition`이 미국 세션마다 프리마켓 시작부터 애프터마켓 끝까지(뉴욕 04:00–20:00, 조기 폐장 17:00, 휴장일 제외) 실시간 조건검색(`usa20290`)을 구독해 첫 목록과 편입·이탈을 받은 시각과 함께 `screeners/kiwoom_condition_watch.sqlite3`에 덧붙여 저장, 30분마다 다시 구독하고 새 목록과 직전 상태의 차이(`differs_from_previous`)로 알림 없이 바뀐 종목을 드러냄, 끊기면 다시 연결(5초~5분), 기록되지 않은 끝은 `interrupted`로 남김, `export-condition --date`로 읽기, 리플레이·백테스트·Agent는 읽지 않음, ADR 0048의 "저장하지 않음"을 이 조건식에 한해 바꿈
- `0052-daily-candidate-screening.md`: (proposed, 초안) 당일 후보 종목 스크리닝 — 조건검색 편입 종목을 A 확정 일봉 진입조건(백테스트 엔진), B 뉴스 재료(Alpaca News 후보·권한 미확인, 규칙 분류 먼저, LLM은 모델 배정 뒤, 재료별 조건 프리셋 표), C 희석 스트레스(희석 분석기 서비스 계약 JSON의 계약 가격대, 가격 전망 없음), D 장외 체결 가격대(Alpaca SIP의 TRF 보고 체결, "다크풀"이라 부르지 않음)로 걸러 카드로 저장, 주문 없음, 사용자가 고른 종목만 SIW Agent로
- `0053-off-exchange-price-structure-model.md`: (accepted) 장외 체결 가격 구조 — 다크풀 스트레스 모델 v2(`darkpool-stress/2.0.0`)를 Alpaca SIP 체결(장외 `D` + lit)로 이식, Decimal, 20세션 세션별 캐시, 불변 등록부·사후 판정·walk-forward·shadow audit까지 이식, 승인 전에는 단계 `UNKNOWN`이고 연구 점수는 등록부에만, 화면에서 "스트레스"·"다크풀"을 쓰지 않음, 주문 없음
- `0054-selection-to-agent-scenario.md`: (proposed, 초안, 흐름은 0057로 대체) 종목 선정에서 SIW Agent 시나리오까지 — 1단계 선정(검색식 모멘텀 → 다크풀·공매도·뉴스·긴 시계열 차트, 장중 계속·주로 미국 정오 전 완료), 2단계 선정 종목만 전략(움직임 예상 분류(주식 수·차트 모양·재료, LLM 필수) → 실시간 수급(자료에 따라 정의) → 희석·다크풀 스트레스 모델 → 전략 적용), 3단계 종목·전략 버전·진입·청산 가격대만 Agent로, 근거는 Research에 두고 외부 감사 LLM과 사용자가 검토, 공매도는 유료 API, 주문 없음
- `0055-intraday-momentum-candidates.md`: (accepted) 하루 내 모멘텀 종목 수집(ADR 0054 U0) — 조건식 편입 자체를 모멘텀으로 보고 거르지 않음, 기록의 빈틈을 구간으로(`watch_coverage.gaps`), 구독 시작 목록에서 본 종목은 편입 시각 모름과 가장 이른 시각, 편입 횟수·머문 시간, `as_of`와 정오(뉴욕 12:00) 기준, 검사 `momentum`(처음 본 시각 전에 닫힌 Alpaca SIP 1분봉의 가격·전일 대비·거래대금 추정, 키움 값과 섞지 않음), 기록기·키움 요청은 바꾸지 않음
- `0056-technique-sources-to-strategy.md`: (proposed, 초안) 매매기법 자료(영상·PDF)에서 규칙 빌더 전략까지 — Commonplace(`cpl`)로 등록해 도서관 경유(영상 출처 자료 격리·PDF 글자 추출은 도서관 회신 대기), SIW Research에서 자료를 골라 근거 인용(영상 시각·PDF 쪽)이 붙은 기법 카드 → 모호한 점은 사용자 답 → 규칙 빌더 JSON 먼저(2026-11-13 사용자 결정) → 백테스트 → Pine은 템플릿, 인용 대조는 스크립트, 모델은 배정 대기, 주문 없음
- `0057-selection-flow-seven-stages.md`: (accepted, 흐름) 종목 선정에서 SIW Agent까지 7단계 — 1 모멘텀 수집(거르지 않음) → 2 재료 영향력(NIR, 없으면 규칙, 판정 불가는 "재료 미확인"으로 통과, 저영향 재료면 그날 제외. 2026-11-14 보충: 저영향은 공모 신청·발표·상장 요건 회복·미달(규칙), 소규모 매출 증가·임상(NIR), 공모 완료·역분할은 재료 있음, 그 밖은 NIR이 급등의 명분만 판단, 명분 없음·재료 없음·미확인은 보수적 전략. U-b 구현: `news_check.conclusions`로 통과·그날 제외·재료 미확인과 전략 보통·보수적, 그날 제외는 3단계 감시 안 함, 요청 context에 cutoff 시가총액(Toss 발행주식수 × 1분봉 종가)) → 3 실시간 수급(스크립트, 1분봉 5봉 중 4봉 거래대금 $5,000·거래량 1,000주, 20봉 중 1%·2호가 이상 3봉, halt 빈 분 제외(halt는 `siw-collector watch-halts`가 SIP statuses를 기록), 지금 시점만 제외·장 마감까지 재진입) → 4 희석·장외 체결·공매도 정보(LLM 없음) → 5 차트 모니터링·가격대(규칙 별도 논의, 장중 수정) → 6 전략 틀에 진입·청산 가격대 → 7 SIW Agent 키움 모의투자 자동 실행, 사용자는 흐름만 확정, 주 1회 희석 LLM 검수, 움직임 분류·피보나치·진입조건 A 폐기
- `0058-pine-import-to-native-indicators.md`: (accepted) Pine 지표를 가져올 때 자체 지표로 변환 — Pine은 TradingView 스크립트를 받아들이는 입력 통로(2026-11-15 사용자 결정), 13,200봉에서 Pine 0.15~1.7초 대 수식 약 24ms 측정, LLM 없는 구문 트리 변환으로 수식 지표(비교·논리·삼항·`x[n]`·설정값 길이·여러 출력·색·`hline`으로 ADR 0026 확장)를 만들고 같은 봉에서 Pine과 모든 값 비교(1e-9) 뒤에만 "변환됨", 원본 코드·해시·변환기 버전 저장, 변환 안 되면 해석기 유지, 반복 한도는 봉 하나 기준으로, 해석기 최적화·Worker·차트 직접 제작은 다시 볼 조건에 둠
- `0059-market-hours-collectors-on-mini-pc.md`: (accepted, 방향) 장중 수집기를 미니PC로 — Mac이 밤에 꺼져 11-18·19 장 기록이 없음(2026-11-23 사용자 결정 "지금 미니PC로 이전 착수"), `watch-condition`·`watch-halts`를 미니PC systemd 사용자 서비스로(키는 Agent 키 탭에서 다시 등록, linger 없음), 같은 키움 계좌 연결은 하나뿐이라 두 기기 동시 실행 금지(미니PC 첫 세션 확인 뒤 Mac LaunchAgent 내림), 미니PC가 원본이고 Mac은 SSH로 SQLite 백업 사본을 가져옴(네트워크 파일시스템·LAN API 없음), 구현 3단계는 단계마다 승인, 흐름·Agent 실행 이전은 따로
- `0060-live-unattended-execution-stage3.md`: (proposed, 초안) SIW Agent 단계 3 실계좌 한도 안 무인 실행 — ADR 0047(주문마다 승인)은 그대로(2026-11-23 사용자 "조건 달아 단계 3 ADR 초안"), 열기 조건 네 가지(모의 무인 5거래일·대조 불일치와 보호 청산 누락 0건, 실계좌 승인 체결 10건 이상, 출처 헤더 대신 앱 안 무장 경로, 장중 상주 장비), 한도 하루 손실 $100·주 $300(닿으면 자동 킬 스위치, 보호 청산은 계속)·동시 3종목 $5,000·처음 10거래일 25% 규모, 하루 주문 수·heartbeat 끊김·장외 주문은 열 때 정함, 조건을 채우고 다시 확정하기 전에는 코드 없음
- `0061-base-bar-fibonacci-setup.md`: (accepted) 규칙 빌더 확장 — 기준봉 피보나치 셋업(`setup`, `base_fib`): 기준봉 조건·2차 상승 돌파(기준봉 값 피연산자)·기다릴 봉 수, 기준봉 저점(1)→2차 상승 고점(0) 선, 다리별 지정가 분할 진입(최대 4)과 다리별 매도 사다리, 손절선, 첫 목표 뒤 본전 손절, 고점은 첫 체결 때 고정(체결 봉 고가 제외), 봉 안 체결 봉은 목표 보류, `risk_pct` 비중, `tv` 거래대금 근사, 백테스트 전용(모의 실행·Pine 템플릿·폼 편집 제외), 초안마다 카드 항목 선택(`items`·`label`, 안 고른 항목은 `excluded`)
- `0062-mini-pc-local-llm.md`: (accepted 방향, 12-02 사용자 확정) 미니PC 로컬 LLM — 장 뒤 텍스트 처리(뉴스 2단계 분류·희석 공시 JSON 추출·영문 공시 한국어 요약) 보조 경로, 주문 경로 제외. 실측(2026-12-02): BIOS가 780M에 6GB 고정 배정해 16GB 중 OS 9.5GiB, SIW 서비스 합 약 250MiB, Ollama 미설치, Mesa Vulkan 있음, gfx1103은 ROCm 지원 표에 없음. 설치 조건 넷(모델 배정 회신·사용자 확정, 32GB 증설, `/data` 2TB, BIOS 배정 확인), Ollama 시스템 서비스(localhost, enable 안 함), 상한(`MemoryMax`·`MemorySwapMax=0`·`OOMScoreAdjust`·`CPUQuota`·`Nice`·idle IO), 뉴욕 20:15 켜기·03:30 끄기 타이머와 평일 03:30~20:15 `ExecCondition` 거부, CPU와 Vulkan을 재서 고름(GTT가 cgroup 상한 밖일 수 있음), 모델 배정 `[회신 #siw-infra-1]`(12-02): 클라우드 유지, 로컬은 증설·GPU 실측 뒤 오프라인 대체 후보로만 평가(`models eval`은 로컬 경로 없음, 실측 뒤 `local:` 추가 요청), ③ 한국어 요약은 클라우드 배정 따로, 측정 전 OpenRouter 후보 평가 먼저, 런타임 선설치 안 함
- `0063-alpaca-sip-live-candle.md`: (accepted, 12-02 사용자 설계 승인) Alpaca SIP 스트림으로 차트 마지막 캔들 실시간 갱신 — 권한 확인(12-02 장중, 인증·구독 성공, SPY 체결 8초 150건; `b`·`u`·연결 한도 값 미확인), 앱 전체에 위로 가는 연결 하나(`AlpacaRealtimeHub`, 종목 있을 때만), `WS /v1/realtime?source=alpaca`의 `live_bar`(형성 중=체결로 만든 근사값·구독이 첫 초부터 본 분만, 마감=Alpaca `b`·`u`, 둘 다 미확정), 보이는 오늘 Alpaca 분봉 차트만 최대 10종목, 다시 연결 백오프 60초·401/402/409 10분 쉼·406은 앱이 물러남(`watch-halts` 우선), 별도 시리즈(지표·마커·백테스트는 REST만, final REST 우선·provisional은 화면에서 대신), 60초마다 REST 다시 조회, N분봉은 세션 정렬 버킷에 접기, 리플레이·지난 날짜 끔, 저장 없음, 토스·메리츠 체결 안 섞음, 데이마켓·일봉 제외
- `0064-trade-history-to-strategy.md`: (accepted, 2026-12-04) 매수·매도 내역에서 전략 후보 만들기 — 전략 추출 세 갈래 중 ①(2026-12-04 사용자), 두 층(A 들여오기·B 추론), 남의 거래(블로그)는 새 장부 `reported_execution`(내 장부·손익과 합산 금지), 공통 후보 행(정밀도·근거·추출 방법·게시 시각), 엑셀은 ADR 0011 흐름 재사용(LLM 없음), 스크린샷은 시각 LLM·행마다 확인·`screenshot_extracted`·이미지 미저장, 블로그는 등록 출처의 공개 피드만·게시 시각 이후만 사용·선택 편향 표시, 추론은 확정 봉 스냅숏·대조 집합·스크립트 임계값 탐색(LLM은 이름만)·재현율 보고·30건 미만 설명용·워크포워드, 단계 엑셀→내 장부 추론→스크린샷→블로그, 모델 배정 회신(OCR·규칙 주 경로, 블로그 인용 대조, 이름 붙이기 LLM 없음, 평가 전 가설)·사용자 결정 7건(네이버 블로그·도서관 경유, 스크린샷 대체 외부는 승인 뒤 표 영역만, 남의 거래 전략은 연구용, 최소 30건, 검사 통과 행만 일괄 확인, 단계 기본안)
- `0065-webull-l2-screen-ocr-trial.md`: (accepted, 2026-12-04) Webull Level 2 화면 캡처·로컬 OCR 한시 시험 — 개인 용도·2026-12-07~12-18만(스크립트가 기간 밖 캡처 거절), 목적은 유료 호가 API 결제 판단, 화면은 L2(합친 수량)일 가능성이 커 "깊이가 판단에 도움이 되는가"를 봄, `scripts/webull_l2/`(Swift Apple Vision OCR·창 캡처, windows·once·ocr·run·report·purge-images), 출처 `webull_screen_ocr`·캡처 시각 근사·저장소 밖 SQLite, 다른 시세와 안 섞고 실행기·스크리닝 입력 아님, 원본 캡처는 기간 뒤 삭제, 로그인·구독·화면 기록 권한은 사용자
- `0066-remote-kill-switch-on-only.md`: (accepted, 2026-12-08 "켜기 전용 만듦") 원격 킬 스위치는 켜기만 — 미니PC 전용 SSH 키에 `command=…,restrict` 강제 명령(`scripts/siw-kill-on` → `services.control.remote_halt`), `SSH_ORIGINAL_COMMAND`는 정확히 `paper`·`live`만, 끄기·다른 인자 거부(되돌려 보여 주지 않음), 저장소 `halt` 그대로(새 주문 정지·무장 해제, 걸린 주문·보호 청산은 ADR 0037·0044대로), `control_events`에 `ssh-forced from <IP>`, 결과 engaged/already_on(0)·refused(2)·failed(1, 원장 없으면 만들지 않음), 키는 앱만·AI는 보지 않음, 미니PC 설정은 운영 인프라, 끄기는 사람이 앱에서
- `0067-candidates-command-for-local-tools.md`: (accepted, 2026-12-09) Codex 등 로컬 도구용 읽기 전용 날짜별 후보 명령 — `scripts/siw-candidates days|day`, 상주 API `GET /v1/screening/sessions`·`/candidates`만(저장·검사 실행·주문 없음, 표준 라이브러리만), `siw_candidates/0.1` 압축 행(검사 결과 빼고 상태만)·`--full`은 API 문서 그대로, 모르는 값 null, 종료 0/2(세션 없는 날 포함)/5, 핸드오프 `docs/runbooks/codex-candidates.md`
- `0068-strategy-common-framework.md`: (proposed, 초안 2026-12-20) 전략 공통 프레임워크 칸 구조 — 필수 3칸(종목 선정·매수·매도, 2026-12-07 사용자), 선택 9칸(손절·시장 국면·비중·분할 진입·청산·보유 규칙·기간·실행 시점·주문 방식·재진입·추가 매수·후보 순위·시간 프레임, 2026-12-20 "제안대로 9개"), 전제 정보(대상 시장·필요 데이터)와 수치화 못 한 부분(정성 판단·모호점), 분석 단계는 손절 선택·최종 수립 단계는 손절 필수(자료에 없으면 사용자 설정으로 표시), 셋업은 종목 선정·트리거는 매수, 매도와 손절 겸용 허용, 국면은 필터와 규칙 교체 구분, 근거는 기법 카드 6장, 규칙 빌더 대응표(시장 국면·후보 순위 없음, 분할·보유·실행 시점 일부). §7(2026-12-20 "카드 스키마부터"): 기법 카드 스키마 v3(`selection` 조건, 문장 칸 11개, 모호점 `field`)·프롬프트 v4, v2 카드는 읽을 때 v3 모양(`universe`→`market`, `position`→`sizing`), 새 추출 기본은 v2·v3는 추출마다 선택(게이트웨이 평가 전), v3 채점은 `selection`을 entry로, `evalset real --framework`, 초안 버전 7
- `0069-candidate-minute-bars-after-close.md`: (accepted, 2026-12-31 "소급 포함 진행") 장 마감 뒤 그날 후보 전체 1분봉 채우기 — `fill-candidates`(조건검색 기록·장중 탈락 포함, 수동 추가), 04:00~20:00 ET, `alpaca-sip` 1m만·Tick 없음, 기존 저장소에 `run_backfill`로, 종목일 원장 `candidate_bars.sqlite3`(`filled`·`no_trades`·`failed`·`not_attempted`와 보강 시각), 기록 빈틈은 `candidate_sessions`, Mac LaunchAgent 매일 10:30(끝난 세션은 건너뜀, 최근 5세션)
- `0070-minute-bar-receipts.md`: (implemented, 2027-01-01) `alpaca-sip` 1분봉을 새로 받을 때마다 수신·검증·저장 시각과 판본을 `bar_receipts.sqlite3`에 추가만 하는 원장 — `live`/`backfill`/`refetch`/`unknown`, 소급 없음, 기록 실패가 수집을 막지 않음
- `0071-alpaca-premarket-scan.md`: (accepted, 2027-01-02) 키움 장전 목록이 비는 동안 Alpaca SIP 1분봉으로 전 종목 장전 급등을 따로 찾기 — 같은 조건식, 별도 저장·별도 목록, 자동 검사 없음
