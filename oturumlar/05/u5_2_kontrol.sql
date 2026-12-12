.pager off
-- Uygulama 2'nin kontrolü. Her geceden sonra DuckDB'de: .read oturumlar/05/u5_2_kontrol.sql
-- Tablodaki satır ve araç sayısı, en son çekim ve tablonun snapshot sayısı
SELECT count(*) AS satir, sum(NUMBER_OF_VEHICLES) AS arac, max(_cekim_zamani) AS son_cekim,
       (SELECT count(*) FROM iceberg_snapshots('lake.silver.trafik_api')) AS snapshot
FROM lake.silver.trafik_api;

-- Satırlar hangi çekimden geliyor: her ölçüm gününün satırları çekim zamanına göre
SELECT DATE_TIME::DATE AS gun, _cekim_zamani, count(*) AS satir
FROM lake.silver.trafik_api
GROUP BY ALL
ORDER BY ALL;

-- Geç gelen ölçüm: sxk3xe sensörünün 1 Şubat 21.00 ölçümü. İlk çekimde 605 araç, ikinci çekimde 757.
SELECT DATE_TIME, GEOHASH, NUMBER_OF_VEHICLES AS arac, _cekim_zamani
FROM lake.silver.trafik_api
WHERE GEOHASH = 'sxk3xe' AND DATE_TIME = TIMESTAMP '2024-02-01 21:00:00';
