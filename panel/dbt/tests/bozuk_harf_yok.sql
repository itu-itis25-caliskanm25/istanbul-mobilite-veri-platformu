-- Test: hat adlarında kodlaması bozulmuş harf kaldı mı?
select distinct hat from {{ ref('hat_saatlik') }} where regexp_matches(hat, '[ÃÄÅ�]')
