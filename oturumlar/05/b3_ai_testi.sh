#!/bin/bash
# Blok 3 AI testi. Depo kökünde çalışır: bash oturumlar/05/b3_ai_testi.sh
# oturumlar/05/ai_testler.yml dosyasındaki testleri trafik_api modelinin YAML dosyasının yerine koyar, yalnızca bu
# YAML testlerini çalıştırır ve özgün dosyayı geri koyar. Tekil testler (tests klasörü) bu çalıştırmaya girmez.
set -uo pipefail
KOK="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$KOK" || exit 1
YAML="$KOK/dbt/models/silver/trafik_api.yml"
YEDEK="$KOK/.lab/trafik_api.yml.yedek"
if ! grep -q "trafik_api" <(grep -v "^#" oturumlar/05/ai_testler.yml); then
    echo "oturumlar/05/ai_testler.yml dosyasında test yok: AI asistanının YAML'ı dosyaya yapıştırılır."
    exit 1
fi
cp "$YAML" "$YEDEK"
trap 'cp "$YEDEK" "$YAML"; rm -f "$YEDEK"' EXIT
cp oturumlar/05/ai_testler.yml "$YAML"
(cd "$KOK/dbt" && dbt-core test --select "trafik_api,test_type:generic" 2>&1) | grep -E "PASS|WARN|ERROR|FAIL|Done|rror" | grep -v "^\s*$"
