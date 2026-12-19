import glob
import math
import re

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


def run(data, k=20, home_adv=40, max_draw=0.34, carry=1.0, use_margin=False, newcomer=START):
    """Walk-forward over all seasons.
    Returns (stats, records):
      stats   = {year: (log_loss_sum, correct, n)}
      records = [(year, (p_home, p_draw, p_away), actual_code), ...]
    """
    ratings = {}
    stats, records = {}, []

    for i, year in enumerate(sorted(data)):
        if i > 0:  # new season: pull ratings part of the way back to average
            for t in ratings:
                ratings[t] = START + carry * (ratings[t] - START)

        def rating(team):
            if team not in ratings:
                ratings[team] = START if i == 0 else newcomer
            return ratings[team]

        ll = correct = n = 0
        for home, away, hg, ag in data[year]:
            probs = outcome_probs(rating(home), rating(away), home_adv, max_draw)
            labelled = dict(zip("HDA", probs))
            actual = result_code(hg, ag)
            ll -= math.log(max(labelled[actual], 1e-9))
            correct += max(labelled, key=labelled.get) == actual
            n += 1
            records.append((year, probs, actual))
            update_ratings(ratings, home, away, hg, ag, k, home_adv, use_margin)
        stats[year] = (ll, correct, n)

    return stats, records