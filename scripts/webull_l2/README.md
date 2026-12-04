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
.venv/bin/python scripts/webull_l2/webull_l2.py report
.venv/bin/python scripts/webull_l2/webull_l2.py purge-images              # 시험 뒤
```

- 데이터: `~/Library/Application Support/siw-webull-l2-trial/`. 출처는 `webull_screen_ocr`이고, 시각은 캡처 시각(근사)입니다.
- 다른 시세와 섞지 않고, 실행기나 스크리닝에도 쓰지 않습니다.
