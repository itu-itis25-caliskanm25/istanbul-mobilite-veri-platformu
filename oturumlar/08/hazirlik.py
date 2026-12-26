"""Oturum 8 | Hazırlık. hazirlik.sh çalıştırır; tek başına çalıştırılmaz.

Adımlar:
  kart     Oturum 7'de kullanılan turnike olaylarını kart numarası ve kart türüyle birlikte lake.bronze.kart_gecis tablosuna yazar
  gold     lake.gold.durak_yogunluk tablosunu kurar: her durağın 5 dakikalık penceredeki tekrarsız geçişi
  ajan     AI ajanı için ayrı bir kimlik açar: yalnızca gold katmanını okuyabilir. Bağlantı .lab/ajan_baglan.sql
  sina     ajanın gold'u okuyup bronze'u okuyamadığını sınar
  sifirla  Uygulama 3'ün tablosunu siler; öteki adımları baştan çalıştırır

Turnike olayları Oturum 7'dekiyle aynı yoldan üretilir: M2 hattının 16 Ocak 2024 Salı sabahı 08.00-08.30 geçişleri,
m2_sabah.csv'deki gerçek saatlik sayılardan, sabit tohumlu bir rastgele sayı üreteciyle. Kart numarası ve kart türü
eğitim için üretilmiştir; gerçek bir kişiye ya da karta ait değildir. Herkesin tablosu aynı olur.
"""
import csv
import random
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import requests

KOK = Path(__file__).resolve().parents[2]
DURUM = KOK / ".lab"
KAYNAK = Path(__file__).with_name("m2_sabah.csv")
ADRES = "http://localhost:8181/api"
KATALOG = "lakehouse"

TOHUM = 16012024
GUN = datetime(2024, 1, 16, 8, 0)
KOPUK_TURNIKE = "TAKSIM-2"
KOPUK_BAS, KOPUK_SON = GUN + timedelta(minutes=6), GUN + timedelta(minutes=9)
KOPUK_GELIS = GUN + timedelta(minutes=24)
TEKRAR_TURNIKE = "SISLI-3"
TEKRAR_BAS, TEKRAR_SON = GUN + timedelta(minutes=6), GUN + timedelta(minutes=9)

# Kart türleri ve payları. Açık veride M2'nin 16 Ocak 08.00 saatinde indirimli kartlar yüzde 58, tam kartlar yüzde 34,
# ücretsiz kartlar yüzde 7,5. Açık veri ücretsiz kartları tek grupta toplar; burada 65 yaş ve engelli kartı ayrıdır.
KART_TURLERI = [("TAM", 34), ("OGRENCI", 53), ("OGRETMEN", 6), ("65_YAS", 5), ("ENGELLI", 2)]

BEKLENEN_SATIR = 21153      # 21.107 olay ve SISLI-3'ün ikinci kez gönderdiği 46 olay
BEKLENEN_OLAY = 21107
AJAN = "ajan"
AJAN_ROLU = "ajan_rolu"
GOLD_OKUR = "gold_okur"
GOLD_YETKILERI = ["NAMESPACE_LIST", "NAMESPACE_READ_PROPERTIES", "TABLE_LIST", "TABLE_READ_PROPERTIES",
                  "TABLE_READ_DATA", "VIEW_LIST", "VIEW_READ_PROPERTIES"]


def sayi(n):
    return f"{n:,}".replace(",", ".")


# --- Turnike olayları: Oturum 7'nin olay.py'siyle aynı üretim --------------------------------------------------

def istasyonlar():
    with KAYNAK.open(encoding="utf-8") as f:
        return [(r["hat"], r["durak"], int(r["saat_07"]), int(r["saat_08"]), int(r["saat_09"]))
                for r in csv.DictReader(f)]


def dakika_hizi(s07, s08, s09, dk):
    t = dk + 0.5
    saatlik = s07 + (s08 - s07) * (t + 30) / 60 if t < 30 else s08 + (s09 - s08) * (t - 30) / 60
    return saatlik / 60


def turnike_sayisi(saatlik):
    return max(2, min(8, saatlik // 1500 + 2))


def olaylar():
    """08.00-08.30 olayları, olay zamanı sırasıyla. olay_id Oturum 7'nin turnike topic'indekiyle aynıdır."""
    rnd = random.Random(TOHUM)
    liste = []
    for hat, durak, s07, s08, s09 in istasyonlar():
        k = turnike_sayisi(s08)
        for dk in range(0, 40):
            hiz = dakika_hizi(s07, s08, s09, dk)
            adet = int(hiz) + (1 if rnd.random() < hiz - int(hiz) else 0)
            for _ in range(adet):
                zaman = GUN + timedelta(minutes=dk, seconds=rnd.randrange(60))
                turnike = f"{durak}-{rnd.randrange(1, k + 1)}"
                if dk < 30:
                    liste.append({"hat": hat, "durak": durak, "turnike": turnike, "zaman": zaman})
    liste.sort(key=lambda o: (o["zaman"], o["durak"], o["turnike"]))
    for i, o in enumerate(liste, 1):
        o["olay_id"] = f"A{i:06d}"
    return liste


def kart_ekle(liste):
    """Her olaya eğitim için üretilmiş bir kart numarası ve kart türü verir."""
    rnd = random.Random(TOHUM + 8)
    turler = [t for t, _ in KART_TURLERI]
    paylar = [p for _, p in KART_TURLERI]
    kullanilan = set()
    for o in liste:
        while True:
            no = f"K{rnd.randrange(10**9):09d}"
            if no not in kullanilan:
                kullanilan.add(no)
                break
        o["kart_no"] = no
        o["kart_turu"] = rnd.choices(turler, weights=paylar)[0]
    return liste


def satirlar(liste):
    """Tabloya yazılacak satırlar: her olay geldiği anla birlikte. SISLI-3'ün 08.06-08.09 olayları bir saniye arayla
    iki kez gelir; TAKSIM-2'nin aynı aralıktaki olayları bağlantı geri gelince, 08.24'te toplu gelir."""
    sira = []
    for o in liste:
        if o["turnike"] == KOPUK_TURNIKE and KOPUK_BAS <= o["zaman"] < KOPUK_SON:
            sira.append((KOPUK_GELIS, o))
            continue
        sira.append((o["zaman"], o))
        if o["turnike"] == TEKRAR_TURNIKE and TEKRAR_BAS <= o["zaman"] < TEKRAR_SON:
            sira.append((o["zaman"] + timedelta(seconds=1), o))
    sira.sort(key=lambda x: (x[0], x[1]["zaman"], x[1]["olay_id"]))
    return sira


# --- Bağlantılar ---------------------------------------------------------------------------------------------------

def baglanti(dosya="baglan.sql"):
    b = duckdb.connect()
    b.execute((DURUM / dosya).read_text(encoding="utf-8"))
    return b


def tek(b, sorgu):
    return b.execute(sorgu).fetchall()[0][0]


def tablo_var(b, sema, tablo):
    return tek(b, f"SELECT count(*) FROM duckdb_tables() WHERE database_name = 'lake' AND schema_name = '{sema}' "
                  f"AND table_name = '{tablo}'") > 0


def ortam():
    degerler = {}
    for satir in (DURUM / "ortam.env").read_text(encoding="utf-8").splitlines():
        if "=" in satir and not satir.startswith("#"):
            anahtar, deger = satir.split("=", 1)
            degerler[anahtar.strip()] = deger.strip()
    return degerler


def jeton(istemci, gizli):
    yanit = requests.post(f"{ADRES}/catalog/v1/oauth/tokens",
                          data={"grant_type": "client_credentials", "client_id": istemci, "client_secret": gizli,
                                "scope": "PRINCIPAL_ROLE:ALL"}, timeout=30)
    yanit.raise_for_status()
    return yanit.json()["access_token"]


def temizle(sema, tablo):
    """Silinen tablonun dosyalarını lakehouse klasöründen kaldırır. Katalog tabloyu silince dosyalar diskte kalır;
    tablo yeniden kurulduğunda klasörde yalnızca yeni tablonun dosyaları bulunur."""
    shutil.rmtree(KOK / "lakehouse" / sema / tablo, ignore_errors=True)


# --- Adımlar -------------------------------------------------------------------------------------------------------

def kart(b, zorla=False):
    if not zorla and tablo_var(b, "bronze", "kart_gecis"):
        satir, olay = b.execute("SELECT count(*), count(DISTINCT olay_id) FROM lake.bronze.kart_gecis").fetchall()[0]
        if (satir, olay) == (BEKLENEN_SATIR, BEKLENEN_OLAY):
            return satir
    liste = kart_ekle(olaylar())
    with tempfile.TemporaryDirectory() as klasor:
        yol = Path(klasor) / "kart_gecis.csv"
        with yol.open("w", encoding="utf-8", newline="") as f:
            yazici = csv.writer(f)
            yazici.writerow(["olay_id", "kart_no", "kart_turu", "hat", "durak", "turnike", "zaman", "gelis_zamani"])
            for gelis, o in satirlar(liste):
                yazici.writerow([o["olay_id"], o["kart_no"], o["kart_turu"], o["hat"], o["durak"], o["turnike"],
                                 o["zaman"].strftime("%Y-%m-%d %H:%M:%S"), gelis.strftime("%Y-%m-%d %H:%M:%S")])
        b.execute("DROP TABLE IF EXISTS lake.bronze.kart_gecis")
        temizle("bronze", "kart_gecis")
        b.execute(f"""CREATE TABLE lake.bronze.kart_gecis AS
                      SELECT * FROM read_csv('{yol}', header = true, columns = {{
                          'olay_id': 'VARCHAR', 'kart_no': 'VARCHAR', 'kart_turu': 'VARCHAR', 'hat': 'VARCHAR',
                          'durak': 'VARCHAR', 'turnike': 'VARCHAR', 'zaman': 'TIMESTAMP',
                          'gelis_zamani': 'TIMESTAMP'}})""")
    return tek(b, "SELECT count(*) FROM lake.bronze.kart_gecis")


def gold(b):
    b.execute("DROP TABLE IF EXISTS lake.gold.durak_yogunluk")
    temizle("gold", "durak_yogunluk")
    b.execute("""CREATE TABLE lake.gold.durak_yogunluk AS
                 SELECT hat, durak, time_bucket(INTERVAL 5 MINUTE, zaman) AS pencere,
                        count(DISTINCT olay_id) AS gecis
                 FROM lake.bronze.kart_gecis
                 GROUP BY hat, durak, pencere""")
    return tek(b, "SELECT count(*) FROM lake.gold.durak_yogunluk")


def ajan():
    o = ortam()
    basliklar = {"Authorization": f"Bearer {jeton(o['POLARIS_ISTEMCI'], o['POLARIS_GIZLI'])}"}
    yonetim = f"{ADRES}/management/v1"

    def istek(yontem, yol, govde=None, kabul=(200, 201, 204, 409)):
        yanit = requests.request(yontem, yonetim + yol, headers=basliklar, json=govde, timeout=30)
        if yanit.status_code not in kabul:
            raise RuntimeError(f"{yontem} {yol}: {yanit.status_code} {yanit.text[:200]}")
        return yanit

    # Kimlik her hazırlıkta yeniden açılır; gizli anahtar yalnızca açılırken bir kez verilir
    istek("DELETE", f"/principals/{AJAN}", kabul=(200, 204, 404))
    kimlik = istek("POST", "/principals", {"principal": {"name": AJAN}, "credentialRotationRequired": False},
                   kabul=(200, 201)).json()["credentials"]
    istek("POST", "/principal-roles", {"principalRole": {"name": AJAN_ROLU}})
    istek("PUT", f"/principals/{AJAN}/principal-roles", {"principalRole": {"name": AJAN_ROLU}})
    istek("POST", f"/catalogs/{KATALOG}/catalog-roles", {"catalogRole": {"name": GOLD_OKUR}})
    for yetki in GOLD_YETKILERI:
        istek("PUT", f"/catalogs/{KATALOG}/catalog-roles/{GOLD_OKUR}/grants",
              {"grant": {"type": "namespace", "namespace": ["gold"], "privilege": yetki}})
    istek("PUT", f"/principal-roles/{AJAN_ROLU}/catalog-roles/{KATALOG}", {"catalogRole": {"name": GOLD_OKUR}})

    # Ajanın bağlantı dosyası: lab bağlantısının aynısı, kimlik ajanın kimliği
    lab = (DURUM / "baglan.sql").read_text(encoding="utf-8")
    satirlar_ = []
    for satir in lab.splitlines():
        s = satir.strip()
        if s.startswith("CLIENT_ID "):
            satir = satir[:len(satir) - len(satir.lstrip())] + f"CLIENT_ID '{kimlik['clientId']}',"
        elif s.startswith("CLIENT_SECRET "):
            satir = satir[:len(satir) - len(satir.lstrip())] + f"CLIENT_SECRET '{kimlik['clientSecret']}',"
        elif s.startswith("-- Lab bağlantısı"):
            satir = ("-- AI ajanının bağlantısı: yalnızca gold katmanını okur. oturumlar/08/hazirlik.sh yazar; "
                     "dosya depoya girmez.")
        satirlar_.append(satir)
    hedef = DURUM / "ajan_baglan.sql"
    hedef.write_text("\n".join(satirlar_) + "\n", encoding="utf-8")
    hedef.chmod(0o600)


def sina():
    b = baglanti("ajan_baglan.sql")
    gecis = tek(b, "SELECT sum(gecis) FROM lake.gold.durak_yogunluk")
    try:
        b.execute("SELECT count(*) FROM lake.bronze.kart_gecis").fetchall()
        return gecis, False
    except Exception as e:
        return gecis, "Forbidden" in str(e) or "not authorized" in str(e)


def sifirla(b):
    b.execute("DROP TABLE IF EXISTS lake.gold.durak_kart_turu")


def main():
    adim = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if adim == "sifirla":
            b = baglanti()
            sifirla(b)
            print(f"Sıfırlandı: {sayi(kart(b, zorla=True))} satır")
        elif adim == "kart":
            print(f"SATIR {kart(baglanti())}")
        elif adim == "gold":
            print(f"SATIR {gold(baglanti())}")
        elif adim == "ajan":
            ajan()
            print("TAMAM")
        elif adim == "sina":
            gecis, kapali = sina()
            print(f"GECIS {gecis} BRONZE {'KAPALI' if kapali else 'ACIK'}")
        else:
            print(__doc__)
            sys.exit(2)
    except Exception as e:
        ilk = next((s.strip() for s in str(e).splitlines() if s.strip()), type(e).__name__)
        print(f"HATA {ilk[:300]}")
        sys.exit(1)


if __name__ == "__main__":
    main()
