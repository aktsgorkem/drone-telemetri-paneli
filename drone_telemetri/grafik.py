"""Telemetri paneli: rota haritası ve zaman grafikleri tek görselde."""
import matplotlib
matplotlib.use("Agg")                     # Ekransız ortamlarda da çalışsın; göstermek için kaydedilen PNG'yi aç
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

from .analiz import yerel_xy, hizlar, haversine, fazlar

FAZ_RENK = {"YERDE": "#bbbbbb", "TIRMANMA": "#8fd18f", "SEYIR": "#8fb8de",
            "ASKIDA": "#f2d98a", "ALCALMA": "#f0a07c"}


def panel_ciz(ucus, ozet, uyarilar, cikti_png):
    o = ucus.ornekler
    t = [x.t for x in o]
    xy = yerel_xy(o)
    yatay, dikey = hizlar(o)
    eve = [haversine(o[0].enlem, o[0].boylam, x.enlem, x.boylam) for x in o]

    fig = plt.figure(figsize=(14, 9))
    fig.suptitle(f"Uçuş paneli – {ucus.kaynak}", fontsize=13)
    gs = fig.add_gridspec(3, 3)

    # 1) Rota: renk irtifayı gösterir
    ax = fig.add_subplot(gs[:2, 0])
    noktalar = [[p[0], p[1]] for p in xy]
    parcalar = [[noktalar[i], noktalar[i + 1]] for i in range(len(noktalar) - 1)]
    lc = LineCollection(parcalar, cmap="viridis", linewidths=2)
    lc.set_array([x.irtifa for x in o[:-1]])
    ax.add_collection(lc)
    ax.plot(0, 0, "r^", ms=10, label="Kalkış")
    ax.plot(xy[-1][0], xy[-1][1], "kv", ms=8, label="İniş")
    ax.autoscale(); ax.set_aspect("equal", adjustable="datalim"); ax.grid(True, alpha=0.4)
    ax.set_xlabel("Doğu (m)"); ax.set_ylabel("Kuzey (m)"); ax.set_title("Rota (renk = irtifa)")
    fig.colorbar(lc, ax=ax, label="İrtifa (m)", shrink=0.7)
    ax.legend(loc="lower right")

    def zaman_grafigi(konum, y, baslik, birim, renk, cizgi=None):
        a = fig.add_subplot(konum)
        for bas, son, faz in fazlar(o):
            a.axvspan(bas, son, color=FAZ_RENK.get(faz, "white"), alpha=0.35, lw=0)
        a.plot(t, y, color=renk, lw=1.4)
        if cizgi is not None:
            a.axhline(cizgi, color="red", ls="--", lw=1)
        a.set_title(baslik, fontsize=10); a.set_ylabel(birim); a.grid(True, alpha=0.4)
        return a

    zaman_grafigi(gs[0, 1], [x.irtifa for x in o], "İrtifa (zemin renkleri = uçuş fazı)", "m", "tab:green")
    zaman_grafigi(gs[0, 2], yatay, "Yatay hız", "m/s", "tab:blue")
    zaman_grafigi(gs[1, 1], dikey, "Dikey hız (+ tırmanma)", "m/s", "tab:purple")
    zaman_grafigi(gs[1, 2], eve, "Kalkış noktasına uzaklık", "m", "tab:brown")
    pil = [x.pil_yuzde if x.pil_yuzde is not None else float("nan") for x in o]
    a = zaman_grafigi(gs[2, 1], pil, "Pil", "%", "tab:red", cizgi=25)
    a.set_xlabel("Zaman (s)")

    # Özet kutusu
    ax = fig.add_subplot(gs[2, 0]); ax.axis("off")
    satirlar = [
        f"Süre: {ozet.sure_s / 60:.1f} dk",
        f"Toplam mesafe: {ozet.toplam_mesafe_m:.0f} m",
        f"Maks irtifa: {ozet.maks_irtifa_m:.1f} m",
        f"Maks uzaklık: {ozet.maks_eve_uzaklik_m:.0f} m",
        f"Maks yatay hız: {ozet.maks_yatay_hiz_ms:.1f} m/s",
    ]
    if ozet.pil_tuketim_yuzde_dk:
        satirlar.append(f"Pil: %{ozet.pil_baslangic:.0f} → %{ozet.pil_bitis:.0f} ({ozet.pil_tuketim_yuzde_dk:.1f} %/dk)")
    ax.text(0, 1, "\n".join(satirlar), va="top", family="monospace", fontsize=10)

    # Uyarılar
    ax = fig.add_subplot(gs[2, 2]); ax.axis("off")
    if uyarilar:
        metin = "\n".join(f"[{u.seviye}] {u.t:5.0f}s {u.mesaj}"[:70] for u in uyarilar[:7])
        ax.text(0, 1, "Uyarılar:\n" + metin, va="top", fontsize=8.5, color="darkred")
    else:
        ax.text(0, 1, "Uyarı yok", va="top", fontsize=11, color="darkgreen")

    fig.tight_layout()
    fig.savefig(cikti_png, dpi=110)
    plt.close(fig)
    return cikti_png
