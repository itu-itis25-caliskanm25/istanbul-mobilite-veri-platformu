-- Tarih boyutu: Ocak ve Şubat 2024'ün her günü bir satır.
select cast(gun as date) as gun,
       ['Pazar', 'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi'][dayofweek(gun) + 1] as gun_adi,
       dayofweek(gun) in (0, 6) as hafta_sonu,
       cast(gun as date) = date '2024-01-01' as tatil
from generate_series(date '2024-01-01', date '2024-02-29', interval 1 day) as t(gun)
