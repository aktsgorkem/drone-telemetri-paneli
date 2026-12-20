# Drone Telemetri Paneli (Python)

Drone uçuş kayıtlarını (CSV) okuyup **uçuşun özetini çıkaran, grafik paneli çizen, güvenlik
uyarıları veren** ve tek dosyalık **HTML rapor** hazırlayan bir analiz aracı.
Uçuş öncesi kontrol listesi de içinde.

![panel](ornekler/riskli_ucus_panel.png)

## Ne yapar?

| Özellik | Açıklama |
|---|---|
| **Esnek CSV okuma** | Farklı uygulamaların sütun adlarını tanır (`lat`, `latitude`, `enlem` …), feet → metre, mph → m/s çevirir, Türkçe Excel'in `;` ayırıcısını ve ondalık virgülünü anlar |
| **Uçuş özeti** | Süre, toplam mesafe, maks irtifa, kalkış noktasına maks uzaklık, yatay/dikey hızlar, pil tüketimi ve tam pille tahmini uçuş süresi |
| **Faz tespiti** | Uçuşu Yerde / Tırmanma / Askıda / Seyir / Alçalma bölümlerine ayırır |
| **Güvenlik uyarıları** | İrtifa ve uzaklık sınırı, düşük pil, az uydu, hızlı alçalma, eve uzak iniş, kaydın havada bitmesi |
| **Panel** | Rota haritası (irtifaya göre renkli) + 5 zaman grafiği + özet + uyarılar tek PNG'de |
| **HTML rapor** | İnternet gerektirmeyen tek dosya, arkadaşına veya hocana gönderebilirsin |
| **GPX** | Rotayı Google Earth'te 3B görmek için |
| **Örnek uçuş üretici** | Elinde kayıt yoksa gerçekçi bir tarama uçuşu (ve sınırları aşan "riskli" bir uçuş) üretir |
| **Kontrol listesi** | Uçuş öncesi 11 maddeyi sorar, tarihli JSON olarak kaydeder |

## Kurulum

```bash
pip install -r requirements.txt
```

## Kullanım

```bash
# Örnek kayıt üret ve analiz et
python -m drone_telemetri ornek ucus.csv
python -m drone_telemetri analiz ucus.csv

# Kendi sınırlarınla
python -m drone_telemetri analiz ucus.csv --maks-irtifa 100 --maks-uzaklik 300 --min-pil 30

# Uçuş öncesi kontrol listesi
python -m drone_telemetri kontrol
```

`analiz` komutu kaydın yanına üç dosya yazar: `*_panel.png`, `*_rapor.html`, `*.gpx`.

`ornekler/` klasöründe hazır iki uçuş ve çıktıları var: `ornek_ucus` (sorunsuz tarama uçuşu) ve
`riskli_ucus` (irtifa, pil, uzaklık ve alçalma uyarıları veren uçuş).

## Kendi uçuş kaydını kullanmak

Gerekli sütunlar: **zaman, enlem, boylam, irtifa**. Diğerleri (hız, pil, uydu, yön) varsa kullanılır.

- **DJI:** Uçuş kayıtlarını (FlightRecord .txt) airdata.com, PhantomHelp Log Viewer gibi bir siteyle CSV'ye çevir.
  Bu sitelerin çoğunun sütun adları zaten tanınıyor.
- **ArduPilot / PX4 (Mission Planner, QGroundControl):** Telemetri kaydını CSV olarak dışa aktar.
- **Kendi Arduino / ESP32 projen:** `zaman,enlem,boylam,irtifa,pil_yuzde` başlıklarıyla CSV yaz, yeter.

Sütun tanınmazsa program hangi sütunları bulduğunu yazar. Adı `drone_telemetri/okuyucu.py` içindeki
`SUTUN_ESLEME` listesine ekle.

## Uyarı sınırları hakkında

Varsayılan sınırlar (120 m irtifa, 500 m uzaklık, %25 pil, 8 uydu, 3 m/s alçalma) **örnek değerlerdir**.
Yasal sınırlar İHA sınıfına, lisans kategorine ve uçuş bölgesine göre değişir. Uçmadan önce SHGM'nin
güncel İHA talimatını ve bölgenin izin durumunu kontrol et, sınırları kendine göre ayarla.

## Dosyalar

```
drone_telemetri/
├── okuyucu.py        → CSV okuma ve sütun eşleme
├── analiz.py         → haversine mesafe, hızlar, özet, faz tespiti
├── uyarilar.py       → güvenlik kuralları (Sinirlar sınıfı ile ayarlanır)
├── grafik.py         → panel PNG
├── rapor.py          → HTML rapor
├── gpx.py            → GPX dışa aktarma
├── ornek_ucus.py     → örnek uçuş üretici
├── kontrol_listesi.py→ uçuş öncesi kontrol
└── __main__.py       → komut satırı
tests/                → 13 test (pytest)
docs/hesaplar.md      → kullanılan formüller
```

## Testler

```bash
pip install pytest
python -m pytest -v
```

## Geliştirme fikirleri

- Pil gerilimi eğrisinden hücre sağlığı tahmini
- Birden çok uçuşu karşılaştıran "uçuş defteri" (toplam uçuş saati, pil döngü sayısı)
- Rüzgâr tahmini: aynı irtifada farklı yönlerdeki yer hızı farkından
- Folium ile gerçek harita altlığı üzerinde etkileşimli rota
