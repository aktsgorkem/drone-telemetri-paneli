"""Flight log (CSV) reader.

Different apps give the columns different names. This module recognises the column
names and converts them to one common format. For a file it doesn't recognise, just add
your column name to COLUMN_ALIASES.
"""
import csv
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Sample:
    t: float                 # Seconds since takeoff
    lat: float
    lon: float
    alt: float               # Metres relative to the takeoff point
    speed: Optional[float] = None       # Horizontal speed m/s (computed from position if missing)
    vspeed: Optional[float] = None      # m/s (computed from altitude if missing)
    battery_pct: Optional[float] = None
    battery_v: Optional[float] = None
    sats: Optional[int] = None
    heading: Optional[float] = None     # Nose direction (degrees)


@dataclass
class Flight:
    samples: List[Sample] = field(default_factory=list)
    source: str = ""
    read_notes: List[str] = field(default_factory=list)


# Common name: known column names (compared lower-case, without spaces).
# Turkish column names are included too, so logs exported from Turkish tools also work.
COLUMN_ALIASES = {
    "t":           ["t", "time", "time(s)", "time_s", "flytime", "flytime(s)", "timestamp_s", "zaman"],
    "t_ms":        ["time(millisecond)", "time_ms", "timestamp_ms", "zaman_ms"],
    "lat":         ["lat", "latitude", "gps_lat", "osd.latitude", "enlem"],
    "lon":         ["lon", "lng", "longitude", "gps_lon", "osd.longitude", "boylam"],
    "alt":         ["alt", "altitude", "height", "height_above_takeoff(meters)",
                    "relative_alt", "osd.height[m]", "rel_alt", "irtifa"],
    "alt_ft":      ["height_above_takeoff(feet)", "altitude(feet)", "osd.height[ft]"],
    "speed":       ["speed", "speed(m/s)", "groundspeed", "ground_speed", "h_speed", "hiz"],
    "speed_mph":   ["speed(mph)"],
    "vspeed":      ["vspeed", "vertical_speed", "climb", "v_speed", "zspeed(m/s)", "dikey_hiz"],
    "battery_pct": ["battery", "battery_percent", "battery(%)", "battery_remaining", "battery_percent(%)",
                    "pil_yuzde"],
    "battery_v":   ["voltage", "battery_voltage", "voltage(v)", "battery_v", "pil_volt"],
    "sats":        ["satellites", "gps_sats", "satellite_count", "gps.sats", "sats", "uydu"],
    "heading":     ["heading", "yaw", "compass_heading(degrees)", "yaw(deg)", "yonelim"],
}


def _norm(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def find_columns(headers):
    """Builds a {common_name: actual_header} dict from the CSV headers."""
    norm = {_norm(h): h for h in headers}
    found = {}
    for common, candidates in COLUMN_ALIASES.items():
        for c in candidates:
            if _norm(c) in norm:
                found[common] = norm[_norm(c)]
                break
    return found


def _number(value):
    """Converts text to a number. Also understands a decimal comma (12,5) from Excel in some locales."""
    if value is None:
        return None
    text = str(value).strip()
    if "," in text and "." not in text:
        text = text.replace(",", ".")
    if text == "" or text.lower() in ("nan", "none", "-"):
        return None
    try:
        return float(text)
    except ValueError:
        return None


def read_csv(path: str) -> Flight:
    with open(path, newline="", encoding="utf-8-sig", errors="ignore") as f:
        sample_text = f.read(4096)
        f.seek(0)
        try:
            delimiter = csv.Sniffer().sniff(sample_text, delimiters=",;\t").delimiter
        except csv.Error:
            delimiter = ","
        reader = csv.DictReader(f, delimiter=delimiter)
        c = find_columns(reader.fieldnames or [])
        flight = Flight(source=path)

        missing = [a for a in ("lat", "lon") if a not in c]
        if missing or ("alt" not in c and "alt_ft" not in c) or ("t" not in c and "t_ms" not in c):
            raise ValueError(f"Required columns not found. Found: {c}. "
                             f"Time, latitude, longitude and altitude columns are needed (reader.py > COLUMN_ALIASES).")

        t0 = None
        skipped = 0
        for row in reader:
            t = _number(row.get(c["t"])) if "t" in c else (_number(row.get(c["t_ms"])) or 0) / 1000.0
            lat, lon = _number(row.get(c["lat"])), _number(row.get(c["lon"]))
            alt = (_number(row.get(c["alt"])) if "alt" in c
                   else (_number(row.get(c["alt_ft"])) or 0) * 0.3048)
            if None in (t, lat, lon, alt) or (lat == 0 and lon == 0):
                skipped += 1              # Rows before the GPS has a fix
                continue
            if t0 is None:
                t0 = t
            speed = _number(row.get(c["speed"])) if "speed" in c else None
            if speed is None and "speed_mph" in c:
                v = _number(row.get(c["speed_mph"]))
                speed = v * 0.44704 if v is not None else None
            sats = _number(row.get(c["sats"])) if "sats" in c else None
            flight.samples.append(Sample(
                t=t - t0, lat=lat, lon=lon, alt=alt, speed=speed,
                vspeed=_number(row.get(c["vspeed"])) if "vspeed" in c else None,
                battery_pct=_number(row.get(c["battery_pct"])) if "battery_pct" in c else None,
                battery_v=_number(row.get(c["battery_v"])) if "battery_v" in c else None,
                sats=int(sats) if sats is not None else None,
                heading=_number(row.get(c["heading"])) if "heading" in c else None,
            ))
        if skipped:
            flight.read_notes.append(f"{skipped} rows skipped because they were incomplete or had no GPS fix")
        flight.samples.sort(key=lambda s: s.t)
        return flight
