-- Hat başına kayıtlı gün sayısı
select hat, sum(gun) as gun_sayisi
from {{ ref('hat_gunluk_ornek') }}
group by hat
