-- Hat başına toplam yolcu
select hat, sum(yolcu_sayisi) as toplam_yolcu
from {{ ref('hat_gunluk_ornek') }}
group by hat
