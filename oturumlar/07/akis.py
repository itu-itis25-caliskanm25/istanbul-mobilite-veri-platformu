"""Bir akış SQL dosyasını Kafka'daki turnike olayları üzerinde çalıştırır.

Kullanım: bash oturumlar/07/akis.sh akis/u7_2_pencere.sql

Betik dört iş yapar:
  1. Kafka'daki turnike topic'ini Spark'la akış olarak okur.
  2. Her olayın JSON değerini kolonlara açar: SQL'in gördüğü gecisler görünümü budur.
  3. Dosyadaki SQL'i bu görünüm üzerinde çalıştırır.
  4. Sonucu parti parti üretir; okunacak olay bitince durur, partilerin özetini ve sonucu yazar.

Dosya INSERT INTO lake.<namespace>.<tablo> ile başlıyorsa sonuç o Iceberg tablosuna yazılır ve
akışın kaldığı yer (checkpoint) .lab/akis/<tablo> klasöründe saklanır.
"""
import glob
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

KOK = Path(__file__).resolve().parents[2]
TR = ZoneInfo("Europe/Istanbul")
# Codespace UTC saatiyle çalışır. Spark'tan dönen zamanları Python yerel saatle açar; yerel saat İstanbul
# yapılır ki pencereler 05.00 değil 08.00 diye görünsün. Spark'ın kendi saat dilimi de aşağıda İstanbul.
os.environ["TZ"] = "Europe/Istanbul"
time.tzset()
PARTI_BOYU = 3000          # bir partide okunacak en fazla olay


def dur(mesaj):
    print(mesaj, file=sys.stderr)
    sys.exit(1)


def sorguyu_oku(dosya):
    """Dosyadaki tek sorguyu, hedef tabloyu ve sorgunun her satırının dosyadaki satır numarasını döndürür."""
    satirlar = dosya.read_text(encoding="utf-8").splitlines()
    for no, satir in enumerate(satirlar, 1):
        if "___" in satir and not satir.strip().startswith("--"):
            dur(f"EKSİK: {dosya} dosyasının {no}. satırında doldurulmamış boşluk (___) var.")
    kalan = [(no, s) for no, s in enumerate(satirlar, 1) if not s.strip().startswith("--")]
    while kalan and not kalan[0][1].strip():
        kalan.pop(0)
    sorgu = "\n".join(s for _, s in kalan).strip().rstrip(";").strip()
    if not sorgu:
        dur(f"EKSİK: {dosya} dosyasında çalıştırılacak sorgu yok.")
    if ";" in sorgu:
        dur("EKSİK: Dosyada tek bir sorgu olmalı; noktalı virgül yalnızca sorgunun sonunda durabilir.")
    satir_no = [no for no, _ in kalan]
    hedef = None
    m = re.match(r"INSERT\s+INTO\s+([\w.]+)\s+(.*)$", sorgu, re.IGNORECASE | re.DOTALL)
    if m:
        hedef, sorgu = m.group(1), m.group(2)
        satir_no = satir_no[m.string[:m.start(2)].count("\n"):]
    return sorgu, hedef, satir_no


def ilk_satir(hata):
    """Spark hatasının ilk dolu satırı: hatanın adı ve açıklaması."""
    return next((s.strip() for s in str(hata).splitlines() if s.strip()), type(hata).__name__)


def sql_hatasi(dosya, hata, satir_no):
    """Spark'ın sorgu içindeki satır numarasını dosyadaki satır numarasına çevirerek yazar."""
    metin = ilk_satir(hata)
    yer = re.search(r"line (\d+),? pos \d+", str(hata))
    metin = re.sub(r"[;(]?\s*line \d+,? pos \d+\)?;?", "", metin).rstrip(" ;")
    if yer and 0 < int(yer.group(1)) <= len(satir_no):
        dur(f"SQL HATASI ({dosya}, {satir_no[int(yer.group(1)) - 1]}. satır): {metin}")
    dur(f"SQL HATASI ({dosya}): {metin}")


def spark_ac():
    from pyspark.sql import SparkSession
    ayar = Path(os.environ.get("SPARK_CONF_DIR", KOK / ".lab" / "spark")) / "spark-defaults.conf"
    jarlar = []
    for satir in ayar.read_text().splitlines():
        if satir.startswith("spark.jars "):
            jarlar += satir.split(None, 1)[1].strip().split(",")
    jarlar += sorted(glob.glob(str(KOK / ".lab" / "jars" / "kafka" / "*.jar")))
    if len(jarlar) < 5:
        dur("EKSİK: Spark'ın Kafka bağlayıcısı bulunamadı. Önce bash oturumlar/07/hazirlik.sh çalıştırın.")
    spark = (SparkSession.builder.appName("akis")
             .config("spark.jars", ",".join(jarlar))
             .config("spark.sql.shuffle.partitions", "2")
             .config("spark.sql.session.timeZone", "Europe/Istanbul")
             .config("spark.sql.streaming.forceDeleteTempCheckpointLocation", "true")
             .config("spark.ui.showConsoleProgress", "false")
             .getOrCreate())
    # Spark'ın kendi hata kayıtları (Java yığın dökümleri, JSON satırları) ekrana gelmez; hata bu betiğin
    # mesajıyla bir kez yazılır.
    spark.sparkContext.setLogLevel("OFF")
    from pyspark.logger import PySparkLogger
    for ad in ("SQLQueryContextLogger", "DataFrameQueryContextLogger"):
        PySparkLogger.getLogger(ad).disabled = True
    return spark


def saat(deger):
    """Spark'ın UTC yazdığı zamanı İstanbul saatiyle gösterir."""
    if not deger:
        return "-"
    z = datetime.strptime(deger[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    return z.astimezone(TR).strftime("%H:%M:%S")


def tablo_yaz(basliklar, satirlar):
    metin = [[str(b) for b in basliklar]] + [[bicim(d) for d in s] for s in satirlar]
    genislik = [max(len(s[i]) for s in metin) for i in range(len(basliklar))]
    for no, s in enumerate(metin):
        print("  ".join(d.rjust(g) if no and d.replace(".", "").isdigit() else d.ljust(g)
                        for d, g in zip(s, genislik)).rstrip())


def bicim(deger):
    if isinstance(deger, datetime):
        return deger.astimezone(TR).strftime("%Y-%m-%d %H:%M")
    if isinstance(deger, int):
        return f"{deger:,}".replace(",", ".")
    return "" if deger is None else str(deger)


def parti_satiri(p):
    zaman = p.get("eventTime", {})
    wm = zaman.get("watermark", "")
    return [p["batchId"], p["numInputRows"], saat(zaman.get("max")),
            saat(wm) if wm and not wm.startswith("1970") else "-"]


def calistir(akis, zamanli):
    """Akış işi sürerken her biten partiyi bir satırla yazar, iş bitince satırları döndürür."""
    if zamanli:
        print(f"{'parti':>5}  {'okunan olay':>11}  {'en geç olay zamanı':<18}  watermark")
    else:
        print(f"{'parti':>5}  {'okunan olay':>11}")
    yazilan = 0
    satirlar = []
    while True:
        bitti = not akis.isActive
        ilerleme = akis.recentProgress
        for p in ilerleme[yazilan:]:
            s = parti_satiri(p)
            satirlar.append(s)
            ek = f"  {s[2]:<18}  {s[3]}" if zamanli else ""
            print(f"{s[0]:>5}  {bicim(s[1]):>11}{ek}", flush=True)
        yazilan = len(ilerleme)
        if bitti:
            break
        time.sleep(0.5)
    if akis.exception() is not None:
        raise akis.exception()
    return satirlar


def sina():
    """Hazırlık için: Spark turnike topic'ini bir kez okuyup olayları sayar."""
    spark = spark_ac()
    adet = (spark.read.format("kafka").option("kafka.bootstrap.servers", "localhost:9092")
            .option("subscribe", "turnike").load().count())
    print(adet)


def sifirla():
    """Uygulama 4'ün tablosunu ve akışların kaldığı yer kayıtlarını siler."""
    import shutil
    spark = spark_ac()
    spark.sql("DROP TABLE IF EXISTS lake.gold.durak_alarm PURGE")
    shutil.rmtree(KOK / ".lab" / "akis", ignore_errors=True)
    print("Sıfırlandı: lake.gold.durak_alarm tablosu ve .lab/akis klasörü silindi.")


def main():
    if sys.argv[1:] == ["--sina"]:
        return sina()
    if sys.argv[1:] == ["--sifirla"]:
        return sifirla()
    if len(sys.argv) != 2:
        dur("Kullanım: bash oturumlar/07/akis.sh akis/<dosya>.sql")
    dosya = Path(sys.argv[1])
    if not dosya.is_file():
        dur(f"EKSİK: {dosya} bulunamadı. Komutu deponun kök klasöründe çalıştırın.")
    sorgu, hedef, satir_no = sorguyu_oku(dosya)
    spark = spark_ac()
    from pyspark.errors import AnalysisException, StreamingQueryException

    # 1. Kafka'daki turnike topic'ini akış olarak oku
    kafka = (spark.readStream.format("kafka")
             .option("kafka.bootstrap.servers", "localhost:9092")
             .option("subscribe", "turnike")
             .option("startingOffsets", "earliest")
             .option("maxOffsetsPerTrigger", PARTI_BOYU)
             .load())
    kafka.createOrReplaceTempView("kafka_ham")

    # 2. JSON değerini kolonlara aç: SQL'in gördüğü gecisler görünümü
    spark.sql("""
        CREATE OR REPLACE TEMP VIEW gecisler AS
        SELECT o.olay_id, o.hat, o.durak, o.turnike,
               to_timestamp(o.zaman) AS zaman,        -- olayın turnikede olduğu an
               timestamp            AS gelis_zamani   -- olayın Kafka'ya geldiği an
        FROM (SELECT from_json(CAST(value AS STRING),
                     'olay_id STRING, hat STRING, durak STRING, turnike STRING, zaman STRING') AS o,
                     timestamp
              FROM kafka_ham)
    """)

    # 3. Dosyadaki SQL'i bu görünüm üzerinde çalıştır
    try:
        sonuc = spark.sql(sorgu)
    except AnalysisException as e:
        sql_hatasi(dosya, e, satir_no)

    # 4. Sonucu parti parti üret; okunacak olay bitince dur
    buyuk = sorgu.upper()
    if hedef:
        mod = "append"
        kayit = KOK / ".lab" / "akis" / hedef
        if not kayit.exists() and spark.catalog.tableExists(hedef):
            print(f"UYARI: {hedef} tablosu var ama akışın kaldığı yer kaydı ({kayit.relative_to(KOK)}) yok. "
                  "Olaylar baştan okunacak; aynı pencereler tabloya ikinci kez yazılabilir.")
        once = spark.table(hedef).count() if spark.catalog.tableExists(hedef) else 0
        yazici = (sonuc.writeStream
                  .format("iceberg")
                  .outputMode(mod)
                  .option("checkpointLocation", str(kayit))
                  .trigger(availableNow=True))
    else:
        mod = "complete" if "GROUP BY" in buyuk and "WATERMARK" not in buyuk else "append"
        yazici = (sonuc.writeStream
                  .format("memory")
                  .queryName("sonuc")
                  .outputMode(mod)
                  .trigger(availableNow=True))
    print(f"Akış işi başladı: turnike topic'i, çıktı modu {mod}"
          + (f", hedef tablo {hedef}" if hedef else "") + ".")
    try:
        akis = yazici.toTable(hedef) if hedef else yazici.start()
        satirlar = calistir(akis, "WATERMARK" in buyuk)
    except (AnalysisException, StreamingQueryException) as e:
        ilk = ilk_satir(e)
        if "without watermark" in str(e) and "WATERMARK" not in buyuk:
            dur("HATA: Sonuç append moduyla yazılacak, ama pencerenin ne zaman kapanacağı belli değil: "
                "sorguda WATERMARK yok.\nSpark'ın mesajı: " + ilk)
        if "without watermark" in str(e):
            dur("HATA: WATERMARK gruplamadan sonra yazılmış. WATERMARK, olayların okunduğu FROM gecisler "
                "satırına yazılır; DISTINCT ve GROUP BY ondan sonra gelir.\nSpark'ın mesajı: " + ilk)
        dur(f"HATA: {ilk}")

    print(f"Akış işi bitti: {len(satirlar)} parti, {bicim(sum(s[1] for s in satirlar))} olay okundu.")
    print()
    if hedef:
        tablo = spark.table(hedef)
        sonra = tablo.count()
        print(f"{hedef}: {sonra} satır; bu çalıştırmada eklenen {sonra - once} satır.")
        df = tablo
    else:
        df = spark.table("sonuc")
        print(f"Sonuç ({mod} modu): {df.count()} satır")
    satirlar = df.orderBy(*df.columns).collect()
    tablo_yaz(df.columns, [list(s) for s in satirlar])


if __name__ == "__main__":
    main()
