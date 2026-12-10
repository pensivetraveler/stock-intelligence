"""Webull L2 패널 종목 일괄 교체.

오늘 후보를 `siw-candidates day`에서 선별해 각 패널에 webull_switch로 입력한다.
종목을 인수로 직접 지정하면 siw-candidates를 무시한다.

사용법 (저장소 루트에서):
  python scripts/webull_l2/switch_candidates.py [옵션] [SYMBOL ...]

예:
  # 오늘 후보 자동 선별 → 16패널 교체
  python scripts/webull_l2/switch_candidates.py

  # dry-run 으로 클릭 없이 확인
  python scripts/webull_l2/switch_candidates.py --dry-run

  # 직접 종목 지정
  python scripts/webull_l2/switch_candidates.py AGXI ICCM TOPP VNDA VRA RANI RENT FEIM

  # 창 ID 명시
  python scripts/webull_l2/switch_candidates.py --window-id 22326

옵션:
  --window-id N     Webull 창 ID (기본: 자동 감지)
  --layout PATH     레이아웃 JSON (기본: layout_16_panels.json)
  --panels N        교체할 패널 수 (기본: 레이아웃 전체)
  --delay SECS      패널 간 대기 시간(초), 기본 1.2
  --dry-run         webull_switch를 --dry-run으로 실행
  --skip-verify     OCR 검증 생략
  --strategy normal|all
                    normal: rally_rationale 종목 우선, all: in_list 전체 (기본: normal)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
SWITCH_BIN = HERE / "webull_switch"
DEFAULT_LAYOUT = HERE / "templates" / "layout_16_panels.json"
CANDIDATES_CMD = REPO_ROOT / "scripts" / "siw-candidates"


# ---------------------------------------------------------------------------
# 후보 선별
# ---------------------------------------------------------------------------


def load_candidates_today() -> list[dict]:
    """siw-candidates day 를 실행해 오늘 후보 목록을 반환한다."""
    result = subprocess.run(
        [str(CANDIDATES_CMD), "day"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"siw-candidates 실패: {result.stderr.strip()[:200]}")
    return json.loads(result.stdout)["candidates"]


def select_symbols(candidates: list[dict], n: int, strategy: str) -> list[str]:
    """후보에서 n개 종목을 선별한다.

    우선순위:
      1. in_list=true
      2. strategy="normal" (rally_rationale) — strategy 옵션이 "normal"일 때
      3. seconds_in_list 내림차순
    """

    def sort_key(c: dict) -> tuple:
        in_list = 0 if c.get("in_list") else 1
        strat = c.get("stage2", {}).get("strategy", "")
        is_normal = 0 if strat == "normal" else 1
        secs = -(c.get("seconds_in_list") or 0)
        if strategy == "normal":
            return (in_list, is_normal, secs)
        return (in_list, secs)

    ranked = sorted(candidates, key=sort_key)
    return [c["symbol"].upper() for c in ranked[:n]]


# ---------------------------------------------------------------------------
# Webull 창 감지
# ---------------------------------------------------------------------------


def detect_window_id(python: str, script: str) -> int:
    result = subprocess.run(
        [python, script, "windows"],
        capture_output=True,
        text=True,
    )
    windows = json.loads(result.stdout or "[]")
    if not windows:
        raise RuntimeError("Webull 창이 감지되지 않습니다. Webull을 실행하세요.")
    if len(windows) > 1:
        ids = [str(w["id"]) for w in windows]
        raise RuntimeError(
            f"Webull 창이 여러 개입니다: {', '.join(ids)}. --window-id 로 지정하세요."
        )
    return int(windows[0]["id"])


# ---------------------------------------------------------------------------
# 패널 전환
# ---------------------------------------------------------------------------


def switch_panel(
    switch_bin: str,
    layout: str,
    panel: int,
    symbol: str,
    window_id: int,
    *,
    dry_run: bool,
    skip_verify: bool,
) -> bool:
    cmd = [
        switch_bin,
        "--layout",
        layout,
        "--panel",
        str(panel),
        "--symbol",
        symbol,
        "--window-id",
        str(window_id),
    ]
    if dry_run:
        cmd.append("--dry-run")
    if skip_verify:
        cmd.append("--skip-verify")

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.stdout.strip():
        print(f"    {result.stdout.strip()}")
    if result.stderr.strip():
        for line in result.stderr.strip().splitlines():
            print(f"    {line}", file=sys.stderr)
    return result.returncode == 0


# ---------------------------------------------------------------------------
# 메인
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Webull L2 패널 종목 일괄 교체",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("symbols", nargs="*", metavar="SYMBOL", help="직접 지정할 종목 목록")
    parser.add_argument("--window-id", type=int, default=0)
    parser.add_argument("--layout", default=str(DEFAULT_LAYOUT))
    parser.add_argument(
        "--panels", type=int, default=0, help="교체할 패널 수 (기본: 레이아웃 전체)"
    )
    parser.add_argument("--delay", type=float, default=1.2, help="패널 간 대기(초)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-verify", action="store_true")
    parser.add_argument("--strategy", choices=["normal", "all"], default="normal")
    args = parser.parse_args()

    # 레이아웃 로드 → 패널 수 확인
    layout_path = Path(args.layout)
    if not layout_path.exists():
        print(f"레이아웃 파일 없음: {layout_path}", file=sys.stderr)
        return 1
    with layout_path.open() as f:
        layout = json.load(f)
    total_panels = len(layout["panels"])
    n_panels = args.panels if args.panels > 0 else total_panels
    if n_panels > total_panels:
        print(
            f"--panels {n_panels} 가 레이아웃 패널 수({total_panels})를 초과합니다.",
            file=sys.stderr,
        )
        return 1

    # webull_switch 바이너리 확인
    if not SWITCH_BIN.exists():
        print("webull_switch 바이너리가 없습니다. 먼저 컴파일하세요:", file=sys.stderr)
        print(f"  bash {HERE}/build_switch.sh", file=sys.stderr)
        return 1

    # 종목 목록
    if args.symbols:
        symbols = [s.upper() for s in args.symbols[:n_panels]]
        print(f"직접 지정 종목 {len(symbols)}개")
    else:
        print("siw-candidates day 에서 오늘 후보 로드 중 ...")
        try:
            candidates = load_candidates_today()
        except Exception as e:
            print(f"오류: {e}", file=sys.stderr)
            return 1
        symbols = select_symbols(candidates, n_panels, args.strategy)
        print(f"후보 {len(candidates)}개 중 {len(symbols)}개 선별 (strategy={args.strategy})")

    if not symbols:
        print("교체할 종목이 없습니다.", file=sys.stderr)
        return 1

    # 창 ID
    window_id = args.window_id
    if window_id == 0:
        try:
            window_id = detect_window_id(sys.executable, str(HERE / "webull_l2.py"))
            print(f"창 ID 자동 감지: {window_id}")
        except RuntimeError as e:
            print(f"오류: {e}", file=sys.stderr)
            return 1

    # 패널 전환
    print()
    print(f"{'[DRY-RUN] ' if args.dry_run else ''}패널 종목 교체 시작: {len(symbols)}개")
    print(f"  창 ID: {window_id}  레이아웃: {layout_path.name}")
    print()

    ok = fail = 0
    for i, symbol in enumerate(symbols, start=1):
        print(f"  패널 {i:2d} → {symbol} ...", end=" ", flush=True)
        success = switch_panel(
            str(SWITCH_BIN),
            str(layout_path),
            i,
            symbol,
            window_id,
            dry_run=args.dry_run,
            skip_verify=args.skip_verify,
        )
        if success:
            print("OK")
            ok += 1
        else:
            print("FAIL")
            fail += 1

        if i < len(symbols):
            import time

            time.sleep(args.delay)

    print()
    print(f"완료: 성공 {ok}, 실패 {fail} / 전체 {len(symbols)}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
