from dotenv import load_dotenv
load_dotenv()

import os, json, requests

TOKEN = os.environ["FOOTBALL_DATA_TOKEN"].strip()
print("Key length:", len(TOKEN), "| starts with:", TOKEN[:4])

URL = "https://api.football-data.org/v4/competitions/PL/matches"
resp = requests.get(URL, headers={"X-Auth-Token": TOKEN}, timeout=30)

print("Status:", resp.status_code)
if resp.status_code != 200:
    print("API says:", resp.text)
    raise SystemExit(1)

matches = resp.json()["matches"]
with open("data/matches.json", "w") as f:
    json.dump(matches, f)

print(f"Saved {len(matches)} matches")
for m in matches[:5]:
    print(m["utcDate"][:10], m["homeTeam"]["name"], "vs", m["awayTeam"]["name"], m["status"])