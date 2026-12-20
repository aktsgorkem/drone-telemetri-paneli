"""python -m pytest -v"""
import json
import xml.etree.ElementTree as ET
import pytest

from drone_telemetry.analysis import haversine, bearing, summarize, phases
from drone_telemetry.reader import read_csv, find_columns
from drone_telemetry.alerts import check, Limits
from drone_telemetry.sample_flight import generate_flight
from drone_telemetry.gpx import write_gpx
from drone_telemetry.plots import draw_dashboard
from drone_telemetry.report import html_report
from drone_telemetry import checklist


def test_haversine_one_degree_of_latitude():
    assert haversine(38.0, 30.0, 39.0, 30.0) == pytest.approx(111195, rel=1e-3)


def test_bearing():
    assert bearing(38, 30, 39, 30) == pytest.approx(0, abs=0.01)       # north
    assert bearing(38, 30, 38, 31) == pytest.approx(90, abs=0.5)       # east


def test_column_aliases_from_different_apps():
    c = find_columns(["time(millisecond)", "latitude", "longitude", "height_above_takeoff(feet)", "speed(mph)"])
    assert c["t_ms"] == "time(millisecond)" and c["alt_ft"].startswith("height") and "speed_mph" in c


def test_semicolon_and_decimal_comma(tmp_path):
    f = tmp_path / "excel.csv"
    f.write_text("Zaman;Enlem;Boylam;Irtifa\n0;38,75;30,53;0\n1;38,7501;30,53;1,5\n2;0;0;2\n",
                 encoding="utf-8")
    fl = read_csv(str(f))
    assert len(fl.samples) == 2 and fl.samples[1].alt == 1.5
    assert fl.read_notes, "Skipping a row without GPS should be reported"


def test_feet_and_mph_conversion(tmp_path):
    f = tmp_path / "dji.csv"
    f.write_text("time(millisecond),latitude,longitude,height_above_takeoff(feet),speed(mph)\n"
                 "1000,38.75,30.53,0,0\n2000,38.7501,30.53,100,10\n", encoding="utf-8")
    fl = read_csv(str(f))
    assert fl.samples[1].t == 1.0
    assert fl.samples[1].alt == pytest.approx(30.48)
    assert fl.samples[1].speed == pytest.approx(4.4704)


def test_missing_column_error(tmp_path):
    f = tmp_path / "broken.csv"
    f.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_csv(str(f))


@pytest.fixture(scope="module")
def normal(tmp_path_factory):
    path = tmp_path_factory.mktemp("f") / "n.csv"
    generate_flight(str(path))
    return read_csv(str(path))


@pytest.fixture(scope="module")
def risky(tmp_path_factory):
    path = tmp_path_factory.mktemp("f") / "r.csv"
    generate_flight(str(path), risky=True)
    return read_csv(str(path))


def test_normal_flight_summary(normal):
    s = summarize(normal.samples)
    assert 49 < s.max_alt_m < 52
    assert 7.5 < s.max_hspeed_ms < 8.6
    assert s.landing_home_distance_m < 5
    assert 900 < s.total_distance_m < 1300
    assert s.battery_end < s.battery_start and s.est_full_flight_min > 5


def test_normal_flight_has_no_alerts(normal):
    assert check(normal.samples) == []


def test_risky_flight_alerts(risky):
    text = " ".join(w.message for w in check(risky.samples))
    for expected in ("Altitude", "Battery", "from the takeoff point", "descent"):
        assert expected in text


def test_limits_can_be_changed(normal):
    alerts = check(normal.samples, Limits(max_alt_m=40))
    assert any("Altitude" in w.message for w in alerts)


def test_phases(normal):
    names = [p for _, _, p in phases(normal.samples)]
    assert names[0] == "GROUND" and "CLIMB" in names and "CRUISE" in names and names[-1] == "GROUND"
    assert names.index("CLIMB") < names.index("CRUISE") < names.index("DESCENT")


def test_outputs(normal, tmp_path):
    s = summarize(normal.samples)
    alerts = check(normal.samples)
    png = draw_dashboard(normal, s, alerts, str(tmp_path / "d.png"))
    htm = html_report(normal, s, alerts, png, str(tmp_path / "r.html"))
    assert open(png, "rb").read(8) == b"\x89PNG\r\n\x1a\n"
    assert "Flight Report" in open(htm, encoding="utf-8").read()
    gpx = write_gpx(normal, str(tmp_path / "f.gpx"))
    root = ET.parse(gpx).getroot()
    assert len(root.findall(".//{http://www.topografix.com/GPX/1/1}trkpt")) == len(normal.samples)


def test_checklist(tmp_path):
    good = checklist.run(str(tmp_path / "c.json"), ["y"] * len(checklist.ITEMS))
    assert good["ready_to_fly"]
    bad = checklist.run(None, ["y"] * (len(checklist.ITEMS) - 1) + ["n"])
    assert not bad["ready_to_fly"]
    assert json.load(open(tmp_path / "c.json", encoding="utf-8"))["ready_to_fly"] is True
