#!/bin/bash
# Oturum 10 | Hazırlık. Depo kökünde, komut terminalinde çalışır: bash oturumlar/10/hazirlik.sh
# 1. Lab servislerini sınar; kapalıysa başlatır.
# 2. Gece zincirinin dosyalarını sınar (dags, gece, oturumlar/09); eksikse Oturum 9 paketini indirir.
# 3. Yedi gecenin tablolarını sınar: 6-12 Şubat'ın trafik ve toplu ulaşım kayıtları, silver tabloları ve köprü
#    raporu. Eksik ya da farklı tabloyu kayıtlı dosyalardan yeniden kurar; doğruysa dokunmaz.
# 4. Panelin tablolarını sınar: Ocak-Mart 2024'ün yolculukları, 2024'ün trafiği ve köprülerin saatlik özeti. Eksik ayı
#    veri klasöründeki dosyasından yükler. Mart bugün ilk kez yüklenir.
# 5. dbt'nin iki ortamını yazar (~/.dbt/profiles.yml): lab üretim, dev geliştirme. Dosya lab kataloğunun gizli
#    anahtarını taşır ve depoya girmez.
# 6. Airflow'un veritabanını kurar ya da günceller; geçmişe dokunmaz.
# Ardından ikinci terminalde Airflow açılır: bash oturumlar/10/airflow.sh
# Baştan almak için: bash oturumlar/10/hazirlik.sh sifirla
#   Panelin tablolarını (gold ve dev_gold), veri dosyalarını, uyarı kayıtlarını ve Airflow'un geçmişini siler.
#   DAG'lara, modele, bulgunuza ve uyarı anahtarına dokunmaz. Airflow açıksa önce Ctrl+C ile kapatılır.
set -uo pipefail
cd "$(dirname "$0")/../.." || exit 1
export LAB_KOK="${PWD}"
DUCK=(duckdb -no-agent -bail -noheader -list :memory: -c ".output /dev/null" -c ".read .lab/baglan.sql" -c ".output")
PSQL=(/usr/lib/postgresql/17/bin/psql -h "${LAB_KOK}/.lab/soket" -p 5432 -d postgres -v ON_ERROR_STOP=1 -qtA)

eksik() { echo "EKSİK: $1 Bu satırı sohbete kopyalayın."; exit 1; }

[ -f .lab/ortam.env ] && [ -f oturumlar/10/hazirlik.sql ] || eksik "dosya depo kökünde çalışır ve önce make oturum N=10 gerekir."
if [ "${1:-}" = "sifirla" ] && curl -sf -o /dev/null --max-time 3 http://localhost:8080/api/v2/monitor/health; then
    eksik "Airflow açık. Önce Airflow terminalinde Ctrl+C ile kapatın, sonra sıfırlamayı tekrarlayın."
fi

echo "1/6 Lab servisleri"
make -s baslat > /dev/null || eksik "lab servisleri başlamadı."

echo "2/6 Gece zincirinin dosyaları"
if [ ! -f gece/dbt/dbt_project.yml ] || [ ! -f oturumlar/09/airflow.sh ] || [ ! -d oturumlar/09/toplu ]; then
    echo "   Eksik dosyalar var; Oturum 9 paketi indiriliyor"
    make -s oturum N=09 > /dev/null || eksik "Oturum 9 paketi indirilemedi."
fi
source oturumlar/09/airflow.env

echo "3/6 Yedi gecenin tabloları (tablolar eksikse bir dakika kadar sürer)"
if [ "${1:-}" = "sifirla" ]; then
    [ "$("${DUCK[@]}" -c ".read oturumlar/10/sifirla.sql" 2>&1 | tail -1)" = "TAMAM" ] || eksik "tablolar silinemedi."
    "${PSQL[@]}" -c "DROP DATABASE IF EXISTS airflow;" > /dev/null 2>&1 || eksik "Airflow'un veritabanı silinemedi."
    rm -rf "${AIRFLOW_HOME}" panel/site/veri .lab/panel_veri .lab/uyarilar.log
    echo "   Sıfırlandı: panelin tabloları ve verisi, uyarı kayıtları, Airflow'un geçmişi silindi"
fi
DURUM="$("${DUCK[@]}" -c ".read oturumlar/10/hazirlik.sql" 2>&1 | tail -1)"
[ "${DURUM}" = "TAMAM" ] || eksik "gece tabloları kurulamadı (${DURUM})."

echo "4/6 Panelin tabloları: Ocak-Mart 2024 (eksik aylar yüklenir)"
/opt/lab/venv/bin/python panel/aylik_yukle.py || eksik "panelin tabloları kurulamadı. Nedeni bir üst satırda."
# Panelin künyesi: adınız GitHub'daki adınızdan gelir. Uygulama 4'te unvanınız ve notlarınız eklenir.
/opt/lab/venv/bin/python - <<'PYTHON'
import json
import re
import subprocess
from pathlib import Path

yol = Path("panel/site/kunye.json")
k = json.loads(yol.read_text(encoding="utf-8"))
git = lambda ad: subprocess.run(["git", "config", "--get", ad], capture_output=True, text=True).stdout.strip()
depo = re.search(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?$", git("remote.origin.url"))
if k["ad"] == "Ad Soyad" and git("user.name"):
    k["ad"] = git("user.name")
if not k["github"] and depo:
    k["github"] = f"https://github.com/{depo[1]}/{depo[2]}"
yol.write_text(json.dumps(k, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
PYTHON

echo "5/6 dbt'nin iki ortamı: üretim (lab) ve geliştirme (dev)"
set -a
source .lab/ortam.env
set +a
mkdir -p ~/.dbt
umask 077
baglanti() {   # iki ortam aynı kataloğa bağlanır; ayrım modelin hangi şemaya yazdığında
cat <<PROFIL
    $1:
      type: duckdb
      path: ":memory:"
      threads: 1
      disable_transactions: true
      extensions: [httpfs, iceberg]
      settings:
        memory_limit: 2GB
        preserve_insertion_order: false
        autoinstall_known_extensions: false
      secrets:
        - type: iceberg
          name: polaris_gizli
          client_id: "${POLARIS_ISTEMCI}"
          client_secret: "${POLARIS_GIZLI}"
          oauth2_server_uri: http://localhost:8181/api/catalog/v1/oauth/tokens
          oauth2_scope: PRINCIPAL_ROLE:ALL
      attach:
        - path: lakehouse
          alias: lake
          type: iceberg
          options:
            secret: polaris_gizli
            uri: http://localhost:8181/api/catalog
            access_delegation_mode: none
            stage_create_tables: "false"
PROFIL
}
{
    echo "# dbt'nin bağlantı dosyası. oturumlar/10/hazirlik.sh yazdı; lab kataloğunun gizli anahtarını taşır, depoya girmez."
    echo "# lab: üretim. Modeller silver ve gold'a yazılır.  dev: geliştirme. Gold modelleri dev_gold'a yazılır."
    echo "lab:"
    echo "  target: lab"
    echo "  outputs:"
    baglanti lab
    baglanti dev
    echo
    echo "# statik: dbt v2, statik analiz örneği (oturumlar/05/statik). Veritabanına bağlanmaz."
    printf 'statik:\n  target: statik\n  outputs:\n    statik:\n      type: duckdb\n      path: ":memory:"\n      threads: 1\n'
} > ~/.dbt/profiles.yml
umask 022
chmod 600 ~/.dbt/profiles.yml
SAY() { "${DUCK[@]}" -c "SELECT count(*) FROM lake.$1;" 2>/dev/null | tail -1; }
if [ "$(SAY silver.trafik_gece)" != "4333" ] || [ "$(SAY silver.toplu_gece)" != "93087" ]; then
    echo "   Silver tabloları eksik; kuruluyor"
    DBT_CIKTISI="$(dbt-core run --project-dir gece/dbt --select silver 2>&1)"
    grep -q "Done. PASS=2 " <<< "${DBT_CIKTISI}" || { tail -5 <<< "${DBT_CIKTISI}"; eksik "dbt silver tablolarını kuramadı."; }
fi
DBT_CIKTISI="$(dbt-core debug --project-dir gece/dbt --target dev 2>&1)"
grep -q "All checks passed" <<< "${DBT_CIKTISI}" || { tail -5 <<< "${DBT_CIKTISI}"; eksik "dbt kataloğa bağlanamadı."; }
if [ "$(SAY gold.kopru_rapor)" != "839" ]; then
    echo "   Köprü raporu eksik; Spark kuruyor (yarım dakika kadar sürer)"
    bash gece/spark.sh -f gece/kopru.sql > /dev/null 2>&1
    [ "$(SAY gold.kopru_rapor)" = "839" ] || eksik "Spark köprü raporunu kuramadı."
fi

echo "6/6 Airflow'un veritabanı (ilk kurulum yarım dakika kadar sürer)"
mkdir -p "${AIRFLOW_HOME}"
if ! "${PSQL[@]}" -c "SELECT 1 FROM pg_roles WHERE rolname = 'airflow'" 2>/dev/null | grep -q 1; then
    "${PSQL[@]}" -c "CREATE ROLE airflow LOGIN;" > /dev/null 2>&1 || eksik "PostgreSQL'de airflow rolü açılamadı."
fi
if ! "${PSQL[@]}" -c "SELECT 1 FROM pg_database WHERE datname = 'airflow'" 2>/dev/null | grep -q 1; then
    "${PSQL[@]}" -c "CREATE DATABASE airflow OWNER airflow;" > /dev/null 2>&1 || eksik "Airflow'un veritabanı açılamadı."
fi
if ! airflow db migrate > "${AIRFLOW_HOME}/db_migrate.log" 2>&1; then
    tail -5 "${AIRFLOW_HOME}/db_migrate.log"
    eksik "Airflow'un veritabanı kurulamadı."
fi

echo "HAZIR: yedi gecenin ve üç ayın tabloları tam, dbt'nin iki ortamı ve Airflow kuruldu"
echo "Sıradaki adım ikinci terminalde: bash oturumlar/10/airflow.sh"
