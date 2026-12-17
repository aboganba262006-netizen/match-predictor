import json
import os
from collections import defaultdict

K = 20            # how fast ratings react to results
HOME_ADV = 65     # Elo points of home advantage
START = 1500      # every team starts equal
MAX_DRAW = 0.30   # draw chance when two teams are evenly matched
HISTORY_PATH = "site/history.json"


def expected(r_home, r_away):
    """Expected score for the home team (0 to 1)."""
    return 1 / (1 + 10 ** ((r_away - (r_home + HOME_ADV)) / 400))


def outcome_probs(r_home, r_away):
    """Home / draw / away probabilities (draw chance is a simple heuristic)."""
    e = expected(r_home, r_away)
    draw = MAX_DRAW * (1 - abs(2 * e - 1))
    return e - draw / 2, draw, 1 - e - draw / 2


def result_code(hg, ag):
    return "H" if hg > ag else "A" if hg < ag else "D"


with open("data/matches.json") as f:
    matches = json.load(f)
matches.sort(key=lambda m: m["utcDate"])

# Load saved prediction history (empty the first time)
if os.path.exists(HISTORY_PATH):
    with open(HISTORY_PATH) as f:
        history = json.load(f)
else:
    history = {}

ratings = defaultdict(lambda: START)
finished = {}  # match id -> actual result

# 1. Learn ratings from finished matches, oldest first
for m in matches:
    if m["status"] != "FINISHED":
        continue
    home, away = m["homeTeam"]["name"], m["awayTeam"]["name"]
    hg = m["score"]["fullTime"]["home"]
    ag = m["score"]["fullTime"]["away"]
    if hg is None or ag is None:
        continue
    actual = 1 if hg > ag else 0.5 if hg == ag else 0
    change = K * (actual - expected(ratings[home], ratings[away]))
    ratings[home] += change
    ratings[away] -= change
    finished[str(m["id"])] = {"result": result_code(hg, ag), "score": f"{hg}-{ag}"}

# 2. Predict upcoming matches and save each one to the history
predictions = []
for m in matches:
    if m["status"] not in ("SCHEDULED", "TIMED"):
        continue
    home, away = m["homeTeam"]["name"], m["awayTeam"]["name"]
    ph, pd_, pa = outcome_probs(ratings[home], ratings[away])
    entry = {
        "id": m["id"],
        "date": m["utcDate"],
        "home": home,
        "away": away,
        "home_win": round(ph * 100),
        "draw": round(pd_ * 100),
        "away_win": round(pa * 100),
        "pick": max(("H", ph), ("D", pd_), ("A", pa), key=lambda x: x[1])[0],
        "result": None,
        "score": None,
    }
    # Overwritten while the match is still upcoming, frozen once it is played
    history[str(m["id"])] = entry
    predictions.append(entry)

# 3. Fill in real results for saved predictions
for mid, entry in history.items():
    if entry["result"] is None and mid in finished:
        entry["result"] = finished[mid]["result"]
        entry["score"] = finished[mid]["score"]

with open("site/predictions.json", "w") as f:
    json.dump(predictions[:10], f, indent=2)
with open(HISTORY_PATH, "w") as f:
    json.dump(history, f, indent=2)

# Summary
judged = [e for e in history.values() if e["result"] is not None]
correct = sum(1 for e in judged if e["pick"] == e["result"])
print(f"Saved predictions: {len(history)} | Judged: {len(judged)} | Correct: {correct}")
print("\nTop 5 teams by rating:")
for team, r in sorted(ratings.items(), key=lambda x: -x[1])[:5]:
    print(f"  {team}: {r:.0f}")