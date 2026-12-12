-- Günlük hat tablosu: her gün ve her hat için bir satır.
-- Geçen pazartesi bu tablo iki ifadeyle kurulmuştu: Ocak için CREATE TABLE, Şubat için INSERT. Model tek bir SELECT.
-- ::bigint: sum DuckDB'de çok büyük tamsayı (HUGEINT) verir; gold.yml'deki sözleşme bu iki kolon için BIGINT ister.
SELECT transition_date AS gun, line_name AS hat,
       sum(number_of_passage)::bigint AS yolculuk,
       sum(number_of_passenger)::bigint AS yolcu
FROM {{ ref('toplu_ulasim') }}
GROUP BY transition_date, line_name
