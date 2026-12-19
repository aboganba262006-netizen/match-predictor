import math

K = 20            # how fast ratings react to results
HOME_ADV = 40     # Elo points of home advantage
START = 1500      # every team starts equal
MAX_DRAW = 0.34   # draw chance when two teams are evenly matched


def expected(r_home, r_away, home_adv=HOME_ADV):
    """Expected score for the home team (0 to 1)."""
    return 1 / (1 + 10 ** ((r_away - (r_home + home_adv)) / 400))


def outcome_probs(r_home, r_away, home_adv=HOME_ADV, max_draw=MAX_DRAW):
    """Home / draw / away probabilities (draw chance is a simple heuristic)."""
    e = expected(r_home, r_away, home_adv)
    draw = max_draw * (1 - abs(2 * e - 1))
    return e - draw / 2, draw, 1 - e - draw / 2


def result_code(hg, ag):
    return "H" if hg > ag else "A" if hg < ag else "D"


def update_ratings(ratings, home, away, hg, ag, k=K, home_adv=HOME_ADV, use_margin=False):
    """Update both teams' ratings after a finished match."""
    actual = 1 if hg > ag else 0.5 if hg == ag else 0
    change = k * (actual - expected(ratings[home], ratings[away], home_adv))
    if use_margin:
        change *= 1 + math.log(1 + abs(hg - ag))  # big wins count for more
    ratings[home] += change
    ratings[away] -= change