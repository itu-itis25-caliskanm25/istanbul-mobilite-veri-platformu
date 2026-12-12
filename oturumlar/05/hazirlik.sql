.pager off
-- Oturum 5 | Hazırlık
-- Bu dosyayı oturumlar/05/hazirlik.sh çalıştırır; DuckDB'de elle çalıştırılmaz.
-- Bugünün dbt modelleri iki bronze tablosunu okur: toplu ulaşım ve trafik. Tablolar doğruysa dosya hiçbir şeyi
-- değiştirmez ve birkaç saniyede biter. Eksik ya da farklı bir tabloyu dosyalardan yeniden kurar; bu durumda bir iki
-- dakika sürer. Silver ve gold tablolarını bugün dbt kurar.

-- 1. Toplu ulaşım bronze tablosu: yoksa ay partition'ıyla ve Ocak dosyasıyla kurulur
CREATE TABLE IF NOT EXISTS lake.bronze.toplu_ulasim
PARTITIONED BY (month(transition_date)) AS
SELECT * EXCLUDE (filename),
       parse_filename(filename) AS _kaynak_dosya,
       now() AS _yukleme_zamani
FROM read_csv('veri/toplu_ulasim_2024_01.csv.gz', filename = true);

-- 2. Ocak dosyası toplu ulaşım bronze tablosunda tam bir kez bulunur
BEGIN TRANSACTION;
DELETE FROM lake.bronze.toplu_ulasim
WHERE _kaynak_dosya = 'toplu_ulasim_2024_01.csv.gz'
  AND (SELECT count(*) FROM lake.bronze.toplu_ulasim
       WHERE _kaynak_dosya = 'toplu_ulasim_2024_01.csv.gz') <> 17283355;
INSERT INTO lake.bronze.toplu_ulasim
SELECT * EXCLUDE (filename), parse_filename(filename), now()
FROM read_csv('veri/toplu_ulasim_2024_01.csv.gz', filename = true)
WHERE NOT EXISTS (SELECT 1 FROM lake.bronze.toplu_ulasim
                  WHERE _kaynak_dosya = 'toplu_ulasim_2024_01.csv.gz');
COMMIT;

-- 3. Şubat dosyası toplu ulaşım bronze tablosunda tam bir kez bulunur
BEGIN TRANSACTION;
DELETE FROM lake.bronze.toplu_ulasim
WHERE _kaynak_dosya = 'toplu_ulasim_2024_02.csv.gz'
  AND (SELECT count(*) FROM lake.bronze.toplu_ulasim
       WHERE _kaynak_dosya = 'toplu_ulasim_2024_02.csv.gz') <> 16958106;
INSERT INTO lake.bronze.toplu_ulasim
SELECT * EXCLUDE (filename), parse_filename(filename), now()
FROM read_csv('veri/toplu_ulasim_2024_02.csv.gz', filename = true)
WHERE NOT EXISTS (SELECT 1 FROM lake.bronze.toplu_ulasim
                  WHERE _kaynak_dosya = 'toplu_ulasim_2024_02.csv.gz');
COMMIT;

-- 4. Trafik bronze tablosu: yoksa Oturum 2 ödevindeki gibi kurulur
CREATE TABLE IF NOT EXISTS lake.bronze.trafik
PARTITIONED BY (month(DATE_TIME)) AS
SELECT * EXCLUDE (filename),
       parse_filename(filename) AS _kaynak_dosya,
       now() AS _yukleme_zamani
FROM read_csv('veri/trafik_2024_01.csv.gz', filename = true);

-- 5. Ocak dosyası trafik bronze tablosunda tam bir kez bulunur
BEGIN TRANSACTION;
DELETE FROM lake.bronze.trafik
WHERE _kaynak_dosya = 'trafik_2024_01.csv.gz'
  AND (SELECT count(*) FROM lake.bronze.trafik
       WHERE _kaynak_dosya = 'trafik_2024_01.csv.gz') <> 957453;
INSERT INTO lake.bronze.trafik
SELECT * EXCLUDE (filename), parse_filename(filename), now()
FROM read_csv('veri/trafik_2024_01.csv.gz', filename = true)
WHERE NOT EXISTS (SELECT 1 FROM lake.bronze.trafik
                  WHERE _kaynak_dosya = 'trafik_2024_01.csv.gz');
COMMIT;

-- 6. Sonuç: tek satır
SELECT CASE
         WHEN (SELECT count(*) FROM lake.bronze.toplu_ulasim) = 34241461
          AND (SELECT count(*) FROM lake.bronze.trafik WHERE _kaynak_dosya = 'trafik_2024_01.csv.gz') = 957453
         THEN 'TAMAM'
         ELSE 'EKSİK'
       END AS durum;
