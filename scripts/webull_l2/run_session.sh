#!/usr/bin/env bash
# run_session.sh — Webull L2 OCR 세션 오케스트레이터
#
# 순서:
#   1. make_panels.py → panels_today.json (이미 있으면 건너뜀)
#   2. webull_switch   → 패널별 종목 전환 (symbol=null 패널은 건너뜀)
#   3. webull_l2.py run → 장 열릴 때부터 닫힐 때까지 캡처
#
# 사용법 (저장소 루트에서):
#   bash scripts/webull_l2/run_session.sh [옵션]
#
# 옵션:
#   --window-id  N      Webull 창 ID (windows 명령으로 확인)
#   --layout     PATH   레이아웃 JSON (기본: layout_16_panels.json)
#   --no-switch         webull_switch 단계를 건너뜀 (종목을 직접 설정한 경우)
#   --interval   N      캡처 간격(초), 기본 60
#   --keep-images       캡처 이미지를 삭제하지 않음
#   --dry-run           webull_switch를 --dry-run으로 실행, webull_l2 는 실행하지 않음
#   --panels-file PATH  panels_today.json 경로 (기본: scripts/webull_l2/panels_today.json)
#   --api        URL    SIW API URL (기본: http://localhost:8765)
#
# 예:
#   bash scripts/webull_l2/run_session.sh --window-id 7153
#   bash scripts/webull_l2/run_session.sh --window-id 7153 --dry-run
#   bash scripts/webull_l2/run_session.sh --no-switch --interval 30

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

LAYOUT="$SCRIPT_DIR/templates/layout_16_panels.json"
TEMPLATE="$SCRIPT_DIR/templates/order_book_l2.json"
SWITCH_BIN="$SCRIPT_DIR/webull_switch"
PYTHON="$REPO_ROOT/.venv/bin/python"

WINDOW_ID=""
NO_SWITCH=0
INTERVAL=60
KEEP_IMAGES=0
DRY_RUN=0
PANELS_FILE="$SCRIPT_DIR/panels_today.json"
API_URL="http://localhost:8765"

# 인수 파싱
while [[ $# -gt 0 ]]; do
  case "$1" in
    --window-id)   WINDOW_ID="$2"; shift 2 ;;
    --layout)      LAYOUT="$2"; shift 2 ;;
    --no-switch)   NO_SWITCH=1; shift ;;
    --interval)    INTERVAL="$2"; shift 2 ;;
    --keep-images) KEEP_IMAGES=1; shift ;;
    --dry-run)     DRY_RUN=1; shift ;;
    --panels-file) PANELS_FILE="$2"; shift 2 ;;
    --api)         API_URL="$2"; shift 2 ;;
    *) echo "알 수 없는 옵션: $1" >&2; exit 1 ;;
  esac
done

echo "=== Webull L2 OCR 세션 시작 $(date '+%Y-%m-%d %H:%M:%S KST') ==="

# ── 1. panels_today.json 생성 ──────────────────────────────────────────────
echo ""
echo "▶ 1단계: 후보 종목 로드"
"$PYTHON" "$SCRIPT_DIR/make_panels.py" \
  --api "$API_URL" \
  --out "$PANELS_FILE"

# panels 파일 파싱 (jq 없이 python으로)
PANEL_DATA=$("$PYTHON" -c "
import json, sys
data = json.load(open('$PANELS_FILE'))
for p in data['panels']:
    if p['symbol']:
        print(p['panel'], p['symbol'])
")

echo "패널 배정:"
echo "$PANEL_DATA" | while read -r panel sym; do
  echo "  패널 $panel → $sym"
done

# ── 2. 창 ID 확인 ──────────────────────────────────────────────────────────
echo ""
echo "▶ 2단계: Webull 창 확인"
if [[ -z "$WINDOW_ID" ]]; then
  WINDOWS_JSON=$("$PYTHON" "$SCRIPT_DIR/webull_l2.py" windows 2>&1)
  echo "$WINDOWS_JSON"
  # 창이 하나면 자동으로 ID 추출
  WIN_COUNT=$(echo "$WINDOWS_JSON" | "$PYTHON" -c "import sys,json; d=json.load(sys.stdin); print(len(d))")
  if [[ "$WIN_COUNT" -eq 1 ]]; then
    WINDOW_ID=$(echo "$WINDOWS_JSON" | "$PYTHON" -c "import sys,json; d=json.load(sys.stdin); print(d[0]['id'])")
    echo "창 ID 자동 선택: $WINDOW_ID"
  else
    echo "오류: 창이 여러 개입니다. --window-id N 으로 지정하세요." >&2
    exit 1
  fi
fi
echo "사용할 창 ID: $WINDOW_ID"

# ── 3. webull_switch: 패널 종목 전환 ──────────────────────────────────────
if [[ "$NO_SWITCH" -eq 0 ]]; then
  echo ""
  echo "▶ 3단계: 패널 종목 전환"

  if [[ ! -x "$SWITCH_BIN" ]]; then
    echo "webull_switch 바이너리가 없습니다. 먼저 컴파일하세요:" >&2
    echo "  bash $SCRIPT_DIR/build_switch.sh" >&2
    exit 1
  fi

  SWITCH_OK=0
  SWITCH_FAIL=0

  echo "$PANEL_DATA" | while read -r panel sym; do
    SWITCH_ARGS=(
      --layout "$LAYOUT"
      --panel  "$panel"
      --symbol "$sym"
      --window-id "$WINDOW_ID"
    )
    if [[ "$DRY_RUN" -eq 1 ]]; then
      SWITCH_ARGS+=(--dry-run)
    fi

    echo -n "  패널 $panel → $sym ... "
    if "$SWITCH_BIN" "${SWITCH_ARGS[@]}"; then
      echo "OK"
      SWITCH_OK=$((SWITCH_OK + 1))
    else
      echo "FAIL (종료 $?)"
      SWITCH_FAIL=$((SWITCH_FAIL + 1))
    fi
    sleep 0.6
  done

  echo "전환 완료: 성공 $SWITCH_OK, 실패 $SWITCH_FAIL"
  if [[ "$SWITCH_FAIL" -gt 0 ]]; then
    echo "경고: 일부 패널 전환 실패. 계속 진행합니다." >&2
  fi
fi

# ── 4. dry-run이면 여기서 종료 ────────────────────────────────────────────
if [[ "$DRY_RUN" -eq 1 ]]; then
  echo ""
  echo "dry-run 완료. --dry-run 없이 다시 실행하면 OCR 캡처가 시작됩니다."
  exit 0
fi

# ── 5. webull_l2.py run ───────────────────────────────────────────────────
echo ""
echo "▶ 4단계: OCR 캡처 시작 (Ctrl-C로 중단)"

RUN_ARGS=(
  "$SCRIPT_DIR/webull_l2.py"
  run
  --layout "$LAYOUT"
  --template "$TEMPLATE"
  --window-id "$WINDOW_ID"
  --interval "$INTERVAL"
)

if [[ "$KEEP_IMAGES" -eq 0 ]]; then
  RUN_ARGS+=(--no-keep-images)
fi

exec "$PYTHON" "${RUN_ARGS[@]}"
