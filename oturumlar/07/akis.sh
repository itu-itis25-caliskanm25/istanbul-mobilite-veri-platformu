#!/bin/bash
# Bir akış SQL dosyasını Kafka'daki turnike olayları üzerinde çalıştırır.
#   bash oturumlar/07/akis.sh akis/u7_2_pencere.sql
# Betiğin adımları oturumlar/07/akis.py dosyasının başında anlatılıyor.
# Spark'ın açılışta yazdığı bilgi satırları ekrana getirilmez; hata satırları gelir.
cd "$(dirname "$0")/../.." || exit 1
bash lab/servis.sh baslat > /dev/null || { echo "EKSİK: lab servisleri başlamadı. Bu satırı sohbete kopyalayın."; exit 1; }
bash lab/servis.sh kafka-baslat > /dev/null 2>&1 \
    || { echo "EKSİK: Kafka başlamadı. Ayrıntı: .lab/log/kafka/sunucu.log. Bu satırı sohbete kopyalayın."; exit 1; }
export SPARK_CONF_DIR="${PWD}/.lab/spark"
/opt/lab/venv/bin/python -u oturumlar/07/akis.py "$@" 2>&1 \
    | grep --line-buffered -v -E "^WARNING: Using incubator modules|Using Spark's default log4j profile|WARN (Utils|NativeCodeLoader)|^Setting default log level|^To adjust logging level|^Picked up JAVA_TOOL_OPTIONS|^\{\"ts\": "
exit "${PIPESTATUS[0]}"
