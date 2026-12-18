import json
import pathlib

import pytest

PATH = pathlib.Path("site/predictions.json")


@pytest.mark.skipif(not PATH.exists(), reason="no predictions file yet")
def test_predictions_file_is_sane():
    predictions = json.loads(PATH.read_text())
    assert len(predictions) > 0
    for p in predictions:
        assert p["home"] and p["away"]
        assert 98 <= p["home_win"] + p["draw"] + p["away_win"] <= 102
        for s in p.get("top_scorers", []):
            assert 0 <= s["prob"] <= 100