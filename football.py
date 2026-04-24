"""
================================================================================
  Football Match Intelligence Dashboard
  Author : Ergi Sula
  Tools  : Python, football-data.org API, urllib, json

  I built this while taking a networking course and getting curious about
  how APIs actually work under the hood. Started as a way to track Real Madrid
  results without jumping between five different sites. Still learning — but
  it works and I use it.

  Usage:
    python football.py                        # show dashboard for Real Madrid
    python football.py --team "Arsenal"       # any team
    python football.py --league PL            # full league standings
    python football.py --scorers PL           # top scorers
================================================================================
"""

import urllib.request
import urllib.error
import json
import argparse
import time
import os
from datetime import datetime, timezone

# ── CONFIG ────────────────────────────────────────────────────────────────────
API_KEY  = "d36e926bb9c44da18b0084c694cf82de"
BASE_URL = "https://api.football-data.org/v4"

# Free tier competitions available
LEAGUES = {
    "PL":  {"id": 2021, "name": "Premier League"},
    "PD":  {"id": 2014, "name": "La Liga"},
    "BL1": {"id": 2002, "name": "Bundesliga"},
    "SA":  {"id": 2019, "name": "Serie A"},
    "FL1": {"id": 2015, "name": "Ligue 1"},
    "CL":  {"id": 2001, "name": "Champions League"},
    "WC":  {"id": 2000, "name": "FIFA World Cup"},
}

# Rate limit: free tier allows 10 calls/minute
# We track calls and sleep if needed
_call_times = []


# ── API HELPER ────────────────────────────────────────────────────────────────
def api_call(endpoint: str) -> dict:
    """
    Make a single API call to football-data.org.
    Handles rate limiting — free tier is 10 calls per minute.
    Returns parsed JSON or raises an error with a clear message.
    """
    global _call_times

    # Rate limit check — wait if we've made 10 calls in last 60 seconds
    now = time.time()
    _call_times = [t for t in _call_times if now - t < 60]
    if len(_call_times) >= 10:
        wait = 60 - (now - _call_times[0])
        if wait > 0:
            print(f"  Rate limit reached — waiting {wait:.0f}s...")
            time.sleep(wait + 1)

    url = f"{BASE_URL}/{endpoint}"
    req = urllib.request.Request(url, headers={"X-Auth-Token": API_KEY})

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            _call_times.append(time.time())
            # Check response headers for rate limit info
            remaining = response.headers.get("X-Requests-Available-Minute", "?")
            data = json.loads(response.read().decode("utf-8"))
            return data

    except urllib.error.HTTPError as e:
        if e.code == 429:
            print("  Too many requests — waiting 60 seconds...")
            time.sleep(61)
            return api_call(endpoint)  # retry once
        elif e.code == 403:
            raise Exception(f"Access denied — this competition may require a paid plan.")
        elif e.code == 404:
            raise Exception(f"Not found: {endpoint}")
        else:
            raise Exception(f"HTTP {e.code}: {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"Connection failed: {e.reason}. Check your internet connection.")


# ── DISPLAY HELPERS ───────────────────────────────────────────────────────────
def sep(char="─", width=70):
    print(char * width)

def header(title):
    sep("═")
    print(f"  {title}")
    sep("═")

def fmt_date(date_str: str) -> str:
    """Convert ISO date string to readable format."""
    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return dt.strftime("%d %b %Y  %H:%M UTC")
    except:
        return date_str

def fmt_result(match: dict, team_id: int) -> str:
    """Return W / D / L for a completed match from a team's perspective."""
    score = match.get("score", {}).get("fullTime", {})
    home  = score.get("home")
    away  = score.get("away")
    if home is None or away is None:
        return "?"
    home_id = match["homeTeam"]["id"]
    if home_id == team_id:
        if home > away:  return "W"
        if home < away:  return "L"
        return "D"
    else:
        if away > home:  return "W"
        if away < home:  return "L"
        return "D"

def result_color(result: str) -> str:
    """Simple terminal color for W/D/L."""
    colors = {"W": "\033[92m", "D": "\033[93m", "L": "\033[91m"}
    reset  = "\033[0m"
    return f"{colors.get(result, '')}{result}{reset}"


# ── FEATURE 1: TEAM SEARCH ────────────────────────────────────────────────────
def find_team(name: str) -> dict:
    """
    Search for a team by name across available competitions.
    Returns team dict with id, name, crest, competition info.
    """
    print(f"\n  Searching for '{name}'...")

    # Search across main leagues
    for code, league in LEAGUES.items():
        try:
            data = api_call(f"competitions/{league['id']}/teams")
            for team in data.get("teams", []):
                if name.lower() in team["name"].lower() or \
                   name.lower() in team.get("shortName", "").lower() or \
                   name.lower() in team.get("tla", "").lower():
                    team["_league_code"] = code
                    team["_league_name"] = league["name"]
                    return team
        except Exception:
            continue  # skip leagues we can't access

    raise Exception(f"Team '{name}' not found in available competitions.")


# ── FEATURE 2: TEAM DASHBOARD ─────────────────────────────────────────────────
def show_team_dashboard(team_name: str):
    """
    Main dashboard for a team:
    - Recent matches (last 5) with results
    - Upcoming fixtures (next 3)
    - Form string (e.g. W W D L W)
    - Goal stats
    """
    team = find_team(team_name)
    team_id   = team["id"]
    team_full = team["name"]
    league    = team.get("_league_name", "")

    header(f"{team_full}  —  Match Intelligence Dashboard")
    print(f"  Competition : {league}")
    print(f"  Team ID     : {team_id}")
    print(f"  Founded     : {team.get('founded', 'N/A')}")
    print(f"  Stadium     : {team.get('venue', 'N/A')}")
    print()

    # ── Recent matches ──────────────────────────────────────────────────────
    try:
        matches_data = api_call(f"teams/{team_id}/matches?status=FINISHED&limit=10")
        matches      = matches_data.get("matches", [])
        recent       = matches[-5:] if len(matches) >= 5 else matches
        recent       = list(reversed(recent))  # most recent first

        sep()
        print("  RECENT RESULTS  (last 5 matches)")
        sep()

        form         = []
        goals_scored = 0
        goals_conceded = 0

        for m in recent:
            date      = fmt_date(m.get("utcDate", ""))
            home_team = m["homeTeam"]["name"]
            away_team = m["awayTeam"]["name"]
            score_ft  = m.get("score", {}).get("fullTime", {})
            h_goals   = score_ft.get("home", 0) or 0
            a_goals   = score_ft.get("away", 0) or 0
            result    = fmt_result(m, team_id)
            form.append(result)

            # Track goals for stats
            if m["homeTeam"]["id"] == team_id:
                goals_scored    += h_goals
                goals_conceded  += a_goals
                score_str = f"{h_goals} - {a_goals}"
            else:
                goals_scored    += a_goals
                goals_conceded  += h_goals
                score_str = f"{a_goals} - {h_goals}"

            competition = m.get("competition", {}).get("name", "")
            print(f"  {result_color(result)}  {date[:11]}  {home_team} vs {away_team}  "
                  f"({score_str})  [{competition}]")

        print()
        form_str = "  Form: " + "  ".join(result_color(r) for r in form)
        print(form_str)
        wins   = form.count("W")
        draws  = form.count("D")
        losses = form.count("L")
        print(f"  Last 5: {wins}W  {draws}D  {losses}L  |  "
              f"Goals scored: {goals_scored}  Goals conceded: {goals_conceded}")
        print(f"  Goal difference: {goals_scored - goals_conceded:+d}")

    except Exception as e:
        print(f"  Could not load recent matches: {e}")

    print()

    # ── Upcoming fixtures ───────────────────────────────────────────────────
    try:
        upcoming_data = api_call(f"teams/{team_id}/matches?status=SCHEDULED&limit=5")
        upcoming      = upcoming_data.get("matches", [])[:3]

        sep()
        print("  UPCOMING FIXTURES  (next 3)")
        sep()

        if not upcoming:
            print("  No upcoming fixtures found.")
        for m in upcoming:
            date        = fmt_date(m.get("utcDate", ""))
            home_team   = m["homeTeam"]["name"]
            away_team   = m["awayTeam"]["name"]
            competition = m.get("competition", {}).get("name", "")
            print(f"  {date}  —  {home_team} vs {away_team}  [{competition}]")

    except Exception as e:
        print(f"  Could not load upcoming fixtures: {e}")

    print()


# ── FEATURE 3: LEAGUE STANDINGS ───────────────────────────────────────────────
def show_standings(league_code: str):
    """
    Display full league standings table.
    Shows position, team, played, won, drawn, lost, GD, points.
    """
    league_code = league_code.upper()
    if league_code not in LEAGUES:
        print(f"  Unknown league '{league_code}'. Available: {', '.join(LEAGUES.keys())}")
        return

    league = LEAGUES[league_code]
    header(f"{league['name']}  —  Current Standings")

    try:
        data     = api_call(f"competitions/{league['id']}/standings")
        standings = data.get("standings", [])

        # Get total table (not home/away split)
        total_table = None
        for s in standings:
            if s.get("type") == "TOTAL":
                total_table = s.get("table", [])
                break

        if not total_table:
            print("  No standings data available.")
            return

        # Season info
        season = data.get("season", {})
        print(f"  Season    : {season.get('startDate', '?')} → {season.get('endDate', '?')}")
        print(f"  Matchday  : {data.get('filters', {}).get('matchday', '?')}")
        print()

        print(f"  {'Pos':>3}  {'Team':<28}  {'P':>3}  {'W':>3}  {'D':>3}  "
              f"{'L':>3}  {'GF':>4}  {'GA':>4}  {'GD':>5}  {'Pts':>4}")
        sep()

        for row in total_table:
            pos  = row.get("position", "?")
            team = row.get("team", {}).get("name", "?")[:27]
            p    = row.get("playedGames", 0)
            w    = row.get("won", 0)
            d    = row.get("draw", 0)
            l    = row.get("lost", 0)
            gf   = row.get("goalsFor", 0)
            ga   = row.get("goalsAgainst", 0)
            gd   = row.get("goalDifference", 0)
            pts  = row.get("points", 0)

            gd_str = f"{gd:+d}"
            print(f"  {pos:>3}  {team:<28}  {p:>3}  {w:>3}  {d:>3}  "
                  f"{l:>3}  {gf:>4}  {ga:>4}  {gd_str:>5}  {pts:>4}")

    except Exception as e:
        print(f"  Could not load standings: {e}")

    print()


# ── FEATURE 4: TOP SCORERS ────────────────────────────────────────────────────
def show_top_scorers(league_code: str, limit: int = 15):
    """
    Display top scorers for a competition.
    Shows rank, player, team, goals, assists, penalties.
    """
    league_code = league_code.upper()
    if league_code not in LEAGUES:
        print(f"  Unknown league. Available: {', '.join(LEAGUES.keys())}")
        return

    league = LEAGUES[league_code]
    header(f"{league['name']}  —  Top Scorers")

    try:
        data    = api_call(f"competitions/{league['id']}/scorers?limit={limit}")
        scorers = data.get("scorers", [])

        if not scorers:
            print("  No scorer data available.")
            return

        print(f"  {'#':>3}  {'Player':<25}  {'Team':<25}  "
              f"{'Goals':>6}  {'Assists':>8}  {'Pens':>5}")
        sep()

        for i, s in enumerate(scorers, 1):
            player  = s.get("player", {}).get("name", "?")[:24]
            team    = s.get("team", {}).get("name", "?")[:24]
            goals   = s.get("goals", 0) or 0
            assists = s.get("assists", 0) or 0
            pens    = s.get("penalties", 0) or 0
            print(f"  {i:>3}  {player:<25}  {team:<25}  "
                  f"{goals:>6}  {assists:>8}  {pens:>5}")

    except Exception as e:
        print(f"  Could not load scorers: {e}")

    print()


# ── FEATURE 5: HEAD TO HEAD ───────────────────────────────────────────────────
def show_head_to_head(team1_name: str, team2_name: str):
    """
    Compare two teams — recent form side by side.
    Shows last 5 results for each team and a simple comparison.
    """
    header(f"Head to Head  —  {team1_name} vs {team2_name}")

    try:
        team1 = find_team(team1_name)
        team2 = find_team(team2_name)

        for team, name in [(team1, team1_name), (team2, team2_name)]:
            team_id = team["id"]
            data    = api_call(f"teams/{team_id}/matches?status=FINISHED&limit=5")
            matches = list(reversed(data.get("matches", [])[-5:]))

            form   = [fmt_result(m, team_id) for m in matches]
            wins   = form.count("W")
            draws  = form.count("D")
            losses = form.count("L")

            print(f"\n  {team['name']}")
            print(f"  Form    : {'  '.join(result_color(r) for r in form)}")
            print(f"  Record  : {wins}W  {draws}D  {losses}L  (last 5)")

    except Exception as e:
        print(f"  Could not load head to head: {e}")

    print()


# ── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Football Match Intelligence Dashboard",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--team",     type=str, default="Real Madrid", help="Team name (default: Real Madrid)")
    parser.add_argument("--league",   type=str, help="League code for standings (PL, PD, BL1, SA, FL1, CL)")
    parser.add_argument("--scorers",  type=str, help="League code for top scorers")
    parser.add_argument("--h2h",      type=str, nargs=2, metavar=("TEAM1", "TEAM2"), help="Head to head comparison")

    args = parser.parse_args()

    print()
    print("  ⚽  Football Match Intelligence Dashboard")
    print(f"  {datetime.now().strftime('%d %B %Y  %H:%M')}")
    print()

    if args.league:
        show_standings(args.league)
    elif args.scorers:
        show_top_scorers(args.scorers)
    elif args.h2h:
        show_head_to_head(args.h2h[0], args.h2h[1])
    else:
        show_team_dashboard(args.team)


if __name__ == "__main__":
    main()
