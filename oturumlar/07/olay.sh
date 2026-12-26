#!/bin/bash
# Turnike olaylarını Kafka'ya yazar ve okur. Betiğin ne yaptığı oturumlar/07/OKU-BENI.md'de anlatılıyor.
#   bash oturumlar/07/olay.sh yaz        deneme topic'ine 12 örnek olay yazar, anahtar durak
#   bash oturumlar/07/olay.sh yaz hat    aynı olayları anahtar hat olacak şekilde yazar
#   bash oturumlar/07/olay.sh oku        deneme topic'ini operasyon tüketici grubuyla okur
#   bash oturumlar/07/olay.sh devam      turnike topic'ine 08.30-08.40 olaylarını ekler
#   bash oturumlar/07/olay.sh durum      turnike topic'indeki olay sayısını yazar
cd "$(dirname "$0")/../.." || exit 1
# Kafka kapalıysa başlatır, çalışıyorsa dokunmaz
bash lab/servis.sh kafka-baslat > /dev/null 2>&1 \
    || { echo "EKSİK: Kafka başlamadı. Ayrıntı: .lab/log/kafka/sunucu.log. Bu satırı sohbete kopyalayın."; exit 1; }
exec /opt/lab/venv/bin/python oturumlar/07/olay.py "$@"
