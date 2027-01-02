-- Takvim: 2024'ün her günü bir satır. Gün türü ve özel günler; panel hafta içi ortalamasını resmi tatilleri katmadan alır.
with gun as (
    select unnest(generate_series(date '2024-01-01', date '2024-12-31', interval 1 day))::date as gun
),
ozel (ilk, son, ad, resmi_tatil) as (
    values (date '2024-01-01', date '2024-01-01', 'Yılbaşı', true),
           (date '2024-01-22', date '2024-02-02', 'Yarıyıl tatili', false),
           (date '2024-03-11', date '2024-04-08', 'Ramazan', false),
           (date '2024-04-09', date '2024-04-12', 'Ramazan Bayramı', true),
           (date '2024-04-23', date '2024-04-23', '23 Nisan', true),
           (date '2024-05-01', date '2024-05-01', '1 Mayıs', true),
           (date '2024-05-19', date '2024-05-19', '19 Mayıs', true),
           (date '2024-06-15', date '2024-06-19', 'Kurban Bayramı', true),
           (date '2024-07-15', date '2024-07-15', '15 Temmuz', true),
           (date '2024-08-30', date '2024-08-30', '30 Ağustos', true),
           (date '2024-10-28', date '2024-10-29', '29 Ekim', true)
)
select g.gun,
       ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar'][isodow(g.gun)] as gun_adi,
       case when isodow(g.gun) = 7 then 'Pazar' when isodow(g.gun) = 6 then 'Cumartesi' else 'Hafta içi' end as gun_turu,
       o.ad                                 as ozel_gun,
       coalesce(o.resmi_tatil, false)       as resmi_tatil
from gun g
left join ozel o on g.gun between o.ilk and o.son
order by g.gun
