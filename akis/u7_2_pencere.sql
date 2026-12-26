-- Uygulama 2 | Taksim'in 5 dakikalık pencereleri
-- Çalıştırmak için komut terminalinde: bash oturumlar/07/akis.sh akis/u7_2_pencere.sql
--
-- gecisler görünümünde her satır bir turnike geçişi. İki zaman kolonu var:
--   zaman         geçişin turnikede olduğu an (olay zamanı)
--   gelis_zamani  olayın Kafka'ya geldiği an
-- ① İki boşluğa da aynı kolon yazılır. Önce zaman yazıp çalıştırın, sonra gelis_zamani yazıp
--   bir kez daha çalıştırın ve iki sonucu karşılaştırın.
SELECT window(___, '5 minutes').start AS pencere,
       durak,
       count(*) AS gecis
FROM gecisler
WHERE durak = 'TAKSIM'
GROUP BY window(___, '5 minutes'), durak;
