"""python -m pytest -v"""
import json
import xml.etree.ElementTree as ET
import pytest

from drone_telemetri.analiz import haversine, kerteriz, ozet_cikar, fazlar
from drone_telemetri.okuyucu import csv_oku, sutunlari_bul
from drone_telemetri.uyarilar import kontrol_et, Sinirlar
from drone_telemetri.ornek_ucus import ucus_uret
from drone_telemetri.gpx import gpx_yaz
from drone_telemetri.grafik import panel_ciz
from drone_telemetri.rapor import html_rapor
from drone_telemetri import kontrol_listesi


def test_haversine_bir_derece_enlem():
    assert haversine(38.0, 30.0, 39.0, 30.0) == pytest.approx(111195, rel=1e-3)


def test_kerteriz():
    assert kerteriz(38, 30, 39, 30) == pytest.approx(0, abs=0.01)       # kuzey
    assert kerteriz(38, 30, 38, 31) == pytest.approx(90, abs=0.5)       # doğu


def test_sutun_esleme_farkli_uygulamalar():
    s = sutunlari_bul(["time(millisecond)", "latitude", "longitude", "height_above_takeoff(feet)", "speed(mph)"])
    assert s["t_ms"] == "time(millisecond)" and s["irtifa_ft"].startswith("height") and "hiz_mph" in s


def test_noktali_virgul_ve_ondalik_virgul(tmp_path):
    f = tmp_path / "excel.csv"
    f.write_text("Zaman;Enlem;Boylam;Irtifa\n0;38,75;30,53;0\n1;38,7501;30,53;1,5\n2;0;0;2\n",
                 encoding="utf-8")
    u = csv_oku(str(f))
    assert len(u.ornekler) == 2 and u.ornekler[1].irtifa == 1.5
    assert u.uyarilar_okuma, "GPS'siz satır atlandığı bildirilmeli"


def test_feet_ve_mph_donusumu(tmp_path):
    f = tmp_path / "dji.csv"
    f.write_text("time(millisecond),latitude,longitude,height_above_takeoff(feet),speed(mph)\n"
                 "1000,38.75,30.53,0,0\n2000,38.7501,30.53,100,10\n", encoding="utf-8")
    u = csv_oku(str(f))
    assert u.ornekler[1].t == 1.0
    assert u.ornekler[1].irtifa == pytest.approx(30.48)
    assert u.ornekler[1].hiz == pytest.approx(4.4704)


def test_eksik_sutun_hatasi(tmp_path):
    f = tmp_path / "bozuk.csv"
    f.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        csv_oku(str(f))


@pytest.fixture(scope="module")
def normal(tmp_path_factory):
    yol = tmp_path_factory.mktemp("u") / "n.csv"
    ucus_uret(str(yol))
    return csv_oku(str(yol))


@pytest.fixture(scope="module")
def riskli(tmp_path_factory):
    yol = tmp_path_factory.mktemp("u") / "r.csv"
    ucus_uret(str(yol), ekstrem=True)
    return csv_oku(str(yol))


def test_normal_ucus_ozeti(normal):
    o = ozet_cikar(normal.ornekler)
    assert 49 < o.maks_irtifa_m < 52
    assert 7.5 < o.maks_yatay_hiz_ms < 8.6
    assert o.inis_eve_uzaklik_m < 5
    assert 900 < o.toplam_mesafe_m < 1300
    assert o.pil_bitis < o.pil_baslangic and o.tahmini_toplam_sure_dk > 5


def test_normal_ucusta_uyari_yok(normal):
    assert kontrol_et(normal.ornekler) == []


def test_riskli_ucus_uyarilari(riskli):
    anahtar = " ".join(u.mesaj for u in kontrol_et(riskli.ornekler))
    for beklenen in ("İrtifa", "pil", "uzaklaşıldı", "alçalma"):
        assert beklenen in anahtar


def test_sinirlar_degistirilebilir(normal):
    u = kontrol_et(normal.ornekler, Sinirlar(maks_irtifa_m=40))
    assert any("İrtifa" in x.mesaj for x in u)


def test_fazlar(normal):
    adlar = [f for _, _, f in fazlar(normal.ornekler)]
    assert adlar[0] == "YERDE" and "TIRMANMA" in adlar and "SEYIR" in adlar and adlar[-1] == "YERDE"
    assert adlar.index("TIRMANMA") < adlar.index("SEYIR") < adlar.index("ALCALMA")


def test_ciktilar(normal, tmp_path):
    o = ozet_cikar(normal.ornekler)
    u = kontrol_et(normal.ornekler)
    png = panel_ciz(normal, o, u, str(tmp_path / "p.png"))
    htm = html_rapor(normal, o, u, png, str(tmp_path / "r.html"))
    assert open(png, "rb").read(8) == b"\x89PNG\r\n\x1a\n"
    assert "Uçuş Raporu" in open(htm, encoding="utf-8").read()
    gpx = gpx_yaz(normal, str(tmp_path / "u.gpx"))
    kok = ET.parse(gpx).getroot()
    assert len(kok.findall(".//{http://www.topografix.com/GPX/1/1}trkpt")) == len(normal.ornekler)


def test_kontrol_listesi(tmp_path):
    hepsi = kontrol_listesi.calistir(str(tmp_path / "k.json"), ["e"] * len(kontrol_listesi.MADDELER))
    assert hepsi["ucusa_uygun"]
    eksik = kontrol_listesi.calistir(None, ["e"] * (len(kontrol_listesi.MADDELER) - 1) + ["h"])
    assert not eksik["ucusa_uygun"]
    assert json.load(open(tmp_path / "k.json", encoding="utf-8"))["ucusa_uygun"] is True
