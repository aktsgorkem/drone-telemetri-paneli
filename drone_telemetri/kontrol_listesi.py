"""Uçuş öncesi kontrol listesi: maddeleri tek tek sorar, sonucu tarihli JSON'a kaydeder."""
import json
from datetime import datetime

MADDELER = [
    ("Mevzuat", "Uçuş bölgesi izinli mi? (SHGM / havaalanı yakınlığı / yasak bölge haritası kontrol edildi)"),
    ("Mevzuat", "İHA kaydı ve pilot lisansı yanımda, süreleri geçerli"),
    ("Hava", "Rüzgâr hızı İHA'nın sınırının altında, yağış yok, görüş iyi"),
    ("Gövde", "Pervaneler çatlak/kırık değil, sıkı takılı"),
    ("Gövde", "Gövde, kollar ve iniş takımında hasar yok"),
    ("Güç", "Uçuş pili ve kumanda pili dolu, pil şişmemiş"),
    ("Sistem", "Pusula (IMU) kalibrasyonu gerekmiyor / yapıldı"),
    ("Sistem", "GPS kilitlendi, en az 8 uydu, eve dönüş noktası kaydedildi"),
    ("Sistem", "Eve dönüş (RTH) irtifası en yüksek engelin üzerinde ayarlı"),
    ("Sistem", "Hafıza kartı takılı ve boş yeri var"),
    ("Çevre", "Kalkış alanı insanlardan ve engellerden uzak"),
]


def calistir(kayit_yolu=None, cevaplar=None):
    """cevaplar verilirse soru sormaz (test için). Hepsi 'e' ise uçuşa uygundur."""
    sonuc = {"tarih": datetime.now().isoformat(timespec="seconds"), "maddeler": []}
    print("UÇUŞ ÖNCESİ KONTROL LİSTESİ  (e = evet, h = hayır)\n")
    for i, (grup, madde) in enumerate(MADDELER):
        if cevaplar is not None:
            c = cevaplar[i]
        else:
            c = ""
            while c not in ("e", "h"):
                c = input(f"[{grup}] {madde}? ").strip().lower()[:1]
        sonuc["maddeler"].append({"grup": grup, "madde": madde, "tamam": c == "e"})
    eksik = [m for m in sonuc["maddeler"] if not m["tamam"]]
    sonuc["ucusa_uygun"] = not eksik
    print()
    if eksik:
        print("UÇMA. Tamamlanmayan maddeler:")
        for m in eksik:
            print("  -", m["madde"])
    else:
        print("Bütün maddeler tamam. İyi uçuşlar!")
    if kayit_yolu:
        with open(kayit_yolu, "w", encoding="utf-8") as f:
            json.dump(sonuc, f, ensure_ascii=False, indent=2)
        print(f"Kayıt: {kayit_yolu}")
    return sonuc
