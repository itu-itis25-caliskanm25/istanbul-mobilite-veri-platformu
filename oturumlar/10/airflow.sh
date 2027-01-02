#!/bin/bash
# Oturum 10 | Airflow terminali. Depo kökünde, ikinci terminalde çalışır: bash oturumlar/10/airflow.sh
# Airflow'u gece zincirini kurduğumuz günkü ayarlarla açar. Terminal açık kaldıkça Airflow çalışır; bu terminale komut
# yazılmaz. Kapatmak için Ctrl+C.
cd "$(dirname "$0")/../.." || exit 1
[ -f oturumlar/09/airflow.sh ] || { echo "EKSİK: önce komut terminalinde bash oturumlar/10/hazirlik.sh çalışır."; exit 1; }
exec bash oturumlar/09/airflow.sh
