#!/bin/bash
# Oturum 10 | Vitrin: deponun ilk sayfasını (README.md) ve panelin künyesini (panel/site/kunye.json) yazar.
# Depo kökünde, komut terminalinde: bash oturumlar/10/vitrin.sh
# Altı kısa soru sorar: adınız, unvanınız, LinkedIn adresiniz, platformun işi, sizi uğraştıran sorun, verdiğiniz karar.
# Lab'ın eski README'si lab/KURULUM.md dosyasına taşınır.
# Yeniden çalıştırılabilir: önceki cevaplarınızı gösterir, Enter cevabı olduğu gibi bırakır.
cd "$(dirname "$0")/../.." || exit 1
PY=/opt/lab/venv/bin/python
[ -x "${PY}" ] || PY=python3
exec "${PY}" oturumlar/10/vitrin.py
