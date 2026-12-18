from dotenv import load_dotenv
load_dotenv()

import os, requests

TOKEN = os.environ["FOOTBALL_DATA_TOKEN"].strip()
url = "https://api.football-data.org/v4/competitions/PL/scorers?limit=50"

resp = requests.get(url, headers={"X-Auth-Token": TOKEN}, timeout=30)
print("Status:", resp.status_code)
if resp.status_code != 200:
    print(resp.text)
    raise SystemExit(1)

scorers = resp.json()["scorers"]
print("Scorers returned:", len(scorers))
print("Fields on first entry:", list(scorers[0].keys()))
for s in scorers[:10]:
    print(s["player"]["name"], "|", s["team"]["name"],
          "| goals", s["goals"], "| assists", s.get("assists"),
          "| penalties", s.get("penalties"), "| played", s.get("playedMatches"))