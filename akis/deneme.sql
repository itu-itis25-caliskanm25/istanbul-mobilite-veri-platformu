-- Deneme dosyası | İleri görevlerin sorgularını buraya yapıştırıp çalıştırın:
-- bash oturumlar/07/akis.sh akis/deneme.sql
SELECT durak, count(*) AS gecis
FROM gecisler
GROUP BY durak;
