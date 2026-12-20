"""Telemetry dashboard: route map and time plots in one image."""
import matplotlib
matplotlib.use("Agg")                     # Works without a display too; open the saved PNG to view it
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

from .analysis import local_xy, speeds, haversine, phases

PHASE_COLOR = {"GROUND": "#bbbbbb", "CLIMB": "#8fd18f", "CRUISE": "#8fb8de",
               "HOVER": "#f2d98a", "DESCENT": "#f0a07c"}


def draw_dashboard(flight, summary, alerts, output_png):
    s = flight.samples
    t = [x.t for x in s]
    xy = local_xy(s)
    horizontal, vertical = speeds(s)
    from_home = [haversine(s[0].lat, s[0].lon, x.lat, x.lon) for x in s]

    fig = plt.figure(figsize=(14, 9))
    fig.suptitle(f"Flight dashboard – {flight.source}", fontsize=13)
    gs = fig.add_gridspec(3, 3)

    # 1) Route: colour shows altitude
    ax = fig.add_subplot(gs[:2, 0])
    points = [[p[0], p[1]] for p in xy]
    segments = [[points[i], points[i + 1]] for i in range(len(points) - 1)]
    lc = LineCollection(segments, cmap="viridis", linewidths=2)
    lc.set_array([x.alt for x in s[:-1]])
    ax.add_collection(lc)
    ax.plot(0, 0, "r^", ms=10, label="Takeoff")
    ax.plot(xy[-1][0], xy[-1][1], "kv", ms=8, label="Landing")
    ax.autoscale(); ax.set_aspect("equal", adjustable="datalim"); ax.grid(True, alpha=0.4)
    ax.set_xlabel("East (m)"); ax.set_ylabel("North (m)"); ax.set_title("Route (colour = altitude)")
    fig.colorbar(lc, ax=ax, label="Altitude (m)", shrink=0.7)
    ax.legend(loc="lower right")

    def time_plot(pos, y, title, unit, color, line=None):
        a = fig.add_subplot(pos)
        for start, end, phase in phases(s):
            a.axvspan(start, end, color=PHASE_COLOR.get(phase, "white"), alpha=0.35, lw=0)
        a.plot(t, y, color=color, lw=1.4)
        if line is not None:
            a.axhline(line, color="red", ls="--", lw=1)
        a.set_title(title, fontsize=10); a.set_ylabel(unit); a.grid(True, alpha=0.4)
        return a

    time_plot(gs[0, 1], [x.alt for x in s], "Altitude (background = flight phase)", "m", "tab:green")
    time_plot(gs[0, 2], horizontal, "Horizontal speed", "m/s", "tab:blue")
    time_plot(gs[1, 1], vertical, "Vertical speed (+ climb)", "m/s", "tab:purple")
    time_plot(gs[1, 2], from_home, "Distance from takeoff point", "m", "tab:brown")
    battery = [x.battery_pct if x.battery_pct is not None else float("nan") for x in s]
    a = time_plot(gs[2, 1], battery, "Battery", "%", "tab:red", line=25)
    a.set_xlabel("Time (s)")

    # Summary box
    ax = fig.add_subplot(gs[2, 0]); ax.axis("off")
    lines = [
        f"Duration: {summary.duration_s / 60:.1f} min",
        f"Total distance: {summary.total_distance_m:.0f} m",
        f"Max altitude: {summary.max_alt_m:.1f} m",
        f"Max distance: {summary.max_home_distance_m:.0f} m",
        f"Max horizontal speed: {summary.max_hspeed_ms:.1f} m/s",
    ]
    if summary.battery_use_pct_min:
        lines.append(f"Battery: {summary.battery_start:.0f}% → {summary.battery_end:.0f}% ({summary.battery_use_pct_min:.1f} %/min)")
    ax.text(0, 1, "\n".join(lines), va="top", family="monospace", fontsize=10)

    # Alerts
    ax = fig.add_subplot(gs[2, 2]); ax.axis("off")
    if alerts:
        text = "\n".join(f"[{w.level}] {w.t:5.0f}s {w.message}"[:70] for w in alerts[:7])
        ax.text(0, 1, "Alerts:\n" + text, va="top", fontsize=8.5, color="darkred")
    else:
        ax.text(0, 1, "No alerts", va="top", fontsize=11, color="darkgreen")

    fig.tight_layout()
    fig.savefig(output_png, dpi=110)
    plt.close(fig)
    return output_png
