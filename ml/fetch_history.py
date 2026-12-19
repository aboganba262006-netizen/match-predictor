from dotenv import load_dotenv
load_dotenv()

import os, json, time, requests

TOKEN = os.environ["FOOTBALL_DATA_TOKEN"].strip()

for season in (2021, 2022, 2023, 2024, 2025):
    path = f"data/matches_{season}.json"
    if os.path.exists(path):
        print(season, "already saved")
        continue
    url = f"https://api.football-data.org/v4/competitions/PL/matches?season={season}"
    resp = requests.get(url, headers={"X-Auth-Token": TOKEN}, timeout=30)
    print(season, "status:", resp.status_code)
    if resp.status_code != 200:
        print("  ", resp.text[:200])
        continue
    matches = resp.json()["matches"]
    with open(path, "w") as f:
        json.dump(matches, f)
    print("  saved", len(matches), "matches")
    time.sleep(7)  # stay under the free-tier rate limit