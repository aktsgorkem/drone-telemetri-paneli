"""Checks a flight log against safety limits.

IMPORTANT: The limits below are example defaults. Legal limits depend on the drone's class,
the pilot's licence category and where you fly. Before flying, check your aviation authority's
current drone rules (in Turkey: SHGM) and the permissions for the area, and change the limits
with `Limits` to match your situation.
"""
from dataclasses import dataclass
from typing import List
from .analysis import haversine, speeds


@dataclass
class Limits:
    max_alt_m: float = 120.0
    max_home_distance_m: float = 500.0     # Aim to stay within visual line of sight
    min_battery_pct: float = 25.0          # Land before dropping below this
    min_sats: int = 8
    max_descent_ms: float = 3.0            # Fast vertical descent: vortex ring risk
    max_hspeed_ms: float = 15.0
    landing_tolerance_m: float = 10.0      # Should land this close to the takeoff point


@dataclass
class Alert:
    level: str       # "CRITICAL", "WARNING", "INFO"
    t: float
    message: str


def check(samples, lim: Limits = Limits()) -> List[Alert]:
    """Reports the first violation of each rule (so the same alert doesn't repeat hundreds of times)."""
    alerts = []
    home = samples[0]
    horizontal, vertical = speeds(samples)
    seen = set()

    def add(key, level, t, message):
        if key not in seen:
            seen.add(key)
            alerts.append(Alert(level, t, message))

    for s, h, v in zip(samples, horizontal, vertical):
        if s.alt > lim.max_alt_m:
            add("alt", "CRITICAL", s.t, f"Altitude limit exceeded: {s.alt:.0f} m (limit {lim.max_alt_m:.0f} m)")
        dist = haversine(home.lat, home.lon, s.lat, s.lon)
        if dist > lim.max_home_distance_m:
            add("distance", "WARNING", s.t, f"Flew {dist:.0f} m from the takeoff point (target ≤ {lim.max_home_distance_m:.0f} m)")
        if s.battery_pct is not None and s.battery_pct < lim.min_battery_pct and s.alt > 2:
            add("battery", "CRITICAL", s.t, f"Battery dropped to {s.battery_pct:.1f}% while airborne (limit {lim.min_battery_pct:.0f}%)")
        if s.sats is not None and s.sats < lim.min_sats and s.alt > 2:
            add("sats", "WARNING", s.t, f"Satellite count dropped to {s.sats}: weak GPS position hold")
        if -v > lim.max_descent_ms and s.alt > 5:
            add("descent", "WARNING", s.t, f"Fast descent: {-v:.1f} m/s (recommended ≤ {lim.max_descent_ms:.1f} m/s)")
        if h > lim.max_hspeed_ms:
            add("speed", "INFO", s.t, f"High horizontal speed: {h:.1f} m/s")

    last = samples[-1]
    landing = haversine(home.lat, home.lon, last.lat, last.lon)
    if last.alt < 2 and landing > lim.landing_tolerance_m:
        alerts.append(Alert("INFO", last.t, f"Landed {landing:.0f} m away from the takeoff point"))
    if last.alt > 5:
        alerts.append(Alert("CRITICAL", last.t, f"Log ends while airborne ({last.alt:.0f} m): possible link loss or crash"))
    return sorted(alerts, key=lambda w: w.t)
