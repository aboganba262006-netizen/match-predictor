import glob
import itertools
import math
import re
from collections import defaultdict

import pandas as pd

from model import START, outcome_probs, result_code, update_ratings


def load_data():
    """One list of (home, away, home_goals, away_goals) per season, oldest first."""
    data = {}
    for path in sorted(glob.glob("data/csv/E0_*.csv")):
        year = int(re.search(r"E0_(\d{4})", path).group(1))
        df = pd.read_csv(path, encoding="latin-1")
        df = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        rows = [(r.HomeTeam, r.AwayTeam, int(r.FTHG), int(r.FTAG)) for r in df.itertuples()]
        if rows:
            data[year] = rows
    return data


def run(data, k, home_adv, max_draw, carry, use_margin):
    """Walk-forward over all seasons. Returns {year: (log_loss_sum, correct, n)}."""
    ratings = defaultdict(lambda: START)
    stats = {}
    for i, year in enumerate(sorted(data)):
        if i > 0:  # new season: pull ratings part of the way back to average
            for t in list(ratings):
                ratings[t] = START + carry * (ratings[t] - START)
        ll = correct = n = 0
        for home, away, hg, ag in data[year]:
            ph, pd_, pa = outcome_probs(ratings[home], ratings[away], home_adv, max_draw)
            probs = {"H": ph, "D": pd_, "A": pa}
            actual = result_code(hg, ag)
            ll -= math.log(max(probs[actual], 1e-9))
            correct += max(probs, key=probs.get) == actual
            n += 1
            update_ratings(ratings, home, away, hg, ag, k, home_adv, use_margin)
        stats[year] = (ll, correct, n)
    return stats


def combine(stats, years):
    ll = sum(stats[y][0] for y in years)
    c = sum(stats[y][1] for y in years)
    n = sum(stats[y][2] for y in years)
    return ll / n, c / n, n


data = load_data()
years = sorted(data)
print("Seasons found:", years)
if len(years) < 4:
    raise SystemExit("Need at least 4 seasons. Run ml/fetch_csv_history.py first.")

warmup = years[0]
test_years = years[-2:]
valid_years = years[1:-2]
print(f"Warm-up only: {warmup} | Validation: {valid_years} | Test: {test_years}\n")

DEFAULT = (20, 65, 0.30, 1.0, False)
grid = itertools.product([15, 20, 25], [10, 20, 30, 40, 50],
                         [0.30, 0.34, 0.38, 0.42], [1.0, 0.85], [False])

results = []
for params in grid:
    v_ll, v_acc, _ = combine(run(data, *params), valid_years)
    results.append((v_ll, v_acc, params))
results.sort()

print("Top 5 settings on VALIDATION seasons (K, home_adv, max_draw, carry, margin):")
for v_ll, v_acc, params in results[:5]:
    print(f"  {params}  log loss {v_ll:.4f}  accuracy {v_acc:.1%}")

d_ll, d_acc, _ = combine(run(data, *DEFAULT), valid_years)
print(f"\nCurrent defaults on validation: log loss {d_ll:.4f}  accuracy {d_acc:.1%}")

best = results[0][2]
print("\nFinal check on TEST seasons (never used to choose settings):")
for name, params in (("defaults", DEFAULT), ("best    ", best),
                     ("simple  ", (20, 40, 0.34, 1.0, False))):
    ll, acc, n = combine(run(data, *params), test_years)
    print(f"  {name} {params}  log loss {ll:.4f}  accuracy {acc:.1%}  ({n} matches)")

total = sum(len(data[y]) for y in test_years)
home_rate = sum(1 for y in test_years for r in data[y] if r[2] > r[3]) / total
print(f"  always-home accuracy {home_rate:.1%} | guessing 1/3 each: log loss {math.log(3):.4f}")