#!/bin/bash
# Panel | veri: tablolardan panelin veri dosyalarını yazar. Depo kökünde: bash panel/veri.sh
# 1. Gece raporunun yolculuk tablosunu ve panelin tablolarını dbt ile kurar, testlerini çalıştırır. Test geçmezse durur.
# 2. Sayfaların okuduğu dosyaları panel/site/veri klasörüne yazar. Yarım dakika kadar sürer.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
PY=/opt/lab/venv/bin/python
[ -x "${PY}" ] || PY=python3
exec "${PY}" panel/veri.py
