#!/bin/bash
# Panel | yayin: panelin yeni verisini depoya gönderir. GitHub gönderimi alınca denetimi çalıştırır ve paneli yayımlar.
# Kullanım: bash panel/yayinla.sh 2024-02-11      (gecenin tarihi commit mesajına yazılır)
# Yalnızca panel/site/veri klasörü commit edilir; üzerinde çalıştığınız diğer dosyalara dokunmaz.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
GECE="${1:-$(date +%F)}"
DOSYA=panel/site/veri
[ -f "${DOSYA}/aktarim.json" ] || { echo "HATA: panelin verisi yok; önce bash panel/veri.sh çalışır."; exit 1; }
if [ -f .lab/yayin_kapali ]; then    # prova: depoya bir şey gönderilmez
    echo "Prova: ${GECE} gecesinin panel verisi hazır, depoya gönderilmedi."
    exit 0
fi
git add "${DOSYA}"
if git diff --cached --quiet -- "${DOSYA}" > /dev/null; then
    echo "Panelin verisi son gönderimden beri değişmemiş."
else
    git commit --quiet -m "Panel verisi: ${GECE} gecesi" -- "${DOSYA}" || { echo "HATA: commit edilemedi."; exit 1; }
fi
# GitHub'da daha yeni bir commit varsa (örneğin dosya tarayıcıda düzenlendiyse) önce o alınır
git pull --quiet --rebase --autostash 2>/dev/null
if ! CIKTI="$(git push --quiet --set-upstream origin HEAD 2>&1)"; then
    echo "HATA: depoya gönderilemedi. $(grep -iE 'error|fatal|rejected' <<< "${CIKTI}" | head -1)"
    exit 1
fi
echo "Gönderildi: ${GECE} gecesinin panel verisi. Denetim GitHub'da başladı."
