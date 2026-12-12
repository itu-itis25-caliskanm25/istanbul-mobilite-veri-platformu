-- Silver toplu ulaşım tablosu. Bronze tablosundaki parça satırlar toplanır; kaynağın iki kez gönderdiği iki günün
-- toplamları ikiye bölünür.
{{ config(partitioned_by='month(transition_date)') }}

with toplam as (
    select transition_date, transition_hour, transport_type_id, road_type, line, transfer_type,
           product_kind, transaction_type_desc, town, line_name, station_poi_desc_cd,
           sum(number_of_passage) as number_of_passage,
           sum(number_of_passenger) as number_of_passenger
    from {{ source('bronze', 'toplu_ulasim') }}
    group by all
)

select transition_date, transition_hour, transport_type_id, road_type, line, transfer_type,
       product_kind, transaction_type_desc, town, line_name, station_poi_desc_cd,
       case when transition_date in (date '2024-01-10', date '2024-02-14') then number_of_passage // 2
            else number_of_passage end::bigint as number_of_passage,
       case when transition_date in (date '2024-01-10', date '2024-02-14') then number_of_passenger // 2
            else number_of_passenger end::bigint as number_of_passenger
from toplam
