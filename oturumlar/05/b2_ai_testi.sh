#!/bin/bash
# Blok 2 AI testi. Depo kökünde çalışır: bash oturumlar/05/b2_ai_testi.sh
# oturumlar/05/ai_trafik_api.sql dosyasındaki modeli trafik_api_ai adıyla üç gece ve bir tekrarla çalıştırır.
# Her geceden sonra satır, araç ve tekrar eden ölçüm sayısını yazar. Beklenen değerler trafik_api modelinindir.
# Test bitince model dosyası ve tablo silinir; trafik_api modeline ve tablosuna dokunulmaz.
set -uo pipefail
KOK="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$KOK" || exit 1
MODEL="$KOK/dbt/models/silver/trafik_api_ai.sql"
if ! grep -qi "select" oturumlar/05/ai_trafik_api.sql; then
    echo "oturumlar/05/ai_trafik_api.sql dosyasında model yok: AI asistanının modeli dosyaya yapıştırılır."
    exit 1
fi
cp oturumlar/05/ai_trafik_api.sql "$MODEL"
temizle() {
    rm -f "$MODEL"
    (cd "$KOK" && duckdb -no-agent -init .lab/baglan.sql :memory: -c "DROP TABLE IF EXISTS lake.silver.trafik_api_ai;" > /dev/null 2>&1)
}
trap temizle EXIT

printf "%-27s %9s %9s %11s %11s %7s %8s\n" "Gece" "satir" "beklenen" "arac" "beklenen" "tekrar" "beklenen"
BEKLENEN=("56426 7226926" "113713 14600673" "114462 14722315" "114462 14722315")
i=0
for gece in 2024-02-02T01-10 2024-02-03T01-10 2024-02-04T01-10 2024-02-04T01-10; do
    ek=""
    [ $i -eq 0 ] && ek="--full-refresh"
    if ! (cd dbt && dbt-core run --select trafik_api_ai $ek --vars "{gece: \"$gece\"}" > /tmp/b2_ai_testi.log 2>&1); then
        echo "dbt-core run hata verdi ($gece). Son satırlar:"
        grep -v "^\s*$" /tmp/b2_ai_testi.log | tail -8
        exit 1
    fi
    sonuc=$(duckdb -no-agent -init .lab/baglan.sql :memory: -csv -noheader -c \
        "SELECT count(*), sum(NUMBER_OF_VEHICLES), count(*) - count(DISTINCT (DATE_TIME, GEOHASH)) FROM lake.silver.trafik_api_ai;" 2>/dev/null | tail -1)
    IFS=, read -r satir arac tekrar <<< "$sonuc"
    read -r b_satir b_arac <<< "${BEKLENEN[$i]}"
    etiket="$gece"
    [ $i -eq 3 ] && etiket="$gece (tekrar)"
    printf "%-27s %9s %9s %11s %11s %7s %8s\n" "$etiket" "$satir" "$b_satir" "$arac" "$b_arac" "$tekrar" "0"
    i=$((i + 1))
done
