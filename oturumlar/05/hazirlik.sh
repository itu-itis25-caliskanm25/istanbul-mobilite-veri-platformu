#!/bin/bash
# Oturum 5 | Hazırlık. Depo kökünde çalışır: bash oturumlar/05/hazirlik.sh
# 1. Lab servislerinin çalıştığını sınar.
# 2. Bronze toplu ulaşım ve trafik tablolarını sınar; eksik ya da farklıysa dosyalardan yeniden kurar.
# 3. dbt'nin bağlantı dosyasını yazar: ~/.dbt/profiles.yml. Dosya lab kataloğunun gizli anahtarını taşır ve
#    depoya girmez.
# 4. dbt'nin kataloğa bağlandığını, tarih boyutunu kurarak sınar. Uygulama 3'ün ilişki testi bu tabloyu okur;
#    oturumun hiçbir komutu onu ayrıca kurmaz.
set -uo pipefail
cd "$(dirname "$0")/../.." || exit 1

if [ ! -f .lab/ortam.env ] || [ ! -f dbt/dbt_project.yml ]; then
    echo "EKSİK: dosya depo kökünde çalışır ve önce make oturum N=05 gerekir. Bu satırı sohbete kopyalayın."
    exit 1
fi

echo "1/4 Lab servisleri"
make -s baslat > /dev/null || { echo "EKSİK: lab servisleri başlamadı. Bu satırı sohbete kopyalayın."; exit 1; }

echo "2/4 Bronze tabloları (tablolar eksikse bir iki dakika sürer)"
DURUM=$(duckdb -no-agent -init .lab/baglan.sql :memory: -csv -noheader -c ".read oturumlar/05/hazirlik.sql" 2>&1 | tail -1)
if [ "$DURUM" != "TAMAM" ]; then
    echo "EKSİK: bronze tabloları beklenenden farklı ($DURUM). Bu satırı sohbete kopyalayın."
    exit 1
fi

echo "3/4 dbt bağlantı dosyası: ~/.dbt/profiles.yml"
set -a
source .lab/ortam.env
set +a
mkdir -p ~/.dbt
umask 077
cat > ~/.dbt/profiles.yml <<PROFIL
# dbt'nin bağlantı dosyası. oturumlar/05/hazirlik.sh yazdı; lab kataloğunun gizli anahtarını taşır, depoya girmez.
# lab: dbt Core, mobilite projesi. Tablolar lab kataloğuna (lake) yazılır.
lab:
  target: lab
  outputs:
    lab:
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

# statik: dbt v2, statik analiz örneği (oturumlar/05/statik). Veritabanına bağlanmaz.
statik:
  target: statik
  outputs:
    statik:
      type: duckdb
      path: ":memory:"
      threads: 1
PROFIL
umask 022
chmod 600 ~/.dbt/profiles.yml

echo "4/4 dbt bağlantısı: tarih boyutu kurulur"
DBT_CIKTISI="$(cd dbt && dbt-core run --select dim_tarih 2>&1)"
if ! grep -q "Done. PASS=1 " <<< "${DBT_CIKTISI}"; then
    echo "EKSİK: dbt kataloğa bağlanamadı. cd dbt && dbt-core run --select dim_tarih çıktısının son satırlarını"
    echo "sohbete kopyalayın."
    exit 1
fi

echo "HAZIR: bronze toplu ulaşım 34.241.461 satır, trafik bronze tablosunda Ocak 957.453 satır, dbt kataloğa bağlı"
