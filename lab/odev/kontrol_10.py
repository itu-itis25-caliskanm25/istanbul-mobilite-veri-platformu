"""Bitirme projesinin kontrolü.

Kullanım: make odev-kontrol N=10
Airflow'un açık olması gerekmez. Betik yedi adımı sınar: denetim, kendi bulgunuz, gece uyarısı, platform zinciri, vitrin,
depo ve canlı panel. Canlı panel adımı internetteki sayfanızı açar ve deponuzdakiyle karşılaştırır. Yedi adım da TAMAM
olunca altı karakterlik kanıt kodunu yazar. Kanıt kodu ve depo bağlantısı Airtable'a yüklenir.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

LAB_KOK = Path(os.environ.get("LAB_KOK", Path(__file__).resolve().parents[2]))
SITE = LAB_KOK / "panel/site"


def git(*arg):
    return subprocess.run(["git", *arg], cwd=LAB_KOK, capture_output=True, text=True).stdout.strip()


def oku(yol):
    dosya = LAB_KOK / yol
    return dosya.read_text(encoding="utf-8") if dosya.exists() else ""


def depo_adi():
    m = re.search(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?$", git("config", "--get", "remote.origin.url"))
    return m.groups() if m else (None, None)


def panel_adresi():
    kullanici, depo = depo_adi()
    return f"https://{(kullanici or '').lower()}.github.io/{depo}/"


def denetim():
    sonuc = subprocess.run(["bash", "panel/denetle.sh"], cwd=LAB_KOK, capture_output=True, text=True)
    if sonuc.returncode != 0:
        hata = next((s.strip() for s in sonuc.stdout.splitlines() if " HATA " in s), "denetim çalışmadı")
        return False, f"{re.sub(r'\s+', ' ', hata)}. Ayrıntı: bash panel/denetle.sh"
    if not (SITE / "veri/aktarim.json").exists():
        return False, "panelin verisi yok: bash panel/veri.sh"
    return True, "dört kontrol geçti"


def bulgu():
    kod = oku("panel/site/bulgum.js").lstrip()
    if not kod or kod.startswith("// yer-tutucu"):
        return False, "panel/site/bulgum.js henüz boş; Uygulama 3'te AI asistanının yazdığı kod bu dosyaya yazılır"
    if kod.startswith("// ornek-bulgu"):
        return False, "panel/site/bulgum.js hazır örneği taşıyor; projede kendi bulgunuz olmalı (panel/istek.md)"
    baslik = re.search(r"baslik\s*:\s*[\"'`]([^\"'`$]+)", kod)
    return True, f"ana sayfada kendi bulgunuz var{': ' + baslik.group(1).strip() if baslik else ''}"


def uyari():
    if not re.search(r"^[^#\n]*\bon_failure_callback[\"']?\s*[:=]\s*uyari_gonder\b", oku("dags/u10_2_uyari.py"), re.M):
        return False, "dags/u10_2_uyari.py dosyasında ① satırı eksik: on_failure_callback"
    if "Zincir: u10_2_uyari" not in oku(".lab/uyarilar.log"):
        return False, "12 Şubat gecesinin uyarısı kayıtta yok; Uygulama 2'nin DAG'ı tetiklenir"
    kanal = "Telegram'a gitti" if "TELEGRAM_SOHBET" in oku(".lab/uyari.env") else "kayda yazıldı"
    return True, f"12 Şubat gecesinin uyarısı {kanal}"


def bagimliliklar(metin):
    """a >> b ve [a, b] >> c satırlarından görev çiftleri; satırlara nasıl bölündüğü fark etmez."""
    ciftler = set()
    for satir in metin.splitlines():
        parcalar = [re.findall(r"\w+", p) for p in satir.split("#")[0].split(">>")]
        for onceki, sonraki in zip(parcalar, parcalar[1:]):
            ciftler |= {(a, b) for a in onceki for b in sonraki}
    return ciftler


def platform():
    gerekli = {("kopru", "panel_verisi"), ("yolculuk", "panel_verisi"), ("panel_verisi", "denetim"), ("denetim", "yayin")}
    if not gerekli <= bagimliliklar(oku("dags/platform.py")):
        return False, "dags/platform.py dosyasında ① satırı eksik: iki kol panele bağlanmamış"
    gece = re.search(r"Panel verisi: (2024-02-\d\d) gecesi", git("log", "--format=%s", "-200"))
    if not gece:
        return False, ("platform DAG'ının depoya gönderdiği panel verisi yok; arayüzde platform için 11 Şubat gecesi "
                       "geriye dönük çalıştırılır")
    return True, f"{gece.group(1)} gecesi uçtan uca çalıştı ve panelin verisini depoya gönderdi"


def vitrin():
    metin = oku("README.md")
    if "## Verdiğim Bir Karar" not in metin or "## Beni En Çok Uğraştıran" not in metin:
        return False, "README.md henüz platformunuzu anlatmıyor: bash oturumlar/10/vitrin.sh"
    try:
        kunye = json.loads(oku("panel/site/kunye.json"))
    except ValueError:
        return False, "panel/site/kunye.json okunamıyor: bash oturumlar/10/vitrin.sh yeniden yazar"
    if kunye.get("ad", "Ad Soyad") == "Ad Soyad" or len(kunye.get("hata", "")) < 40 or len(kunye.get("karar", "")) < 40:
        return False, "panelin künyesi eksik (ad, uğraştıran sorun, karar): bash oturumlar/10/vitrin.sh"
    if panel_adresi().lower() not in metin.lower():
        return False, f"README.md dosyasında panelin adresi yok: {panel_adresi()}"
    return True, "README ve panelin künyesi sizi ve platformu anlatıyor"


def depo():
    durum = subprocess.run(["git", "status", "--porcelain", "--", "dags", "gece", "panel", "README.md", "RUNBOOK.md",
                            ".github"], cwd=LAB_KOK, capture_output=True, text=True).stdout
    degisen = [s[3:] for s in durum.splitlines() if not s.endswith("panel/istek.md")]
    if degisen:
        return False, f"gönderilmemiş değişiklik var: {', '.join(degisen[:3])}. git add -A, git commit, git push"
    subprocess.run(["git", "fetch", "--quiet", "origin"], cwd=LAB_KOK, capture_output=True)
    ileride = git("rev-list", "--count", "@{upstream}..HEAD")
    if not ileride:
        return False, "dalınız GitHub'a hiç gönderilmemiş: git push --set-upstream origin main"
    if ileride != "0":
        return False, f"{ileride} commit GitHub'a gönderilmemiş: git push"
    return True, "bütün değişiklikler GitHub'da"


def canli_panel():
    adres = panel_adresi()
    yerel = json.loads((SITE / "veri/aktarim.json").read_text(encoding="utf-8"))
    canli = None
    for _ in range(12):    # yayın bir iki dakika sürebilir
        try:
            def getir(ad):
                istek = urllib.request.Request(f"{adres}{ad}?{int(time.time())}", headers={"Cache-Control": "no-cache"})
                with urllib.request.urlopen(istek, timeout=20) as yanit:
                    return yanit.read()
            canli = json.loads(getir("veri/aktarim.json"))
            if canli["zaman"] == yerel["zaman"] and all(getir(ad) == (SITE / ad).read_bytes() for ad in ("bulgum.js", "kunye.json")):
                return True, f"{adres} yayında; verisi, bulgusu ve künyesi deponuzdakiyle aynı"
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            pass
        time.sleep(10)
    if canli is None:
        return False, (f"{adres} açılmıyor. Depoda Settings, Pages, Source: GitHub Actions seçili olmalı ve Actions "
                       "sayfasındaki son çalıştırma yeşil bitmeli")
    return False, "canlı panel deponuzdakinden eski; Actions sayfasındaki son çalıştırma yeşil bitince kontrol tekrarlanır"


def main():
    os.chdir(LAB_KOK)
    kullanici, _ = depo_adi()
    print("Bitirme projesi sınanıyor. Canlı panel adımı iki dakikaya kadar sürebilir.\n")
    if kullanici is None or kullanici == "veri-muhendisligi-bootcamp":
        print("HATA: depo sizin hesabınızda değil. Bitirme projesi kendi GitHub hesabınızdaki depoda teslim edilir.")
        sys.exit(1)
    adimlar = [("Denetim", denetim), ("Bulgu", bulgu), ("Uyarı", uyari), ("Platform", platform), ("Vitrin", vitrin), ("Depo", depo),
               ("Canlı panel", canli_panel)]
    hepsi = True
    for ad, islem in adimlar:
        if ad == "Canlı panel" and not hepsi:
            print(f"  {ad:<12}{'-':<7}önceki adımlar TAMAM olduğunda sınanır")
            continue
        tamam, ayrinti = islem()
        print(f"  {ad:<12}{'TAMAM' if tamam else 'HATA':<7}{ayrinti}", flush=True)
        hepsi = hepsi and tamam
    print()
    if hepsi:
        toplam = json.loads((SITE / "veri/sehir.json").read_text(encoding="utf-8"))["toplam"]["yolculuk"]
        kod = hashlib.sha256(f"odev-10|{kullanici.lower()}|{toplam}".encode()).hexdigest()[:6].upper()
        print(f"Bitirme projesi tamam. Kanıt kodu: {kod} (GitHub kullanıcısı: {kullanici})")
        sys.exit(0)
    print("Bitirme projesi tamamlanmadı. HATA satırındaki açıklama eksik adımı gösterir.")
    sys.exit(1)


if __name__ == "__main__":
    main()
