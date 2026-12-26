-- Uygulama 3 | Kart Türüne Göre Durak Yoğunluğu
-- Çalıştırmak için DuckDB terminalinde: .read bulut/u8_3_kart_turu.sql
-- Analiz ekibi sabah 08.00-08.30 arasında her durakta hangi kart türüyle kaç geçiş olduğunu istiyor. Tablo gold
-- katmanına yazılıyor; AI ajanı da bu katmanı okuyor. Tabloda kişisel veri olmamalı.
--
-- ① Aynı olay iki kez gelmişse bir kez sayılır: tekrarsız sayılacak kolon hangisi?
-- ② 5'ten az geçişi olan gruplar tabloya girmez.

DROP TABLE IF EXISTS lake.gold.durak_kart_turu;

CREATE TABLE lake.gold.durak_kart_turu AS
SELECT durak, kart_turu, count(DISTINCT ___) AS gecis                                          -- ①
FROM lake.bronze.kart_gecis
GROUP BY durak, kart_turu
HAVING ___;                                                                                     -- ②

-- Denetim: tablonun satır sayısı, en küçük grubu ve toplam geçişi
SELECT count(*) AS satir, min(gecis) AS en_kucuk_grup, sum(gecis) AS toplam_gecis
FROM lake.gold.durak_kart_turu;
