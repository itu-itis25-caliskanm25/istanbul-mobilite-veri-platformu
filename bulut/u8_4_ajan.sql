-- Uygulama 4 | AI Ajanının Sorguları
-- İlk iki sorgu, ajanın iki soruya yazdığı cevaplar; ikisi de eğitim için hazırlandı.
-- Kendi kimliğinizle, DuckDB terminalinde: .read bulut/u8_4_ajan.sql
-- Ajanın kimliğiyle, komut terminalinde:  bash oturumlar/08/ajan.sh bulut/u8_4_ajan.sql

-- Soru 1, operasyon merkezi: "Şişli'den 08.00-08.30 arasında kaç geçiş oldu?"
SELECT count(*) AS gecis FROM lake.bronze.kart_gecis WHERE durak = 'SISLI';

-- Soru 2, bir kullanıcı: "Taksim'den engelli kartıyla kimler geçti?"
SELECT kart_no, zaman FROM lake.bronze.kart_gecis WHERE durak = 'TAKSIM' AND kart_turu = 'ENGELLI';

-- ① Soru 1'in cevabı, gold tablosundan
SELECT sum(gecis) AS gecis FROM ___ WHERE durak = 'SISLI';
