"""Aylık dosyalar -> tablolar: panelin okuduğu üç aylık yolculuk ve on iki aylık trafik.
Depo kökünde: python panel/aylik_yukle.py

  bronze.toplu_ulasim       Ocak ve Şubat 2024        34.241.461 satır
  bronze.toplu_ulasim_mart  Mart 2024                 17.742.375 satır
  silver.toplu_ulasim       Ocak ve Şubat, temiz      16.779.679 satır
  bronze.trafik             2024'ün on iki ayı        19.080.773 satır
  gold.kopru_saatlik        köprülerin saatlik özeti      40.083 satır

Tablo tamsa dokunmaz. Eksik ay, veri/ klasöründeki dosyasından yüklenir; dosya da yoksa önce indirilir. Mart, eski aylara
dokunmadan kendi tablosuna yazılır.
"""
import subprocess
import sys
import time
from pathlib import Path

import duckdb

KOK = Path(__file__).resolve().parents[1]
TOPLU = {"toplu_ulasim_2024_01.csv.gz": 17283355, "toplu_ulasim_2024_02.csv.gz": 16958106}
MART = {"toplu_ulasim_2024_03.csv.gz": 17742375}
TRAFIK = dict(zip([f"trafik_2024_{ay:02d}.csv.gz" for ay in range(1, 13)],
                  [957453, 1597848, 1745209, 1613448, 1659879, 1546301, 1777494, 1720457, 1716507, 1769643, 1710138, 1266396]))
SILVER, KOPRU = 16779679, 40083
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
OKU = "SELECT * EXCLUDE (filename), parse_filename(filename) AS _kaynak_dosya, now() AS _yukleme_zamani FROM read_csv('veri/{}', filename = true)"


def sayi(n):
    return f"{n:,}".replace(",", ".")


def var(b, ad):
    sema, tablo = ad.split(".")
    return b.execute("SELECT count(*) FROM duckdb_tables() WHERE database_name = 'lake' AND schema_name = ? AND table_name = ?",
                     [sema, tablo]).fetchone()[0] == 1


def dosyalar(b, ad):
    """Tablodaki satır sayısı, dosya dosya."""
    return dict(b.execute(f"SELECT _kaynak_dosya, count(*) FROM lake.{ad} GROUP BY 1").fetchall()) if var(b, ad) else {}


def satir(b, ad):
    return b.execute(f"SELECT count(*) FROM lake.{ad}").fetchone()[0] if var(b, ad) else 0


def yaz(is_adi, islem):
    print(f"   {is_adi} ...", end="", flush=True)
    bas = time.time()
    islem()
    print(f" tamam ({time.time() - bas:.0f} sn)", flush=True)


def yukle(b, ad, beklenen, bolum=""):
    """Eksik ya da farklı sayıda satır taşıyan ayı dosyasından yeniden yükler; tanınmayan dosyadan gelen satırlar silinir."""
    simdi = dosyalar(b, ad)
    if simdi == beklenen:
        return False
    if not var(b, ad):
        b.execute(f"CREATE TABLE lake.{ad} {bolum} AS {OKU.format(next(iter(beklenen)))} LIMIT 0")
    for dosya in [d for d in simdi if d not in beklenen]:
        b.execute(f"DELETE FROM lake.{ad} WHERE _kaynak_dosya IS NOT DISTINCT FROM ?", [dosya])
    for dosya, n in beklenen.items():
        if simdi.get(dosya) == n:
            continue

        def islem():
            b.execute("BEGIN")
            if dosya in simdi:
                b.execute(f"DELETE FROM lake.{ad} WHERE _kaynak_dosya = ?", [dosya])
            b.execute(f"INSERT INTO lake.{ad} {OKU.format(dosya)}")
            b.execute("COMMIT")
        tur = "yolculuk kayıtları" if dosya.startswith("toplu") else "trafik ölçümleri"
        yaz(f"{AYLAR[int(dosya[-9:-7]) - 1]} 2024, {tur}: {sayi(n)} satır", islem)
    return True


def main():
    b = duckdb.connect()
    b.execute((KOK / ".lab/baglan.sql").read_text(encoding="utf-8"))
    b.execute("SET preserve_insertion_order = false")
    b.execute("SET memory_limit = '3GB'")
    eksik = [d for ad, beklenen in (("bronze.toplu_ulasim", TOPLU), ("bronze.toplu_ulasim_mart", MART), ("bronze.trafik", TRAFIK))
             for d, n in beklenen.items() if dosyalar(b, ad).get(d) != n]
    if any(not (KOK / "veri" / d).exists() for d in eksik):
        print("   Eksik veri dosyaları indiriliyor", flush=True)
        if subprocess.run([sys.executable, "lab/veri_indir.py"], cwd=KOK, stdout=subprocess.DEVNULL).returncode != 0:
            sys.exit("   Veri dosyaları indirilemedi. İnternet bağlantısı sınanır, komut yeniden çalıştırılır.")

    degisti = yukle(b, "bronze.toplu_ulasim", TOPLU, "PARTITIONED BY (month(transition_date))")
    yukle(b, "bronze.toplu_ulasim_mart", MART)
    if degisti or satir(b, "silver.toplu_ulasim") != SILVER:
        # dbt/models/silver/toplu_ulasim.sql ile aynı temizlik: parça satırlar toplanır, iki kez bulunan iki gün teke iner
        def silver():
            b.execute("DROP TABLE IF EXISTS lake.silver.toplu_ulasim")
            b.execute("""CREATE TABLE lake.silver.toplu_ulasim PARTITIONED BY (month(transition_date)) AS
                WITH toplam AS (
                    SELECT transition_date, transition_hour, transport_type_id, road_type, line, transfer_type, product_kind, transaction_type_desc,
                           town, line_name, station_poi_desc_cd, sum(number_of_passage) AS number_of_passage, sum(number_of_passenger) AS number_of_passenger
                    FROM lake.bronze.toplu_ulasim GROUP BY ALL)
                SELECT * REPLACE (
                    CASE WHEN transition_date IN (DATE '2024-01-10', DATE '2024-02-14') THEN number_of_passage // 2 ELSE number_of_passage END::BIGINT AS number_of_passage,
                    CASE WHEN transition_date IN (DATE '2024-01-10', DATE '2024-02-14') THEN number_of_passenger // 2 ELSE number_of_passenger END::BIGINT AS number_of_passenger)
                FROM toplam""")
        yaz("Ocak ve Şubat'ın silver tablosu", silver)
    degisti = yukle(b, "bronze.trafik", TRAFIK, "PARTITIONED BY (month(DATE_TIME))")
    if degisti or satir(b, "gold.kopru_saatlik") != KOPRU:
        # spark/kopru_saatlik.sql ile aynı hesap
        def kopru():
            b.execute("DROP TABLE IF EXISTS lake.gold.kopru_saatlik")
            b.execute("""CREATE TABLE lake.gold.kopru_saatlik AS
                SELECT k.kopru, t.DATE_TIME::DATE AS tarih, hour(t.DATE_TIME)::INTEGER AS saat, round(avg(t.NUMBER_OF_VEHICLES), 1) AS ort_arac,
                       round(avg(t.AVERAGE_SPEED), 1) AS ort_hiz, count(*) AS olcum
                FROM lake.bronze.trafik t JOIN lake.silver.kopru_hucre k ON t.GEOHASH = k.geohash GROUP BY ALL""")
        yaz("Köprülerin saatlik özeti", kopru)

    son = {"bronze.toplu_ulasim": sum(TOPLU.values()), "bronze.toplu_ulasim_mart": sum(MART.values()), "silver.toplu_ulasim": SILVER,
           "bronze.trafik": sum(TRAFIK.values()), "gold.kopru_saatlik": KOPRU}
    farkli = [f"{ad} {sayi(satir(b, ad))} satır, beklenen {sayi(n)}" for ad, n in son.items() if satir(b, ad) != n]
    if farkli:
        sys.exit(f"   {'; '.join(farkli)}")


if __name__ == "__main__":
    try:
        main()
    except (duckdb.Error, OSError) as e:
        sys.exit(f"   {type(e).__name__}: {str(e).splitlines()[0]}")
