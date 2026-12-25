"""Download Impect's open data for the Bundesliga 2023/24 into ./data (306 matches). Files already there are left alone.

    python download.py
"""
import gzip
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from flow import DATA, SEASON

BASE = "https://raw.githubusercontent.com/ImpectAPI/open-data/main/data/"


def get(name):
    path = DATA / name
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(BASE + name, headers={"Accept-Encoding": "gzip"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                raw = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
            json.loads(raw)  # a cut-off file must not reach the disk
            path.write_bytes(raw)
            return
        except (OSError, ValueError):
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))


if __name__ == "__main__":
    for kind in ("matches", "squads", "players"):
        get(f"{kind}/{kind}_{SEASON}.json")
    matches = json.loads((DATA / f"matches/matches_{SEASON}.json").read_text(encoding="utf8"))
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(get, [f"events/events_{m['id']}.json" for m in matches]))
    print(len(matches), "matches in", DATA)
