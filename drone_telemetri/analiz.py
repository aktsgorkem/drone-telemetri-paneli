"""Uçuş istatistikleri: mesafe, hız, irtifa, pil tüketimi, eve uzaklık."""
from dataclasses import dataclass
from math import radians, sin, cos, asin, sqrt, atan2, degrees
from typing import List, Optional

DUNYA_YARICAPI = 6371000.0   # m


def haversine(lat1, lon1, lat2, lon2):
    """İki GPS noktası arası yer yüzeyindeki mesafe (metre)."""
    p1, p2 = radians(lat1), radians(lat2)
    dp, dl = p2 - p1, radians(lon2 - lon1)
    a = sin(dp / 2) ** 2 + cos(p1) * cos(p2) * sin(dl / 2) ** 2
    return 2 * DUNYA_YARICAPI * asin(sqrt(a))


def kerteriz(lat1, lon1, lat2, lon2):
    """1. noktadan 2. noktaya yön (derece, 0 = kuzey, 90 = doğu)."""
    p1, p2, dl = radians(lat1), radians(lat2), radians(lon2 - lon1)
    y = sin(dl) * cos(p2)
    x = cos(p1) * sin(p2) - sin(p1) * cos(p2) * cos(dl)
    return (degrees(atan2(y, x)) + 360) % 360


def yerel_xy(ornekler):
    """GPS noktalarını kalkış noktası merkezli metre cinsinden (doğu, kuzey) koordinatlara çevirir."""
    o0 = ornekler[0]
    sonuc = []
    for o in ornekler:
        kuzey = haversine(o0.enlem, o0.boylam, o.enlem, o0.boylam) * (1 if o.enlem >= o0.enlem else -1)
        dogu = haversine(o0.enlem, o0.boylam, o0.enlem, o.boylam) * (1 if o.boylam >= o0.boylam else -1)
        sonuc.append((dogu, kuzey))
    return sonuc


@dataclass
class Ozet:
    sure_s: float
    toplam_mesafe_m: float
    maks_irtifa_m: float
    maks_eve_uzaklik_m: float
    maks_yatay_hiz_ms: float
    ort_yatay_hiz_ms: float
    maks_tirmanma_ms: float
    maks_alcalma_ms: float
    pil_baslangic: Optional[float]
    pil_bitis: Optional[float]
    pil_tuketim_yuzde_dk: Optional[float]
    tahmini_toplam_sure_dk: Optional[float]
    min_uydu: Optional[int]
    inis_eve_uzaklik_m: float


def turev_hizlar(ornekler):
    """Konum ve irtifa farkından hızları hesaplar (kayıtta yoksa)."""
    yatay, dikey = [0.0], [0.0]
    for a, b in zip(ornekler, ornekler[1:]):
        dt = b.t - a.t
        if dt <= 0:
            yatay.append(yatay[-1]); dikey.append(dikey[-1]); continue
        yatay.append(haversine(a.enlem, a.boylam, b.enlem, b.boylam) / dt)
        dikey.append((b.irtifa - a.irtifa) / dt)
    return yatay, dikey


def hareketli_ortalama(dizi, n=3):
    """GPS gürültüsünü azaltmak için basit hareketli ortalama."""
    if n <= 1:
        return list(dizi)
    sonuc = []
    for i in range(len(dizi)):
        pencere = dizi[max(0, i - n + 1): i + 1]
        sonuc.append(sum(pencere) / len(pencere))
    return sonuc


def hizlar(ornekler):
    """Her örnek için (yatay, dikey) hız: kayıttaki değer varsa onu, yoksa hesaplananı kullanır."""
    hy, hd = turev_hizlar(ornekler)
    hy, hd = hareketli_ortalama(hy, 3), hareketli_ortalama(hd, 3)
    yatay = [o.hiz if o.hiz is not None else h for o, h in zip(ornekler, hy)]
    dikey = [o.dikey_hiz if o.dikey_hiz is not None else h for o, h in zip(ornekler, hd)]
    return yatay, dikey


def ozet_cikar(ornekler) -> Ozet:
    if len(ornekler) < 2:
        raise ValueError("Analiz için en az 2 örnek gerekli")
    ev = ornekler[0]
    mesafe = sum(haversine(a.enlem, a.boylam, b.enlem, b.boylam) for a, b in zip(ornekler, ornekler[1:]))
    eve = [haversine(ev.enlem, ev.boylam, o.enlem, o.boylam) for o in ornekler]
    yatay, dikey = hizlar(ornekler)
    sure = ornekler[-1].t - ornekler[0].t

    pil = [o.pil_yuzde for o in ornekler if o.pil_yuzde is not None]
    pb = pil[0] if pil else None
    ps = pil[-1] if pil else None
    tuketim = tahmin = None
    if pil and sure > 30 and pb > ps:
        tuketim = (pb - ps) / (sure / 60)                  # %/dk
        tahmin = 100 / tuketim                             # Tam pille kaç dk uçar
    uydular = [o.uydu for o in ornekler if o.uydu is not None]

    return Ozet(
        sure_s=sure, toplam_mesafe_m=mesafe,
        maks_irtifa_m=max(o.irtifa for o in ornekler),
        maks_eve_uzaklik_m=max(eve),
        maks_yatay_hiz_ms=max(yatay), ort_yatay_hiz_ms=mesafe / sure if sure > 0 else 0,
        maks_tirmanma_ms=max(dikey), maks_alcalma_ms=-min(dikey),
        pil_baslangic=pb, pil_bitis=ps, pil_tuketim_yuzde_dk=tuketim, tahmini_toplam_sure_dk=tahmin,
        min_uydu=min(uydular) if uydular else None,
        inis_eve_uzaklik_m=eve[-1],
    )


def fazlar(ornekler, esik_ms=0.5) -> List[tuple]:
    """Uçuşu fazlara böler: KALKIŞ, TIRMANMA, SEYİR, ASKIDA, ALÇALMA, İNİŞ. [(başlangıç_t, bitiş_t, faz), ...]"""
    yatay, dikey = hizlar(ornekler)
    etiketler = []
    for o, h, d in zip(ornekler, yatay, dikey):
        if o.irtifa < 1.0:
            e = "YERDE"
        elif d > esik_ms:
            e = "TIRMANMA"
        elif d < -esik_ms:
            e = "ALCALMA"
        elif h > 1.5:
            e = "SEYIR"
        else:
            e = "ASKIDA"
        etiketler.append(e)
    sonuc = []
    bas = 0
    for i in range(1, len(etiketler) + 1):
        if i == len(etiketler) or etiketler[i] != etiketler[bas]:
            sonuc.append((ornekler[bas].t, ornekler[i - 1].t, etiketler[bas]))
            bas = i
    # 2 sn'den kısa parçaları komşusuna kat (gürültü)
    birlesik = []
    for p in sonuc:
        if birlesik and (p[1] - p[0] < 2.0 or birlesik[-1][2] == p[2]):
            birlesik[-1] = (birlesik[-1][0], p[1], birlesik[-1][2])
        else:
            birlesik.append(p)
    return birlesik
