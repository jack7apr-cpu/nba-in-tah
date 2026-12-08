#!/usr/bin/env python3
"""Refresh the raw Sleeper files the Opus engine reads (data/<season>/...), stdlib only.

    fetch_raw.py [--data data]

Writes league, users, rosters, matchups (all weeks so far) and projections + stats for the current and previous
week, plus any older week that is missing or was last saved before it ended. Rows keep Sleeper's raw shape.
"""
import argparse, json, os, sys, time, urllib.request

LEAGUE = os.environ.get("LEAGUE_ID", "1410748359358099456")
POS = "&".join(f"position[]={p}" for p in ("PG", "SG", "SF", "PF", "C"))


def get(url):
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "nba-in-tah/1.0"}), timeout=60))
        except Exception:
            if i == 2:
                raise
            time.sleep(3 * (i + 1))


def put(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w"), separators=(",", ":"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    a = ap.parse_args()
    st = get("https://api.sleeper.app/v1/state/nba")
    season, week = st["season"], st["week"]
    d = f"{a.data}/{season}"
    put(f"{a.data}/state.json", st)
    put(f"{d}/league.json", get(f"https://api.sleeper.app/v1/league/{LEAGUE}"))
    put(f"{d}/users.json", get(f"https://api.sleeper.app/v1/league/{LEAGUE}/users"))
    put(f"{d}/rosters.json", get(f"https://api.sleeper.app/v1/league/{LEAGUE}/rosters"))
    # fetched.json remembers what is final: "stats" = weeks fetched after they ended, "live" = weeks whose matchup file
    # was saved while still being played. A run that was skipped for weeks therefore fills every gap.
    try:
        with open(f"{d}/fetched.json") as f:
            seen = json.load(f)
    except FileNotFoundError:
        seen = {}
    final, live = set(seen.get("stats", [])), set(seen.get("live", []))
    # finished matchups are frozen once saved after the week ended: Sleeper's matchup endpoint is not stable for past
    # weeks (its starters_points drifted from the numbers we first stored). An all-zero file was never really scored.
    for w in range(1, week + 1):
        path = f"{d}/matchups/week_{w:02d}.json"
        if w < week and w not in live and os.path.exists(path):
            with open(path) as f:
                if any(m.get("points") for m in json.load(f)):
                    continue
        put(path, get(f"https://api.sleeper.app/v1/league/{LEAGUE}/matchups/{w}"))
        live.discard(w)
        if w == week:
            live.add(w)
    for w in range(1, week + 1):
        for kind in ("projections", "stats"):
            path = f"{d}/{kind}/week_{w:02d}.json"
            settled = w < week - 1 and os.path.exists(path) and (kind == "projections" or w in final)
            if not settled:
                put(path, get(f"https://api.sleeper.com/{kind}/nba/{season}/{w}?season_type=regular&{POS}"))
        if w < week:
            final.add(w)
    put(f"{d}/fetched.json", {"stats": sorted(final), "live": sorted(live)})
    print(f"refreshed {season} week {week}")


if __name__ == "__main__":
    sys.exit(main())
