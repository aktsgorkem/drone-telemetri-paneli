"""Generates a realistic sample flight log (to try things out without a real log).

Scenario: takeoff → climb to 50 m → survey a 200x120 m area (lawnmower pattern)
→ return home → land. Battery, satellite count and GPS noise are included.
"""
import csv
import random
from math import cos, radians, hypot

HOME = (39.9334, 32.8597)     # Example coordinate: Kızılay, Ankara (change it to your own location)
M_LAT = 1 / 111320.0          # Degrees of latitude per metre


def _degrees(east, north):
    return HOME[0] + north * M_LAT, HOME[1] + east * M_LAT / cos(radians(HOME[0]))


def generate_flight(path, step=0.5, speed=8.0, alt=50.0, seed=1, risky=False):
    """risky=True: a flight that breaks the altitude and battery limits and triggers alerts."""
    rnd = random.Random(seed)
    if risky:
        alt = 135.0
    rows = []
    t = 0.0
    x = y = z = 0.0
    battery = 50.0 if risky else 100.0   # The risky flight starts on a half-charged battery

    def record(vx=0.0, vy=0.0, vz=0.0):
        nonlocal t, battery
        lat, lon = _degrees(x + rnd.gauss(0, 0.6), y + rnd.gauss(0, 0.6))
        use = 0.055 + 0.012 * hypot(vx, vy) + (0.04 if vz > 0 else 0)   # %/s
        if risky:
            use *= 1.15
        battery = max(0.0, battery - use * step)
        sats = 14 + rnd.randint(-2, 2) if t > 5 else 9
        rows.append({
            "time": f"{t:.1f}", "lat": f"{lat:.7f}", "lon": f"{lon:.7f}",
            "alt": f"{max(0.0, z + rnd.gauss(0, 0.15)):.2f}",
            "speed": f"{hypot(vx, vy):.2f}", "vspeed": f"{vz:.2f}",
            "battery_percent": f"{battery:.1f}", "battery_voltage": f"{14.8 + 2.0 * battery / 100:.2f}",
            "satellites": sats,
        })
        t += step

    def go(tx, ty, tz, hspeed=speed, vspeed=3.0):
        nonlocal x, y, z
        while True:
            dx, dy, dz = tx - x, ty - y, tz - z
            d = hypot(dx, dy)
            step_h = hspeed * step
            step_v = vspeed * step
            vx = vy = vz = 0.0
            if d > step_h:
                vx, vy = dx / d * hspeed, dy / d * hspeed
            elif d > 0:
                vx, vy = dx / step, dy / step
            if abs(dz) > step_v:
                vz = vspeed if dz > 0 else -vspeed
            elif dz != 0:
                vz = dz / step
            x += vx * step; y += vy * step; z += vz * step
            record(vx, vy, vz)
            if hypot(tx - x, ty - y) < 0.01 and abs(tz - z) < 0.01:
                return

    for _ in range(6):
        record()                                   # Motors running, on the ground
    go(0, 0, alt, vspeed=4.0 if risky else 3.0)
    for _ in range(6):
        record()                                   # Hover
    lane = 30.0
    for i in range(5):                             # Lawnmower pattern
        go(20 + i * lane / 1.5, 40 + (120 if i % 2 == 0 else 0), alt)
        go(20 + (i + 1) * lane / 1.5, 40 + (120 if i % 2 == 0 else 0), alt)
    if risky:
        go(560, 200, alt, hspeed=16)               # Out beyond visual range
    go(0, 0, alt)                                  # Return home
    go(0, 0, 3, vspeed=4.5 if risky else 2.5)
    go(0, 0, 0, vspeed=0.7)
    for _ in range(4):
        record()

    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)
