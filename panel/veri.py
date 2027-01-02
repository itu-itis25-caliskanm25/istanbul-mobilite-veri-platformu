"""Panelin veri dosyaları: tablolar -> panel/site/veri/. Çalıştıran: bash panel/veri.sh

1. Gece raporunun yolculuk tablosu (gece/dbt) üretime kurulur ve sınanır.
2. Panelin tabloları (panel/dbt) kurulur ve sınanır. Bir test geçmezse panel eski haliyle kalır.
3. Sayfaların okuduğu JSON dosyaları yazılır: şehir özeti, hatlar, istasyonlar, köprüler, harita.
4. İndirilebilen veri setleri Parquet olarak, teknik sayfanın kaydı JSON olarak yazılır.
Dosyalar önce .lab/panel_veri klasöründe hazırlanır; hepsi tamamlanınca yalnızca değişenler panele geçer.
"""
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import duckdb

KOK = Path(__file__).resolve().parents[1]
PANEL_VERI = KOK / "panel/site/veri"
HEDEF = KOK / ".lab/panel_veri"          # dosyalar burada hazırlanır
DBT = KOK / "panel/dbt"
ISTANBUL = ZoneInfo("Europe/Istanbul")
METROBUS = ("34", "34A", "34B", "34C", "34G", "34Z")
GUN_TURLERI = ["Hafta içi", "Cumartesi", "Pazar"]


def sayi(n):
    return f"{n:,}".replace(",", ".")


def yaz(ad, icerik):
    """JSON dosyası yer kaplamasın diye boşluksuz yazılır."""
    yol = HEDEF / ad
    yol.write_text(json.dumps(icerik, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return yol.stat().st_size


def yuvarla(x):
    """Küçük hatlarda tek ondalık kalır, büyük sayılar tam sayıya yuvarlanır."""
    if x is None:
        return None
    x = float(x)
    return round(x, 1) if x < 20 else round(x)


def dizi(satirlar, boy, bos=0):
    """(sıra, değer) çiftlerinden sabit boylu liste."""
    liste = [bos] * boy
    for i, deger in satirlar:
        liste[i] = deger
    return liste


def baglan():
    b = duckdb.connect()
    b.execute((KOK / ".lab/baglan.sql").read_text(encoding="utf-8"))
    b.execute("USE lake.gold")
    # Olağan gün: resmi tatil, yarıyıl tatili ve Ramazan dışındaki gün. Saat saat ortalamalar bu günlerden alınır.
    b.execute(f"""
        CREATE TEMP TABLE hs AS
        SELECT CASE WHEN h.hat IN {METROBUS} THEN 'METROBUS' ELSE h.hat END AS hat, h.gun, h.saat, g.gun_turu,
               g.ozel_gun IS NULL AS olagan, sum(h.yolculuk)::BIGINT AS y
        FROM lake.gold.hat_saatlik h JOIN lake.gold.gunler g USING (gun) GROUP BY ALL""")
    b.execute("""
        CREATE TEMP TABLE gunluk AS
        SELECT g.gun, g.gun_adi, g.gun_turu, g.ozel_gun, g.ozel_gun IS NULL AS olagan, sum(hs.y)::BIGINT AS y
        FROM lake.gold.gunler g JOIN hs USING (gun) GROUP BY ALL ORDER BY g.gun""")
    b.execute("""
        CREATE TEMP TABLE hat AS
        SELECT CASE WHEN alt_tur = 'Metrobüs' THEN 'METROBUS' ELSE hat END AS hat,
               CASE WHEN alt_tur = 'Metrobüs' THEN 'Metrobüs' ELSE kisa_ad END AS ad,
               CASE WHEN alt_tur = 'Metrobüs' THEN 'Beylikdüzü – Söğütlüçeşme' ELSE guzergah END AS guzergah,
               tur, alt_tur, min(ilk_gun) AS ilk, max(son_gun) AS son, sum(yolculuk)::BIGINT AS y
        FROM lake.gold.hatlar GROUP BY ALL""")
    return b


def sehir(b):
    """Ana sayfanın verisi."""
    q = lambda s: b.execute(s).fetchall()
    ilk, son = q("SELECT min(gun)::VARCHAR, max(gun)::VARCHAR FROM gunluk")[0]
    trafik = q("SELECT min(DATE_TIME)::DATE::VARCHAR, max(DATE_TIME)::DATE::VARCHAR, count(DISTINCT DATE_TIME::DATE), count(*) FROM lake.bronze.trafik")[0]
    saatlik = {t: dizi(q(f"SELECT saat, round(sum(y) / (SELECT count(*) FROM gunluk WHERE olagan AND gun_turu = '{t}'))::BIGINT "
                         f"FROM hs WHERE olagan AND gun_turu = '{t}' GROUP BY saat"), 24) for t in GUN_TURLERI}
    donem = lambda a, z: dizi(q(f"SELECT saat, round(sum(y) / count(DISTINCT gun))::BIGINT FROM hs WHERE gun_turu = 'Hafta içi' "
                                f"AND gun BETWEEN '{a}' AND '{z}' GROUP BY saat"), 24)
    toplam = q("SELECT sum(y)::BIGINT FROM gunluk")[0][0]
    hatlar = q("""SELECT h.hat, h.ad, h.guzergah, h.alt_tur, round(sum(s.y) / count(DISTINCT s.gun))::BIGINT AS gunluk
                  FROM hs s JOIN hat h USING (hat) WHERE s.olagan AND s.gun_turu = 'Hafta içi' GROUP BY ALL ORDER BY gunluk DESC LIMIT 10""")
    kopru = q("""SELECT k.kopru, k.saat, round(median(k.ort_hiz))::INT, round(median(k.ort_arac))::INT
                 FROM lake.gold.kopru_saatlik k JOIN lake.gold.gunler g ON g.gun = k.tarih
                 WHERE g.gun_turu = 'Hafta içi' AND NOT g.resmi_tatil GROUP BY ALL ORDER BY ALL""")
    return {
        "donem": {"yolculuk": [ilk, son], "trafik": [trafik[0], trafik[1]], "trafik_gun": trafik[2]},
        "toplam": {"yolculuk": toplam, "hat": q("SELECT count(*) FROM hat")[0][0],
                   "istasyon": q("SELECT count(DISTINCT (hat, istasyon)) FROM lake.gold.istasyon_saatlik")[0][0],
                   "trafik_noktasi": q("SELECT count(DISTINCT nokta) FROM lake.gold.trafik_noktalari")[0][0], "trafik_olcumu": trafik[3]},
        "gunluk_ortalama": dict(q("SELECT gun_turu, round(avg(y))::BIGINT FROM gunluk WHERE olagan GROUP BY 1")),
        "tur_payi": dict(q("SELECT h.tur, round(100.0 * sum(s.y) / (SELECT sum(y) FROM hs), 1) FROM hs s JOIN hat h USING (hat) GROUP BY 1 ORDER BY 2 DESC")),
        "saatlik": saatlik,
        "ramazan": {"once": donem("2024-02-19", "2024-03-08"), "ramazan": donem("2024-03-11", "2024-03-29")},
        "gunler": [{"gun": g, "ad": a, "yolculuk": y, "ozel": o} for g, a, y, o in q("SELECT gun::VARCHAR, gun_adi, y, ozel_gun FROM gunluk ORDER BY gun")],
        "hatlar": [dict(zip(("hat", "ad", "guzergah", "tur", "gunluk"), h)) for h in hatlar],
        "kopruler": [{"ad": k, "hiz": [x[2] for x in kopru if x[0] == k], "arac": [x[3] for x in kopru if x[0] == k]} for k in dict.fromkeys(x[0] for x in kopru)],
    }


def hatlar(b):
    """Keşfet sayfası: hat listesi ve her hattın saat saat, gün gün yolculuğu."""
    gun_sayisi = {(h, t): n for h, t, n in b.execute("""
        SELECT h.hat, g.gun_turu, count(*) FROM hat h JOIN gunluk g ON g.gun BETWEEN h.ilk AND h.son AND g.olagan GROUP BY ALL""").fetchall()}
    saat, gun = {}, {}
    for h, t, s, y in b.execute("SELECT hat, gun_turu, saat, sum(y) FROM hs WHERE olagan GROUP BY ALL").fetchall():
        saat.setdefault(h, [[0] * 24 for _ in GUN_TURLERI])[GUN_TURLERI.index(t)][s] = yuvarla(y / gun_sayisi[(h, t)])
    ilk = b.execute("SELECT min(gun) FROM gunluk").fetchone()[0]
    adet = b.execute("SELECT count(*) FROM gunluk").fetchone()[0]
    for h, g, y in b.execute("SELECT hat, gun, sum(y)::BIGINT FROM hs GROUP BY ALL").fetchall():
        gun.setdefault(h, [0] * adet)[(g - ilk).days] = y
    liste = [{"k": k, "a": a, "g": g, "t": t, "y": y} for k, a, g, t, y in
             b.execute("SELECT hat, ad, guzergah, alt_tur, y FROM hat ORDER BY y DESC, hat").fetchall()]
    return liste, {h["k"]: {"s": saat.get(h["k"], [[0] * 24] * 3), "g": gun[h["k"]]} for h in liste}


def istasyonlar(b):
    """Raylı hatların istasyonları: olağan günlerde hafta içi ve hafta sonu saat saat ortalama."""
    sonuc = {}
    for h, i, ici, s, y, n in b.execute("""
        WITH acik AS (SELECT hat, istasyon, min(gun) ilk, max(gun) son FROM lake.gold.istasyon_saatlik GROUP BY ALL),
             gunler AS (SELECT a.hat, a.istasyon, g.gun_turu = 'Hafta içi' ici, count(*) n FROM acik a JOIN gunluk g ON g.gun BETWEEN a.ilk AND a.son AND g.olagan GROUP BY ALL)
        SELECT i.hat, i.istasyon, g.gun_turu = 'Hafta içi' AS ici, i.saat, sum(i.yolculuk), any_value(n.n)
        FROM lake.gold.istasyon_saatlik i JOIN gunluk g ON g.gun = i.gun AND g.olagan
        JOIN gunler n ON n.hat = i.hat AND n.istasyon = i.istasyon AND n.ici = (g.gun_turu = 'Hafta içi') GROUP BY ALL ORDER BY ALL""").fetchall():
        sonuc.setdefault(h, {}).setdefault(i, [[0] * 24, [0] * 24])[0 if ici else 1][s] = yuvarla(y / n)
    return {h: sorted(({"a": i, "s": s} for i, s in ist.items()), key=lambda x: -sum(x["s"][0])) for h, ist in sonuc.items()}


def kopruler(b):
    sonuc = {}
    for k, t, s, hiz, arac in b.execute("""
        SELECT k.kopru, g.gun_turu, k.saat, round(median(k.ort_hiz))::INT, round(median(k.ort_arac))::INT
        FROM lake.gold.kopru_saatlik k JOIN lake.gold.gunler g ON g.gun = k.tarih WHERE NOT g.resmi_tatil GROUP BY ALL""").fetchall():
        d = sonuc.setdefault(k, {"hiz": [[None] * 24 for _ in GUN_TURLERI], "arac": [[None] * 24 for _ in GUN_TURLERI]})
        d["hiz"][GUN_TURLERI.index(t)][s], d["arac"][GUN_TURLERI.index(t)][s] = hiz, arac
    for k, ay, hiz in b.execute("""
        SELECT k.kopru, month(k.tarih), round(median(k.ort_hiz), 1)::DOUBLE FROM lake.gold.kopru_saatlik k JOIN lake.gold.gunler g ON g.gun = k.tarih
        WHERE g.gun_turu = 'Hafta içi' AND NOT g.resmi_tatil AND k.saat BETWEEN 7 AND 20 GROUP BY ALL""").fetchall():
        sonuc[k].setdefault("ay", [None] * 12)[ay - 1] = hiz
    return [{"ad": k, **sonuc[k]} for k in sorted(sonuc)]


def harita(b):
    """Trafik haritası: noktaların yeri, her saatin araç sayısı ve hızı. Değerler nokta sırası x 24 saat diye art arda durur."""
    noktalar = b.execute("SELECT nokta, any_value(enlem), any_value(boylam) FROM lake.gold.trafik_noktalari GROUP BY 1 ORDER BY 1").fetchall()
    sira = {n[0]: i for i, n in enumerate(noktalar)}
    d = {a: {t: [None] * (24 * len(noktalar)) for t in ("ici", "sonu")} for a in ("arac", "hiz")}
    for n, t, s, arac, hiz in b.execute("SELECT nokta, gun_turu, saat, arac, hiz FROM lake.gold.trafik_noktalari").fetchall():
        i, k = sira[n] * 24 + s, "ici" if t == "Hafta içi" else "sonu"
        d["arac"][k][i], d["hiz"][k][i] = arac, hiz
    return {"nokta": [[e, y] for _, e, y in noktalar], "arac": d["arac"]}, d["hiz"]


SETLER = {    # indirilebilen veri setleri: dosya adı, sorgu ve kolonların okunur adı
    "hatlarin_saatlik_yolculugu": ("SELECT hat, gun, saat, yolculuk FROM lake.gold.hat_saatlik ORDER BY hat, gun, saat"),
    "hatlarin_gunluk_yolculugu": ("SELECT h.hat, d.guzergah, d.alt_tur AS tur, h.gun, sum(h.yolculuk)::BIGINT AS yolculuk FROM lake.gold.hat_saatlik h "
                                  "JOIN lake.gold.hatlar d USING (hat) GROUP BY ALL ORDER BY h.hat, h.gun"),
    "istasyonlarin_saatlik_yolculugu": ("SELECT d.kisa_ad AS hat, i.istasyon, i.gun, i.saat, i.yolculuk FROM lake.gold.istasyon_saatlik i "
                                        "JOIN lake.gold.hatlar d USING (hat) ORDER BY ALL"),
    "koprulerin_saatlik_trafigi": ("SELECT kopru, tarih AS gun, saat, ort_arac AS arac, ort_hiz AS hiz FROM lake.gold.kopru_saatlik ORDER BY ALL"),
    "trafik_haritasi_noktalari": ("SELECT nokta, enlem, boylam, gun_turu, saat, arac, hiz FROM lake.gold.trafik_noktalari ORDER BY ALL"),
    "hatlar": ("SELECT hat, kisa_ad AS ad, guzergah, tur, alt_tur, ilk_gun, son_gun, yolculuk FROM lake.gold.hatlar ORDER BY yolculuk DESC, hat"),
    "takvim": ("SELECT gun, gun_adi, gun_turu, ozel_gun, resmi_tatil FROM lake.gold.gunler ORDER BY gun"),
}


KOD = [    # teknik sayfanın bağlantıları; depoda olmayan yol listeye girmez
    ("panel/aylik_yukle.py", "Aylık dosyaların yüklenmesi"), ("dbt/models", "Temizlik adımı"), ("panel/dbt/models", "Panelin tabloları"), ("panel/dbt/tests", "Denetimler"),
    ("dags/platform.py", "Gece akışı"), ("spark/kopru_saatlik.sql", "Köprü hesabı"), ("akis", "Olay akışı"),
    (".github/workflows/yayin.yml", "Yayın hattı"), ("panel/veri.py", "Panelin veri dosyaları"), ("panel/site", "Bu sitenin kendisi"),
]


def setler(b):
    tanim = json.loads((KOK / "panel/setler.json").read_text(encoding="utf-8"))
    liste = []
    for ad, sorgu in SETLER.items():
        yol = HEDEF / f"{ad}.parquet"
        parca = 30_000 if ad == "hatlarin_saatlik_yolculugu" else 122_880    # küçük parça: tek hattı soran sayfa az veri indirir
        satir = b.execute(f"COPY ({sorgu}) TO '{yol}' (FORMAT parquet, ROW_GROUP_SIZE {parca})").fetchone()[0]
        kolonlar = b.execute(f"DESCRIBE {sorgu}").fetchall()
        t = tanim[ad]
        liste.append({"ad": ad, **{k: t[k] for k in ("baslik", "aciklama", "donem", "tablo")}, "satir": satir, "boyut": yol.stat().st_size,
                      "kolonlar": [{"ad": k[0], "tip": "sayi" if re.match(r"BIGINT|INTEGER|DOUBLE|DECIMAL", k[1]) else "gun" if k[1] == "DATE" else "metin",
                                    "baslik": t["kolonlar"][k[0]][0], "aciklama": t["kolonlar"][k[0]][1]} for k in kolonlar]})
    return liste


def istasyon_gunluk(b):
    """Raylı istasyonların gün gün geçişi: hat kodu -> istasyon -> 91 günün sayısı."""
    ilk, adet = b.execute("SELECT min(gun), count(*) FROM gunluk").fetchone()
    sonuc = {}
    for h, i, g, y in b.execute("SELECT hat, istasyon, gun, sum(yolculuk)::BIGINT FROM lake.gold.istasyon_saatlik GROUP BY ALL ORDER BY ALL").fetchall():
        sonuc.setdefault(h, {}).setdefault(i, [0] * adet)[(g - ilk).days] = y
    return sonuc


def teknik(b, basla):
    """Teknik sayfa: platformun bütün tabloları, katmanları ve test sonuçları."""
    tanim = json.loads((KOK / "panel/tablolar.json").read_text(encoding="utf-8"))
    tablolar = []
    for sema, kisa in b.execute("SELECT schema_name, table_name FROM duckdb_tables() WHERE database_name = 'lake' ORDER BY ALL").fetchall():
        ad = f"{sema}.{kisa}"
        if ad not in tanim["tablolar"]:
            continue
        son = b.execute(f"SELECT epoch(timestamp_ms), summary FROM iceberg_snapshots('lake.{ad}') ORDER BY timestamp_ms, sequence_number").fetchall()
        if not son:
            continue
        t = dict(tanim["tablolar"][ad])
        yedek = t.pop("yedek", {})
        if not (KOK / t["dosya"]).is_file():    # tabloyu bu depoda başka bir dosya kurduysa o yazılır; kod yoksa bağlantı verilmez
            t.update({"dosya": ""} | yedek)
        tablolar.append({"ad": ad, "katman": sema, **t, "satir": b.execute(f"SELECT count(*) FROM lake.{ad}").fetchone()[0],
                         "kolon": len(b.execute(f"DESCRIBE lake.{ad}").fetchall()), "boyut": int(son[-1][1].get("total-files-size", 0)),
                         "surum": len(son), "yenilendi": datetime.fromtimestamp(son[-1][0], ISTANBUL).strftime("%Y-%m-%d %H:%M")})
    testler = []
    for r in json.loads((DBT / "target/run_results.json").read_text(encoding="utf-8"))["results"]:
        if r["unique_id"].startswith("test."):
            testler.append({"ad": r["unique_id"].split(".")[2], "gecti": r["status"] == "pass"})
    # Gece akışı ile aylık dosya aynı günleri ayrı ayrı sayar; iki sonuç eşit olmalı
    gece = b.execute("""SELECT count(DISTINCT gun), sum(yolculuk)::BIGINT,
        (SELECT sum(yolculuk)::BIGINT FROM lake.gold.hat_saatlik WHERE gun IN (SELECT gun FROM lake.gold.yolculuk_gunluk)) FROM lake.gold.yolculuk_gunluk""").fetchone()
    if gece[1] != gece[2]:
        sys.exit(f"HATA: gece akışı {sayi(gece[1])}, aylık dosya {sayi(gece[2])} yolculuk sayıyor; panel eski haliyle kaldı.")
    # Dosyalardaki toplam: iki kez bulunan üç günün ikinci kopyası çıkınca paneldeki toplam kalır
    dosyada, kopya = b.execute("""SELECT sum(number_of_passage)::BIGINT,
        (sum(number_of_passage) FILTER (transition_date IN ('2024-01-10', '2024-02-14', '2024-03-13')) // 2)::BIGINT
        FROM (SELECT transition_date, number_of_passage FROM lake.bronze.toplu_ulasim UNION ALL SELECT transition_date, number_of_passage FROM lake.bronze.toplu_ulasim_mart)""").fetchone()
    q = lambda s: b.execute(s).fetchone()[0]
    adlar = "read_csv('panel/dbt/adlar/istasyon_adlari.csv', header = true, all_varchar = true)"
    return {"tablolar": tablolar, "kaynaklar": tanim["kaynaklar"], "panel": tanim["panel"], "aktarim": datetime.now(ISTANBUL).strftime("%Y-%m-%d"),
            "ham": {"dosya": q("SELECT count(DISTINCT _kaynak_dosya) FROM (SELECT _kaynak_dosya FROM lake.bronze.toplu_ulasim UNION ALL SELECT _kaynak_dosya FROM lake.bronze.toplu_ulasim_mart UNION ALL SELECT _kaynak_dosya FROM lake.bronze.trafik)"),
                    "yolculuk": sum(t["satir"] for t in tablolar if t["ad"].startswith("bronze.toplu_ulasim")), "trafik": sum(t["satir"] for t in tablolar if t["ad"] == "bronze.trafik")},
            "adlar": {"yazim": q(f"SELECT count(*) FROM {adlar}"), "istasyon": q(f"SELECT count(DISTINCT (hat, istasyon)) FROM {adlar}")},
            "toplam": {"dosyada": dosyada, "kopya": kopya, "panelde": q("SELECT sum(yolculuk)::BIGINT FROM lake.gold.hat_saatlik")},
            "setler": len(SETLER), "kod": [k for k in KOD if (KOK / k[0]).exists()],
            "testler": testler, "gece": {"gun": gece[0], "gece": gece[1], "aylik": gece[2]}, "sure": round(time.time() - basla)}


def dbt(proje, *secim):
    """dbt projesini üretime kurar ve testlerini çalıştırır. Geçmezse nedenini yazar ve durur; panele dokunulmaz."""
    p = subprocess.run(["dbt-core", "--no-use-colors", "build", "--project-dir", proje, *secim], cwd=KOK, capture_output=True, text=True)
    ozet = re.search(r"Done\. PASS=(\d+) WARN=\d+ ERROR=(\d+)", p.stdout)
    if ozet and ozet.group(2) == "0":
        return len(re.findall(r"\[PASS in", p.stdout))
    if "yolculuk_toplami" in p.stdout and "FAIL" in p.stdout:
        sys.exit("HATA: yolculuk_gunluk tablosunun testi geçmedi; panel eski haliyle kaldı. Ayrıntı: bash panel/denetle.sh")
    hata = [re.sub(r"^\d\d:\d\d:\d\d\s+", "", x) for x in p.stdout.splitlines() if re.search(r"FAIL|ERROR|Error", x)]
    sys.exit(f"HATA: {proje} kurulamadı ya da bir testi geçmedi; panel eski haliyle kaldı.\n" + "\n".join(hata[:4]))


def panele_gecir():
    """Hazırlanan dosyalardan yalnızca değişenler panele kopyalanır: depoya da yalnızca onlar gider."""
    PANEL_VERI.mkdir(parents=True, exist_ok=True)
    for eski in PANEL_VERI.iterdir():
        if not (HEDEF / eski.name).exists():
            eski.unlink()
    for yeni in HEDEF.iterdir():
        hedef = PANEL_VERI / yeni.name
        if not hedef.exists() or hedef.read_bytes() != yeni.read_bytes():
            shutil.copyfile(yeni, hedef)


def main():
    basla = time.time()
    shutil.rmtree(HEDEF, ignore_errors=True)
    HEDEF.mkdir(parents=True)
    print("1/4 Gece raporunun yolculuk tablosu", flush=True)
    dbt("gece/dbt", "--select", "yolculuk_gunluk", "yolculuk_toplami")
    print("2/4 Panelin tabloları ve testleri", flush=True)
    test = dbt("panel/dbt")
    b = baglan()
    print("3/4 Sayfaların verisi", flush=True)
    liste, detay = hatlar(b)
    noktalar, hiz = harita(b)
    ozet = sehir(b)
    for ad, icerik in (("sehir.json", ozet), ("hatlar.json", liste), ("hat_detay.json", detay), ("istasyonlar.json", istasyonlar(b)),
                       ("istasyon_gunluk.json", istasyon_gunluk(b)), ("kopruler.json", kopruler(b)), ("harita.json", noktalar), ("harita_hiz.json", hiz)):
        yaz(ad, icerik)
    print("4/4 İndirilebilen veri setleri ve teknik sayfa", flush=True)
    yaz("setler.json", setler(b))
    yaz("teknik.json", teknik(b, basla))
    yaz("aktarim.json", {"zaman": datetime.now(ISTANBUL).strftime("%Y-%m-%d %H:%M")})
    b.close()
    panele_gecir()
    mb = f"{sum(d.stat().st_size for d in PANEL_VERI.iterdir()) / 1e6:.1f}".replace(".", ",")
    print(f"\nHAZIR: panelin verisi yazıldı ({mb} MB). {sayi(ozet['toplam']['yolculuk'])} yolculuk, {ozet['toplam']['hat']} hat, {test} test geçti.")


if __name__ == "__main__":
    main()
