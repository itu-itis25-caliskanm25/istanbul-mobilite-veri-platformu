#!/bin/bash
# Panel | denetim: yayından önceki dört kontrol. Depo kökünde: bash panel/denetle.sh
# Aynı komut iki yerde çalışır:
#   Codespace'te       geliştirme ortamı: model lake.dev_gold'a gerçek veriyle kurulur
#   GitHub Actions'ta  denetim ortamı: model geçici bir veritabanına örnek veriyle kurulur
# Bir kontrol geçmezse komut hata koduyla biter ve panel yayına çıkmaz.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
PY=/opt/lab/venv/bin/python
[ -x "${PY}" ] || PY=python3
exec "${PY}" panel/denetle.py
