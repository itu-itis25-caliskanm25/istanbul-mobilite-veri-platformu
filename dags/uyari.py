"""Uyarı: bir görev bütün denemelerinde başarısız olursa telefona Telegram mesajı gider.

Airflow, DAG'daki on_failure_callback ayarında adı yazan fonksiyonu görevin son denemesi de başarısız olunca çağırır.
Bot anahtarı bu dosyada yazmaz: .lab/uyari.env dosyasından okunur ve .lab klasörü depoya gitmez.
Her uyarı .lab/uyarilar.log dosyasına da yazılır. Telegram kurulmadıysa uyarı yalnızca bu dosyaya gider.
"""
import json
import os
import re
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path

KOK = Path(os.environ.get("LAB_KOK", Path(__file__).resolve().parents[1]))

# Hata satırında geçen ifade -> RUNBOOK.md'deki satır
RUNBOOK = [("503|504|Timeout|zaman aşımı", 1), ("Eksik veriyle devam edilmez", 2), ("409|CommitFailed", 3),
           ("Denetim geçmedi|dbt testi geçmedi", 4)]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def ayar():
    """.lab/uyari.env dosyasındaki AD=değer satırları."""
    dosya = KOK / ".lab/uyari.env"
    if not dosya.exists():
        return {}
    return dict(s.strip().split("=", 1) for s in dosya.read_text(encoding="utf-8").splitlines() if "=" in s)


def gonder(metin):
    """Mesajı kayda yazar; Telegram kuruluysa telefona da gönderir."""
    with open(KOK / ".lab/uyarilar.log", "a", encoding="utf-8") as kayit:
        kayit.write(f"--- {datetime.now():%Y-%m-%d %H:%M:%S}\n{metin}\n")
    a = ayar()
    if not a.get("TELEGRAM_ANAHTAR") or not a.get("TELEGRAM_SOHBET"):
        return False
    istek = urllib.request.Request(
        f"{a.get('TELEGRAM_ADRES', 'https://api.telegram.org')}/bot{a['TELEGRAM_ANAHTAR']}/sendMessage",
        data=json.dumps({"chat_id": a["TELEGRAM_SOHBET"], "text": metin,
                         "link_preview_options": {"is_disabled": True}}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(istek, timeout=20) as yanit:
            return json.loads(yanit.read())["ok"]
    except Exception as hata:    # adres anahtarı taşır; hata metni olduğu gibi yazılmaz
        print(f"Telegram mesajı gönderilemedi: {type(hata).__name__}")
        return False


def hata_satiri(ti, deneme):
    """Görevin son denemesinin kaydındaki HATA satırı ya da geçmeyen dbt testinin adı; yoksa None."""
    harita = f"map_index={ti.map_index}/" if (ti.map_index or -1) >= 0 else ""
    kayit = Path(os.environ["AIRFLOW_HOME"], "logs", f"dag_id={ti.dag_id}", f"run_id={ti.run_id}",
                 f"task_id={ti.task_id}", f"{harita}attempt={deneme}.log")
    metin = kayit.read_text(encoding="utf-8") if kayit.exists() else ""
    bulunan = re.findall(r"HATA:?\s*([^\"\\\n]+)|(kalite: [^\"\\\n]+Eksik veriyle devam edilmez)", metin)
    test = re.search(r"\[ERROR\]: in test (\w+)", re.sub(r"(?:\\u001b|\x1b)\[[0-9;]*m", "", metin))
    return next((a or b for a, b in reversed(bulunan)), None) or (test and f"dbt testi geçmedi: {test.group(1)}")


def depo_adresi():
    adres = subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=KOK, capture_output=True,
                           text=True).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?$", adres)
    return m.groups() if m else ("kullanici", "istanbul-mobilite-veri-platformu")


def uyari_gonder(context):
    """on_failure_callback: Airflow bu fonksiyonu görevin bilgileriyle (context) çağırır."""
    ti = context["ti"]
    hata = hata_satiri(ti, ti.try_number) or str(context.get("exception", "bilinmiyor")).splitlines()[0]
    satir = next((no for kalip, no in RUNBOOK if re.search(kalip, hata)), 5)
    kullanici, depo = depo_adresi()
    gonder("\n".join([
        "PLATFORM DURDU",
        f"Zincir: {ti.dag_id}",
        f"Görev: {ti.task_id}, {ti.try_number} denemede de başarısız",
        f"Hata: {hata.strip()}",
        f"Yapılacak iş: RUNBOOK.md, {satir}. satır",
        f"https://github.com/{kullanici}/{depo}/blob/main/RUNBOOK.md",
    ]))


def yayin_haberi(context):
    """on_success_callback: platformun son görevi bitince gelen mesaj."""
    kullanici, depo = depo_adresi()
    yil, ay, gun = context["ds"].split("-")    # 2024-02-11 -> 11 Şubat 2024
    gonder("\n".join([
        "PANEL GÜNCELLENDİ",
        f"Gece: {int(gun)} {AYLAR[int(ay) - 1]} {yil}",
        "Denetim GitHub'da geçince yeni sayılar yayında olur:",
        f"https://{kullanici.lower()}.github.io/{depo}/",
    ]))
