-- Metriğin tek tanımı: aylık hat yolculuğu. Raporlar ve AI asistanları bu görünümden okur.
{{ config(materialized='view') }}

select month(f.gun) as ay, f.hat, d.guzergah, sum(f.yolculuk) as yolculuk
from {{ ref('fact_hat_gunluk') }} as f
join {{ ref('dim_hat') }} as d on f.hat = d.hat
group by all
