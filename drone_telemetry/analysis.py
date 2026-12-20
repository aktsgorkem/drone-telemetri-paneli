"""Flight statistics: distance, speed, altitude, battery use, distance from home."""
from dataclasses import dataclass
from math import radians, sin, cos, asin, sqrt, atan2, degrees
from typing import List, Optional

EARTH_RADIUS = 6371000.0   # m


def haversine(lat1, lon1, lat2, lon2):
    """Distance along the Earth's surface between two GPS points (metres)."""
    p1, p2 = radians(lat1), radians(lat2)
    dp, dl = p2 - p1, radians(lon2 - lon1)
    a = sin(dp / 2) ** 2 + cos(p1) * cos(p2) * sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS * asin(sqrt(a))


def bearing(lat1, lon1, lat2, lon2):
    """Direction from point 1 to point 2 (degrees, 0 = north, 90 = east)."""
    p1, p2, dl = radians(lat1), radians(lat2), radians(lon2 - lon1)
    y = sin(dl) * cos(p2)
    x = cos(p1) * sin(p2) - sin(p1) * cos(p2) * cos(dl)
    return (degrees(atan2(y, x)) + 360) % 360


def local_xy(samples):
    """Converts GPS points to (east, north) metres centred on the takeoff point."""
    s0 = samples[0]
    result = []
    for s in samples:
        north = haversine(s0.lat, s0.lon, s.lat, s0.lon) * (1 if s.lat >= s0.lat else -1)
        east = haversine(s0.lat, s0.lon, s0.lat, s.lon) * (1 if s.lon >= s0.lon else -1)
        result.append((east, north))
    return result


@dataclass
class Summary:
    duration_s: float
    total_distance_m: float
    max_alt_m: float
    max_home_distance_m: float
    max_hspeed_ms: float
    avg_hspeed_ms: float
    max_climb_ms: float
    max_descent_ms: float
    battery_start: Optional[float]
    battery_end: Optional[float]
    battery_use_pct_min: Optional[float]
    est_full_flight_min: Optional[float]
    min_sats: Optional[int]
    landing_home_distance_m: float


def derived_speeds(samples):
    """Computes speeds from position and altitude changes (when the log doesn't have them)."""
    horizontal, vertical = [0.0], [0.0]
    for a, b in zip(samples, samples[1:]):
        dt = b.t - a.t
        if dt <= 0:
            horizontal.append(horizontal[-1]); vertical.append(vertical[-1]); continue
        horizontal.append(haversine(a.lat, a.lon, b.lat, b.lon) / dt)
        vertical.append((b.alt - a.alt) / dt)
    return horizontal, vertical


def moving_average(values, n=3):
    """Simple moving average to smooth out GPS noise."""
    if n <= 1:
        return list(values)
    result = []
    for i in range(len(values)):
        window = values[max(0, i - n + 1): i + 1]
        result.append(sum(window) / len(window))
    return result


def speeds(samples):
    """(horizontal, vertical) speed for every sample: the logged value if present, otherwise the computed one."""
    hs, vs = derived_speeds(samples)
    hs, vs = moving_average(hs, 3), moving_average(vs, 3)
    horizontal = [s.speed if s.speed is not None else h for s, h in zip(samples, hs)]
    vertical = [s.vspeed if s.vspeed is not None else v for s, v in zip(samples, vs)]
    return horizontal, vertical


def summarize(samples) -> Summary:
    if len(samples) < 2:
        raise ValueError("At least 2 samples are needed for analysis")
    home = samples[0]
    distance = sum(haversine(a.lat, a.lon, b.lat, b.lon) for a, b in zip(samples, samples[1:]))
    from_home = [haversine(home.lat, home.lon, s.lat, s.lon) for s in samples]
    horizontal, vertical = speeds(samples)
    duration = samples[-1].t - samples[0].t

    battery = [s.battery_pct for s in samples if s.battery_pct is not None]
    bs = battery[0] if battery else None
    be = battery[-1] if battery else None
    use = estimate = None
    if battery and duration > 30 and bs > be:
        use = (bs - be) / (duration / 60)                  # %/min
        estimate = 100 / use                               # Minutes on a full battery
    sats = [s.sats for s in samples if s.sats is not None]

    return Summary(
        duration_s=duration, total_distance_m=distance,
        max_alt_m=max(s.alt for s in samples),
        max_home_distance_m=max(from_home),
        max_hspeed_ms=max(horizontal), avg_hspeed_ms=distance / duration if duration > 0 else 0,
        max_climb_ms=max(vertical), max_descent_ms=-min(vertical),
        battery_start=bs, battery_end=be, battery_use_pct_min=use, est_full_flight_min=estimate,
        min_sats=min(sats) if sats else None,
        landing_home_distance_m=from_home[-1],
    )


def phases(samples, threshold_ms=0.5) -> List[tuple]:
    """Splits the flight into phases: GROUND, CLIMB, CRUISE, HOVER, DESCENT. [(start_t, end_t, phase), ...]"""
    horizontal, vertical = speeds(samples)
    labels = []
    for s, h, v in zip(samples, horizontal, vertical):
        if s.alt < 1.0:
            label = "GROUND"
        elif v > threshold_ms:
            label = "CLIMB"
        elif v < -threshold_ms:
            label = "DESCENT"
        elif h > 1.5:
            label = "CRUISE"
        else:
            label = "HOVER"
        labels.append(label)
    result = []
    start = 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            result.append((samples[start].t, samples[i - 1].t, labels[start]))
            start = i
    # Merge pieces shorter than 2 s into their neighbour (noise)
    merged = []
    for p in result:
        if merged and (p[1] - p[0] < 2.0 or merged[-1][2] == p[2]):
            merged[-1] = (merged[-1][0], p[1], merged[-1][2])
        else:
            merged.append(p)
    return merged
