-- Projede kullanılan SQL sorguları.
-- Her sorgu kısa ve tek bir iş yapıyor. Python tarafı (src/veri.py) bu dosyayı okuyup
-- "-- name: ..." satırlarına göre sorguları ayırıyor.

-- name: tum_satislar
SELECT tarih, urun, fiyat, adet, hafta_sonu
FROM satislar;

-- name: urun_ozeti
SELECT urun,
       ROUND(AVG(fiyat)) AS ortalama_fiyat,
       ROUND(AVG(adet))  AS gunluk_ortalama_adet
FROM satislar
GROUP BY urun;

-- name: aylik_ciro
SELECT SUBSTR(tarih, 1, 7) AS ay,
       SUM(fiyat * adet)   AS ciro
FROM satislar
GROUP BY ay
ORDER BY ay;

-- name: urunler
SELECT urun, temel_fiyat, birim_maliyet
FROM urunler;

-- name: sabit_giderler
SELECT gider, aylik_tutar
FROM sabit_giderler;

-- name: calisanlar
SELECT calisan_sayisi, aylik_maliyet, gunluk_kapasite
FROM calisanlar;
