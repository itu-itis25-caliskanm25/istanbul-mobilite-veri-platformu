-- Oturum 6 | Ödev: bir hafta önceyle karşılaştırma
-- Bu dosyayı siz dolduruyorsunuz. Çalıştırma, terminalde depo kökünden:
--   bash oturumlar/06/spark.sh -f spark/kopru_haftalik.sql
-- Dosya kendi başına çalışır: ikinci kez çalıştığında aynı tabloyu verir.

-- Adım 1. lake.gold.kopru_haftalik tablosu
-- Kaynak: lake.gold.kopru_saatlik. Her köprü, gün ve saat için bir satır. Kolonlar:
--   kopru, tarih, saat, ort_arac  kaynak tablodaki gibi
--   gecen_hafta                   aynı köprüde, 7 gün önce, aynı saatteki ort_arac
--   fark                          ort_arac - gecen_hafta, bir ondalıkla
-- 7 gün önceki satırı olmayan satırlar tabloya girmez.
CREATE OR REPLACE TABLE lake.gold.kopru_haftalik
USING iceberg
AS
SELECT
    b.kopru,
    b.tarih,
    b.saat,
    b.ort_arac,
    g.ort_arac AS gecen_hafta,
    ROUND(b.ort_arac - g.ort_arac, 1) AS fark
FROM lake.gold.kopru_saatlik b
JOIN lake.gold.kopru_saatlik g
    ON b.kopru = g.kopru
    AND b.saat = g.saat
    AND g.tarih = DATE_SUB(b.tarih, 7);

-- Adım 2. Bakım ekibinin sorusu: gece 03.00'te trafiği haftadan haftaya en çok oynayan köprü
-- Her köprü için saat 3 satırlarında fark'ın mutlak değerinin ortalaması (abs), büyükten küçüğe.
SELECT
    kopru,
    ROUND(AVG(ABS(fark)), 1) AS ort_oynama
FROM lake.gold.kopru_haftalik
WHERE saat = 3
GROUP BY kopru
ORDER BY ort_oynama DESC;

-- Performans notu. Her sorunun altındaki Cevap satırını doldurun; satırlar -- ile başlar.
-- 1. Spark Adım 1'deki join için hangi stratejiyi seçti? Planın hangi satırında gördünüz, neden bu stratejiyi seçti?
-- Cevap: Spark BroadcastHashJoin yöntemini seçmiştir.
-- lake.gold.kopru_saatlik tablosu yalnızca 1 dosyadan
-- ve 207.0 KB veriden oluşmaktadır. Tablo küçük olduğu
-- için Spark bir tarafı belleğe broadcast ederek JOIN
-- işlemini gerçekleştirmiştir.
-- 2. lake.gold.kopru_haftalik kaç dosyadan oluşuyor? Bu tabloya partition ekler miydiniz? Neden?
-- Cevap: lake.gold.kopru_haftalik tablosu 1 dosyadan
-- oluşmaktadır ve ortalama dosya boyutu 261.0 KB'dır.
-- Partition eklemem çünkü tablo küçük ve tek dosyada
-- tutulmaktadır. Partition eklemek gereksiz küçük
-- dosyalar ve ek yönetim maliyeti oluşturabilir.
-- 3. Adım 2'nin sonucuna göre bakım ekibi geçen haftanın gece trafiğine hangi köprüde en az güvenebilir?
-- Cevap: Yavuz Sultan Selim Köprüsü. Saat 03.00'te
-- haftalık ortalama mutlak trafik değişimi 13.1 ile
-- en yüksektir. Bu nedenle geçen haftanın gece trafiği
-- verisine en az bu köprüde güvenilebilir.
