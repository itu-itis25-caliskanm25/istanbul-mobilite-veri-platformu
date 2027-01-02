-- Raylı sistem istasyonları: her istasyonun her günü ve her saati. Kaynak her girişi ayrı adla yazar (ŞİŞLİ 2 KUZEY);
-- istasyon_adlari.csv bir istasyonun bütün girişlerini tek adda toplar.
select g.hat, a.istasyon, g.gun, g.saat, sum(g.yolculuk)::bigint as yolculuk
from {{ ref('gecisler') }} g
join read_csv('{{ var("adlar", "panel/dbt/adlar") }}/istasyon_adlari.csv', header = true, all_varchar = true) a
  on a.hat = g.hat and a.kaynak_adi = g.kaynak_istasyon
group by all
order by hat, istasyon, gun, saat
