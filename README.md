# Match Predictor
![Tests](https://github.com/aboganba262006-netizen/match-predictor/actions/workflows/tests.yml/badge.svg)

A web app that predicts Premier League match outcomes with an Elo rating model, tracks its own accuracy honestly, and updates itself every day.

**Live demo:** https://your-link.vercel.app

![Predictions page](docs/predictions.png)
![Track record page](docs/track-record.png)

## What it does

- Shows home / draw / away probabilities for upcoming matches
- Saves every prediction before kickoff, then records the real result
- Backtests the model on the current season, using only information available before each match
- Refreshes automatically every day with no server to maintain

## How it works

```
football-data.org API
        |
  GitHub Actions (daily)
        |
  ml/fetch_matches.py -> data/matches.json
  ml/elo.py           -> site/predictions.json, site/history.json
  ml/backtest.py      -> site/backtest.json
        |
  commit to repo -> Vercel redeploys the static site
```

- **Model:** Elo ratings with a home-advantage bonus. Win probability comes from the Elo formula, and the draw probability is a simple heuristic that peaks when teams are evenly matched.
- **Warm-up:** ratings are first built from the three previous seasons, so the current season starts with meaningful values.
- **Frontend:** plain HTML, CSS and JavaScript that reads the JSON files. No backend or database.

## Results

Walk-forward backtest on the current season (as of 17 Dec 2026, 150 matches):

| | Accuracy | Log loss |
|---|---|---|
| This model | 48.0% | 1.043 |
| Always pick home win | 42.0% | n/a |
| Guess 1/3 each | n/a | 1.099 |

The model beats the naive baselines slightly, but the sample is small and the margin is within noise. Football is hard to predict, and strong bookmaker models only reach roughly 50-55% accuracy. The live site shows current numbers, since the backtest reruns daily.
## Goalscorer predictions

For each upcoming match the app lists the three players most likely to score.

1. Estimate expected goals for each team from this season's attack and defence strength (shrunk toward the league average, since samples are small).
2. Take each top-100 scorer's goals per match played and scale it by how this fixture's expected team goals compare to that team's average.
3. Convert to the chance of scoring at least once: `1 - exp(-expected goals)`.

**Limits:** it uses season totals only, so it doesn't know about injuries, suspensions, lineups or penalty takers, and it only covers players in the top-100 scorers list. The free API provides no per-match goal data, so this feature is an untested baseline.

## Model tuning

Elo settings (K, home advantage, draw rate) were tuned with a walk-forward search over 12 seasons of historical results from football-data.co.uk, used only for tuning. Settings were chosen on the 2016-2024 seasons and then checked once on the held-out 2025-26 seasons. On those, log loss improved from 1.061 to 1.051 (guessing 1/3 each scores 1.099), and accuracy was 47.2% against 42.5% for always picking the home team. The main change was a smaller home advantage (65 to 40 Elo points) and a higher draw rate (0.30 to 0.34).

A calibration check over 11 seasons found predicted outcome rates close to the actual ones (home 43.2% vs 44.5%, draw 23.5% vs 23.5%, away 33.3% vs 32.0%). Alternatives (a goal-margin bonus, shrinking ratings between seasons, lower starting ratings for promoted teams) were checked season by season, and none improved the model reliably, so it stays simple.

## Limitations

- The model almost never picks a draw, which is typical for this kind of model.
- Newly promoted teams start at the default rating.
- `K` and the home advantage are not tuned yet, since tuning on a small sample would just fit noise.

## Roadmap

- Tune model parameters on more seasons
- Add more leagues
- Tests and CI checks

## Run locally

```bash
git clone https://github.com/aboganba262006-netizen/match-predictor.git
cd match-predictor
python3 -m venv .venv
source .venv/bin/activate
pip install requests pandas python-dotenv
echo "FOOTBALL_DATA_TOKEN=your_key_here" > .env   # free key from football-data.org
python3 ml/fetch_matches.py
python3 ml/fetch_history.py
python3 ml/elo.py
python3 ml/backtest.py
python3 -m http.server 8000 --directory site
```

Then open http://localhost:8000.

## Disclaimer

Predictions are for fun and learning, not betting advice.

Football data provided by the Football-Data.org API.