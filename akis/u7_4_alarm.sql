-- Uygulama 4 | Alarm tablosu
-- Çalıştırmak için komut terminalinde: bash oturumlar/07/akis.sh akis/u7_4_alarm.sql
--
-- Bu sorguyu bir AI asistanı yazdı (hazırlanmış örnek). Asistana verilen istek:
--   "Bir istasyonda 5 dakikada 700 ve üstü geçiş olursa o pencereyi lake.gold.durak_alarm
--    tablosuna yaz. Aynı geçiş iki kez sayılmasın."
-- Sorguyu olduğu gibi çalıştırın ve sonucu okuyun.
INSERT INTO lake.gold.durak_alarm
SELECT window(zaman, '5 minutes').start AS pencere,
       durak,
       count(*) AS gecis
FROM (SELECT DISTINCT olay_id, durak, zaman
      FROM gecisler)
GROUP BY window(zaman, '5 minutes'), durak
HAVING count(*) >= 700;
