"""Turnike geçiş olaylarını Kafka'ya yazar ve okur.

Olaylar gerçek veriden üretilir: M2 hattının 16 Ocak 2024 Salı sabahı 07.00, 08.00 ve
09.00 saatlerindeki istasyon geçiş sayıları (veri/toplu_ulasim_2024_01.csv.gz, m2_sabah.csv).
Dakikalık geçiş hızı bu saatlik sayılar arasında doğrusal olarak değişir; geçişlerin dakika
içindeki saniyesi sabit tohumlu bir rastgele sayı üretecinden gelir. Herkesin topic'i aynı olur.

Komutlar (olay.sh üzerinden çalışır):
  yaz [durak|hat]  deneme topic'ine 12 örnek olay yazar; anahtar durak ya da hat olur
  oku              deneme topic'ini "operasyon" tüketici grubuyla okur
  sabah            turnike topic'ini 08.00-08.30 olaylarıyla kurar (hazırlık çalıştırır)
  devam            turnike topic'ine 08.30-08.40 olaylarını ekler
  durum            turnike topic'inde kaç olay olduğunu yazar
  sifirla          deneme topic'ini ve operasyon grubunu siler, turnike topic'ini baştan kurar
"""
import csv
import json
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from confluent_kafka import Consumer, KafkaError, KafkaException, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

SUNUCU = "localhost:9092"
TOHUM = 16012024
TR = timezone(timedelta(hours=3))
GUN = datetime(2024, 1, 16, 8, 0, tzinfo=TR)
KAYNAK = Path(__file__).with_name("m2_sabah.csv")

# Senaryonun iki olayı: bağlantısı kopan turnike ve aynı geçişi iki kez gönderen turnike
KOPUK_TURNIKE = "TAKSIM-2"
KOPUK_BAS, KOPUK_SON = GUN + timedelta(minutes=6), GUN + timedelta(minutes=9)
KOPUK_GELIS = GUN + timedelta(minutes=24)
TEKRAR_TURNIKE = "SISLI-3"
TEKRAR_BAS, TEKRAR_SON = GUN + timedelta(minutes=6), GUN + timedelta(minutes=9)

BEKLENEN = {"sabah": 21153, "devam": 7660}

# Kafka yeni açıldığında, bağlantı yeni kurulurken ya da tüketici grubu yeniden dengelenirken düşebilen
# istekler; bunlar yeniden denenir
GECICI = {KafkaError._DESTROY_BROKER, KafkaError._TRANSPORT, KafkaError._TIMED_OUT, KafkaError._ALL_BROKERS_DOWN,
          KafkaError._RESOLVE, KafkaError._WAIT_COORD, KafkaError.LEADER_NOT_AVAILABLE,
          KafkaError.NOT_LEADER_FOR_PARTITION, KafkaError.COORDINATOR_NOT_AVAILABLE, KafkaError.NOT_COORDINATOR,
          KafkaError.COORDINATOR_LOAD_IN_PROGRESS, KafkaError.REBALANCE_IN_PROGRESS}


def ayar(**ek):
    """Bütün Kafka istemcilerinin ortak ayarları.

    localhost hem IPv4 (127.0.0.1) hem IPv6 (::1) adresine çözülebilir; lab'daki Kafka yalnızca IPv4'te
    dinler. broker.address.family=v4 istemciyi doğrudan IPv4'e gönderir. log_level=2 kütüphanenin bağlantı
    denemelerini ekrana yazmasını engeller; gerçek bir hata bu betiğin mesajıyla bir kez yazılır."""
    a = {"bootstrap.servers": SUNUCU, "broker.address.family": "v4", "log_level": 2}
    a.update(ek)
    return a


def tekrarla(islem, *args, **kwargs):
    """İşlemi geçici bir Kafka hatasında 30 saniye boyunca yeniden dener; geçici olmayan hata hemen yükselir."""
    son = time.time() + 30
    while True:
        try:
            return islem(*args, **kwargs)
        except KafkaException as e:
            if e.args[0].code() not in GECICI or time.time() > son:
                raise
            time.sleep(1)


def kafka_bekle():
    """Kafka metadata isteğine cevap verene kadar bekler, en fazla 60 saniye."""
    yonetici = AdminClient(ayar())
    son = time.time() + 60
    while True:
        try:
            yonetici.list_topics(timeout=5)
            return
        except KafkaException:
            if time.time() > son:
                raise
            time.sleep(1)


def sayi(n):
    return f"{n:,}".replace(",", ".")


def istasyonlar():
    with KAYNAK.open(encoding="utf-8") as f:
        return [(r["hat"], r["durak"], int(r["saat_07"]), int(r["saat_08"]), int(r["saat_09"]))
                for r in csv.DictReader(f)]


def dakika_hizi(s07, s08, s09, dk):
    """08.00'dan dk dakika sonraki dakikanın beklenen geçiş sayısı.

    Saatlik sayı saatin ortasındaki hız kabul edilir (07.30, 08.30, 09.30); arası doğrusal."""
    t = dk + 0.5
    saatlik = s07 + (s08 - s07) * (t + 30) / 60 if t < 30 else s08 + (s09 - s08) * (t - 30) / 60
    return saatlik / 60


def turnike_sayisi(saatlik):
    return max(2, min(8, saatlik // 1500 + 2))


def olaylar(bas_dk, son_dk):
    """[bas_dk, son_dk) dakikaları için olayları olay zamanı sırasıyla üretir."""
    rnd = random.Random(TOHUM)
    liste = []
    for hat, durak, s07, s08, s09 in istasyonlar():
        k = turnike_sayisi(s08)
        # Her dakikanın geçişleri ayrı üretilir; böylece 08.30-08.40 eklenince öncesi değişmez
        for dk in range(0, 40):
            hiz = dakika_hizi(s07, s08, s09, dk)
            adet = int(hiz) + (1 if rnd.random() < hiz - int(hiz) else 0)
            for _ in range(adet):
                zaman = GUN + timedelta(minutes=dk, seconds=rnd.randrange(60))
                turnike = f"{durak}-{rnd.randrange(1, k + 1)}"
                if bas_dk <= dk < son_dk:
                    liste.append({"hat": hat, "durak": durak, "turnike": turnike, "zaman": zaman})
    liste.sort(key=lambda o: (o["zaman"], o["durak"], o["turnike"]))
    on_ek = "A" if bas_dk == 0 else "B"
    for i, o in enumerate(liste, 1):
        o["olay_id"] = f"{on_ek}{i:06d}"
    return liste


def gelis_sirasi(liste):
    """Olayları turnikelerin merkeze gönderdiği sırayla dizer: (geliş zamanı, olay)."""
    sira = []
    for o in liste:
        if o["turnike"] == KOPUK_TURNIKE and KOPUK_BAS <= o["zaman"] < KOPUK_SON:
            sira.append((KOPUK_GELIS, o))           # bağlantı geri gelince toplu gönderilir
            continue
        sira.append((o["zaman"], o))
        if o["turnike"] == TEKRAR_TURNIKE and TEKRAR_BAS <= o["zaman"] < TEKRAR_SON:
            sira.append((o["zaman"] + timedelta(seconds=1), o))   # ağ hatası: ikinci kez
    sira.sort(key=lambda x: (x[0], x[1]["zaman"], x[1]["olay_id"]))
    return sira


def deger(o):
    return json.dumps({"olay_id": o["olay_id"], "hat": o["hat"], "durak": o["durak"],
                       "turnike": o["turnike"], "zaman": o["zaman"].isoformat()},
                      ensure_ascii=False)


def uretici():
    # murmur2: Kafka'nın Java araçlarıyla aynı anahtar aynı partition'a gider
    return Producer(ayar(**{"partitioner": "murmur2_random", "linger.ms": 20}))


def topic_kur(ad, partition=3, sifirla=False):
    yonetici = AdminClient(ayar())
    var = ad in tekrarla(yonetici.list_topics, timeout=10).topics
    if var and not sifirla:
        return
    if var:
        yonetici.delete_topics([ad])[ad].result()
        for _ in range(50):
            if ad not in tekrarla(yonetici.list_topics, timeout=10).topics:
                break
            time.sleep(0.2)
    # retention.ms=-1: olaylar süre dolunca silinmez; geçmiş tarihli olaylar da saklanır
    istek = NewTopic(ad, num_partitions=partition, replication_factor=1, config={"retention.ms": "-1"})
    for _ in range(50):
        try:
            yonetici.create_topics([istek])[ad].result()
            return
        except KafkaException as e:
            if "TOPIC_ALREADY_EXISTS" not in str(e) and "marked for deletion" not in str(e):
                raise
            time.sleep(0.2)


def olay_sayisi(ad):
    t = Consumer(ayar(**{"group.id": "sayac"}))
    meta = tekrarla(t.list_topics, ad, timeout=10).topics.get(ad)
    if meta is None or meta.error is not None:
        t.close()
        return None
    toplam = 0
    for p in meta.partitions:
        alt, ust = tekrarla(t.get_watermark_offsets, TopicPartition(ad, p), timeout=10)
        toplam += ust - alt
    t.close()
    return toplam


def yaz_ornek(anahtar):
    topic_kur("deneme")
    ilk_iki_dakika = olaylar(0, 2)
    ornek = []
    for durak in ("TAKSIM", "SISLI", "YENIKAPI"):
        hepsi = [o for o in ilk_iki_dakika if o["durak"] == durak]
        ornek += [hepsi[i * len(hepsi) // 4] for i in range(4)]   # iki dakikaya yayılan dört olay
    ornek.sort(key=lambda o: o["zaman"])
    raporlar = []
    p = uretici()
    for o in ornek:
        k = o["hat"] if anahtar == "hat" else o["durak"]
        p.produce("deneme", key=k, value=deger(o),
                  on_delivery=lambda err, m, o=o: raporlar.append((o, m)))
    p.flush(10)
    print(f"deneme topic'ine {len(ornek)} olay yazıldı. Anahtar: {anahtar}")
    print(f"{'zaman':<9} {'durak':<9} {'anahtar':<9} {'partition':>9} {'offset':>7}")
    for o, m in sorted(raporlar, key=lambda r: (r[0]["zaman"], r[0]["durak"])):
        print(f"{o['zaman']:%H:%M:%S} {o['durak']:<9} {m.key().decode():<9} {m.partition():>9} {m.offset():>7}")


def oku():
    t = Consumer(ayar(**{"group.id": "operasyon", "auto.offset.reset": "earliest", "enable.auto.commit": False}))
    meta = tekrarla(t.list_topics, "deneme", timeout=10).topics.get("deneme")
    if meta is None or meta.error is not None:
        t.close()
        sys.exit("deneme topic'i yok. Önce bash oturumlar/07/olay.sh yaz çalıştırın.")
    parcalar = [TopicPartition("deneme", p) for p in sorted(meta.partitions)]
    # Grubun kaldığı yer (commit edilmiş offset) ile topic'in sonu arasındaki olaylar okunacak
    bekleyen = 0
    for tp in tekrarla(t.committed, parcalar, timeout=10):
        alt, ust = tekrarla(t.get_watermark_offsets, tp, timeout=10)
        bekleyen += ust - (tp.offset if tp.offset >= 0 else alt)
    if bekleyen == 0:
        t.close()
        print("Okunacak yeni olay yok: operasyon grubu deneme topic'indeki bütün olayları daha önce okudu.")
        return
    t.subscribe(["deneme"])
    okunan = []
    bas = time.time()
    while len(okunan) < bekleyen and time.time() - bas < 30:
        m = t.poll(0.5)
        if m is not None and not m.error():
            okunan.append(m)
    tekrarla(t.commit, asynchronous=False)
    t.close()
    print(f"operasyon grubu {len(okunan)} olay okudu ve kaldığı yeri kaydetti.")
    print(f"{'partition':>9} {'offset':>7} {'anahtar':<9} {'durak':<9} {'zaman':<9}")
    for m in sorted(okunan, key=lambda m: (m.partition(), m.offset())):
        o = json.loads(m.value())
        print(f"{m.partition():>9} {m.offset():>7} {m.key().decode():<9} {o['durak']:<9} {o['zaman'][11:19]}")


def yaz_turnike(bas_dk, son_dk, senaryo):
    p = uretici()
    sira = gelis_sirasi(olaylar(bas_dk, son_dk)) if bas_dk == 0 else [(o["zaman"], o) for o in olaylar(bas_dk, son_dk)]
    for gelis, o in sira:
        p.produce("turnike", key=o["durak"], value=deger(o), timestamp=int(gelis.timestamp() * 1000))
        p.poll(0)
    kalan = p.flush(30)
    if kalan:
        sys.exit(f"EKSİK: {kalan} olay Kafka'ya yazılamadı.")
    return len(sira)


def sabah():
    var = olay_sayisi("turnike")
    if var in (BEKLENEN["sabah"], BEKLENEN["sabah"] + BEKLENEN["devam"]):
        print(f"turnike topic'i hazır: {sayi(var)} olay.")
        return
    topic_kur("turnike", sifirla=True)
    adet = yaz_turnike(0, 30, "sabah")
    print(f"turnike topic'i kuruldu: {sayi(adet)} olay (08.00-08.30).")


def devam():
    var = olay_sayisi("turnike")
    if var == BEKLENEN["sabah"] + BEKLENEN["devam"]:
        print("08.30-08.40 olayları zaten yazılmış; topic'e bir şey eklenmedi.")
        return
    if var != BEKLENEN["sabah"]:
        sys.exit(f"EKSİK: turnike topic'inde {sayi(var or 0)} olay var, {sayi(BEKLENEN['sabah'])} bekleniyordu. "
                 "Önce bash oturumlar/07/hazirlik.sh çalıştırın.")
    adet = yaz_turnike(30, 40, "devam")
    print(f"turnike topic'ine {sayi(adet)} olay eklendi (08.30-08.40). Topic'te artık {sayi(olay_sayisi('turnike'))} olay var.")


def durum():
    print(f"turnike topic'inde {sayi(olay_sayisi('turnike') or 0)} olay var.")


def sifirla():
    """deneme topic'ini ve operasyon grubunu siler, turnike topic'ini 08.00-08.30 haline getirir."""
    yonetici = AdminClient(ayar())
    if "deneme" in tekrarla(yonetici.list_topics, timeout=10).topics:
        yonetici.delete_topics(["deneme"])["deneme"].result()
    try:
        yonetici.delete_consumer_groups(["operasyon"])["operasyon"].result()
    except KafkaException:
        pass                                  # grup hiç kurulmamışsa silinecek bir şey yok
    topic_kur("turnike", sifirla=True)
    adet = yaz_turnike(0, 30, "sabah")
    print(f"Sıfırlandı: deneme topic'i ve operasyon grubu silindi, turnike topic'inde {sayi(adet)} olay var.")


if __name__ == "__main__":
    komut = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        kafka_bekle()
        if komut == "yaz":
            anahtar = sys.argv[2] if len(sys.argv) > 2 else "durak"
            if anahtar not in ("durak", "hat"):
                sys.exit("Anahtar durak ya da hat olur: bash oturumlar/07/olay.sh yaz hat")
            yaz_ornek(anahtar)
        elif komut == "oku":
            oku()
        elif komut == "sabah":
            sabah()
        elif komut == "devam":
            devam()
        elif komut == "durum":
            durum()
        elif komut == "sifirla":
            sifirla()
        else:
            sys.exit("Kullanım: bash oturumlar/07/olay.sh {yaz [durak|hat]|oku|devam|durum}")
    except KafkaException as e:
        sys.exit(f"EKSİK: Kafka'ya bağlanılamadı ({e}). Komut terminalinde make kafka-baslat çalıştırın.")
