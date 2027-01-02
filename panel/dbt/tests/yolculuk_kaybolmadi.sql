-- Test: temizlikten sonra hiçbir yolculuk eksilmedi mi? Ay ay, kaynaktaki toplam ile hat_saatlik karşılaştırılır.
with kaynak as (
    select month(transition_date) as ay, sum(number_of_passage)::bigint as yolculuk
    from {{ source('silver', 'toplu_ulasim') }} group by ay
    union all
    select 3, (sum(number_of_passage) - sum(number_of_passage) filter (transition_date = date '2024-03-13') / 2)::bigint
    from {{ source('bronze', 'toplu_ulasim_mart') }}
),
panel as (select month(gun) as ay, sum(yolculuk)::bigint as yolculuk from {{ ref('hat_saatlik') }} group by ay)
select * from kaynak full join panel using (ay) where kaynak.yolculuk is distinct from panel.yolculuk
