K = 20            # how fast ratings react to results
HOME_ADV = 65     # Elo points of home advantage
START = 1500      # every team starts equal
MAX_DRAW = 0.30   # draw chance when two teams are evenly matched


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


def update_ratings(ratings, home, away, hg, ag):
    """Update both teams' ratings after a finished match."""
    actual = 1 if hg > ag else 0.5 if hg == ag else 0
    change = K * (actual - expected(ratings[home], ratings[away]))
    ratings[home] += change
    ratings[away] -= change