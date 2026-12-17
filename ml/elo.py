import glob
import json
import os
from collections import defaultdict


from model import K, START, expected, outcome_probs, result_code

HISTORY_PATH = "site/history.json"

past = []
for p in sorted(glob.glob("data/matches_20*.json")):
    with open(p) as f:
        past += json.load(f)
with open("data/matches.json") as f:
    current = json.load(f)
matches = sorted(past + current, key=lambda m: m["utcDate"])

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