"""Uçuş kaydı (CSV) okuyucu.

Farklı uygulamalar sütunlara farklı adlar verir. Bu modül sütun adlarını
tanıyıp ortak bir biçime çevirir. Tanımadığın bir dosya için SUTUN_ESLEME'ye
kendi sütun adını eklemen yeterli.
"""
import csv
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Ornek:
    t: float                 # Kalkıştan itibaren saniye
    enlem: float
    boylam: float
    irtifa: float            # Kalkış noktasına göre metre
    hiz: Optional[float] = None        # Yatay hız m/s (yoksa konumdan hesaplanır)
    dikey_hiz: Optional[float] = None  # m/s (yoksa irtifadan hesaplanır)
    pil_yuzde: Optional[float] = None
    pil_volt: Optional[float] = None
    uydu: Optional[int] = None
    yonelim: Optional[float] = None    # Burun yönü (derece)


@dataclass
class Ucus:
    ornekler: List[Ornek] = field(default_factory=list)
    kaynak: str = ""
    uyarilar_okuma: List[str] = field(default_factory=list)


# Ortak ad: bilinen sütun adları (küçük harf, boşluksuz karşılaştırılır)
SUTUN_ESLEME = {
    "t":         ["t", "zaman", "time", "time(s)", "time_s", "flytime", "flytime(s)", "timestamp_s"],
    "t_ms":      ["time(millisecond)", "time_ms", "zaman_ms", "timestamp_ms"],
    "enlem":     ["enlem", "lat", "latitude", "gps_lat", "osd.latitude"],
    "boylam":    ["boylam", "lon", "lng", "longitude", "gps_lon", "osd.longitude"],
    "irtifa":    ["irtifa", "alt", "altitude", "height", "height_above_takeoff(meters)",
                  "relative_alt", "osd.height[m]", "rel_alt"],
    "irtifa_ft": ["height_above_takeoff(feet)", "altitude(feet)", "osd.height[ft]"],
    "hiz":       ["hiz", "speed", "speed(m/s)", "groundspeed", "ground_speed", "h_speed"],
    "hiz_mph":   ["speed(mph)"],
    "dikey_hiz": ["dikey_hiz", "vspeed", "vertical_speed", "climb", "v_speed", "zspeed(m/s)"],
    "pil_yuzde": ["pil_yuzde", "battery", "battery_percent", "battery(%)", "battery_remaining", "battery_percent(%)"],
    "pil_volt":  ["pil_volt", "voltage", "battery_voltage", "voltage(v)", "battery_v"],
    "uydu":      ["uydu", "satellites", "gps_sats", "satellite_count", "gps.sats"],
    "yonelim":   ["yonelim", "heading", "yaw", "compass_heading(degrees)", "yaw(deg)"],
}


def _normal(ad: str) -> str:
    return ad.strip().lower().replace(" ", "_")


def sutunlari_bul(basliklar):
    """CSV başlıklarından {ortak_ad: gerçek_başlık} sözlüğü üretir."""
    norm = {_normal(b): b for b in basliklar}
    bulunan = {}
    for ortak, adaylar in SUTUN_ESLEME.items():
        for a in adaylar:
            if _normal(a) in norm:
                bulunan[ortak] = norm[_normal(a)]
                break
    return bulunan


def _sayi(deger):
    """Metni sayıya çevirir. Türkçe Excel'in ondalık virgülünü (12,5) de anlar."""
    if deger is None:
        return None
    metin = str(deger).strip()
    if "," in metin and "." not in metin:
        metin = metin.replace(",", ".")
    if metin == "" or metin.lower() in ("nan", "none", "-"):
        return None
    try:
        return float(metin)
    except ValueError:
        return None


def csv_oku(yol: str) -> Ucus:
    with open(yol, newline="", encoding="utf-8-sig", errors="ignore") as f:
        ornek_metin = f.read(4096)
        f.seek(0)
        try:
            ayirici = csv.Sniffer().sniff(ornek_metin, delimiters=",;\t").delimiter
        except csv.Error:
            ayirici = ","
        okuyucu = csv.DictReader(f, delimiter=ayirici)
        s = sutunlari_bul(okuyucu.fieldnames or [])
        ucus = Ucus(kaynak=yol)

        eksik = [a for a in ("enlem", "boylam") if a not in s]
        if eksik or ("irtifa" not in s and "irtifa_ft" not in s) or ("t" not in s and "t_ms" not in s):
            raise ValueError(f"Gerekli sütunlar bulunamadı. Bulunanlar: {s}. "
                             f"Zaman, enlem, boylam ve irtifa sütunları gerekli (okuyucu.py > SUTUN_ESLEME).")

        t0 = None
        atlanan = 0
        for satir in okuyucu:
            t = _sayi(satir.get(s["t"])) if "t" in s else (_sayi(satir.get(s["t_ms"])) or 0) / 1000.0
            enlem, boylam = _sayi(satir.get(s["enlem"])), _sayi(satir.get(s["boylam"]))
            irtifa = (_sayi(satir.get(s["irtifa"])) if "irtifa" in s
                      else (_sayi(satir.get(s["irtifa_ft"])) or 0) * 0.3048)
            if None in (t, enlem, boylam, irtifa) or (enlem == 0 and boylam == 0):
                atlanan += 1              # GPS henüz kilitlenmemiş satırlar
                continue
            if t0 is None:
                t0 = t
            hiz = _sayi(satir.get(s["hiz"])) if "hiz" in s else None
            if hiz is None and "hiz_mph" in s:
                v = _sayi(satir.get(s["hiz_mph"]))
                hiz = v * 0.44704 if v is not None else None
            uydu = _sayi(satir.get(s["uydu"])) if "uydu" in s else None
            ucus.ornekler.append(Ornek(
                t=t - t0, enlem=enlem, boylam=boylam, irtifa=irtifa, hiz=hiz,
                dikey_hiz=_sayi(satir.get(s["dikey_hiz"])) if "dikey_hiz" in s else None,
                pil_yuzde=_sayi(satir.get(s["pil_yuzde"])) if "pil_yuzde" in s else None,
                pil_volt=_sayi(satir.get(s["pil_volt"])) if "pil_volt" in s else None,
                uydu=int(uydu) if uydu is not None else None,
                yonelim=_sayi(satir.get(s["yonelim"])) if "yonelim" in s else None,
            ))
        if atlanan:
            ucus.uyarilar_okuma.append(f"{atlanan} satır eksik/GPS'siz olduğu için atlandı")
        ucus.ornekler.sort(key=lambda o: o.t)
        return ucus
