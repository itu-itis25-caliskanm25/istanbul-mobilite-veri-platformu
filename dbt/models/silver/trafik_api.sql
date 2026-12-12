-- Trafik API'sinin yanıtları. Her satır bir sensörün (GEOHASH) bir saatlik ölçümü.
-- Uygulama 2: gece işi uzuyor. Model şimdilik tablo: her gece bütün yanıt dosyalarını okur ve tabloyu baştan kurar.
-- İstek: model her gece yalnızca yeni gelen çekimleri işlesin. API geç gelen ölçümleri ertesi gece yeniden gönderir;
-- aynı ölçüm iki kez sayılmasın.
-- ① config'in içine, partitioned_by satırının üstüne: modelin türü, bir ölçümü tanımlayan kolonlar ve strateji.
-- ② WHERE satırının hemen altına is_incremental bloğu: her gece hangi kayıtlar okunacak?
-- Kalıplar ve boşluklar oturumlar/05/OKU-BENI.md dosyasında. Kaydedin (Ctrl+S).
{{ config(
    partitioned_by='month(DATE_TIME)',
    merge_update_condition='DBT_INTERNAL_SOURCE._cekim_zamani > DBT_INTERNAL_DEST._cekim_zamani'
) }}

with kayit as (
    select r.DATE_TIME::timestamp as DATE_TIME,
           r.GEOHASH,
           r.LATITUDE::double as LATITUDE,
           r.LONGITUDE::double as LONGITUDE,
           r.MINIMUM_SPEED::bigint as MINIMUM_SPEED,
           r.MAXIMUM_SPEED::bigint as MAXIMUM_SPEED,
           r.AVERAGE_SPEED::bigint as AVERAGE_SPEED,
           r.NUMBER_OF_VEHICLES::bigint as NUMBER_OF_VEHICLES,
           parse_filename(filename) as _kaynak_dosya,
           strptime(left(parse_filename(filename), 16), '%Y-%m-%dT%H-%M') as _cekim_zamani
    from (select unnest(result.records) as r, filename
          from {{ source('api', 'trafik_yanitlari') }})
)

select *
from kayit
where _cekim_zamani <= strptime('{{ var("gece") }}', '%Y-%m-%dT%H-%M')

qualify row_number() over (partition by DATE_TIME, GEOHASH
                           order by _cekim_zamani desc, _kaynak_dosya) = 1
