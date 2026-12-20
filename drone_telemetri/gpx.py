"""Uçuş rotasını GPX dosyasına yazar (Google Earth, GPX Viewer vb. ile açılır)."""
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape


def gpx_yaz(ucus, yol, baslangic_zamani=None, ad="Drone ucusu"):
    t0 = baslangic_zamani or datetime(2026, 1, 1, tzinfo=timezone.utc)
    noktalar = "\n".join(
        f'      <trkpt lat="{o.enlem:.7f}" lon="{o.boylam:.7f}"><ele>{o.irtifa:.1f}</ele>'
        f'<time>{(t0 + timedelta(seconds=o.t)).strftime("%Y-%m-%dT%H:%M:%SZ")}</time></trkpt>'
        for o in ucus.ornekler)
    icerik = f"""<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="drone-telemetri-paneli" xmlns="http://www.topografix.com/GPX/1/1">
  <trk><name>{escape(ad)}</name>
    <trkseg>
{noktalar}
    </trkseg>
  </trk>
</gpx>
"""
    with open(yol, "w", encoding="utf-8") as f:
        f.write(icerik)
    return yol
