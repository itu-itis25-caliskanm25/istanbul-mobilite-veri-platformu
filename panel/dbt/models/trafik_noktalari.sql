-- Trafik haritası: her nokta, gün türü ve saat için ortadaki (medyan) araç sayısı ve hız. Ortalama yerine medyan:
-- kaynağın çok az ya da çok fazla ölçüm yazdığı birkaç gün sonucu değiştirmez.
select t.GEOHASH                                           as nokta,
       round(any_value(t.LATITUDE), 4)                     as enlem,
       round(any_value(t.LONGITUDE), 4)                    as boylam,
       case when g.gun_turu = 'Hafta içi' then 'Hafta içi' else 'Hafta sonu' end as gun_turu,
       hour(t.DATE_TIME)::integer                          as saat,
       round(median(t.NUMBER_OF_VEHICLES))::integer        as arac,
       round(median(t.AVERAGE_SPEED))::integer             as hiz,
       count(*)::integer                                   as olcum
from {{ source('bronze', 'trafik') }} t
join {{ ref('gunler') }} g on g.gun = t.DATE_TIME::date
where not g.resmi_tatil
group by all
order by nokta, gun_turu, saat
