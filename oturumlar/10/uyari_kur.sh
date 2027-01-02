#!/bin/bash
# Oturum 10 | Uyarı kanalını kurar. Depo kökünde, komut terminalinde: bash oturumlar/10/uyari_kur.sh
# Telegram botunun anahtarını sorar (yazılan görünmez), botunuza yazdığınız ilk mesajdan sohbetinizi bulur, ikisini
# .lab/uyari.env dosyasına yazar ve telefona bir deneme mesajı gönderir. .lab klasörü depoya gitmez.
# Telegram kullanmayanlar soruyu Enter ile geçer; uyarılar yalnızca .lab/uyarilar.log dosyasına yazılır.
cd "$(dirname "$0")/../.." || exit 1
PY=/opt/lab/venv/bin/python
[ -x "${PY}" ] || PY=python3
exec "${PY}" oturumlar/10/uyari_kur.py
