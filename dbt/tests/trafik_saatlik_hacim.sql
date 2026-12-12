-- Hacim bandı: API'den gelen her ölçüm saati 2.200 ile 2.500 arasında kayıt taşır.
-- Test bandın dışında kalan saatleri döndürür. Geç gelen saatler ertesi gecenin çekimiyle tamamlandığı için
-- test uyarı verir, pipeline'ı durdurmaz.
{{ config(severity='warn') }}

select DATE_TIME, count(*) as kayit
from {{ ref('trafik_api') }}
group by DATE_TIME
having count(*) not between 2200 and 2500
