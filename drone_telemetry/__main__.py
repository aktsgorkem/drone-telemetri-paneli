"""Command line:

  python -m drone_telemetry sample flight.csv            # generate a sample flight log
  python -m drone_telemetry sample risky.csv --risky     # a sample that breaks the limits
  python -m drone_telemetry analyze flight.csv           # summary + dashboard PNG + HTML report + GPX
  python -m drone_telemetry analyze flight.csv --max-alt 100 --max-distance 300
  python -m drone_telemetry checklist                    # pre-flight checklist
"""
import argparse
import os
import sys
from datetime import datetime

from .reader import read_csv
from .analysis import summarize, phases
from .alerts import check, Limits
from .plots import draw_dashboard
from .report import html_report
from .gpx import write_gpx
from .sample_flight import generate_flight
from . import checklist


def analyze_command(a):
    flight = read_csv(a.file)
    for m in flight.read_notes:
        print("Note:", m)
    summary = summarize(flight.samples)
    limits = Limits(max_alt_m=a.max_alt, max_home_distance_m=a.max_distance, min_battery_pct=a.min_battery)
    alerts = check(flight.samples, limits)

    print(f"\n=== {a.file} ===")
    print(f"Duration        : {summary.duration_s / 60:.1f} min")
    print(f"Total distance  : {summary.total_distance_m:.0f} m")
    print(f"Max altitude    : {summary.max_alt_m:.1f} m")
    print(f"Max distance    : {summary.max_home_distance_m:.0f} m")
    print(f"Max h. speed    : {summary.max_hspeed_ms:.1f} m/s")
    if summary.battery_use_pct_min:
        print(f"Battery         : {summary.battery_start:.0f}% -> {summary.battery_end:.0f}%  "
              f"({summary.battery_use_pct_min:.1f} %/min, ~{summary.est_full_flight_min:.0f} min on a full battery)")
    print("\nPhases:")
    for b, e, p in phases(flight.samples):
        print(f"  {b:6.0f} - {e:6.0f} s  {p}")
    print("\nAlerts:" if alerts else "\nNo alerts.")
    for w in alerts:
        print(f"  [{w.level:<8}] {w.t:6.0f} s  {w.message}")

    base = os.path.splitext(a.file)[0]
    png = draw_dashboard(flight, summary, alerts, base + "_dashboard.png")
    htm = html_report(flight, summary, alerts, png, base + "_report.html")
    gpx = write_gpx(flight, base + ".gpx")
    print(f"\nOutputs:\n  {png}\n  {htm}  (open in a browser)\n  {gpx}  (open in Google Earth)")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="drone_telemetry", description="Drone flight log analysis")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("analyze", help="analyze a flight log")
    a.add_argument("file")
    a.add_argument("--max-alt", type=float, default=120.0)
    a.add_argument("--max-distance", type=float, default=500.0)
    a.add_argument("--min-battery", type=float, default=25.0)

    s = sub.add_parser("sample", help="generate a sample flight log")
    s.add_argument("file")
    s.add_argument("--risky", action="store_true", help="generate a flight that breaks the limits")

    c = sub.add_parser("checklist", help="pre-flight checklist")
    c.add_argument("--save", default=f"checklist_{datetime.now():%Y%m%d_%H%M}.json")

    a = p.parse_args(argv)
    if a.command == "analyze":
        return analyze_command(a)
    if a.command == "sample":
        n = generate_flight(a.file, risky=a.risky)
        print(f"{a.file}: {n} rows written")
        return 0
    if a.command == "checklist":
        checklist.run(a.save)
        return 0


if __name__ == "__main__":
    sys.exit(main())
