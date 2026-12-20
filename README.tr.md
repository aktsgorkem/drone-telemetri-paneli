# Drone Telemetri Paneli

*[English](README.md)*

Bir drone uçuş kaydını (CSV) okuyup uçuş sırasında ne olduğunu çıkaran, sonra bunu tek sayfalık bir panele,
HTML rapora ve GPX rotasına çeviren bir Python aracı. Bir uçuşa dönüp hızlıca bakmanın ve uygulamanın göstermediği
şeyleri görmenin bir yolunu istedim: pilin sınıra ne kadar yaklaştığı, drone'un ne kadar uzağa gittiği ya da bir
alçalmanın fazla hızlı olup olmadığı gibi.

![panel](examples/risky_flight_dashboard.png)

## Ne yapıyor?

- **Farklı uygulamaların kayıtlarını okuyor.** Yaygın sütun adlarını tanıyor (`lat`, `latitude`, `enlem` …),
  feet'i metreye, mph'yi m/s'ye çeviriyor, `;` ile ayrılmış ve ondalık virgüllü dosyaları da anlıyor.
- **Uçuşu özetliyor.** Süre, toplam mesafe, en yüksek irtifa, kalkış noktasına en uzak mesafe, hızlar, dakika
  başına pil tüketimi ve tam pille tahmini uçuş süresi.
- **Uçuşu fazlara ayırıyor:** yerde, tırmanma, seyir, askıda ve alçalma.
- **Riskli anları işaretliyor.** İrtifa ve uzaklık sınırları, havadayken düşük pil, az uydu, hızlı alçalma,
  kalkıştan uzak iniş ve havadayken biten kayıt.
- **Paylaşılabilir çıktılar üretiyor.** Panel PNG'si (irtifaya göre renkli rota ve beş zaman grafiği),
  internetsiz çalışan tek dosyalık HTML rapor ve Google Earth için GPX rotası.
- **Uçuş öncesi kontrol listesi var.** 11 soru soruyor ve cevapları tarihli bir JSON dosyasına kaydediyor.
- **Örnek uçuş üretebiliyor.** Elinde kayıt yoksa bir tane üretiyor; sınırları aşan "riskli" bir uçuş da dahil.

## Çalıştırma

```bash
pip install -r requirements.txt

python -m drone_telemetry sample flight.csv           # örnek kayıt üret
python -m drone_telemetry analyze flight.csv          # özet + panel + rapor + GPX
python -m drone_telemetry analyze flight.csv --max-alt 100 --max-distance 300 --min-battery 30
python -m drone_telemetry checklist                   # uçuş öncesi kontrol listesi
```

`analyze` komutu kaydın yanına üç dosya yazıyor: `*_dashboard.png`, `*_report.html` ve `*.gpx`.
`examples/` klasöründe çıktılarıyla birlikte iki hazır uçuş var: `sample_flight` (sorunsuz bir tarama uçuşu) ve
`risky_flight` (irtifa, pil, uzaklık ve alçalma uyarıları veren bir uçuş).

### Kendi kaydını kullanmak

Gerekli sütunlar **zaman, enlem, boylam ve irtifa**. Hız, pil, uydu ve yön varsa onlar da kullanılıyor.

- **DJI:** Uçuş kaydını Airdata ya da PhantomHelp gibi bir kayıt görüntüleme sitesiyle CSV'ye çevir; bu sitelerin
  sütun adları zaten tanınıyor.
- **ArduPilot / PX4:** Telemetri kaydını Mission Planner ya da QGroundControl'den CSV olarak dışa aktar.
- **Kendi Arduino / ESP32 projen:** `time,lat,lon,alt,battery_percent` başlıklarıyla bir CSV yazman yeterli.
  Türkçe başlıklar (`zaman,enlem,boylam,irtifa,pil_yuzde`) da tanınıyor.

Bir sütun tanınmazsa program bulabildiklerini yazıyor. Adı `drone_telemetry/reader.py` içindeki
`COLUMN_ALIASES` listesine eklemen yeterli.

### Uyarı sınırları hakkında

Varsayılan sınırlar (120 m irtifa, 500 m uzaklık, %25 pil, 8 uydu, 3 m/s alçalma) **örnek değerler**. Yasal
sınırlar İHA sınıfına, lisans kategorine ve uçtuğun bölgeye göre değişiyor; uçmadan önce SHGM'nin güncel İHA
talimatını kontrol et ve sınırları ona göre ayarla.

## Zorlandığım kısımlar

- **Her uygulama sütunlarına farklı ad veriyor.** Her uygulama için ayrı bir okuyucu yazmak yerine, bilinen
  adların bir listesini birkaç ortak ada eşledim. Yeni bir uygulamayı desteklemek genelde tek satır.
- **GPS gürültüsü.** Ham GPS noktalarından hesaplanan hız sürekli zıplıyor; bu yüzden kısa bir hareketli
  ortalamadan geçiyor, 2 saniyeden kısa uçuş fazları da komşularına katılıyor.
- **Üç yüz değil, tek uyarı.** Bir dakika boyunca aşılan bir sınır, yoksa her örnekte bir uyarı üretirdi. Artık
  her kural sadece ilk aşıldığı anı bildiriyor.

Formüller (haversine mesafe, yerel koordinatlar, pil tahmini, faz kuralları) [docs/calculations.md](docs/calculations.md)
dosyasında anlatılıyor.

## Testler

```bash
pip install pytest
python -m pytest -v
```

13 test; mesafe hesaplarını, sütun eşlemeyi, birim dönüşümlerini, özeti, uyarıları, fazları ve üretilen dosyaları
kontrol ediyor. Bu depodaki örnekler gerçek bir uçuştan değil, yerleşik örnek uçuş üreticisinden geliyor.

## Sırada ne var?

Gerilim eğrisinden hücre sağlığı tahmini, birçok uçuşu birleştiren bir uçuş defteri (toplam saat, pil döngüsü),
farklı yönlerdeki yer hızından rüzgâr tahmini ve Folium ile etkileşimli bir harita.

---
*Bu bir öğrenme projesi. Claude adlı yapay zekâ asistanıyla birlikte yazdım ve her parçanın nasıl çalıştığını
öğrenmek için kullanıyorum.*
