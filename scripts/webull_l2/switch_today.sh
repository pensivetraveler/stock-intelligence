#!/usr/bin/env bash
# switch_today.sh — 오늘 후보 종목으로 Webull L2 패널 일괄 교체
#
# 사용법:
#   bash scripts/webull_l2/switch_today.sh [switch_candidates.py 옵션]
#
# 예:
#   bash scripts/webull_l2/switch_today.sh                # 자동 감지 & 실행
#   bash scripts/webull_l2/switch_today.sh --dry-run      # dry-run
#   bash scripts/webull_l2/switch_today.sh --refresh      # 캐시 무시하고 창 재감지
#   bash scripts/webull_l2/switch_today.sh --panels 8     # 패널 8개만
#
# 창 ID는 ~/.cache/siw/webull_window_id 에 캐시된다.
# --refresh 를 붙이면 캐시를 버리고 다시 감지한다.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../.." && pwd)"
PYTHON="$REPO_ROOT/.venv/bin/python"
CACHE_FILE="${HOME}/.cache/siw/webull_window_id"

# Swift 인라인으로 Webull 창 ID 목록 출력 (가장 큰 창 → stdout, 경고 → stderr)
_find_window_id() {
  swift - 2>/tmp/_siw_swift_err <<'SWIFT'
import AppKit
import Foundation

let apps = NSWorkspace.shared.runningApplications
guard let app = apps.first(where: {
    $0.localizedName?.lowercased().contains("webull") == true
}) else {
    fputs("오류: Webull이 실행되어 있지 않습니다\n", stderr)
    exit(1)
}
let pid = app.processIdentifier

// window-id 미지정이므로 화면에 보이는 창 전체 조회
let list = CGWindowListCopyWindowInfo(
    [.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID
) as? [[String: Any]] ?? []

struct WInfo { let id: Int; let area: CGFloat }
var windows: [WInfo] = []
for info in list {
    guard (info[kCGWindowOwnerPID as String] as? Int32) == pid else { continue }
    guard let bd = info[kCGWindowBounds as String] as? [String: Any],
          let rect = CGRect(dictionaryRepresentation: bd as CFDictionary),
          rect.width > 400 else { continue }
    if let wid = info[kCGWindowNumber as String] as? Int {
        windows.append(WInfo(id: wid, area: rect.width * rect.height))
    }
}

if windows.isEmpty {
    fputs("오류: Webull 창을 찾을 수 없습니다\n", stderr)
    exit(1)
}

let best = windows.max(by: { $0.area < $1.area })!
if windows.count > 1 {
    let ids = windows.map { String($0.id) }.joined(separator: ", ")
    fputs("창 \(windows.count)개 감지 [\(ids)] → 가장 큰 창 \(best.id) 선택\n", stderr)
}
print(best.id)
SWIFT
  local rc=$?
  [[ -s /tmp/_siw_swift_err ]] && cat /tmp/_siw_swift_err >&2
  return $rc
}

# ----------------------------------------------------------
# 1. --refresh / --window-id 옵션 파싱
# ----------------------------------------------------------
REFRESH=0
EXPLICIT_WINDOW_ID=""
PASS_ARGS=()

i=0
args=("$@")
while [[ $i -lt ${#args[@]} ]]; do
  arg="${args[$i]}"
  case "$arg" in
    --refresh)
      REFRESH=1
      ;;
    --window-id)
      i=$(( i + 1 ))
      EXPLICIT_WINDOW_ID="${args[$i]}"
      ;;
    --window-id=*)
      EXPLICIT_WINDOW_ID="${arg#--window-id=}"
      ;;
    *)
      PASS_ARGS+=("$arg")
      ;;
  esac
  i=$(( i + 1 ))
done

# ----------------------------------------------------------
# 2. 창 ID 결정
# ----------------------------------------------------------
WINDOW_ID=""

if [[ -n "$EXPLICIT_WINDOW_ID" ]]; then
  # 명시적으로 지정한 경우
  WINDOW_ID="$EXPLICIT_WINDOW_ID"
  echo "창 ID 지정: $WINDOW_ID"
elif [[ $REFRESH -eq 0 ]] && [[ -f "$CACHE_FILE" ]]; then
  # 캐시 사용
  CACHED=$(cat "$CACHE_FILE")
  if [[ "$CACHED" =~ ^[0-9]+$ ]]; then
    WINDOW_ID="$CACHED"
    echo "캐시된 창 ID: $WINDOW_ID  (갱신: --refresh)"
  fi
fi

if [[ -z "$WINDOW_ID" ]]; then
  echo "Webull 창 ID 감지 중..."
  WINDOW_ID=$(_find_window_id)
  mkdir -p "$(dirname "$CACHE_FILE")"
  echo "$WINDOW_ID" > "$CACHE_FILE"
  echo "창 ID: $WINDOW_ID  (캐시 저장: $CACHE_FILE)"
fi

# ----------------------------------------------------------
# 3. switch_candidates.py 실행
# ----------------------------------------------------------
echo ""
exec "$PYTHON" "$HERE/switch_candidates.py" \
  --window-id "$WINDOW_ID" \
  "${PASS_ARGS[@]+"${PASS_ARGS[@]}"}"
