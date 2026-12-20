"""Tek dosyalık HTML uçuş raporu (grafik gömülü, internet gerekmez)."""
import base64
import html
from datetime import datetime
from .analiz import fazlar

FAZ_ADI = {"YERDE": "Yerde", "TIRMANMA": "Tırmanma", "SEYIR": "Seyir", "ASKIDA": "Askıda", "ALCALMA": "Alçalma"}


def html_rapor(ucus, ozet, uyarilar, png_yolu, cikti_html):
    with open(png_yolu, "rb") as f:
        resim = base64.b64encode(f.read()).decode()
    renk = {"KRITIK": "#c62828", "UYARI": "#ef6c00", "BILGI": "#1565c0"}
    uyari_satir = "".join(
        f"<tr><td style='color:{renk[u.seviye]};font-weight:bold'>{u.seviye}</td>"
        f"<td>{u.t:.0f} s</td><td>{html.escape(u.mesaj)}</td></tr>" for u in uyarilar
    ) or "<tr><td colspan=3>Uyarı yok</td></tr>"
    faz_satir = "".join(
        f"<tr><td>{FAZ_ADI.get(f, f)}</td><td>{b:.0f} s</td><td>{s:.0f} s</td><td>{s - b:.0f} s</td></tr>"
        for b, s, f in fazlar(ucus.ornekler)
    )

    def satir(ad, deger):
        return f"<tr><th>{ad}</th><td>{deger}</td></tr>"

    pil = (f"%{ozet.pil_baslangic:.0f} → %{ozet.pil_bitis:.0f}" if ozet.pil_baslangic is not None else "kayıtta yok")
    ozet_satir = "".join([
        satir("Uçuş süresi", f"{ozet.sure_s / 60:.1f} dk ({ozet.sure_s:.0f} s)"),
        satir("Toplam mesafe", f"{ozet.toplam_mesafe_m:.0f} m"),
        satir("Maks irtifa", f"{ozet.maks_irtifa_m:.1f} m"),
        satir("Kalkış noktasına maks uzaklık", f"{ozet.maks_eve_uzaklik_m:.0f} m"),
        satir("Maks / ortalama yatay hız", f"{ozet.maks_yatay_hiz_ms:.1f} / {ozet.ort_yatay_hiz_ms:.1f} m/s"),
        satir("Maks tırmanma / alçalma", f"{ozet.maks_tirmanma_ms:.1f} / {ozet.maks_alcalma_ms:.1f} m/s"),
        satir("Pil", pil),
        satir("Pil tüketimi", f"{ozet.pil_tuketim_yuzde_dk:.1f} %/dk" if ozet.pil_tuketim_yuzde_dk else "-"),
        satir("Bu tempoda tam pil süresi", f"{ozet.tahmini_toplam_sure_dk:.1f} dk" if ozet.tahmini_toplam_sure_dk else "-"),
        satir("En düşük uydu sayısı", ozet.min_uydu if ozet.min_uydu is not None else "-"),
        satir("İniş noktasının kalkışa uzaklığı", f"{ozet.inis_eve_uzaklik_m:.1f} m"),
    ])
    sayfa = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<title>Uçuş raporu</title>
<style>
 body{{font-family:Segoe UI,Arial,sans-serif;max-width:1150px;margin:24px auto;color:#222}}
 h1{{margin-bottom:0}} .alt{{color:#666;margin-top:4px}}
 table{{border-collapse:collapse;margin:12px 0}} th,td{{border:1px solid #ddd;padding:6px 10px;text-align:left}}
 th{{background:#f4f4f4}} img{{width:100%;border:1px solid #ddd}}
 .kutu{{display:flex;gap:28px;flex-wrap:wrap}}
</style></head><body>
<h1>Uçuş Raporu</h1>
<p class="alt">Kaynak: {html.escape(ucus.kaynak)} · {len(ucus.ornekler)} örnek · oluşturma: {datetime.now():%d.%m.%Y %H:%M}</p>
<div class="kutu"><div><h2>Özet</h2><table>{ozet_satir}</table></div>
<div><h2>Uçuş fazları</h2><table><tr><th>Faz</th><th>Başlangıç</th><th>Bitiş</th><th>Süre</th></tr>{faz_satir}</table></div></div>
<h2>Uyarılar</h2><table><tr><th>Seviye</th><th>Zaman</th><th>Açıklama</th></tr>{uyari_satir}</table>
<p class="alt">Uyarı sınırları örnek değerlerdir; yasal sınırlar için SHGM'nin güncel İHA talimatına bak.</p>
<h2>Panel</h2><img src="data:image/png;base64,{resim}" alt="Telemetri paneli">
</body></html>"""
    with open(cikti_html, "w", encoding="utf-8") as f:
        f.write(sayfa)
    return cikti_html
