.pager off
-- Uygulama 1'in kontrolü. DuckDB'de: .read oturumlar/05/u5_1_kontrol.sql
-- Saat sayısı 24 olmalı. Modelin toplamı fact tablosunun toplamına eşit olmalı: ikisi de aynı silver tablosunu okur.
SELECT (SELECT count(*) FROM lake.gold.saatlik_yolculuk) AS saat_sayisi,
       (SELECT sum(yolculuk) FROM lake.gold.saatlik_yolculuk) AS saatlik_toplam,
       (SELECT sum(yolculuk) FROM lake.gold.fact_hat_gunluk) AS fact_toplam;

-- En yoğun üç saat
SELECT saat, yolculuk FROM lake.gold.saatlik_yolculuk ORDER BY yolculuk DESC LIMIT 3;
