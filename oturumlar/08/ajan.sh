#!/bin/bash
# Bir SQL dosyasını AI ajanının kimliğiyle çalıştırır. Depo kökünde:
#   bash oturumlar/08/ajan.sh bulut/u8_4_ajan.sql
# Ajanın kimliği hazırlıkta açılır ve yalnızca gold katmanını okuyabilir.
cd "$(dirname "$0")/../.." || exit 1
bash lab/servis.sh baslat > /dev/null || { echo "EKSİK: lab servisleri başlamadı. Bu satırı sohbete kopyalayın."; exit 1; }
/opt/lab/venv/bin/python oturumlar/08/ajan.py "$@"
