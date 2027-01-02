-- Üç ayın temiz geçişleri: gün, saat, hat ve istasyon. Ocak ve Şubat silver.toplu_ulasim tablosundan, sonradan eklenen
-- Mart bronze'dan gelir. İki iş burada yapılır: hat adındaki bozuk harfler onarılır ve dosyada iki kez bulunan günün
-- toplamı ikiye bölünür. Hatların ve istasyonların gold tabloları bu tablodan kurulur.
{{ config(schema='silver') }}

select transition_date                      as gun,
       transition_hour::integer             as saat,
       {{ hat_adi('line_name') }}           as hat,
       station_poi_desc_cd                  as kaynak_istasyon,
       sum(number_of_passage)::bigint       as yolculuk
from {{ source('silver', 'toplu_ulasim') }}
group by all

union all

select gun, saat, hat, kaynak_istasyon,
       case when gun = date '2024-03-13' then yolculuk // 2 else yolculuk end as yolculuk    -- 13 Mart dosyada iki kez var
from (
    select transition_date                  as gun,
           transition_hour::integer         as saat,
           {{ hat_adi('line_name') }}       as hat,
           station_poi_desc_cd              as kaynak_istasyon,
           sum(number_of_passage)::bigint   as yolculuk
    from {{ source('bronze', 'toplu_ulasim_mart') }}
    group by all
)
