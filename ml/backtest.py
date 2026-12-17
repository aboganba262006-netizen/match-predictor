import json
import math
from collections import defaultdict

from model import START, outcome_probs, result_code, update_ratings

WARMUP = 40  # skip the first matches, while ratings are still close to 1500

with open("data/matches.json") as f:
    matches = json.load(f)
matches.sort(key=lambda m: m["utcDate"])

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
        "date": m["utcDate"],
        "home": home,
        "away": away,
        "score": f"{hg}-{ag}",
        "pick": pick,
        "result": actual,
        "p_actual": probs[actual],
    })

    update_ratings(ratings, home, away, hg, ag)

evaluated = rows[WARMUP:]
n = len(evaluated)
if n == 0:
    raise SystemExit("Not enough finished matches yet.")

model_acc = sum(r["pick"] == r["result"] for r in evaluated) / n
home_acc = sum(r["result"] == "H" for r in evaluated) / n     # baseline: always pick home
log_loss = -sum(math.log(max(r["p_actual"], 1e-9)) for r in evaluated) / n
uniform_log_loss = math.log(3)                                  # baseline: 1/3 each

summary = {
    "matches_played": len(rows),
    "warmup_skipped": WARMUP,
    "matches_evaluated": n,
    "model_accuracy": round(model_acc * 100, 1),
    "always_home_accuracy": round(home_acc * 100, 1),
    "log_loss": round(log_loss, 3),
    "uniform_log_loss": round(uniform_log_loss, 3),
}

with open("site/backtest.json", "w") as f:
    json.dump({"summary": summary,
               "matches": [{**r, "p_actual": round(r["p_actual"], 3)} for r in evaluated]},
              f, indent=2)

print("Backtest (walk-forward, no peeking at results)")
for k, v in summary.items():
    print(f"  {k}: {v}")