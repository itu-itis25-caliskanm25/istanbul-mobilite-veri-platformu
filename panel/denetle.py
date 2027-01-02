"""Yayından önceki dört kontrol. Çalıştıran: bash panel/denetle.sh

1. Gizli bilgi       Depoya giden dosyalarda anahtar ya da parola var mı?
2. Python dosyaları  DAG dosyaları ve betikler hatasız derleniyor mu?
3. dbt modelleri     Modeller kuruluyor ve testleri geçiyor mu? Gold'daki sayı silver'ı tutuyor mu?
4. Panel             Veri dosyaları birbirini tutuyor mu? Kişisel bulgunun sayıları veriden mi hesaplanıyor?
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb

KOK = Path(__file__).resolve().parents[1]
GITHUB = os.environ.get("GITHUB_ACTIONS") == "true" or not (KOK / ".lab/baglan.sql").exists()
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

# Bilinen anahtar biçimleri. Kural: bulunan değer ekrana yazılmaz, yalnızca dosyası ve satırı yazılır.
KALIPLAR = {
    "Telegram bot anahtarı": r"(?<![0-9:])\d{8,10}:AA[A-Za-z0-9_-]{30,45}(?![\w-])",
    "GitHub anahtarı": r"\bgh[pousr]_[A-Za-z0-9]{36,}|\bgithub_pat_[A-Za-z0-9_]{50,}",
    "AWS anahtarı": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    "Google anahtarı": r"\bAIza[0-9A-Za-z_-]{35}\b",
    "AI servisi anahtarı": r"\bsk-[A-Za-z0-9_-]{32,}",
    "özel anahtar": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}


def sayi(n):
    return f"{n:,}".replace(",", ".")


def tarih(t):
    return f"{t.day} {AYLAR[t.month - 1]}"


def gizli_bilgi():
    """1. Depodaki ve depoya eklenecek dosyalar taranır; .gitignore'un dışarıda tuttuğu dosyalar depoya gitmez."""
    liste = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=KOK, capture_output=True, text=True)
    dosyalar = [d for d in liste.stdout.splitlines() if d]
    lab_gizlileri = []
    ortam = KOK / ".lab/ortam.env"
    if ortam.exists():    # lab'ın kendi anahtarı da aranır; değeri hiçbir yere yazılmaz
        for ad, deger in re.findall(r"^(?:export )?(\w*(?:GIZLI|PAROLA|SIFRE)\w*)=[\"']?([^\"'\s]{12,})", ortam.read_text(), re.M):
            lab_gizlileri.append(deger)
    bulunan = []
    for ad in dosyalar:
        yol = KOK / ad
        if ad.startswith(".lab/"):
            bulunan.append(f"{ad}: lab'ın gizli dosyası depoya eklenmiş")
            continue
        if not yol.is_file() or yol.stat().st_size > 2_000_000:
            continue
        ham = yol.read_bytes()
        if b"\0" in ham[:4096]:
            continue
        for no, satir in enumerate(ham.decode("utf-8", "ignore").splitlines(), 1):
            for tur, kalip in KALIPLAR.items():
                if re.search(kalip, satir):
                    bulunan.append(f"{ad}, {no}. satır: {tur}")
            if any(g in satir for g in lab_gizlileri):
                bulunan.append(f"{ad}, {no}. satır: lab'ın gizli anahtarı")
    if bulunan:
        return False, "depoya giden dosyalarda gizli bilgi var", bulunan[:5] + [
            "Anahtar dosyadan silinir. Gönderildiyse artık gizli değildir: iptal edilir ve yenisi alınır."]
    return True, f"depoya giden {sayi(len(dosyalar))} dosyada anahtar ya da parola yok", []


def python_dosyalari():
    """2. DAG dosyaları ve panelin betikleri derlenir: yazım hatası olan bir DAG gece hiç çalışmaz."""
    dosyalar = sorted([*KOK.glob("dags/*.py"), *KOK.glob("panel/*.py")])
    for yol in dosyalar:
        try:
            compile(yol.read_text(encoding="utf-8"), str(yol), "exec")
        except SyntaxError as e:
            return False, f"{yol.relative_to(KOK)} derlenmiyor", [f"{e.lineno}. satır: {e.msg}"]
    return True, f"dags ve panel klasörlerindeki {len(dosyalar)} dosya hatasız", []


def dbt_modelleri():
    """3. Gold modeli kurulur, testleri çalışır; sayı tutmuyorsa farkı gün gün yazar."""
    dbt = shutil.which("dbt-core") or shutil.which("dbt")
    komut = [dbt, "--no-use-colors", "build", "--project-dir", "gece/dbt"]
    gecici = None
    if GITHUB:
        gecici = tempfile.mkdtemp()
        db = f"{gecici}/denetim.duckdb"
        b = duckdb.connect(db)
        b.execute("CREATE SCHEMA bronze; CREATE SCHEMA silver; CREATE SCHEMA gold;")
        ornek = KOK / "panel/denetim"
        b.execute(f"CREATE TABLE bronze.toplu_gece AS FROM read_csv('{ornek}/toplu_gece.csv')")
        b.execute(f"CREATE TABLE bronze.trafik_gece AS SELECT * REPLACE (_gece::DATE AS _gece) "
                  f"FROM read_csv('{ornek}/trafik_gece.csv', all_varchar = true)")    # API metin gönderir
        b.close()
        ortam = dict(os.environ, DENETIM_DB=db)
        komut += ["--profiles-dir", "panel/denetim", "--target", "denetim"]
        sema = "gold"
    else:
        ortam = dict(os.environ)
        komut += ["--target", "dev", "--select", "yolculuk_gunluk", "yolculuk_toplami"]
        sema = "dev_gold"
    cikti = subprocess.run(komut, cwd=KOK, capture_output=True, text=True, env=ortam).stdout
    m = re.search(r"Done\. PASS=(\d+) WARN=\d+ ERROR=(\d+)", cikti)
    if m and m.group(2) == "0":
        testler = len(re.findall(r"\[PASS in", cikti))
        yer = "geçici veritabanına, örnek veriyle" if GITHUB else "lake.dev_gold'a, gerçek veriyle"
        return True, f"modeller {yer} kuruldu; {testler} test geçti", []
    if re.search(r"yolculuk_toplami", cikti) and re.search(r"FAIL \d+ yolculuk_toplami", cikti):
        b = duckdb.connect()
        if GITHUB:
            b.execute(f"ATTACH '{db}' AS lake (READ_ONLY)")
        else:
            b.execute((KOK / ".lab/baglan.sql").read_text(encoding="utf-8"))
        farklar = b.execute(f"""
            SELECT gun, g.y, s.y FROM (SELECT gun, sum(yolculuk)::BIGINT y FROM lake.{sema}.yolculuk_gunluk GROUP BY 1) g
            FULL JOIN (SELECT transition_date gun, sum(number_of_passage)::BIGINT y FROM lake.silver.toplu_gece GROUP BY 1) s
            USING (gun) WHERE g.y IS DISTINCT FROM s.y ORDER BY gun""").fetchall()
        b.close()
        satirlar = [f"{tarih(g) + ':':<10}gold {sayi(x or 0)}, silver {sayi(y or 0)} yolculuk"
                    for g, x, y in farklar]
        return False, "yolculuk_gunluk kuruldu ama yolculuk sayısı silver'ı tutmuyor", satirlar + [
            "Model: gece/dbt/models/gold/yolculuk_gunluk.sql"]
    hata = [s.strip() for s in cikti.splitlines() if re.search(r"Error|FAIL|does not|not found|syntax", s)]
    hata = [re.sub(r"^\d\d:\d\d:\d\d\s+", "", s) for s in hata]
    if not cikti.strip() or "Could not find profile" in cikti or "does not have a target named" in cikti:
        hata = ["dbt'nin bağlantı dosyası eksik: önce bash oturumlar/10/hazirlik.sh"]
    return False, "dbt modeli kuramadı", hata[:4] or ["dbt çıktısı okunamadı"]


def js_tara(kod):
    """JavaScript dosyasının ekrana yazılan metinlerini ayıklar. (metinler, sorun) döndürür: metinler (satır, yazı) çiftleri,
    ${...} içinde hesaplanan değerler çıkmış halde; sorun, dosya yarım kalmışsa nedeni."""
    metinler, yigin, i, satir, son = [], [], 0, 1, ""
    while i < len(kod):
        k = kod[i]
        if k == "\n":
            satir += 1
        if kod.startswith("//", i):
            i = (kod + "\n").index("\n", i)
            continue
        if kod.startswith("/*", i):
            bitis = kod.find("*/", i)
            if bitis < 0:
                return metinler, "yorum kapanmamış"
            satir += kod.count("\n", i, bitis)
            i = bitis + 2
            continue
        if k in "\"'" or k == "`" or (k == "}" and yigin and yigin[-1] == "${"):
            if k == "}":
                yigin.pop()
                kapanis = "`"
            else:
                kapanis = k
            j, yazi, bas = i + 1, "", satir
            while j < len(kod) and kod[j] != kapanis:
                if kapanis == "`" and kod.startswith("${", j):
                    break
                if kod[j] == "\n":
                    satir += 1
                    if kapanis != "`":
                        return metinler, f"{bas}. satırdaki yazı kapanmamış"
                yazi += kod[j]
                j += 2 if kod[j] == "\\" else 1
            if j >= len(kod):
                return metinler, f"{bas}. satırdaki yazı kapanmamış"
            metinler.append((bas, yazi))
            if kod[j] == kapanis:
                i, son = j + 1, "x"
            else:
                yigin.append("${")
                i, son = j + 2, "{"
            continue
        if k == "/" and son in "(,=:[!&|?{};":    # düzenli ifade: /.../
            j = i + 1
            while j < len(kod) and kod[j] not in "/\n":
                j += 2 if kod[j] == "\\" else 1
            i, son = j + 1, "x"
            continue
        if k in "([{":
            yigin.append(k)
        elif k in ")]}":
            if not yigin or yigin.pop() != {")": "(", "]": "[", "}": "{"}[k]:
                return metinler, f"{satir}. satırda fazladan {k} var"
        if not k.isspace():
            son = k
        i += 1
    return metinler, "dosya yarım kalmış; asistanın cevabı eksik kopyalanmış olabilir" if yigin else None


ELLE = re.compile(r"\b\d{1,3}(?:\.\d{3})+\b|\b\d+(?:[.,]\d+)?\s*(?:bin|milyon)\b|yüzde\s+\d+|%\s?\d+|\b(?!(?:19|20)\d\d\b)\d{4,}\b", re.I)


def bulgu_dosyasi(yol):
    """panel/site/bulgum.js: AI asistanının yazdığı bölüm. (yazılmış mı, sorunlar) döndürür."""
    kod = yol.read_text(encoding="utf-8") if yol.exists() else ""
    if not kod.strip() or kod.lstrip().startswith("// yer-tutucu"):
        return False, []
    if "```" in kod:
        return True, ["kod kutusunun ``` işaretleri de kopyalanmış; bu satırlar silinir"]
    if not re.search(r"\bbulgu\s*\(", kod):
        return True, ["bulgu(...) çağrısı yok; asistana isteğin tamamı yapıştırılmamış olabilir"]
    metinler, sorun = js_tara(kod)
    node = shutil.which("node")
    if node:    # GitHub'ın makinesinde JavaScript'in kendi denetimi de var
        p = subprocess.run([node, "--check", str(yol)], capture_output=True, text=True)
        hata = next((x for x in p.stderr.splitlines() if "Error" in x), None)
        no = re.search(r"bulgum\.js:(\d+)", p.stderr)
        sorun = f"{no.group(1) + '. satır: ' if no else ''}{hata}" if p.returncode else None
    if sorun:
        return True, [f"dosya çalışmaz: {sorun}"]
    ust = lambda metin: set(re.findall(r"^(?:async\s+)?(?:const|let|var|function|class)\s+(\w+)", metin, re.M))    # dosyanın en dışında tanımlanan adlar
    cakisan = sorted(ust(kod) & set().union(*(ust((yol.parent / d).read_text(encoding="utf-8")) for d in ("site.js", "harita.js", "anasayfa.js"))))
    if cakisan:
        return True, [f"{cakisan[0]} adı panelin kendi betiklerinde de var; dosya çalışmaz. Asistana yazılır: bütün kod bulgu(...) çağrısının içinde olsun"]
    sorunlar = [f"{no}. satırda elle yazılmış sayı: {ELLE.search(yazi).group(0).strip()}. Sayı veriden hesaplanmalı"
                for no, yazi in metinler if ELLE.search(yazi)]
    if any(re.search(r"https?://", yazi) for _, yazi in metinler) or re.search(r"\bimport\b", kod):
        sorunlar.append("dosya dışarıdan bir şey yüklüyor; yalnızca panelin kendi dosyaları kullanılır")
    return True, sorunlar[:4]


def panel():
    """4. Panelin veri dosyaları kendi içinde tutuyor mu, kişisel bulgunun sayıları veriden mi geliyor?"""
    site = KOK / "panel/site"
    veri = site / "veri"
    if not (veri / "aktarim.json").exists():
        return True, "panelin verisi henüz yok; sayfada \"Yayın hattı çalışıyor\" yazar", []
    try:
        oku = lambda ad: json.loads((veri / f"{ad}.json").read_text(encoding="utf-8"))
        toplam, teknik = oku("sehir")["toplam"]["yolculuk"], oku("teknik")
        eksik = [s["ad"] for s in oku("setler") if not (veri / f"{s['ad']}.parquet").exists()]
        if sum(sum(h["g"]) for h in oku("hat_detay").values()) != toplam or teknik["toplam"]["panelde"] != toplam:
            return False, "veri dosyaları birbirini tutmuyor", ["Yeniden yazılır: bash panel/veri.sh"]
        if eksik:
            return False, f"indirilebilen veri seti eksik: {', '.join(eksik)}", ["Yeniden yazılır: bash panel/veri.sh"]
        if not all(t["gecti"] for t in teknik["testler"]) or teknik["gece"]["gece"] != teknik["gece"]["aylik"]:
            return False, "panelin tablolarında geçmeyen bir test var", ["Ayrıntı: bash panel/veri.sh"]
        json.loads((site / "kunye.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as e:
        return False, "panelin dosyaları okunamıyor", [f"{type(e).__name__}: {e}", "Veri yeniden yazılır: bash panel/veri.sh"]
    var, sorunlar = bulgu_dosyasi(site / "bulgum.js")
    if sorunlar:
        return False, "panel/site/bulgum.js yayına hazır değil", sorunlar
    ek = "bulgunun sayıları veriden hesaplanıyor" if var else "kişisel bulgu henüz yazılmadı"
    return True, f"{sayi(toplam)} yolculuk, {len(teknik['testler'])} test geçti; {ek}", []


def main():
    os.chdir(KOK)
    ortam = "denetim ortamı (GitHub'ın makinesi, örnek veri)" if GITHUB else "geliştirme ortamı (lake.dev_gold, gerçek veri)"
    print(f"Denetim · {ortam}\n", flush=True)
    adimlar = [("Gizli bilgi", gizli_bilgi), ("Python dosyaları", python_dosyalari), ("dbt modelleri", dbt_modelleri),
               ("Panel", panel)]
    hepsi = True
    for no, (ad, islem) in enumerate(adimlar, 1):
        tamam, ozet, ayrinti = islem()
        print(f"{no}/4 {ad:<17}{'TAMAM' if tamam else 'HATA':<7}{ozet}", flush=True)
        for satir in ayrinti:
            print(f"{'':28}{satir}", flush=True)
        hepsi = hepsi and tamam
    print()
    if not hepsi:
        print("Denetim geçmedi: panel yayına çıkmaz. HATA satırının altı ne arayacağınızı söyler.")
        sys.exit(1)
    print("Denetim geçti.")


if __name__ == "__main__":
    main()
