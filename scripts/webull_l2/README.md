# Webull L2 화면 시험 (ADR 0065, 2026-12-07 ~ 12-18)

개인 용도의 한시 시험입니다. 유료 호가 API를 결제할 가치가 있는지 판단하는 데만 씁니다. 시험 기간이 지나면 스크립트가 캡처를 거절합니다.

준비(직접 하실 일):

1. Webull 데스크톱에 로그인하고 Level 2 창을 엽니다. 장중에 그 창을 가리지 말고 띄워 둡니다.
2. 스크립트를 실행할 터미널에 화면 기록 권한을 줍니다(시스템 설정 > 개인정보 보호 및 보안 > 화면 기록).

실행(저장소 루트에서, 저장소 가상환경으로):

```bash
.venv/bin/python scripts/webull_l2/webull_l2.py windows
.venv/bin/python scripts/webull_l2/webull_l2.py once --symbol AMD          # 레이아웃 확인(시작 전에도 됨)
.venv/bin/python scripts/webull_l2/webull_l2.py ocr <캡처.png> --rows      # 칸 위치 보기 → 템플릿 만들기
.venv/bin/python scripts/webull_l2/webull_l2.py run --symbol AMD --template template.json
.venv/bin/python scripts/webull_l2/webull_l2.py run --layout scripts/webull_l2/templates/layout_7_panels.json --template scripts/webull_l2/templates/order_book_l2.json --window-id <창 번호>   # 7개 패널을 한 장으로
.venv/bin/python scripts/webull_l2/webull_l2.py report
.venv/bin/python scripts/webull_l2/webull_l2.py purge-images              # 시험 뒤
```

첫 장중 캡처 결과(2026-12-07, 프리마켓):

- 화면은 `Order Book (L2)` 패널입니다. 열은 `Size | Bid | (단계 수 50) | Ask | Size`이고 **가격대별로 합친 수량**만 나옵니다. MPID, 주문 건수, 주문 단위(L3) 정보는 없습니다. 패널 아래에 "Level 2 Market Data is powered by Nasdaq TotalView"라고 적혀 있습니다. 미국 전체 시장이 아니라 Nasdaq 호가로 봅니다(추정, 확인 안 됨).
- 한쪽에 최대 50단계까지 보입니다. `Overnight Consolidated LV2` 패널은 구독하지 않아 비어 있고, 시험에서 쓰지 않습니다.
- 판독할 때는 패널 하나의 표 부분(깊이 그래프 아래)만 `--crop`으로 자르고 `templates/order_book_l2.json`을 씁니다. 3008×1692 창(Retina 픽셀 6016×3384)에 패널 7개를 띄운 경우, 첫 패널은 `--crop 102,480,690,2080`이고 다음 패널은 x에 약 692씩 더합니다. 창 배치가 바뀌면 `ocr <캡처> --crop ... --rows`로 다시 확인합니다.
- 여러 패널(2026-12-07 사용자 결정: 7개 모두): `--layout`을 쓰면 한 번 찍은 화면에서 패널마다 머리줄(종목)과 표를 읽습니다. 종목은 패널 머리줄에서 읽으므로, 패널의 종목을 바꿔도 따로 고칠 것이 없습니다. 모든 영역을 도우미 한 번 호출로 읽어서(PNG를 한 번만 엶) 한 프레임에 약 12초가 걸립니다.
- Webull 창이 다른 창에 가려지거나 화면이 잠기면, macOS가 마지막으로 그린 화면을 그대로 돌려줍니다. 화면 아래 `Local Time`이 멈춘 것으로 알 수 있습니다.
- 세로로 긴 영역을 한 번에 넘기면 Vision이 한 열을 통째로 빠뜨리는 일이 있어서(INLF 매수 열), 잘라 낸 영역을 520픽셀 띠로 나눠 읽습니다. 패널 하나를 읽는 데 약 3초가 걸리므로, `run`의 실제 간격은 2초보다 깁니다.

- 데이터: `~/Library/Application Support/siw-webull-l2-trial/`. 출처는 `webull_screen_ocr`이고, 시각은 캡처 시각(근사)입니다.
- 다른 시세와 섞지 않고, 실행기나 스크리닝에도 쓰지 않습니다.
