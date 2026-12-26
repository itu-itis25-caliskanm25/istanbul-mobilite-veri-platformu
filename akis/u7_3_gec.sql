-- Uygulama 3 | Geç gelen ve iki kez gelen geçişler
-- Çalıştırmak için komut terminalinde: bash oturumlar/07/akis.sh akis/u7_3_gec.sql
--
-- TAKSIM-2 turnikesinin bağlantısı 08.06-08.09 arasında koptu; bu geçişler Kafka'ya 08.24'te geldi.
-- SISLI-3 turnikesi aynı dakikalardaki geçişleri ağ hatası yüzünden iki kez gönderdi.
-- ① Aynı olay_id bir kez sayılsın: SELECT'ten sonra tek kelime.
-- ② Bekleme süresi, dakika: önce 5, sonra 15 yazıp iki kez çalıştırın.
-- ③ Son çalıştırma: ①'e yazdığınız kelimeyi silin, bekleme 15 dakika kalsın.
SELECT window(zaman, '5 minutes').start AS pencere,
       durak,
       count(*) AS gecis
FROM (SELECT ___ olay_id, durak, zaman
      FROM gecisler WATERMARK zaman DELAY OF INTERVAL ___ MINUTES)
WHERE durak IN ('TAKSIM', 'SISLI')
GROUP BY window(zaman, '5 minutes'), durak;
