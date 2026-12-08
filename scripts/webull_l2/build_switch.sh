#!/usr/bin/env bash
# build_switch.sh — ax_explore 와 webull_switch 컴파일
# 실행: bash scripts/webull_l2/build_switch.sh
# 출력: scripts/webull_l2/ax_explore  및  scripts/webull_l2/webull_switch

set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"

echo "▶ ax_explore 컴파일..."
swiftc "$DIR/ax_explore.swift" \
    -o "$DIR/ax_explore" \
    -framework AppKit \
    -framework ApplicationServices

echo "▶ webull_switch 컴파일..."
swiftc "$DIR/webull_switch.swift" \
    -o "$DIR/webull_switch" \
    -framework AppKit \
    -framework ApplicationServices

echo "완료: $DIR/ax_explore  $DIR/webull_switch"
echo
echo "다음 단계:"
echo "  1. Webull 실행 후 ax_explore 로 접근성 트리 확인:"
echo "       $DIR/ax_explore --max-depth 3 --find textfield"
echo
echo "  2. 종목 전환 (dry-run 먼저):"
echo "       $DIR/webull_switch --layout $DIR/templates/layout_7_panels.json \\"
echo "           --panel 1 --symbol AAPL --dry-run"
echo
echo "  3. 실제 전환:"
echo "       $DIR/webull_switch --layout $DIR/templates/layout_7_panels.json \\"
echo "           --panel 1 --symbol AAPL"
