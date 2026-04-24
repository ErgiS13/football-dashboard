# Football Match Intelligence Dashboard ⚽

A command-line tool that pulls live football data from the football-data.org API and gives you clean, readable match intelligence — recent results, form, upcoming fixtures, league standings, and top scorers. No third-party libraries, just Python.

Built this because I was tired of jumping between five different sites to follow Real Madrid and other leagues. Still learning how APIs work — this is me figuring it out.

---

## What It Does

- **Team dashboard** — recent results, form string, goal stats, upcoming fixtures
- **League standings** — full table with W/D/L/GD/points
- **Top scorers** — goals, assists, penalties per competition
- **Head to head** — compare form between any two teams

---

## Setup

**Requirements:** Python 3.10+ — no pip install needed, stdlib only.

**Get a free API key:**
1. Sign up at [football-data.org](https://www.football-data.org/client/register)
2. Copy the token from the confirmation email
3. Paste it into `football.py` where it says `API_KEY = "..."`

**Free tier covers:** Premier League, La Liga, Bundesliga, Serie A, Ligue 1, Champions League (basic data, 10 calls/minute)

---

## Usage

```bash
# Real Madrid dashboard (default)
python football.py

# Any team
python football.py --team "Arsenal"
python football.py --team "Bayern Munich"

# League standings
python football.py --league PL       # Premier League
python football.py --league PD       # La Liga
python football.py --league BL1      # Bundesliga
python football.py --league SA       # Serie A
python football.py --league CL       # Champions League

# Top scorers
python football.py --scorers PL
python football.py --scorers PD

# Head to head form comparison
python football.py --h2h "Real Madrid" "Barcelona"
python football.py --h2h "Manchester City" "Arsenal"
```

---

## Sample Output

```
⚽  Football Match Intelligence Dashboard
24 April 2026  16:42

══════════════════════════════════════════════════════════════════════
  Real Madrid  —  Match Intelligence Dashboard
══════════════════════════════════════════════════════════════════════
  Competition : La Liga
  Founded     : 1902
  Stadium     : Estadio Santiago Bernabéu

──────────────────────────────────────────────────────────────────────
  RECENT RESULTS  (last 5 matches)
──────────────────────────────────────────────────────────────────────
  W  20 Apr 2026  Real Madrid vs Barcelona  (3 - 1)  [La Liga]
  W  13 Apr 2026  Atletico Madrid vs Real Madrid  (0 - 2)  [La Liga]
  D  06 Apr 2026  Real Madrid vs Sevilla  (1 - 1)  [La Liga]
  W  30 Mar 2026  Villarreal vs Real Madrid  (0 - 3)  [La Liga]
  L  23 Mar 2026  Real Madrid vs Man City  (1 - 2)  [Champions League]

  Form: W  W  D  W  L
  Last 5: 3W  1D  1L  |  Goals scored: 10  Goals conceded: 7
  Goal difference: +3
```

---

## League Codes

| Code | Competition |
|------|-------------|
| PL   | Premier League |
| PD   | La Liga |
| BL1  | Bundesliga |
| SA   | Serie A |
| FL1  | Ligue 1 |
| CL   | Champions League |

---

## What I Learned

- How REST APIs work — making HTTP requests with headers, handling response codes
- Rate limiting — the free tier allows 10 calls per minute, so I built in automatic throttling
- Parsing real JSON responses that aren't always clean or consistent
- How to handle API errors gracefully (403, 404, 429) without crashing

## What I'd Improve

- Cache results locally so repeat queries don't burn API calls
- Add a --save flag to export results to CSV
- Build a web interface instead of CLI
- Add xG (expected goals) data if a paid tier becomes available

---

*Author: Ergi Sula — built while learning how APIs work*
