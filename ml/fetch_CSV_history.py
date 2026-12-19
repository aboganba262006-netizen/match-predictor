import os
import requests

os.makedirs("data/csv", exist_ok=True)

for year in range(2015, 2027):  # seasons 2015/16 up to the current 2026/27
    code = f"{str(year)[2:]}{str(year + 1)[2:]}"   # 2015 -> "1516"
    path = f"data/csv/E0_{year}.csv"
    if os.path.exists(path) and year < 2026:
        print(year, "already saved")
        continue
    url = f"https://www.football-data.co.uk/mmz4281/{code}/E0.csv"
    resp = requests.get(url, timeout=30)
    print(year, code, "status:", resp.status_code)
    if resp.status_code == 200 and len(resp.content) > 1000:
        with open(path, "wb") as f:
            f.write(resp.content)