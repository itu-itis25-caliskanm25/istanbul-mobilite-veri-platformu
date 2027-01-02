-- Oturum 10 | Hazırlık: yedi gecenin bronze tabloları. hazirlik.sh çalıştırır.
-- Tabloların satır sayısı doğruysa hiçbir şey değişmez. Eksik ya da farklı tablo, oturumlar/09 klasöründeki kayıtlı
-- API yanıtlarından ve portal dosyalarından baştan yazılır.

-- 1. Köprü hücreleri: 26 satır
CREATE TABLE IF NOT EXISTS lake.silver.kopru_hucre AS
SELECT * FROM read_csv('oturumlar/09/kopru_hucre.csv');
BEGIN TRANSACTION;
DELETE FROM lake.silver.kopru_hucre WHERE (SELECT count(*) FROM lake.silver.kopru_hucre) <> 26;
INSERT INTO lake.silver.kopru_hucre
SELECT * FROM read_csv('oturumlar/09/kopru_hucre.csv')
WHERE NOT EXISTS (SELECT 1 FROM lake.silver.kopru_hucre);
COMMIT;

-- 2. Trafik API'sinin yedi gecesi: 4.632 kayıt
CREATE TABLE IF NOT EXISTS lake.bronze.trafik_gece (
    _gece DATE, _dosya VARCHAR, _id BIGINT, DATE_TIME VARCHAR, LATITUDE VARCHAR, LONGITUDE VARCHAR, GEOHASH VARCHAR,
    MINIMUM_SPEED VARCHAR, MAXIMUM_SPEED VARCHAR, AVERAGE_SPEED VARCHAR, NUMBER_OF_VEHICLES VARCHAR);
SET VARIABLE trafik_tam = (SELECT count(*) = 4632 AND count(DISTINCT _gece) = 7 FROM lake.bronze.trafik_gece);
BEGIN TRANSACTION;
DELETE FROM lake.bronze.trafik_gece WHERE NOT getvariable('trafik_tam');
INSERT INTO lake.bronze.trafik_gece
SELECT left(parse_filename(filename), 10)::DATE, parse_filename(filename), r._id, r.DATE_TIME, r.LATITUDE, r.LONGITUDE,
       r.GEOHASH, r.MINIMUM_SPEED, r.MAXIMUM_SPEED, r.AVERAGE_SPEED, r.NUMBER_OF_VEHICLES
FROM (SELECT unnest(result.records) AS r, filename
      FROM read_json('oturumlar/09/api/2024-02-*_sayfa*.json', filename = true))
WHERE NOT getvariable('trafik_tam');
COMMIT;

-- 3. Toplu ulaşım portalının yedi gecesi: 93.087 kayıt
CREATE TABLE IF NOT EXISTS lake.bronze.toplu_gece (
    _gece DATE, _dosya VARCHAR, transition_date DATE, transition_hour INTEGER, road_type VARCHAR, line_name VARCHAR,
    number_of_passage BIGINT, number_of_passenger BIGINT);
SET VARIABLE toplu_tam = (SELECT count(*) = 93087 AND count(DISTINCT _gece) = 7 FROM lake.bronze.toplu_gece);
BEGIN TRANSACTION;
DELETE FROM lake.bronze.toplu_gece WHERE NOT getvariable('toplu_tam');
INSERT INTO lake.bronze.toplu_gece
SELECT left(parse_filename(filename), 10)::DATE, parse_filename(filename), transition_date, transition_hour, road_type,
       line_name, number_of_passage, number_of_passenger
FROM read_csv('oturumlar/09/toplu/2024-02-*_*.csv.gz', filename = true,
              columns = {'transition_date': 'DATE', 'transition_hour': 'INTEGER', 'road_type': 'VARCHAR',
                         'line_name': 'VARCHAR', 'number_of_passage': 'BIGINT', 'number_of_passenger': 'BIGINT'})
WHERE NOT getvariable('toplu_tam');
COMMIT;

SELECT CASE WHEN (SELECT count(*) FROM lake.silver.kopru_hucre) = 26
             AND (SELECT count(*) FROM lake.bronze.trafik_gece) = 4632
             AND (SELECT count(*) FROM lake.bronze.toplu_gece) = 93087
            THEN 'TAMAM' ELSE 'EKSİK' END;
