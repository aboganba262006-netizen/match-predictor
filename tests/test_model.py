import math
from collections import defaultdict

from model import HOME_ADV, MAX_DRAW, START, expected, outcome_probs, result_code, update_ratings


def test_stronger_team_is_favoured():
    assert expected(1700, 1500) > expected(1500, 1500) > expected(1300, 1500)


def test_home_advantage_exists():
    assert expected(1500, 1500) > 0.5


def test_probabilities_sum_to_one_and_are_valid():
    for rh in (1200, 1500, 1800):
        for ra in (1200, 1500, 1800):
            ph, pd_, pa = outcome_probs(rh, ra)
            assert math.isclose(ph + pd_ + pa, 1.0)
            assert min(ph, pd_, pa) >= 0


def test_draw_is_most_likely_when_teams_are_evenly_matched():
    # Home rating lower by exactly the home advantage, so e = 0.5
    _, pd_, _ = outcome_probs(START - HOME_ADV, START)
    assert math.isclose(pd_, MAX_DRAW)


def test_result_code():
    assert result_code(2, 1) == "H"
    assert result_code(0, 3) == "A"
    assert result_code(1, 1) == "D"


def test_rating_update_is_zero_sum_and_rewards_winner():
    ratings = defaultdict(lambda: START)
    update_ratings(ratings, "A", "B", 2, 0)
    assert ratings["A"] > START > ratings["B"]
    assert math.isclose(ratings["A"] + ratings["B"], 2 * START)


def test_upset_moves_ratings_more_than_expected_result():
    expected_win = defaultdict(lambda: START)
    update_ratings(expected_win, "H", "A", 1, 0)
    upset = defaultdict(lambda: START)
    update_ratings(upset, "H", "A", 0, 1)
    assert abs(upset["H"] - START) > abs(expected_win["H"] - START)