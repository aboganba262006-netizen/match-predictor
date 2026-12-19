# Match Predictor

![Tests](https://github.com/aboganba262006-netizen/match-predictor/actions/workflows/tests.yml/badge.svg)

A web app that predicts Premier League match outcomes with an Elo rating model, tracks its own accuracy honestly, and updates itself every day.

**Live demo:** https://match-predictor-site.vercel.app/

![Predictions page](docs/predictions.png)
![Track record page](docs/track-record.png)

## What it does

- Shows home / draw / away probabilities and the three most likely goalscorers for upcoming matches
- Saves every prediction before kickoff, then records the real result
- Backtests the model on the current season, using only information available before each match
- Refreshes automatically every day with no server to maintain

## How it works

```
football-data.org API (free tier)
        |
  GitHub Actions (daily)
        |
  ml/fetch_matches.py  -> data/matches.json
  ml/fetch_scorers.py  -> data/scorers.json, data/scorer_snapshots.json
  ml/elo.py            -> site/predictions.json, site/history.json
  ml/scorers.py        -> adds likely scorers to predictions and history
  ml/backtest.py       -> site/backtest.json
        |
  commit to repo -> Vercel redeploys the static site
```

- **Model:** Elo ratings with a home-advantage bonus. Win probability comes from the Elo formula, and the draw probability is a simple heuristic that peaks when teams are evenly matched.
- **Warm-up:** ratings are first built from the three previous seasons, so the current season starts with meaningful values.
- **Frontend:** plain HTML, CSS and JavaScript that reads the JSON files. No backend or database.

## Project structure

```
ml/                  model, scorer logic, daily scripts, tuning and validation
site/                static website and the JSON files it reads
data/                match and scorer data
tests/               pytest tests, run in CI on every push
.github/workflows/   daily update and test workflows
```

## Results

Walk-forward backtest on the current season (as of 19 Dec 2026, 150 matches):

| | Accuracy | Log loss |
|---|---|---|
| This model | 48.0% | 1.043 |
| Always pick home win | 42.0% | n/a |
| Guess 1/3 each | n/a | 1.099 |

The model beats the naive baselines, but the sample is small and the margin is within noise. Football is hard to predict, and strong bookmaker models only reach roughly 50-55% accuracy. This table is a snapshot; the live site shows current numbers, since the backtest reruns daily.

## Goalscorer predictions

For each upcoming match the app lists the three players most likely to score.

1. Estimate expected goals for each team from this season's attack and defence strength (shrunk toward the league average, since samples are small).
2. Take each top-100 scorer's goals per match played and scale it by how this fixture's expected team goals compare to that team's average.
3. Convert to the chance of scoring at least once: `1 - exp(-expected goals)`.

**Limits:** it uses season totals only, so it doesn't know about injuries, suspensions, lineups or penalty takers, and it only covers players in the top-100 scorers list. The free API provides no per-match goal data, so this feature is an untested baseline. To measure it later, the daily job stores snapshots of season goal totals, and the picks are saved before each match.

## Model tuning

Elo settings (K, home advantage, draw rate) were tuned with a walk-forward search over 12 seasons of historical results from football-data.co.uk, used only for tuning. Settings were chosen on the 2016/17 to 2024/25 seasons, then compared with the original settings on the 2025/26 season and the partial 2026/27 season (530 matches). The test seasons were looked at after two search rounds, so this is not a perfectly clean test. On them, log loss improved from 1.061 to 1.051 (guessing 1/3 each scores 1.099), and accuracy was 47.2% against 42.5% for always picking the home team. The main change was a smaller home advantage (65 to 40 Elo points) and a higher draw rate (0.30 to 0.34).

A calibration check over 11 seasons found predicted outcome rates close to the actual ones (home 43.2% vs 44.5%, draw 23.5% vs 23.5%, away 33.3% vs 32.0%); since the settings were tuned on most of these seasons, it is a rough check. Alternatives (a goal-margin bonus, shrinking ratings between seasons, lower starting ratings for promoted teams) were compared season by season, and none improved the model reliably, so it stays simple.

## Limitations

- The model almost never picks a draw, which is typical for this kind of model.
- Newly promoted teams start at the default rating.
- Small samples: the current-season backtest covers 150 matches, so its numbers can move by several points.
- Goalscorer picks are not yet evaluated (see Roadmap).

## Roadmap

- Evaluate the goalscorer picks using the daily goal-total snapshots, once enough data has built up
- Add more leagues
- Try expected-goals data for a stronger model

## Run locally

```bash
git clone https://github.com/aboganba262006-netizen/match-predictor.git
cd match-predictor
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
echo "FOOTBALL_DATA_TOKEN=your_key_here" > .env   # free key from football-data.org
python3 ml/fetch_matches.py
python3 ml/fetch_history.py    # seasons older than the last three need a paid plan, so errors for those are expected
python3 ml/fetch_scorers.py
python3 ml/elo.py
python3 ml/scorers.py
python3 ml/backtest.py
python3 -m http.server 8000 --directory site
```

Then open http://localhost:8000. Run the tests with `pytest`.

To reproduce the tuning, run `python3 ml/fetch_csv_history.py`, then `python3 ml/tune.py` and `python3 ml/validate.py`.

## Disclaimer

Predictions are for fun and learning, not betting advice.

Football data provided by the Football-Data.org API. Historical results used for tuning from football-data.co.uk.