"""panels_today.json 생성기: SIW 선별 후보 API → 7패널 배정.

사용법:
  python scripts/webull_l2/make_panels.py \\
      [--today YYYY-MM-DD] [--yesterday YYYY-MM-DD] \\
      [--api http://localhost:8765] \\
      [--panels 7] \\
      [--out panels_today.json]

동작:
  1. 오늘 후보 → 패널 앞부분 채움
  2. 어제 후보 → 나머지 패널 채움
  3. 7개를 채우지 못하면 남은 패널은 비워 둠(symbol = null)
  4. 출력 파일이 없거나 --force가 있으면 덮어씀; 같은 날짜면 아무것도 하지 않음

출력 예:
  {
    "session_date": "2026-12-08",
    "generated_at": "2026-12-08T14:00:00+09:00",
    "panels": [
      {"panel": 1, "symbol": "INV",  "note": "12-08 후보"},
      {"panel": 2, "symbol": "QXL",  "note": "12-08 후보"},
      ...
    ]
  }
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
NEW_YORK = ZoneInfo("America/New_York")
KST = ZoneInfo("Asia/Seoul")


# ---------------------------------------------------------------------------
# 날짜 헬퍼
# ---------------------------------------------------------------------------

def prev_weekday(d: date) -> date:
    """d 이전 평일 (토→금, 일→금, 그 외→하루 전)."""
    day = d - timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


# ---------------------------------------------------------------------------
# API 호출
# ---------------------------------------------------------------------------

def fetch_candidates(api_base: str, session_date: date) -> list[str]:
    """GET /v1/screening/candidates?session_date=YYYY-MM-DD → 종목 목록(순서 유지).

    응답 형식은 두 가지를 허용:
      • {"candidates": [{"symbol": "INV", ...}, ...]}
      • [{"symbol": "INV", ...}, ...]
    종목만 추출해 반환한다.
    """
    url = f"{api_base}/v1/screening/candidates?session_date={session_date.isoformat()}"
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            payload = json.loads(resp.read().decode())
    except Exception as exc:
        raise RuntimeError(f"API 호출 실패 ({url}): {exc}") from exc

    if isinstance(payload, dict):
        rows = payload.get("candidates") or payload.get("data") or []
    elif isinstance(payload, list):
        rows = payload
    else:
        rows = []

    symbols: list[str] = []
    for row in rows:
        if isinstance(row, dict):
            sym = str(row.get("symbol") or row.get("ticker") or "").strip().upper()
        elif isinstance(row, str):
            sym = row.strip().upper()
        else:
            continue
        if sym:
            symbols.append(sym)
    return symbols


# ---------------------------------------------------------------------------
# 패널 배정
# ---------------------------------------------------------------------------

def assign_panels(
    today_symbols: list[str],
    yesterday_symbols: list[str],
    n_panels: int,
    today_date: date,
    yesterday_date: date,
) -> list[dict]:
    """오늘 후보 → 앞자리, 어제 후보 → 나머지, 중복 제거."""
    seen: set[str] = set()
    slots: list[dict] = []

    def add(sym: str, note: str) -> None:
        if sym not in seen and len(slots) < n_panels:
            seen.add(sym)
            slots.append({"panel": len(slots) + 1, "symbol": sym, "note": note})

    today_note = f"{today_date.month:02d}-{today_date.day:02d} 후보"
    yesterday_note = f"{yesterday_date.month:02d}-{yesterday_date.day:02d} 후보"

    for sym in today_symbols:
        add(sym, today_note)
    for sym in yesterday_symbols:
        add(sym, yesterday_note)

    # 남은 슬롯은 symbol=null
    while len(slots) < n_panels:
        slots.append({"panel": len(slots) + 1, "symbol": None, "note": None})

    return slots


# ---------------------------------------------------------------------------
# 메인
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--today",
                        help="오늘 날짜 YYYY-MM-DD (기본: 미국 동부 오늘)")
    parser.add_argument("--yesterday",
                        help="어제 날짜 YYYY-MM-DD (기본: 오늘의 직전 평일)")
    parser.add_argument("--api", default="http://localhost:8765",
                        help="SIW API 베이스 URL (기본: http://localhost:8765)")
    parser.add_argument("--panels", type=int, default=7,
                        help="패널 수 (기본: 7)")
    parser.add_argument("--out", default=str(HERE / "panels_today.json"),
                        help="출력 파일 경로 (기본: scripts/webull_l2/panels_today.json)")
    parser.add_argument("--force", action="store_true",
                        help="같은 날짜라도 덮어씀")
    args = parser.parse_args(argv)

    now_et = datetime.now(NEW_YORK)
    today_date = date.fromisoformat(args.today) if args.today else now_et.date()
    yesterday_date = (
        date.fromisoformat(args.yesterday) if args.yesterday else prev_weekday(today_date)
    )
    out_path = Path(args.out)

    # 같은 날짜면 건너뜀
    if not args.force and out_path.exists():
        try:
            existing = json.loads(out_path.read_text())
            if existing.get("session_date") == today_date.isoformat():
                print(f"이미 {today_date} 패널 파일이 있습니다. --force로 덮어쓸 수 있습니다.",
                      file=sys.stderr)
                return 0
        except Exception:
            pass

    # 후보 조회
    errors: list[str] = []
    today_syms: list[str] = []
    yesterday_syms: list[str] = []

    try:
        today_syms = fetch_candidates(args.api, today_date)
        print(f"오늘({today_date}) 후보: {today_syms}", file=sys.stderr)
    except RuntimeError as exc:
        errors.append(str(exc))
        print(f"경고: {exc}", file=sys.stderr)

    try:
        yesterday_syms = fetch_candidates(args.api, yesterday_date)
        print(f"어제({yesterday_date}) 후보: {yesterday_syms}", file=sys.stderr)
    except RuntimeError as exc:
        errors.append(str(exc))
        print(f"경고: {exc}", file=sys.stderr)

    if not today_syms and not yesterday_syms:
        print("오류: 후보를 하나도 가져오지 못했습니다.", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 2

    panels = assign_panels(today_syms, yesterday_syms, args.panels, today_date, yesterday_date)

    output = {
        "session_date": today_date.isoformat(),
        "generated_at": datetime.now(KST).isoformat(timespec="seconds"),
        "today_date": today_date.isoformat(),
        "yesterday_date": yesterday_date.isoformat(),
        "panels": panels,
    }

    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2))
    null_count = sum(1 for p in panels if p["symbol"] is None)
    filled = args.panels - null_count
    print(f"작성 완료: {out_path} ({filled}/{args.panels} 패널 채움)", file=sys.stderr)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
