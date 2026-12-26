#!/bin/bash
# Oturum 8 | Hazırlık. Depo kökünde çalışır: bash oturumlar/08/hazirlik.sh
# 1. Lab servislerini sınar; kapalıysa başlatır. Bugün Kafka ve Spark gerekmez.
# 2. Oturum 7'de kullanılan turnike olaylarını kart numarası ve kart türüyle birlikte lake.bronze.kart_gecis
#    tablosuna yazar.
#    Tablo doğruysa dokunmaz. Kart numarası ve kart türü eğitim için üretilmiştir.
# 3. lake.gold.durak_yogunluk tablosunu kurar ve AI ajanı için yalnızca gold katmanını okuyan bir kimlik açar.
#    Ajanın bağlantısı .lab/ajan_baglan.sql dosyasına yazılır; dosya kimliğin gizli anahtarını taşır, depoya girmez.
# 4. Ajanın gold tablosunu okuyabildiğini, bronze tablosunu okuyamadığını sınar.
# Baştan almak için: bash oturumlar/08/hazirlik.sh sifirla
#   Uygulama 3'ün tablosunu siler, kart tablosunu yeniden kurar.
set -uo pipefail
cd "$(dirname "$0")/../.." || exit 1
PY=/opt/lab/venv/bin/python

if [ ! -f .lab/ortam.env ] || [ ! -f oturumlar/08/m2_sabah.csv ]; then
    echo "EKSİK: dosya depo kökünde çalışır ve önce make oturum N=08 gerekir. Bu satırı sohbete kopyalayın."
    exit 1
fi

echo "1/4 Lab servisleri"
make -s baslat > /dev/null || { echo "EKSİK: lab servisleri başlamadı. Bu satırı sohbete kopyalayın."; exit 1; }

echo "2/4 Kart geçişleri: lake.bronze.kart_gecis"
if [ "${1:-}" = "sifirla" ]; then
    SONUC="$("${PY}" oturumlar/08/hazirlik.py sifirla 2>&1 | tail -1)"
    case "${SONUC}" in
        Sıfırlandı*) echo "   ${SONUC}" ;;
        *) echo "EKSİK: tablolar sıfırlanamadı (${SONUC}). Bu satırı sohbete kopyalayın."; exit 1 ;;
    esac
fi
SATIR="$("${PY}" oturumlar/08/hazirlik.py kart 2>&1 | tail -1)"
[ "${SATIR}" = "SATIR 21153" ] || { echo "EKSİK: kart tablosu kurulamadı (${SATIR}). Bu satırı sohbete kopyalayın."; exit 1; }

echo "3/4 Gold tablosu ve AI ajanının kimliği"
GOLD="$("${PY}" oturumlar/08/hazirlik.py gold 2>&1 | tail -1)"
[ "${GOLD}" = "SATIR 96" ] || { echo "EKSİK: gold tablosu kurulamadı (${GOLD}). Bu satırı sohbete kopyalayın."; exit 1; }
AJAN="$("${PY}" oturumlar/08/hazirlik.py ajan 2>&1 | tail -1)"
[ "${AJAN}" = "TAMAM" ] || { echo "EKSİK: ajanın kimliği açılamadı (${AJAN}). Bu satırı sohbete kopyalayın."; exit 1; }

echo "4/4 Ajanın okuyabildikleri"
SINA="$("${PY}" oturumlar/08/hazirlik.py sina 2>&1 | tail -1)"
[ "${SINA}" = "GECIS 21107 BRONZE KAPALI" ] || { echo "EKSİK: ajanın yetkisi beklenenden farklı (${SINA}). Bu satırı sohbete kopyalayın."; exit 1; }

echo "HAZIR: lake.bronze.kart_gecis 21.153 satır, lake.gold.durak_yogunluk 96 satır; ajan gold'u okuyor, bronze'u okuyamıyor"
