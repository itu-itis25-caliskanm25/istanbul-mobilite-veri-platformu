"""Uygulama 2 | Uyarı: zincir gece durursa telefona mesaj gelsin.

12 Şubat gecesi API 4. sayfayı vermedi ve zincir durdu. Zincir doğru olanı yaptı, eksik veriyle rapor kurmadı; ama
durduğundan kimsenin haberi olmadı. Köprü bakım ekibi raporun gelmediğini sabah kendisi fark etti.

Görev: ① ortak ayarlara, görev başarısız olunca çalışacak fonksiyonu ekleyin ve dosyayı kaydedin (Ctrl+S). Sonra
arayüzden bu DAG'ı tetikleyin; telefonunuza gelen mesajı okuyup geceyi RUNBOOK.md'ye göre tamamlayın.
Ayrıntılar oturumlar/10/OKU-BENI.md dosyasında.
"""
import json
import math
import os
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, task
from uyari import uyari_gonder  # dags/uyari.py: mesajı hazırlar ve gönderir

KOK = os.environ["LAB_KOK"]
GECE = "2024-02-12"  # bu uygulamada tek gece çalışır: API'nin 4. sayfayı vermediği gece

with DAG(
    dag_id="u10_2_uyari",
    schedule=None,
    max_active_runs=1,
    default_args={
        "cwd": KOK,
        "retries": 2,
        "retry_delay": pendulum.duration(seconds=15),
        # ① Görev başarısız olunca
        "on_failure_callback": uyari_gonder,
    },
):

    @task
    def sayfalar():
        """Gecenin sayfa listesi: 676 kayıt, 200'lük sayfalar -> [1, 2, 3, 4]."""
        ilk = json.loads(Path(KOK, f"oturumlar/09/api/{GECE}_sayfa1.json").read_text(encoding="utf-8"))["result"]
        return list(range(1, math.ceil(ilk["total"] / ilk["limit"]) + 1))

    @task.bash
    def sayfa_indir(sayfa):
        return f"bash gece/indir.sh {GECE} {sayfa}"

    bronze = BashOperator(task_id="bronze", bash_command=f"bash gece/duckdb.sh gece/bronze.sql {GECE}")
    kalite = BashOperator(task_id="kalite", bash_command=f"bash gece/duckdb.sh gece/kalite.sql {GECE}", retries=0)
    silver = BashOperator(task_id="silver", bash_command="dbt-core run --project-dir gece/dbt --select trafik_gece")

    sayfa_indir.expand(sayfa=sayfalar()) >> bronze >> kalite >> silver
