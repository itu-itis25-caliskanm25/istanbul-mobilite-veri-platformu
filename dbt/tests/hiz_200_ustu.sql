-- Tekil test: hatalı satırları döndüren bir SELECT. Satır dönerse test başarısız olur.
-- Saatte 200 km'yi geçen azami hız bir ölçüm hatası olabilir. Test uyarı verir, pipeline'ı durdurmaz.
{{ config(severity='warn') }}

select DATE_TIME, GEOHASH, MAXIMUM_SPEED
from {{ ref('trafik_api') }}
where MAXIMUM_SPEED > 200
