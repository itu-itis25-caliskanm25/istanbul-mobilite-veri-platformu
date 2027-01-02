-- Test: iki kez yazılmış bir gün kaldı mı? Bir günün yolculuğu, bir önceki ve bir sonraki haftanın aynı gününün
-- ortalamasının 1,6 katını aşıyorsa o gün büyük olasılıkla iki kez yüklenmiştir.
with gunluk as (select gun, sum(yolculuk) as y from {{ ref('hat_saatlik') }} group by gun)
select a.gun, a.y, avg(b.y) as komsu_ortalamasi
from gunluk a join gunluk b on abs(date_diff('day', a.gun, b.gun)) = 7
group by a.gun, a.y
having a.y > 1.6 * avg(b.y)
