"""Single-file HTML flight report (the plot is embedded, no internet needed)."""
import base64
import html
from datetime import datetime
from .analysis import phases

PHASE_NAME = {"GROUND": "On the ground", "CLIMB": "Climb", "CRUISE": "Cruise", "HOVER": "Hover", "DESCENT": "Descent"}


def html_report(flight, summary, alerts, png_path, output_html):
    with open(png_path, "rb") as f:
        image = base64.b64encode(f.read()).decode()
    color = {"CRITICAL": "#c62828", "WARNING": "#ef6c00", "INFO": "#1565c0"}
    alert_rows = "".join(
        f"<tr><td style='color:{color[w.level]};font-weight:bold'>{w.level}</td>"
        f"<td>{w.t:.0f} s</td><td>{html.escape(w.message)}</td></tr>" for w in alerts
    ) or "<tr><td colspan=3>No alerts</td></tr>"
    phase_rows = "".join(
        f"<tr><td>{PHASE_NAME.get(p, p)}</td><td>{b:.0f} s</td><td>{e:.0f} s</td><td>{e - b:.0f} s</td></tr>"
        for b, e, p in phases(flight.samples)
    )

    def row(name, value):
        return f"<tr><th>{name}</th><td>{value}</td></tr>"

    battery = (f"{summary.battery_start:.0f}% → {summary.battery_end:.0f}%" if summary.battery_start is not None
               else "not in the log")
    summary_rows = "".join([
        row("Flight time", f"{summary.duration_s / 60:.1f} min ({summary.duration_s:.0f} s)"),
        row("Total distance", f"{summary.total_distance_m:.0f} m"),
        row("Max altitude", f"{summary.max_alt_m:.1f} m"),
        row("Max distance from takeoff", f"{summary.max_home_distance_m:.0f} m"),
        row("Max / average horizontal speed", f"{summary.max_hspeed_ms:.1f} / {summary.avg_hspeed_ms:.1f} m/s"),
        row("Max climb / descent", f"{summary.max_climb_ms:.1f} / {summary.max_descent_ms:.1f} m/s"),
        row("Battery", battery),
        row("Battery use", f"{summary.battery_use_pct_min:.1f} %/min" if summary.battery_use_pct_min else "-"),
        row("Full-battery flight time at this rate", f"{summary.est_full_flight_min:.1f} min" if summary.est_full_flight_min else "-"),
        row("Lowest satellite count", summary.min_sats if summary.min_sats is not None else "-"),
        row("Landing distance from takeoff", f"{summary.landing_home_distance_m:.1f} m"),
    ])
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Flight report</title>
<style>
 body{{font-family:Segoe UI,Arial,sans-serif;max-width:1150px;margin:24px auto;color:#222}}
 h1{{margin-bottom:0}} .sub{{color:#666;margin-top:4px}}
 table{{border-collapse:collapse;margin:12px 0}} th,td{{border:1px solid #ddd;padding:6px 10px;text-align:left}}
 th{{background:#f4f4f4}} img{{width:100%;border:1px solid #ddd}}
 .row{{display:flex;gap:28px;flex-wrap:wrap}}
</style></head><body>
<h1>Flight Report</h1>
<p class="sub">Source: {html.escape(flight.source)} · {len(flight.samples)} samples · generated: {datetime.now():%Y-%m-%d %H:%M}</p>
<div class="row"><div><h2>Summary</h2><table>{summary_rows}</table></div>
<div><h2>Flight phases</h2><table><tr><th>Phase</th><th>Start</th><th>End</th><th>Duration</th></tr>{phase_rows}</table></div></div>
<h2>Alerts</h2><table><tr><th>Level</th><th>Time</th><th>Description</th></tr>{alert_rows}</table>
<p class="sub">The alert limits are example values; check your aviation authority's current drone rules for the legal limits.</p>
<h2>Dashboard</h2><img src="data:image/png;base64,{image}" alt="Telemetry dashboard">
</body></html>"""
    with open(output_html, "w", encoding="utf-8") as f:
        f.write(page)
    return output_html
