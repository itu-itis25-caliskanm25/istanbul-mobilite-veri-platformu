-- Hat boyutu: her hat bir satır. Kaynaktaki kod ve büyük harfli güzergah yerine okunur adlar.
select h.hat,
       coalesce(a.kisa_ad, h.hat)                    as kisa_ad,
       coalesce(a.guzergah, h.hat)                   as guzergah,
       coalesce(a.tur, 'Otobüs ve metrobüs')         as tur,
       coalesce(a.alt_tur, 'Otobüs')                 as alt_tur,
       min(h.gun)                                    as ilk_gun,
       max(h.gun)                                    as son_gun,
       sum(h.yolculuk)::bigint                       as yolculuk
from {{ ref('hat_saatlik') }} h
left join read_csv('{{ var("adlar", "panel/dbt/adlar") }}/hat_adlari.csv', header = true, all_varchar = true) a using (hat)
group by all
order by yolculuk desc
