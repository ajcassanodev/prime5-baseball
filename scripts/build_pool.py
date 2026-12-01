"""One-off: build data/playground_pool_2026.json from the MLB Stats API.

The 2026 season is over, so the eligible-Friday pool is fixed. It is
bundled as data (see app/rotation.py) instead of being fetched live
on first use — the /schedule endpoint rate-limits the server
(Dec 1, 2026), and a 27-request burst on first rotation is exactly
what trips it. Run from the repo root; needs network (works from a
machine where the API answers).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import mlb as mlb_mod
from app.rotation import MIN_GAMES, season_fridays

OUT = Path(__file__).resolve().parent.parent / "data" / "playground_pool_2026.json"
CURRENT = "2026-09-25"  # the seeded playground week, marked used


def main() -> None:
    rows = []
    for friday in season_fridays():
        games = mlb_mod.parse_schedule(
            mlb_mod.fetch_schedule(friday.isoformat()))
        print(f"{friday.isoformat()}: {len(games)} games")
        if len(games) >= MIN_GAMES:
            rows.append({"friday_date": friday.isoformat(),
                         "games": len(games)})
    if CURRENT not in {r["friday_date"] for r in rows}:
        games = mlb_mod.parse_schedule(mlb_mod.fetch_schedule(CURRENT))
        rows.append({"friday_date": CURRENT, "games": len(games)})
    rows.sort(key=lambda r: r["friday_date"])
    OUT.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
