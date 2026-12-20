# Drone Telemetry Dashboard

*[Türkçe](README.tr.md)*

A Python tool that reads a drone flight log (CSV), works out what happened during the flight and turns it
into a one-page dashboard, an HTML report and a GPX track. I wanted a quick way to look back at a flight and
see things the app doesn't point out: how close the battery got to the limit, how far the drone went, or
whether a descent was too fast.

![dashboard](examples/risky_flight_dashboard.png)

## What it does

- **Reads logs from different apps.** It recognises common column names (`lat`, `latitude`, `osd.latitude` …),
  converts feet to metres and mph to m/s, and handles `;`-separated files with a decimal comma.
- **Summarises the flight.** Duration, total distance, max altitude, max distance from takeoff, speeds,
  battery use per minute and an estimate of the full-battery flight time.
- **Splits it into phases:** ground, climb, cruise, hover and descent.
- **Flags risky moments.** Altitude and distance limits, low battery while airborne, few satellites, fast
  descent, landing far from takeoff, and a log that ends mid-air.
- **Makes outputs you can share.** A dashboard PNG (route coloured by altitude plus five time plots),
  a single-file HTML report that works offline, and a GPX track for Google Earth.
- **Comes with a pre-flight checklist** that asks 11 questions and saves the answers to a dated JSON file.
- **Can generate sample flights** if you don't have a log yet, including a "risky" one that breaks the limits.

## Running it

```bash
pip install -r requirements.txt

python -m drone_telemetry sample flight.csv           # make a sample log
python -m drone_telemetry analyze flight.csv          # summary + dashboard + report + GPX
python -m drone_telemetry analyze flight.csv --max-alt 100 --max-distance 300 --min-battery 30
python -m drone_telemetry checklist                   # pre-flight checklist
```

`analyze` writes three files next to the log: `*_dashboard.png`, `*_report.html` and `*.gpx`.
The `examples/` folder has two ready-made flights with their outputs: `sample_flight` (a clean survey flight)
and `risky_flight` (one that triggers altitude, battery, distance and descent alerts).

### Using your own log

The required columns are **time, latitude, longitude and altitude**. Speed, battery, satellites and heading
are used if they're there.

- **DJI:** convert the flight record to CSV with a log viewer site such as Airdata or PhantomHelp; their column
  names are already recognised.
- **ArduPilot / PX4:** export the telemetry log as CSV from Mission Planner or QGroundControl.
- **Your own Arduino / ESP32 project:** write a CSV with `time,lat,lon,alt,battery_percent` headers.

If a column isn't recognised, the program prints what it did find. Add the name to `COLUMN_ALIASES` in
`drone_telemetry/reader.py`.

### About the alert limits

The defaults (120 m altitude, 500 m distance, 25% battery, 8 satellites, 3 m/s descent) are **example values**.
The legal limits depend on the drone's class, your licence category and where you fly, so check your aviation
authority's current rules (in Turkey, SHGM) before flying and adjust the limits to match.

## The tricky parts

- **Every app names its columns differently.** Instead of writing a parser per app, the reader maps a list of
  known aliases to a few common names. Adding support for a new app is usually one line.
- **GPS noise.** Speed computed from raw GPS points jumps around, so it goes through a short moving average,
  and flight phases shorter than 2 seconds are merged into their neighbours.
- **One alert, not three hundred.** A limit that's broken for a minute would otherwise produce an alert on
  every sample. Each rule now reports only the first moment it was broken.

The formulas (haversine distance, local coordinates, battery estimate, phase rules) are explained in
[docs/calculations.md](docs/calculations.md).

## Tests

```bash
pip install pytest
python -m pytest -v
```

13 tests cover the distance maths, the column mapping, unit conversions, the summary, the alerts, the
phases and the generated files. The examples in this repo come from the built-in sample flight generator,
not from a real flight.

## What's next

Estimating cell health from the voltage curve, a flight logbook that combines many flights (total hours,
battery cycles), estimating wind from ground speed in different directions, and an interactive map with Folium.

---
*This is a study project. I wrote it together with Claude, an AI assistant, and I'm using it to learn how
each part works.*
