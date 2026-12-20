"""Komut satırı:

  python -m drone_telemetri ornek ucus.csv            # örnek uçuş kaydı üret
  python -m drone_telemetri ornek riskli.csv --riskli # sınırları aşan örnek
  python -m drone_telemetri analiz ucus.csv           # özet + panel PNG + HTML rapor + GPX
  python -m drone_telemetri analiz ucus.csv --maks-irtifa 100 --maks-uzaklik 300
  python -m drone_telemetri kontrol                    # uçuş öncesi kontrol listesi
"""
import argparse
import os
import sys
from datetime import datetime

from .okuyucu import csv_oku
from .analiz import ozet_cikar, fazlar
from .uyarilar import kontrol_et, Sinirlar
from .grafik import panel_ciz
from .rapor import html_rapor
from .gpx import gpx_yaz
from .ornek_ucus import ucus_uret
from . import kontrol_listesi


def analiz_komutu(a):
    ucus = csv_oku(a.dosya)
    for m in ucus.uyarilar_okuma:
        print("Not:", m)
    ozet = ozet_cikar(ucus.ornekler)
    sinir = Sinirlar(maks_irtifa_m=a.maks_irtifa, maks_eve_uzaklik_m=a.maks_uzaklik, min_pil_yuzde=a.min_pil)
    uyarilar = kontrol_et(ucus.ornekler, sinir)

    print(f"\n=== {a.dosya} ===")
    print(f"Süre            : {ozet.sure_s / 60:.1f} dk")
    print(f"Toplam mesafe   : {ozet.toplam_mesafe_m:.0f} m")
    print(f"Maks irtifa     : {ozet.maks_irtifa_m:.1f} m")
    print(f"Maks uzaklık    : {ozet.maks_eve_uzaklik_m:.0f} m")
    print(f"Maks yatay hız  : {ozet.maks_yatay_hiz_ms:.1f} m/s")
    if ozet.pil_tuketim_yuzde_dk:
        print(f"Pil             : %{ozet.pil_baslangic:.0f} -> %{ozet.pil_bitis:.0f}  "
              f"({ozet.pil_tuketim_yuzde_dk:.1f} %/dk, tam pille ~{ozet.tahmini_toplam_sure_dk:.0f} dk)")
    print("\nFazlar:")
    for b, s, f in fazlar(ucus.ornekler):
        print(f"  {b:6.0f} - {s:6.0f} s  {f}")
    print("\nUyarılar:" if uyarilar else "\nUyarı yok.")
    for u in uyarilar:
        print(f"  [{u.seviye:<6}] {u.t:6.0f} s  {u.mesaj}")

    taban = os.path.splitext(a.dosya)[0]
    png = panel_ciz(ucus, ozet, uyarilar, taban + "_panel.png")
    htm = html_rapor(ucus, ozet, uyarilar, png, taban + "_rapor.html")
    gpx = gpx_yaz(ucus, taban + ".gpx")
    print(f"\nÇıktılar:\n  {png}\n  {htm}  (tarayıcıda aç)\n  {gpx}  (Google Earth'te aç)")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="drone_telemetri", description="Drone uçuş kaydı analizi")
    alt = p.add_subparsers(dest="komut", required=True)

    a = alt.add_parser("analiz", help="uçuş kaydını analiz et")
    a.add_argument("dosya")
    a.add_argument("--maks-irtifa", type=float, default=120.0)
    a.add_argument("--maks-uzaklik", type=float, default=500.0)
    a.add_argument("--min-pil", type=float, default=25.0)

    o = alt.add_parser("ornek", help="örnek uçuş kaydı üret")
    o.add_argument("dosya")
    o.add_argument("--riskli", action="store_true", help="sınırları aşan bir uçuş üret")

    k = alt.add_parser("kontrol", help="uçuş öncesi kontrol listesi")
    k.add_argument("--kayit", default=f"kontrol_{datetime.now():%Y%m%d_%H%M}.json")

    a = p.parse_args(argv)
    if a.komut == "analiz":
        return analiz_komutu(a)
    if a.komut == "ornek":
        n = ucus_uret(a.dosya, ekstrem=a.riskli)
        print(f"{a.dosya}: {n} satır yazıldı")
        return 0
    if a.komut == "kontrol":
        kontrol_listesi.calistir(a.kayit)
        return 0


if __name__ == "__main__":
    sys.exit(main())
