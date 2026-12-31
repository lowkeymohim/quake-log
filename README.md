# quake-log

An automated log of notable earthquakes, from the
[USGS real-time feed](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php).

A GitHub Actions workflow runs every 4 hours and logs the 4 strongest events of the
past day that are not recorded yet, one commit per event (about 24 a day).
Records are in `data/`, one CSV per UTC day.

To change the volume, edit `COMMITS_PER_RUN` or the `cron` line in
`.github/workflows/log-quakes.yml`. To stop it, disable the workflow in the Actions tab.
