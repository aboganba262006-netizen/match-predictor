import glob
import json
import math
from collections import defaultdict

from model import START, outcome_probs, result_code, update_ratings


def load(path):
    with open(path) as f:
        return json.load(f)


past = [m for p in sorted(glob.glob("data/matches_20*.json")) for m in load(p)]
current = load("data/matches.json")
current_ids = {m["id"] for m in current}

matches = sorted(past + current, key=lambda m: m["utcDate"])

ratings = defaultdict(lambda: START)
rows = []

for m in matches:
    if m["status"] != "FINISHED":
        continue
    hg = m["score"]["fullTime"]["home"]
    ag = m["score"]["fullTime"]["away"]
    if hg is None or ag is None:
        continue
    home, away = m["homeTeam"]["name"], m["awayTeam"]["name"]

    # Predict using only what was known BEFORE this match
    ph, pd_, pa = outcome_probs(ratings[home], ratings[away])
    probs = {"H": ph, "D": pd_, "A": pa}
    pick = max(probs, key=probs.get)
    actual = result_code(hg, ag)

    rows.append({
        "id": m["id"],
        "date": m["utcDate"],
        "home": home,
        "away": away,
        "score": f"{hg}-{ag}",
        "pick": pick,
        "result": actual,
        "p_actual": probs[actual],
    })
    update_ratings(ratings, home, away, hg, ag)

# Judge only the current season; earlier seasons just warm up the ratings
evaluated = [r for r in rows if r["id"] in current_ids]
n = len(evaluated)
if n == 0:
    raise SystemExit("Not enough finished matches yet.")

model_acc = sum(r["pick"] == r["result"] for r in evaluated) / n
home_acc = sum(r["result"] == "H" for r in evaluated) / n
log_loss = -sum(math.log(max(r["p_actual"], 1e-9)) for r in evaluated) / n

summary = {
    "warmup_matches": len(rows) - n,
    "matches_evaluated": n,
    "model_accuracy": round(model_acc * 100, 1),
    "always_home_accuracy": round(home_acc * 100, 1),
    "log_loss": round(log_loss, 3),
    "uniform_log_loss": round(math.log(3), 3),
}

with open("site/backtest.json", "w") as f:
    json.dump({"summary": summary,
               "matches": [{**r, "p_actual": round(r["p_actual"], 3)} for r in evaluated]},
              f, indent=2)

print("Backtest (walk-forward, warmed up on previous seasons)")
for k, v in summary.items():
    print(f"  {k}: {v}")