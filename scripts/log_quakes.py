"""Log recent earthquakes from USGS, one git commit per event.

Each run commits the strongest events of the past day that are not logged yet.
"""
import csv
import json
import os
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

FEED = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
DATA = Path("data")
FIELDS = ["id", "time_utc", "magnitude", "place", "longitude", "latitude", "depth_km", "url"]
COMMITS_PER_RUN = int(os.environ.get("COMMITS_PER_RUN", "4"))


def fetch(attempts=5):
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(FEED, timeout=30) as response:
                return json.load(response)["features"]
        except (OSError, ValueError):
            if attempt == attempts:
                raise
            time.sleep(10 * attempt)


def logged_ids():
    ids = set()
    for path in sorted(DATA.glob("*.csv"))[-4:]:
        with path.open(encoding="utf-8", newline="") as f:
            ids.update(row["id"] for row in csv.DictReader(f))
    return ids


def log_event(event):
    props = event["properties"]
    lon, lat, depth = event["geometry"]["coordinates"]
    when = datetime.fromtimestamp(props["time"] / 1000, timezone.utc)
    path = DATA / f"{when:%Y-%m-%d}.csv"
    new_file = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        if new_file:
            writer.writerow(FIELDS)
        writer.writerow([event["id"], f"{when:%Y-%m-%dT%H:%M:%SZ}", props["mag"],
                         props["place"], lon, lat, depth, props["url"]])
    subprocess.run(["git", "add", "--", str(path)], check=True)
    subprocess.run(["git", "commit", "-q", "-m",
                    f"Log M{props['mag']:.1f} earthquake: {props['place']}"], check=True)


def main():
    DATA.mkdir(exist_ok=True)
    seen = logged_ids()
    fresh = [e for e in fetch()
             if e["id"] not in seen and e["properties"]["mag"] is not None]
    fresh.sort(key=lambda e: e["properties"]["mag"], reverse=True)
    batch = fresh[:COMMITS_PER_RUN]
    for event in batch:
        log_event(event)
    print(f"Created {len(batch)} commits")
    if len(batch) < COMMITS_PER_RUN:
        raise SystemExit(f"Only {len(batch)} new events were available")


if __name__ == "__main__":
    main()
