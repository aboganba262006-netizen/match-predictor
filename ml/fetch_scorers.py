from dotenv import load_dotenv
load_dotenv()

import os, json, requests
from datetime import datetime, timezone

TOKEN = os.environ["FOOTBALL_DATA_TOKEN"].strip()
URL = "https://api.football-data.org/v4/competitions/PL/scorers?limit=100"
SNAPSHOTS = "data/scorer_snapshots.json"

resp = requests.get(URL, headers={"X-Auth-Token": TOKEN}, timeout=30)
resp.raise_for_status()

out = [
    {
        "name": s["player"]["name"],
        "team": s["team"]["name"],
        "goals": s["goals"] or 0,
        "played": s.get("playedMatches") or 0,
        "penalties": s.get("penalties") or 0,
    }
    for s in resp.json()["scorers"]
]

with open("data/scorers.json", "w") as f:
    json.dump(out, f, indent=2)

# Only the GitHub workflow records snapshots, so local test runs never
# create conflicts with the bot's commits.
if os.environ.get("GITHUB_ACTIONS") == "true":
    snapshots = []
    if os.path.exists(SNAPSHOTS):
        with open(SNAPSHOTS) as f:
            snapshots = json.load(f)
    snapshots.append({
        "time": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "totals": {f"{s['name']}|{s['team']}": s["goals"] for s in out},
    })
    with open(SNAPSHOTS, "w") as f:
        json.dump(snapshots, f)
    print(f"Saved {len(out)} scorers | snapshots stored: {len(snapshots)}")
else:
    print(f"Saved {len(out)} scorers (not recording a snapshot outside GitHub Actions)")