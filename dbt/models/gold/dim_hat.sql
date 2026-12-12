-- Hat boyutu: her hat bir satır. Güzergah adındaki tırnak ve baştaki, sondaki boşluk temizlenir.
select line_name as hat,
       any_value(trim(replace(line, '"', ''))) as guzergah,
       mode(road_type) as yol_turu
from {{ ref('toplu_ulasim') }}
group by line_name
