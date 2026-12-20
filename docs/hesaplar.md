# Kullanılan Hesaplar

## İki GPS noktası arası mesafe (haversine)

Dünya küre kabul edilir (R = 6 371 km):

```
a = sin²(Δφ/2) + cos φ1 · cos φ2 · sin²(Δλ/2)
d = 2R · arcsin(√a)
```
φ enlem, λ boylam (radyan). Birkaç km'lik drone uçuşlarında hata santimetre düzeyindedir.

Kontrol: 1° enlem farkı ≈ 111.2 km (testlerde doğrulanır).

## Yerel koordinat (metre)

Rota çizimi için her nokta kalkış noktasına göre (doğu, kuzey) metreye çevrilir:
- kuzey = aynı boylamda, enlem farkının haversine mesafesi
- doğu = aynı enlemde, boylam farkının haversine mesafesi

## Hız

Kayıtta hız sütunu yoksa ardışık iki noktadan hesaplanır:
```
v_yatay = mesafe / Δt        v_dikey = Δirtifa / Δt
```
GPS gürültüsünü azaltmak için 3 örneklik hareketli ortalama uygulanır.

## Pil

```
tüketim (%/dk) = (pil_başlangıç − pil_bitiş) / süre_dk
tam pille süre (dk) = 100 / tüketim
```
Bu tahmin uçuşun temposuna bağlıdır: rüzgârlı havada ve hızlı uçuşta süre kısalır.

## Faz tespiti

| Koşul | Faz |
|---|---|
| irtifa < 1 m | Yerde |
| dikey hız > 0.5 m/s | Tırmanma |
| dikey hız < −0.5 m/s | Alçalma |
| yatay hız > 1.5 m/s | Seyir |
| diğer | Askıda |

2 saniyeden kısa parçalar komşu faza katılır (gürültüden doğan kısa geçişleri yok saymak için).

## Neden hızlı dikey alçalma uyarısı?

Çok pervaneli İHA'lar kendi pervane rüzgârının içine hızla dikey alçalınca kaldırma kaybedebilir
("vortex ring state"). Bu yüzden dikey alçalma hızını sınırlamak ya da alçalırken yatay hareket etmek önerilir.
