{# Kodlaması bozulmuş Türkçe harfleri onarır: 11ÃœS -> 11ÜS. UTF-8 metin Windows-1252 diye okununca her Türkçe harf iki işarete dönüşür. #}
{% macro hat_adi(kolon) -%}
{%- set ciftler = [('Ã‡', 'Ç'), ('Äž', 'Ğ'), ('Ä°', 'İ'), ('Ã–', 'Ö'), ('Åž', 'Ş'), ('Ãœ', 'Ü'),
                   ('Ã§', 'ç'), ('ÄŸ', 'ğ'), ('Ä±', 'ı'), ('Ã¶', 'ö'), ('ÅŸ', 'ş'), ('Ã¼', 'ü')] -%}
{%- for _ in ciftler %}replace({% endfor %}{{ kolon }}{% for bozuk, dogru in ciftler %}, '{{ bozuk }}', '{{ dogru }}'){% endfor %}
{%- endmacro %}
