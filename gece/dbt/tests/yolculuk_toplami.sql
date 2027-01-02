-- Test: gold tablosundaki günlük yolculuk, silver'daki günlük yolculukla aynı mı?
-- Tekil test, hatalı satırları döndüren bir SELECT'tir. Satır dönerse test başarısız olur ve denetim durur.
with silver_toplam as (
    select transition_date as gun, sum(number_of_passage)::bigint as silver_yolculuk
    from {{ ref('toplu_gece') }}
    group by gun
),
gold_toplam as (
    select gun, sum(yolculuk)::bigint as gold_yolculuk
    from {{ ref('yolculuk_gunluk') }}
    group by gun
)
select gun, gold_yolculuk, silver_yolculuk
from silver_toplam
full join gold_toplam using (gun)
where gold_yolculuk is distinct from silver_yolculuk
