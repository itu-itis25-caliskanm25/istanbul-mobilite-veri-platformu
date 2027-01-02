-- Oturum 10 | Sıfırlama: panelin üretim ve geliştirme tabloları silinir. hazirlik.sh sifirla çalıştırır.
-- Panelin okuduğu aylık tablolar (toplu ulaşım, trafik, köprülerin saatlik özeti) yerinde kalır.
CREATE SCHEMA IF NOT EXISTS lake.dev_gold;
DROP TABLE IF EXISTS lake.dev_gold.yolculuk_gunluk;
DROP TABLE IF EXISTS lake.gold.yolculuk_gunluk;
DROP TABLE IF EXISTS lake.gold.hat_saatlik;
DROP TABLE IF EXISTS lake.gold.hatlar;
DROP TABLE IF EXISTS lake.gold.istasyon_saatlik;
DROP TABLE IF EXISTS lake.gold.trafik_noktalari;
DROP TABLE IF EXISTS lake.gold.gunler;
DROP TABLE IF EXISTS lake.silver.gecisler;
SELECT 'TAMAM';
