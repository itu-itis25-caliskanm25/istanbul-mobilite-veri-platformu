-- Uygulama 2 | Projenin Aylık Faturası
-- Çalıştırmak için DuckDB terminalinde: .read bulut/u8_2_fatura.sql
-- Fiyatlar: AWS'nin Frankfurt bölgesindeki taahhütsüz (on-demand) liste fiyatları, Aralık 2026.
-- Kur: 1 dolar = 51,2 TL (11 Aralık 2026).
-- ① Kafka ve alarm işi aynı sunucuda, 7/24 açık. AWS bir ayı 730 saat sayar.
-- ② Sunucu yalnızca metro çalışırken açık kalsın: pazartesi-perşembe ve pazar 06.00-24.00, günde 18 saat;
--    cuma ve cumartesi 24 saat, çünkü o iki günün seferleri ertesi sabah 06.00'ya kadar sürer.
--    Bir haftanın saatini çarpımlarla yazın; bir ay 52 / 12 hafta.

WITH olay AS (
    -- Bir kart olayının diskte kapladığı yer: lab'daki tablonun dosya boyutu bölü satır sayısı
    SELECT summary['total-files-size']::DOUBLE / summary['total-records']::DOUBLE AS bayt
    FROM iceberg_snapshots('lake.bronze.kart_gecis')
    ORDER BY sequence_number DESC
    LIMIT 1
),
kalem AS (
    -- Depolama: İstanbul'da hafta içi bir günde 7-8 milyon yolculuk yapılıyor; bir yılda 8 milyon x 365 olay
    SELECT 'Depolama: bir yılın kart olayları' AS kalem, 8e6 * 365 * bayt / 1e9 AS miktar, 'GB-ay' AS birim,
           0.0245 AS dolar
    FROM olay
    UNION ALL
    SELECT 'Hesaplama: Kafka ve alarm sunucusu', ___, 'saat', 0.1207                          -- ①
    UNION ALL
    SELECT 'Hesaplama: gece rapor işi, günde 1 saat', 30, 'saat', 0.1207
    UNION ALL
    -- Veri çıkışı: ayda ilk 100 GB ücretsiz
    SELECT 'Veri çıkışı: rapor ve alarm ekranı', 20, 'GB', 0
)
SELECT kalem, round(miktar)::INTEGER AS miktar, birim,
       round(miktar * dolar * 51.2)::INTEGER AS aylik_tl,
       round(100 * miktar * dolar / sum(miktar * dolar) OVER (), 1) AS yuzde
FROM kalem
ORDER BY aylik_tl DESC;

-- Metro saatlerinde açık sunucu
SELECT round(___)::INTEGER AS aylik_saat,                                                                -- ②
       round(aylik_saat * 0.1207 * 51.2)::INTEGER AS aylik_tl,
       round(730 * 0.1207 * 51.2)::INTEGER - aylik_tl AS tasarruf_tl;
