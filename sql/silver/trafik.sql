.pager off

-- =========================================================
-- Oturum 4 Ödevi: Silver Trafik
-- =========================================================

-- ADIM 1: Şubat API JSON dosyalarının tipli görünümü
CREATE OR REPLACE VIEW trafik_api AS
SELECT
    r.DATE_TIME::TIMESTAMP AS DATE_TIME,
    r.GEOHASH::VARCHAR AS GEOHASH,
    r.LATITUDE::DOUBLE AS LATITUDE,
    r.LONGITUDE::DOUBLE AS LONGITUDE,
    r.MINIMUM_SPEED::BIGINT AS MINIMUM_SPEED,
    r.MAXIMUM_SPEED::BIGINT AS MAXIMUM_SPEED,
    r.AVERAGE_SPEED::BIGINT AS AVERAGE_SPEED,
    r.NUMBER_OF_VEHICLES::BIGINT AS NUMBER_OF_VEHICLES,
    parse_filename(filename) AS _kaynak_dosya,
    strptime(
        left(parse_filename(filename), 16),
        '%Y-%m-%dT%H-%M'
    ) AS _cekim_zamani
FROM (
    SELECT unnest(result.records) AS r, filename
    FROM read_json(
        'veri/api/trafik_1_subat/*.json',
        filename = true
    )

    UNION ALL

    SELECT unnest(result.records) AS r, filename
    FROM read_json(
        'veri/api/trafik_2_subat/*.json',
        filename = true
    )
);


-- ADIM 2: Silver trafik tablosunu oluştur
CREATE TABLE IF NOT EXISTS lake.silver.trafik (
    DATE_TIME TIMESTAMP,
    GEOHASH VARCHAR,
    LATITUDE DOUBLE,
    LONGITUDE DOUBLE,
    MINIMUM_SPEED BIGINT,
    MAXIMUM_SPEED BIGINT,
    AVERAGE_SPEED BIGINT,
    NUMBER_OF_VEHICLES BIGINT,
    _kaynak_dosya VARCHAR,
    _cekim_zamani TIMESTAMP
)
PARTITIONED BY (month(DATE_TIME));


-- ADIM 3: Ocak Bronze verisini Silver tablosuna aktar
MERGE INTO lake.silver.trafik AS h
USING (
    SELECT
        DATE_TIME,
        GEOHASH,
        LATITUDE,
        LONGITUDE,
        MINIMUM_SPEED,
        MAXIMUM_SPEED,
        AVERAGE_SPEED,
        NUMBER_OF_VEHICLES,
        _kaynak_dosya,
        _yukleme_zamani::TIMESTAMP AS _cekim_zamani
    FROM lake.bronze.trafik
    WHERE _kaynak_dosya = 'trafik_2024_01.csv.gz'
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY DATE_TIME, GEOHASH
        ORDER BY _yukleme_zamani DESC
    ) = 1
) AS k
ON h.DATE_TIME = k.DATE_TIME
AND h.GEOHASH = k.GEOHASH

WHEN MATCHED AND k._cekim_zamani > h._cekim_zamani
    THEN UPDATE BY NAME

WHEN NOT MATCHED
    THEN INSERT BY NAME;


-- ADIM 4: Şubat API kayıtlarını Silver tablosuyla birleştir
MERGE INTO lake.silver.trafik AS h
USING (
    SELECT *
    FROM trafik_api
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY DATE_TIME, GEOHASH
        ORDER BY _cekim_zamani DESC
    ) = 1
) AS k
ON h.DATE_TIME = k.DATE_TIME
AND h.GEOHASH = k.GEOHASH

WHEN MATCHED AND k._cekim_zamani > h._cekim_zamani
    THEN UPDATE BY NAME

WHEN NOT MATCHED
    THEN INSERT BY NAME;


-- ADIM 5: Günlük satır ve araç sayısı kontrolü
SELECT
    CAST(DATE_TIME AS DATE) AS gun,
    COUNT(*) AS satir_sayisi,
    SUM(NUMBER_OF_VEHICLES) AS toplam_arac
FROM lake.silver.trafik
WHERE DATE_TIME >= TIMESTAMP '2024-01-01 00:00:00'
  AND DATE_TIME <  TIMESTAMP '2024-03-01 00:00:00'
GROUP BY CAST(DATE_TIME AS DATE)
ORDER BY gun;


-- Silver tablosundaki toplam kayıt sayısı
SELECT
    COUNT(*) AS toplam_satir,
    SUM(NUMBER_OF_VEHICLES) AS toplam_arac
FROM lake.silver.trafik;


-- Iceberg snapshot sayısı
SELECT
    COUNT(*) AS snapshot_sayisi
FROM iceberg_snapshots('lake.silver.trafik');