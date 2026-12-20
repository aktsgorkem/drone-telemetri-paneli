"""Uçuş kaydını güvenlik sınırlarına göre kontrol eder.

ÖNEMLİ: Aşağıdaki sınırlar örnek varsayılanlardır. Yasal sınırlar İHA sınıfına,
lisans kategorisine ve uçuş bölgesine göre değişir. Uçmadan önce SHGM'nin güncel
İHA talimatını ve uçacağın bölgenin izinlerini kontrol et; sınırları kendi
durumuna göre `Sinirlar` ile değiştir.
"""
from dataclasses import dataclass
from typing import List
from .analiz import haversine, hizlar


@dataclass
class Sinirlar:
    maks_irtifa_m: float = 120.0
    maks_eve_uzaklik_m: float = 500.0       # Görüş hattı içinde kalma hedefi
    min_pil_yuzde: float = 25.0             # Bu değerin altına inmeden iniş
    min_uydu: int = 8
    maks_alcalma_ms: float = 3.0            # Hızlı dikey alçalma: vortex ring riski
    maks_yatay_hiz_ms: float = 15.0
    inis_tolerans_m: float = 10.0           # Kalkış noktasına bu kadar yakın inmeli


@dataclass
class Uyari:
    seviye: str      # "KRITIK", "UYARI", "BILGI"
    t: float
    mesaj: str


def kontrol_et(ornekler, s: Sinirlar = Sinirlar()) -> List[Uyari]:
    """Her kural için ilk ihlal anını raporlar (aynı uyarı yüzlerce kez tekrar etmesin)."""
    uyarilar = []
    ev = ornekler[0]
    yatay, dikey = hizlar(ornekler)
    gorulen = set()

    def ekle(anahtar, seviye, t, mesaj):
        if anahtar not in gorulen:
            gorulen.add(anahtar)
            uyarilar.append(Uyari(seviye, t, mesaj))

    for o, h, d in zip(ornekler, yatay, dikey):
        if o.irtifa > s.maks_irtifa_m:
            ekle("irtifa", "KRITIK", o.t, f"İrtifa sınırı aşıldı: {o.irtifa:.0f} m (sınır {s.maks_irtifa_m:.0f} m)")
        uzak = haversine(ev.enlem, ev.boylam, o.enlem, o.boylam)
        if uzak > s.maks_eve_uzaklik_m:
            ekle("uzaklik", "UYARI", o.t, f"Kalkış noktasından {uzak:.0f} m uzaklaşıldı (hedef ≤ {s.maks_eve_uzaklik_m:.0f} m)")
        if o.pil_yuzde is not None and o.pil_yuzde < s.min_pil_yuzde and o.irtifa > 2:
            ekle("pil", "KRITIK", o.t, f"Havadayken pil %{o.pil_yuzde:.1f} seviyesine düştü (sınır %{s.min_pil_yuzde:.0f})")
        if o.uydu is not None and o.uydu < s.min_uydu and o.irtifa > 2:
            ekle("uydu", "UYARI", o.t, f"Uydu sayısı {o.uydu}'e düştü: GPS konum tutma zayıf")
        if -d > s.maks_alcalma_ms and o.irtifa > 5:
            ekle("alcalma", "UYARI", o.t, f"Hızlı alçalma: {-d:.1f} m/s (öneri ≤ {s.maks_alcalma_ms:.1f} m/s)")
        if h > s.maks_yatay_hiz_ms:
            ekle("hiz", "BILGI", o.t, f"Yüksek yatay hız: {h:.1f} m/s")

    son = ornekler[-1]
    inis = haversine(ev.enlem, ev.boylam, son.enlem, son.boylam)
    if son.irtifa < 2 and inis > s.inis_tolerans_m:
        uyarilar.append(Uyari("BILGI", son.t, f"İniş kalkış noktasından {inis:.0f} m uzakta yapıldı"))
    if son.irtifa > 5:
        uyarilar.append(Uyari("KRITIK", son.t, f"Kayıt havadayken bitiyor ({son.irtifa:.0f} m): bağlantı kaybı veya kaza olabilir"))
    return sorted(uyarilar, key=lambda u: u.t)
