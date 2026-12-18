from dotenv import load_dotenv
load_dotenv()

import os, json, requests

TOKEN = os.environ["FOOTBALL_DATA_TOKEN"].strip()
URL = "https://api.football-data.org/v4/competitions/PL/scorers?limit=100"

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
print(f"Saved {len(out)} scorers")