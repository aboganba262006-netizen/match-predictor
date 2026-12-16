import json
from collections import defaultdict

K = 20            # how fast ratings react to results
HOME_ADV = 65     # Elo points of home advantage
START = 1500      # every team starts equal
MAX_DRAW = 0.30   # draw chance when two teams are evenly matched


def expected(r_home, r_away):
    """Expected score for the home team (0 to 1)."""
    return 1 / (1 + 10 ** ((r_away - (r_home + HOME_ADV)) / 400))


def outcome_probs(r_home, r_away):
    """Turn the Elo expectation into home / draw / away probabilities.
    The draw chance is a simple heuristic: highest when teams are even."""
    e = expected(r_home, r_away)
    draw = MAX_DRAW * (1 - abs(2 * e - 1))
    return e - draw / 2, draw, 1 - e - draw / 2


with open("data/matches.json") as f:
    matches = json.load(f)
matches.sort(key=lambda m: m["utcDate"])

ratings = defaultdict(lambda: START)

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

# 2. Predict upcoming matches
predictions = []
for m in matches:
    if m["status"] not in ("SCHEDULED", "TIMED"):
        continue
    home, away = m["homeTeam"]["name"], m["awayTeam"]["name"]
    ph, pd_, pa = outcome_probs(ratings[home], ratings[away])
    predictions.append({
        "date": m["utcDate"],
        "home": home,
        "away": away,
        "home_win": round(ph * 100),
        "draw": round(pd_ * 100),
        "away_win": round(pa * 100),
    })
predictions = predictions[:10]

with open("data/predictions.json", "w") as f:
    json.dump(predictions, f, indent=2)

print("Top 5 teams by rating:")
for team, r in sorted(ratings.items(), key=lambda x: -x[1])[:5]:
    print(f"  {team}: {r:.0f}")
print("\nNext predictions:")
for p in predictions[:5]:
    print(f"  {p['date'][:10]} {p['home']} vs {p['away']}: "
          f"{p['home_win']}% / {p['draw']}% / {p['away_win']}%")