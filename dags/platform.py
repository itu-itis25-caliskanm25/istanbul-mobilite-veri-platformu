"""İstanbul Mobilite Veri Platformu | gece zincirinin bütünü.

Her gece 03.10'da iki kaynak yan yana işlenir: trafik API'si ve toplu ulaşım portalı. İki kolun gold tabloları hazır
olunca panelin verisi yazılır, denetlenir ve depoya gönderilir; GitHub aynı denetimi geçen paneli yayına çıkarır.
Bir görev durursa telefona uyarı gelir (dags/uyari.py), yapılacak iş RUNBOOK.md dosyasında yazar.

Uygulama 4: ① dosyanın sonundaki eksik satır, iki kolu panele bağlar.
"""
import json
import math
import os
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, TaskGroup, task
from uyari import uyari_gonder, yayin_haberi

KOK = os.environ["LAB_KOK"]
GECE = "{{ ds }}"

with DAG(
    dag_id="platform",
    schedule="10 3 * * *",
    start_date=pendulum.datetime(2024, 2, 6, tz="Europe/Istanbul"),
    end_date=pendulum.datetime(2024, 2, 12, 23, 59, tz="Europe/Istanbul"),
    catchup=False,
    max_active_runs=1,
    default_args={
        "cwd": KOK,
        "retries": 2,
        "retry_delay": pendulum.duration(seconds=15),
        "on_failure_callback": uyari_gonder,
    },
):
    # 1. kol: trafik API'si -> köprü raporu. TaskGroup, Grafik'te bir kolun görevlerini tek kutuda toplar.
    with TaskGroup("trafik"):

        @task
        def sayfalar(ds=None):
            ilk = json.loads(Path(KOK, f"oturumlar/09/api/{ds}_sayfa1.json").read_text(encoding="utf-8"))["result"]
            return list(range(1, math.ceil(ilk["total"] / ilk["limit"]) + 1))

        @task.bash
        def sayfa_indir(sayfa):
            return f"bash gece/indir.sh {GECE} {sayfa}"

        t_bronze = BashOperator(task_id="bronze", bash_command=f"bash gece/duckdb.sh gece/bronze.sql {GECE}")
        t_kalite = BashOperator(task_id="kalite", bash_command=f"bash gece/duckdb.sh gece/kalite.sql {GECE}", retries=0)
        t_silver = BashOperator(task_id="silver", bash_command="dbt-core run --project-dir gece/dbt --select trafik_gece")
        kopru = BashOperator(task_id="kopru", bash_command="bash gece/spark.sh -f gece/kopru.sql")
        sayfa_indir.expand(sayfa=sayfalar()) >> t_bronze >> t_kalite >> t_silver >> kopru

    # 2. kol: toplu ulaşım portalı -> günlük yolculuk
    with TaskGroup("toplu"):

        @task
        def dosyalar(ds=None):
            liste = json.loads(Path(KOK, f"oturumlar/09/toplu/{ds}_liste.json").read_text(encoding="utf-8"))
            return [d["tur"] for d in liste["dosyalar"]]

        @task.bash
        def dosya_indir(tur):
            return f"bash gece/toplu_indir.sh {GECE} {tur}"

        p_bronze = BashOperator(task_id="bronze", bash_command=f"bash gece/duckdb.sh gece/toplu_bronze.sql {GECE}")
        p_kalite = BashOperator(task_id="kalite", bash_command=f"bash gece/duckdb.sh gece/toplu_kalite.sql {GECE}",
                                retries=0)
        yolculuk = BashOperator(task_id="yolculuk", bash_command="dbt-core build --project-dir gece/dbt "
                                                                 "--select toplu_gece yolculuk_gunluk yolculuk_toplami")
        dosya_indir.expand(tur=dosyalar()) >> p_bronze >> p_kalite >> yolculuk

    # Panel: gold tablolarından veri dosyası, denetim, depoya gönderim. Komutun sonundaki boşluk gerekli: Airflow, .sh
    # ile biten komutu bir şablon dosyasının adı sayar.
    panel_verisi = BashOperator(task_id="panel_verisi", bash_command="bash panel/veri.sh ")
    denetim = BashOperator(task_id="denetim", bash_command="bash panel/denetle.sh ", retries=0)
    yayin = BashOperator(task_id="yayin", bash_command=f"bash panel/yayinla.sh {GECE}",
                         on_success_callback=yayin_haberi)

    # ① Köprü raporu ve günlük yolculuk hazır olunca panel_verisi, ardından denetim ve yayin
    [kopru, yolculuk] >> panel_verisi >> denetim >> yayin
