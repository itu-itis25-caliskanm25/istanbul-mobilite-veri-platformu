-- Panelin yolculuk tablosu: haftanın her günü ve her ulaşım türü için bir satır.
-- Kolonlar: gun, tur (Raylı, Karayolu, Deniz) ve o gün o türle yapılan yolculuk sayısı (yolculuk).
-- Bu modeli bir AI asistanı yazdı. Model hata vermeden çalışıyor; sayının doğru olup olmadığını denetim söylüyor.
--
-- Silver tablosunda iki sayı kolonu var:
--   number_of_passage     yolculuk: turnikeden her geçiş bir yolculuk sayılır
--   number_of_passenger   yolcu: aynı saatte aynı hatta iki kez geçen kart bir yolcu sayılır
select transition_date                    as gun,
       case road_type
         when 'RAYLI'  then 'Raylı'
         when 'OTOYOL' then 'Karayolu'
         when 'DENİZ'  then 'Deniz'
       end                                as tur,
       sum(number_of_passage)::bigint   as yolculuk
from {{ ref('toplu_gece') }}
group by gun, tur
