-- Her hattın her günü ve her saati bir satır. Paneldeki bütün yolculuk sayıları bu tablodan gelir.
-- Satırlar hatta göre sıralı yazılır: tek bir hattı soran sorgu dosyanın yalnızca o parçasını okur.
select hat, gun, saat, sum(yolculuk)::bigint as yolculuk
from {{ ref('gecisler') }}
group by all
order by hat, gun, saat
