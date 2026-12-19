import json
import math
from collections import defaultdict

SHRINK = 4      # pulls small-sample team rates toward the league average
MIN_PLAYED = 5  # ignore players with very few appearances

with open("data/matches.json") as f:
    matches = json.load(f)
with open("data/scorers.json") as f:
    scorers = json.load(f)
with open("site/predictions.json") as f:
    predictions = json.load(f)
with open("site/history.json") as f:
    history = json.load(f)

# Team scoring and conceding this season
gf, ga, games = defaultdict(int), defaultdict(int), defaultdict(int)
home_goals = away_goals = n = 0
for m in matches:
    if m["status"] != "FINISHED":
        continue
    hg = m["score"]["fullTime"]["home"]
    ag = m["score"]["fullTime"]["away"]
    if hg is None or ag is None:
        continue
    h, a = m["homeTeam"]["name"], m["awayTeam"]["name"]
    gf[h] += hg; ga[h] += ag; games[h] += 1
    gf[a] += ag; ga[a] += hg; games[a] += 1
    home_goals += hg; away_goals += ag; n += 1

if n == 0:
    raise SystemExit("No finished matches yet.")

avg_home, avg_away = home_goals / n, away_goals / n
league_avg = (avg_home + avg_away) / 2


def shrunk(total, g):
    return (total + SHRINK * league_avg) / (g + SHRINK)


def attack(t):
    return shrunk(gf[t], games[t]) / league_avg


def defence(t):
    return shrunk(ga[t], games[t]) / league_avg


unmatched = {s["team"] for s in scorers} - set(games)
if unmatched:
    print("Warning: scorer teams not found in match data:", unmatched)

by_team = defaultdict(list)
for s in scorers:
    if s["played"] >= MIN_PLAYED and games[s["team"]] > 0:
        by_team[s["team"]].append(s)

for p in predictions:
    home, away = p["home"], p["away"]
    xg_home = avg_home * attack(home) * defence(away)
    xg_away = avg_away * attack(away) * defence(home)

    candidates = []
    for team, xg in ((home, xg_home), (away, xg_away)):
        if games[team] == 0 or gf[team] == 0:
            continue
        team_gpm = gf[team] / games[team]
        for s in by_team.get(team, []):
            expected = (s["goals"] / s["played"]) * (xg / team_gpm)
            prob = 1 - math.exp(-expected)
            candidates.append({"name": s["name"], "team": team,
                               "prob": round(prob * 100)})
    candidates.sort(key=lambda c: -c["prob"])

    p["xg_home"] = round(xg_home, 2)
    p["xg_away"] = round(xg_away, 2)
    p["top_scorers"] = candidates[:3]

    # Save the picks with the match so they are frozen once it is played
    entry = history.get(str(p["id"]))
    if entry is not None and entry["result"] is None:
        entry["top_scorers"] = p["top_scorers"]

with open("site/predictions.json", "w") as f:
    json.dump(predictions, f, indent=2)
with open("site/history.json", "w") as f:
    json.dump(history, f, indent=2)

for p in predictions[:3]:
    print(f"{p['home']} vs {p['away']} (xG {p['xg_home']} - {p['xg_away']})")
    for s in p["top_scorers"]:
        print(f"   {s['name']} ({s['team']}): {s['prob']}%")