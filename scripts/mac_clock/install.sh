#!/bin/sh
# Mac 시계를 5분마다 time.apple.com에 맞추는 시스템 작업을 설치하거나 지운다.
#   sudo sh scripts/mac_clock/install.sh            설치(다시 실행해도 된다)
#   sudo sh scripts/mac_clock/install.sh --remove   제거
# root로 도는 것은 macOS의 /usr/bin/sntp뿐이다. macOS의 자동 시각 설정은 그대로 둔다.
set -eu

LABEL=com.siw.clock-sync
TARGET="/Library/LaunchDaemons/$LABEL.plist"
SOURCE="$(cd "$(dirname "$0")" && pwd)/$LABEL.plist"

case "${1:-}" in
  "" | --remove) ;;
  *) echo "사용법: sudo sh $0 [--remove]" >&2; exit 2 ;;
esac
if [ "$(id -u)" -ne 0 ]; then
  echo "관리자 권한이 필요합니다: sudo sh $0 ${1:-}" >&2
  exit 1
fi

if launchctl print "system/$LABEL" >/dev/null 2>&1; then
  launchctl bootout "system/$LABEL"
  # bootout은 끝나기 전에 돌아올 수 있어 잠깐 기다린다.
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    launchctl print "system/$LABEL" >/dev/null 2>&1 || break
    sleep 1
  done
fi

if [ "${1:-}" = "--remove" ]; then
  rm -f "$TARGET"
  echo "지웠습니다. 기록(/var/log/siw-clock-sync.log)은 남겨 둡니다."
  exit 0
fi

plutil -lint "$SOURCE" >/dev/null
install -o root -g wheel -m 644 "$SOURCE" "$TARGET"
launchctl bootstrap system "$TARGET"
sleep 8
echo "설치했습니다. 지금 시계 오차(초, 앞의 숫자):"
/usr/bin/sntp -t 5 time.apple.com || echo "시각 서버가 답하지 않았습니다. 5분 뒤 다시 시도합니다."
