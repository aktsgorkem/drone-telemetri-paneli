"""Gerçekçi örnek uçuş kaydı üretir (elinde kayıt yoksa denemek için).

Senaryo: kalkış → 50 m'ye tırmanma → 200x120 m alan tarama (çim biçme deseni)
→ eve dönüş → iniş. Pil, uydu sayısı ve GPS gürültüsü de eklenir.
"""
import csv
import random
from math import cos, radians, hypot

EV = (39.9334, 32.8597)       # Örnek koordinat: Ankara, Kızılay (kendi konumunla değiştirebilirsin)
M_ENLEM = 1 / 111320.0        # 1 metre kaç derece enlem


def _derece(dogu, kuzey):
    return EV[0] + kuzey * M_ENLEM, EV[1] + dogu * M_ENLEM / cos(radians(EV[0]))


def ucus_uret(yol, sure_adim=0.5, hiz=8.0, irtifa=50.0, tohum=1, ekstrem=False):
    """ekstrem=True: irtifa ve pil sınırlarını aşan, uyarı üretecek bir uçuş."""
    rnd = random.Random(tohum)
    if ekstrem:
        irtifa = 135.0
    satirlar = []
    t = 0.0
    x = y = z = 0.0
    pil = 50.0 if ekstrem else 100.0   # Riskli uçuş yarı dolu pille başlıyor

    def kaydet(vx=0.0, vy=0.0, vz=0.0):
        nonlocal t, pil
        lat, lon = _derece(x + rnd.gauss(0, 0.6), y + rnd.gauss(0, 0.6))
        tuketim = 0.055 + 0.012 * hypot(vx, vy) + (0.04 if vz > 0 else 0)   # %/s
        if ekstrem:
            tuketim *= 1.15
        pil = max(0.0, pil - tuketim * sure_adim)
        uydu = 14 + rnd.randint(-2, 2) if t > 5 else 9
        satirlar.append({
            "zaman": f"{t:.1f}", "enlem": f"{lat:.7f}", "boylam": f"{lon:.7f}",
            "irtifa": f"{max(0.0, z + rnd.gauss(0, 0.15)):.2f}",
            "hiz": f"{hypot(vx, vy):.2f}", "dikey_hiz": f"{vz:.2f}",
            "pil_yuzde": f"{pil:.1f}", "pil_volt": f"{14.8 + 2.0 * pil / 100:.2f}",
            "uydu": uydu,
        })
        t += sure_adim

    def git(hx, hy, hz, yatay_hiz=hiz, dikey_hiz=3.0):
        nonlocal x, y, z
        while True:
            dx, dy, dz = hx - x, hy - y, hz - z
            d = hypot(dx, dy)
            adim_y = yatay_hiz * sure_adim
            adim_z = dikey_hiz * sure_adim
            vx = vy = vz = 0.0
            if d > adim_y:
                vx, vy = dx / d * yatay_hiz, dy / d * yatay_hiz
            elif d > 0:
                vx, vy = dx / sure_adim, dy / sure_adim
            if abs(dz) > adim_z:
                vz = dikey_hiz if dz > 0 else -dikey_hiz
            elif dz != 0:
                vz = dz / sure_adim
            x += vx * sure_adim; y += vy * sure_adim; z += vz * sure_adim
            kaydet(vx, vy, vz)
            if hypot(hx - x, hy - y) < 0.01 and abs(hz - z) < 0.01:
                return

    for _ in range(6):
        kaydet()                                   # Motorlar çalışıyor, yerde
    git(0, 0, irtifa, dikey_hiz=4.0 if ekstrem else 3.0)
    for _ in range(6):
        kaydet()                                   # Askıda bekleme
    serit = 30.0
    for i in range(5):                             # Çim biçme deseni
        git(20 + i * serit / 1.5, 40 + (120 if i % 2 == 0 else 0), irtifa)
        git(20 + (i + 1) * serit / 1.5, 40 + (120 if i % 2 == 0 else 0), irtifa)
    if ekstrem:
        git(560, 200, irtifa, yatay_hiz=16)       # Görüş mesafesinden uzağa
    git(0, 0, irtifa)                             # Eve dönüş
    git(0, 0, 3, dikey_hiz=4.5 if ekstrem else 2.5)
    git(0, 0, 0, dikey_hiz=0.7)
    for _ in range(4):
        kaydet()

    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader()
        w.writerows(satirlar)
    return len(satirlar)
