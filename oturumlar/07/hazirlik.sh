#!/bin/bash
# Oturum 7 | Hazırlık. Depo kökünde çalışır: bash oturumlar/07/hazirlik.sh
# 1. Lab servislerinin çalıştığını sınar ve Kafka'yı başlatır.
# 2. Spark'ın Kafka bağlayıcısını (dört jar dosyası) Maven Central'dan .lab/jars/kafka klasörüne indirir.
#    Dosyalar zaten varsa ve sağlama toplamları tutuyorsa yeniden indirmez.
# 3. turnike topic'ini kurar: M2'nin 08.00-08.30 turnike olayları. Topic doğruysa dokunmaz.
# 4. Spark'ın Kafka'dan okuyabildiğini, topic'teki olayları sayarak sınar.
# Baştan almak için: bash oturumlar/07/hazirlik.sh sifirla
#   deneme topic'ini, operasyon grubunu, Uygulama 4'ün tablosunu ve akış kayıtlarını siler; turnike topic'ini yeniden kurar.
set -uo pipefail
cd "$(dirname "$0")/../.." || exit 1
PY=/opt/lab/venv/bin/python

if [ ! -f .lab/ortam.env ] || [ ! -f oturumlar/07/m2_sabah.csv ]; then
    echo "EKSİK: dosya depo kökünde çalışır ve önce make oturum N=07 gerekir. Bu satırı sohbete kopyalayın."
    exit 1
fi

echo "1/4 Lab servisleri ve Kafka"
make -s baslat > /dev/null || { echo "EKSİK: lab servisleri başlamadı. Bu satırı sohbete kopyalayın."; exit 1; }
make -s kafka-baslat > /dev/null 2>&1 || { echo "EKSİK: Kafka başlamadı. Ayrıntı: .lab/log/kafka/sunucu.log. Bu satırı sohbete kopyalayın."; exit 1; }

echo "2/4 Spark'ın Kafka bağlayıcısı"
JAR=.lab/jars/kafka
MAVEN=https://repo1.maven.org/maven2
mkdir -p "${JAR}"
while read -r yol ozet; do
    dosya="$(basename "${yol}")"
    if [ -f "${JAR}/${dosya}" ] && echo "${ozet}  ${JAR}/${dosya}" | sha256sum -c --quiet - > /dev/null 2>&1; then
        continue
    fi
    if ! curl -fsSL --retry 3 -o "${JAR}/${dosya}.indir" "${MAVEN}/${yol}" \
       || ! echo "${ozet}  ${JAR}/${dosya}.indir" | sha256sum -c --quiet - > /dev/null 2>&1; then
        rm -f "${JAR}/${dosya}.indir"
        echo "EKSİK: ${dosya} indirilemedi. Bu satırı sohbete kopyalayın."
        exit 1
    fi
    mv "${JAR}/${dosya}.indir" "${JAR}/${dosya}"
done <<'LISTE'
org/apache/spark/spark-sql-kafka-0-10_2.13/4.1.4/spark-sql-kafka-0-10_2.13-4.1.4.jar 94f9514f64b319aa31c3b2061bf2fb75700f82e14845fda71337a13696855710
org/apache/spark/spark-token-provider-kafka-0-10_2.13/4.1.4/spark-token-provider-kafka-0-10_2.13-4.1.4.jar b641257bf720279865206a9cd8d69691c8004bc18e653829c6e1aa1d748c6716
org/apache/kafka/kafka-clients/3.9.1/kafka-clients-3.9.1.jar 7568b998572d256f0b7bc0afdc1b7a2588b8b08415c62ce314c864a6851ae9d9
org/apache/commons/commons-pool2/2.12.1/commons-pool2-2.12.1.jar 5273c8bc8c0dca2211175c0d27efbd7228efae99689aac001a8e1ef8e872e9ef
LISTE

export SPARK_CONF_DIR="${PWD}/.lab/spark"
if [ "${1:-}" = "sifirla" ]; then
    echo "   Sıfırlama: deneme topic'i, operasyon grubu, Uygulama 4'ün tablosu ve akış kayıtları siliniyor"
    "${PY}" oturumlar/07/akis.py --sifirla 2>&1 | grep "^Sıfırlandı" || { echo "EKSİK: Uygulama 4'ün tablosu silinemedi. Bu satırı sohbete kopyalayın."; exit 1; }
    "${PY}" oturumlar/07/olay.py sifirla || exit 1
fi

echo "3/4 turnike topic'i"
"${PY}" oturumlar/07/olay.py sabah || exit 1

echo "4/4 Spark'ın Kafka'dan okuması"
SAYI="$("${PY}" oturumlar/07/akis.py --sina 2>&1 | tail -1)"
case "${SAYI}" in
    21153|28813) ;;
    *) echo "EKSİK: Spark turnike topic'ini okuyamadı. Son satır: ${SAYI}. Bu satırı sohbete kopyalayın."; exit 1 ;;
esac

echo "HAZIR: Kafka çalışıyor, turnike topic'inde ${SAYI:0:-3}.${SAYI: -3} olay var, Spark Kafka'dan okuyabiliyor"
