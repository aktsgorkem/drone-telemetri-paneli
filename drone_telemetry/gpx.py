"""Writes the flight route to a GPX file (opens in Google Earth, GPX viewers, etc.)."""
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape


def write_gpx(flight, path, start_time=None, name="Drone flight"):
    t0 = start_time or datetime(2026, 1, 1, tzinfo=timezone.utc)
    points = "\n".join(
        f'      <trkpt lat="{s.lat:.7f}" lon="{s.lon:.7f}"><ele>{s.alt:.1f}</ele>'
        f'<time>{(t0 + timedelta(seconds=s.t)).strftime("%Y-%m-%dT%H:%M:%SZ")}</time></trkpt>'
        for s in flight.samples)
    content = f"""<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="drone-telemetry-dashboard" xmlns="http://www.topografix.com/GPX/1/1">
  <trk><name>{escape(name)}</name>
    <trkseg>
{points}
    </trkseg>
  </trk>
</gpx>
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path
