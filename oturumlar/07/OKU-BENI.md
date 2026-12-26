# Oturum 7 | Çalışma Dosyası

Bugüne kadar tablolar gece toplu yüklendi: dosya geldi, tablo kuruldu, rapor sabah hazırdı. Bugün veri dosya olarak değil, olay olarak geliyor: turnikeden her geçiş, olduğu anda gönderilen küçük bir kayıt. Olayları Apache Kafka'ya yazacak ve Kafka'dan okuyacaksınız; ardından Spark'ın akış motoru Structured Streaming ile 5 dakikalık pencerelerde sayacaksınız. Akış sorguları `akis` klasöründeki SQL dosyalarında. Dosyayı doldurup kaydedecek, komut terminalinde çalıştıracaksınız. Her dosyanın satırları bu dosyada, sorgunun hemen altında anlatılır.

Bugünün hikayesi: İstanbul Mobilite Veri Platformu'nun veri ekibindesiniz. Platformun ikinci ihtiyacı en geç 5 dakikada güncellenen durak yoğunluğu ve alarmdı. Raylı sistem operasyon merkezi M2 hattında her istasyonun geçişlerini 5 dakikalık pencerelerle görmek istiyor. Bir istasyonda 5 dakikada 700 ya da daha fazla geçiş olursa alarm istiyor. Veri, M2'nin 16 Ocak 2024 Salı sabahı: 08.00 ile 08.30 arasında 21.153 olay.

Olaylar gerçek saatlik sayılardan üretildi. Toplu ulaşım verisindeki M2 istasyonlarının 07.00, 08.00 ve 09.00 geçiş sayıları dakikalara ve saniyelere dağıtıldı. Herkesin topic'i aynıdır; sonuçlar herkeste aynı çıkar.

Uygulamayı bitiremezseniz: çözüm slaytından sonra eğitmen çözümü sohbete yapıştırır. Çözümü dosyaya yapıştırıp kaydedin ve sonraki uygulamaya geçin.

## Komut Terminali

Bugün bütün komutlar komut terminaline yazılır: Codespace'in açtığı, satırı `$` ile biten terminal. Spark SQL terminali yalnızca Uygulama 4'ün ileri görevinde açılır.

- Kafka'ya olay yazan ve Kafka'dan olay okuyan komut: `bash oturumlar/07/olay.sh`.
- Akış işini çalıştıran komut: `bash oturumlar/07/akis.sh akis/<dosya>.sql`. Betik her çalıştırmada Spark'ı açar, o ana kadar Kafka'ya gelen olayları işler ve Spark'ı kapatır. İş sürerken her biten parti ekrana bir satır yazar; iş bitince `Akış işi bitti` satırı ve sonuç gelir.
- İki betik de Kafka kapalıysa önce Kafka'yı başlatır.
- SQL dosyasında değişiklik yaptıktan sonra dosyayı kaydedin (Ctrl+S), sonra komutu çalıştırın. Betik dosyanın diskteki halini okur.

## Hazırlık

Komut terminalinde, depo kökünde:

```
make oturum N=07
bash oturumlar/07/hazirlik.sh
```

Son satır `HAZIR: Kafka çalışıyor, turnike topic'inde 21.153 olay var, Spark Kafka'dan okuyabiliyor` yazar. Hazırlık dört adımda çalışır:

- Lab servislerine bakar ve Kafka'yı başlatır.
- Spark'ın Kafka bağlayıcısını indirir: dört jar dosyası, `.lab/jars/kafka` klasörüne. Spark Kafka'yı bu dosyalarla okur; dosyalar lab imajında yok.
- `turnike` topic'ini kurar: M2'nin 08.00-08.30 olayları.
- Spark'ın Kafka'dan okuyabildiğini, topic'teki olayları sayarak dener.

Son satırda `EKSİK` görürseniz o satırı sohbete kopyalayın.

Yeni klasörler: `oturumlar/07` bugünün betikleri, `akis` uygulamaların SQL dosyaları.

## Blok 1 | Olaylar Ve Kafka

Amaç: olayları Kafka'ya yazmak ve okumak; partition, offset ve tüketici grubunun ne işe yaradığını kendi olaylarınızda görmek.

- Olay (event): bir şeyin olduğu anın kaydı. Turnike geçişi bir olaydır: hangi istasyon, hangi turnike, hangi saniye.
- Toplu işleme (batch): veri birikir, iş belli saatlerde çalışır. Akış işleme (streaming): olaylar geldikçe işlenir.
- Apache Kafka: olayların yazıldığı ve okunduğu sistem. Turnikeler olayı Kafka'ya yazar, operasyon merkezinin programı Kafka'dan okur. İki taraf birbirini beklemez: okuyan program bir süre kapalı kalırsa olaylar Kafka'da durur, program açılınca kaldığı yerden okur.
- Broker: Kafka'nın olayları saklayan sunucusu. İşyerinde Kafka birkaç broker'dan oluşan bir kümedir ve her olayın kopyası birden çok broker'da durur; bir sunucu çökerse olaylar kaybolmaz. Lab'da tek broker çalışır.
- Topic: olayların yazıldığı, adı olan kayıt. Bugün iki topic var: `deneme` Uygulama 1'de, `turnike` Uygulama 2, 3 ve 4'te.
- Partition: topic'in parçası. Kafka topic'i parçalara böler; böylece olaylar birden çok programla aynı anda yazılıp okunabilir. Bugünkü topic'lerin üçer partition'ı var.
- Offset: olayın partition içindeki sıra numarası. 0'dan başlar, her yeni olayla bir artar. Kafka olayların sırasını yalnızca partition içinde korur.
- Anahtar (key): olayla birlikte yazılan değer. Kafka anahtarı bir hesaptan geçirir ve aynı anahtarlı olayları hep aynı partition'a yazar.
- Tüketici grubu (consumer group): topic'i birlikte okuyan programların ortak adı. Grup her partition'da kaldığı offset'i Kafka'ya kaydeder; yeniden açılınca oradan devam eder.
- Kafka olayları okunduktan sonra silmez. Olayların ne kadar saklanacağı topic'in ayarıdır (retention). Bugünkü topic'ler olayları süresiz saklar.

**Uygulama 1: Kafka'ya yazmak ve okumak (15 dakika)**

Operasyon merkezinin programı geçişleri Kafka'dan okuyacak. Önce küçük bir `deneme` topic'inde Kafka'nın olayları nasıl sakladığını göreceksiniz: 12 olay yazacak, iki kez okuyacak, sonra anahtarı değiştirip yeniden yazacaksınız. Olaylar üç istasyonun 08.00-08.02 arasındaki geçişleri: TAKSIM, SISLI ve YENIKAPI, her birinden dört olay.

- `olay.sh yaz`: deneme topic'ine 12 olay yazar. Anahtar istasyonun adı, yani durak. Kafka her olayın yazıldığı partition'ı ve offset'i bildirir; betik bunları tabloya yazar.
- `olay.sh oku`: deneme topic'ini `operasyon` grubu adıyla okur ve grubun kaldığı yeri Kafka'ya kaydeder.
- `olay.sh yaz hat`: aynı 12 olayı yazar. Anahtar bu kez hattın adı: `M2`.

- ① Olayları yazın:

```
bash oturumlar/07/olay.sh yaz
```

Hangi istasyon hangi partition'a gitti? Aynı istasyonun dört olayının offset'leri nasıl ilerliyor?

- ② Olayları okuyun:

```
bash oturumlar/07/olay.sh oku
```

Betik okunan olayları partition ve offset sırasıyla yazar. Her partition'ın içinde olaylar hangi sırada?

- ③ Aynı komutu bir kez daha çalıştırın. Olaylar Kafka'da duruyor; grup neden hiçbir şey okumadı?
- ④ Anahtarı değiştirin, olayları yeniden yazın ve okuyun:

```
bash oturumlar/07/olay.sh yaz hat
bash oturumlar/07/olay.sh oku
```

Olaylar kaç partition'a dağıldı?

- Sohbete: durak anahtarıyla TAKSIM'in partition'ı, hat anahtarıyla kullanılan partition sayısı ve operasyon merkezinin topic'i için seçeceğiniz anahtar, nedeniyle.
- İleri görev: Grubun Kafka'daki kaydına Kafka'nın kendi aracıyla bakın. `bash oturumlar/07/olay.sh yaz hat` ile 12 olay daha yazın ve okumadan önce şunu çalıştırın:

```
/opt/lab/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group operasyon
```

`CURRENT-OFFSET` grubun kaydettiği yer, `LOG-END-OFFSET` partition'daki son olaydan sonraki offset, `LAG` grubun henüz okumadığı olay sayısı. `oku` ile olayları okuyup aracı yeniden çalıştırın: `LAG` ne oldu?

## Blok 2 | Structured Streaming Ve Pencere

Amaç: Kafka'daki olayları Spark'la akış olarak okumak ve 5 dakikalık pencerelerde saymak; olay zamanıyla geliş zamanının farkını sonuçta görmek.

- Structured Streaming: Spark'ın akış motoru. Akan veriyi sonu gelmeyen bir tablo gibi görür: her yeni olay tabloya eklenen bir satırdır. Sorgu bildiğimiz SQL'dir; Spark yeni olaylar geldikçe sonucu günceller.
- Mikro parti (micro-batch): Spark gelen olayları küçük partiler halinde işler. Bugün bir partide en fazla 3.000 olay okunur.
- `akis.sh` dört iş yapar: `turnike` topic'ini akış olarak okur; her olayın değerini kolonlara açar, `gecisler` görünümü budur; dosyadaki SQL'i bu görünüm üzerinde çalıştırır; sonucu parti parti üretir ve okunacak olay bitince durur. İşyerinde aynı iş durmadan çalışır.
- `gecisler` görünümünün kolonları: `olay_id`, `hat`, `durak`, `turnike`, `zaman`, `gelis_zamani`.
- Olay zamanı: geçişin turnikede olduğu an, `zaman` kolonu. Geliş zamanı: olayın Kafka'ya ulaştığı an, `gelis_zamani` kolonu. Bağlantı sorunsuzken ikisinin arasında bir saniye bile yoktur; bağlantı koptuğunda dakikalar olabilir.
- Pencere: zamanı eşit dilimlere bölmek. `window(zaman, '5 minutes')` her olayı 5 dakikalık dilimine koyar: 08.00-08.05, 08.05-08.10 ve devamı.
- Çıktı modu: sonucun her partiden sonra nasıl yazılacağı. Complete modunda sonuç tablosunun tamamı her partide yeniden yazılır; önceki partide sayılan bir pencerenin sayısı sonraki partide değişebilir.

**Uygulama 2: Taksim'in 5 dakikalık pencereleri (20 dakika)**

Operasyon merkezi Taksim'in yoğunluğunu 5 dakikalık pencerelerle görmek istiyor. Pencereyi hangi zamana göre kuracağınıza siz karar vereceksiniz: geçişin turnikede olduğu ana göre mi, olayın Kafka'ya geldiği ana göre mi?

Dosya: `akis/u7_2_pencere.sql`

```
SELECT window(___, '5 minutes').start AS pencere,
       durak,
       count(*) AS gecis
FROM gecisler
WHERE durak = 'TAKSIM'
GROUP BY window(___, '5 minutes'), durak;
```

- `window(___, '5 minutes')`: olayı 5 dakikalık penceresine koyar. Boşluğa pencerenin kurulacağı zaman kolonu yazılır.
- `.start AS pencere`: pencerenin başladığı an.
- `count(*) AS gecis`: penceredeki geçiş sayısı.
- `WHERE durak = 'TAKSIM'`: yalnızca Taksim'in geçişleri.
- `GROUP BY window(...), durak`: her pencere bir satır. İki boşluğa aynı kolon yazılır.

Çalıştırma, komut terminalinde:

```
bash oturumlar/07/akis.sh akis/u7_2_pencere.sql
```

- ① İki boşluğa `zaman` yazın, dosyayı kaydedin ve çalıştırın. Ekranda önce partiler akar: her satır bir parti ve okunan olay sayısı. Ardından sonuç gelir: altı pencere.
- ② Boşluklara `gelis_zamani` yazıp bir kez daha çalıştırın.
- ③ İki sonucu karşılaştırın. Hangi pencereler değişti? Kaç geçiş hangi pencereden hangisine kaydı? Operasyon merkezi hangisini görmeli?
- Sohbete: iki sonuçta 08.05 ve 08.20 pencerelerinin sayıları ve seçtiğiniz kolon.
- İleri görev: kayan pencere. `window(zaman, '10 minutes', '5 minutes')` 10 dakikalık pencereler kurar ve her 5 dakikada bir yeni pencere başlar; bir geçiş iki pencereye birden sayılır. Sorguyu `akis/deneme.sql` dosyasına yazın ve `bash oturumlar/07/akis.sh akis/deneme.sql` ile çalıştırın. 08.05 penceresi kaç geçiş? Neden?

```
SELECT window(zaman, '10 minutes', '5 minutes').start AS pencere,
       durak,
       count(*) AS gecis
FROM gecisler
WHERE durak = 'TAKSIM'
GROUP BY window(zaman, '10 minutes', '5 minutes'), durak;
```

## Blok 3 | Geç Ve Tekrar Eden Olaylar

Amaç: geç gelen ve iki kez gelen olayların sonucu nasıl bozduğunu görmek, sonucu düzeltmek ve beklemenin bedelini ölçmek.

- Durum (state): Spark'ın partiler arasında hatırladığı ara sonuç. Pencere sayımında her açık pencerenin o ana kadarki sayısı durumda tutulur. Pencere kapanmazsa durum her partide büyür.
- Watermark: Spark'ın "bu andan eski olay artık beklenmez" dediği zaman. Hesabı: o ana kadar görülen en geç olay zamanı eksi bekleme süresi. Watermark bir pencerenin bitişini geçince pencere kapanır.
- Kapanan pencerenin sonucu bir kez yazılır ve pencere durumdan silinir. Kapanmış pencereye sonradan gelen olay sayılmaz.
- Bekleme süresi bir karardır. Kısa bekleme sonucu erken verir ama geç olayları kaçırır; uzun bekleme geç olayları yakalar ama sonucu geç verir.
- Append modu: her pencere yalnızca kapandığında, bir kez yazılır. Sorguda WATERMARK varsa `akis.sh` append modunu kullanır.
- WATERMARK'lı sorgularda her partinin satırında iki zaman daha görünür: `en geç olay zamanı` o partide görülen en geç olay zamanı, `watermark` o partide geçerli watermark.
- Tekrar eden olay: aynı olayın iki kez gelmesi. Ağ hatasında turnike gönderdiği olayın ulaştığından emin olamaz ve olayı yeniden gönderir. Her olayın `olay_id`'si tektir; iki kez gelen olayın iki kopyasının `olay_id`'si aynıdır.
- `SELECT DISTINCT`: sonuçtaki aynı satırların yalnızca birini bırakır. Akışta tekrarları ayıklamak için Spark görülen satırları hatırlar; bu da durumdur ve watermark onun ne zaman silineceğini belirler.

**Uygulama 3: geç gelen ve iki kez gelen geçişler (20 dakika)**

Sabah iki şey oldu. TAKSIM-2 turnikesinin bağlantısı 08.06 ile 08.09 arasında koptu; turnike bu dakikalardaki geçişleri bağlantı geri gelince, 08.24'te gönderdi. SISLI-3 turnikesi aynı dakikalardaki geçişleri ağ hatası yüzünden iki kez gönderdi. Operasyon merkezinin iki sorusu var: Taksim'in 08.05 penceresi doğru sayılıyor mu, Şişli'nin 08.05 penceresi alarm eşiğini gerçekten geçiyor mu?

Dosya: `akis/u7_3_gec.sql`

```
SELECT window(zaman, '5 minutes').start AS pencere,
       durak,
       count(*) AS gecis
FROM (SELECT ___ olay_id, durak, zaman
      FROM gecisler WATERMARK zaman DELAY OF INTERVAL ___ MINUTES)
WHERE durak IN ('TAKSIM', 'SISLI')
GROUP BY window(zaman, '5 minutes'), durak;
```

- İç sorgu, `SELECT ___ olay_id, durak, zaman FROM gecisler`: geçişlerin üç kolonu. Birinci boşluğa gelen kelime aynı `olay_id`'nin bir kez sayılmasını sağlar.
- `WATERMARK zaman DELAY OF INTERVAL ___ MINUTES`: olay zamanı `zaman` kolonu, bekleme süresi ikinci boşluğa yazılan dakika.
- `WHERE durak IN ('TAKSIM', 'SISLI')`: iki istasyon.
- Dış sorgu Uygulama 2'nin sorgusu: 5 dakikalık pencere ve sayım.

Çalıştırma, komut terminalinde:

```
bash oturumlar/07/akis.sh akis/u7_3_gec.sql
```

- ① Boşlukları doldurun: tekrarları ayıklayan kelime ve bekleme süresi 5. Dosyayı kaydedip çalıştırın. Taksim 08.05 kaç? Uygulama 2'de olay zamanıyla kaçtı?
- ② Bekleme süresini 15 yapıp çalıştırın. Taksim 08.05 kaç? Sonuçta neden daha az pencere var?
- ③ Birinci boşluğa yazdığınız kelimeyi silin, bekleme süresi 15 kalsın ve çalıştırın. Şişli 08.05 kaç? Alarm eşiği 700.
- Sohbete: üç çalıştırmada Taksim 08.05 ve Şişli 08.05 sayıları ve operasyon merkezine önerdiğiniz bekleme süresi, nedeniyle.
- İleri görev: İki kez gelen geçişler hangi turnikeden geldi? Sorguyu `akis/deneme.sql` dosyasına yazıp çalıştırın. Kaç satır geldi, hangi turnike?

```
SELECT turnike, olay_id, min(zaman) AS zaman, count(*) AS kac
FROM gecisler
GROUP BY turnike, olay_id
HAVING count(*) > 1;
```

## Blok 4 | Kesin Sonuç Ve Alarm Tablosu

Amaç: akış sonucunu Iceberg tablosuna yazmak ve akış işi yeniden başlatıldığında aynı satırın ikinci kez yazılmadığını görmek.

- Akış işi sonucu bir tabloya da yazabilir. Dosya `INSERT INTO lake.gold.durak_alarm` ile başlarsa `akis.sh` sonucu bu Iceberg tablosuna ekler; tablo yoksa ilk çalıştırmada kurulur.
- Append modu tabloya yalnızca kapanmış pencereleri yazar. Watermark yoksa pencere hiç kapanmaz; Spark böyle bir sorguyu append modunda çalıştırmaz.
- Checkpoint (kaldığı yer kaydı): akış işinin Kafka'da hangi offset'e kadar okuduğunu ve durumunu sakladığı klasör. Lab'da `.lab/akis/<tablo>`. İş yeniden başlatılınca kayıttan devam eder.
- Exactly-once (tam bir kez): her olayın sonuca bir kez girmesi; iş çökse de, yeniden başlatılsa da. Kafka'daki offset'ler, checkpoint ve Iceberg'in her partiyi tek bir snapshot olarak yazması bunu birlikte sağlar.

**Eğitmenin gösterimi: kayıt silinirse**

Eğitmen Uygulama 4'ün sonunda akışın kaldığı yer kaydını siler ve işi yeniden çalıştırır. Gösterimi eğitmenin ekranında izleyin; kendi kaydınızı silmeyin.

**Uygulama 4: alarm tablosu (15 dakika)**

Operasyon merkezinin alarm ekranı `lake.gold.durak_alarm` tablosunu okuyacak: bir istasyonda 5 dakikada 700 ya da daha fazla geçiş olan pencereler. Ekipten biri sorguyu bir AI asistanına yazdırdı. Sorguyu çalıştırıp eksiğini düzelteceksiniz; ardından işi yeniden başlatacak ve yeni olaylarla bir kez daha çalıştıracaksınız.

Dosya: `akis/u7_4_alarm.sql`

```
INSERT INTO lake.gold.durak_alarm
SELECT window(zaman, '5 minutes').start AS pencere,
       durak,
       count(*) AS gecis
FROM (SELECT DISTINCT olay_id, durak, zaman
      FROM gecisler)
GROUP BY window(zaman, '5 minutes'), durak
HAVING count(*) >= 700;
```

- `INSERT INTO lake.gold.durak_alarm`: sonuç bu tabloya eklenir.
- `HAVING count(*) >= 700`: yalnızca 700 ve üstü geçişli pencereler. `HAVING` da `WHERE` gibi süzer, ama gruplamadan sonra çalışır.

- ① Sorguyu olduğu gibi çalıştırın ve hata mesajını okuyun. Eksik ne?

```
bash oturumlar/07/akis.sh akis/u7_4_alarm.sql
```

- ② Sorguyu düzeltin, bekleme süresi 5 dakika olsun. Kaydedip çalıştırın. Tabloya kaç satır yazıldı? Hangi istasyonlar?
- ③ Hiçbir şeyi değiştirmeden bir kez daha çalıştırın. Kaç olay okundu, kaç satır eklendi? Neden?
- ④ 08.30-08.40 olaylarını Kafka'ya ekleyin ve işi bir kez daha çalıştırın:

```
bash oturumlar/07/olay.sh devam
bash oturumlar/07/akis.sh akis/u7_4_alarm.sql
```

Kaç olay okundu? Tabloya hangi satırlar eklendi?

- Sohbete: ②, ③ ve ④'te eklenen satır sayıları ve ③'te işin neden hiç olay okumadığı.
- İleri görev: Iceberg her partiyi bir snapshot olarak yazar. Yeni bir terminalde `bash oturumlar/06/spark.sh` komutuyla Spark terminalini açın ve aşağıdaki sorguyla tablonun snapshot'larını sayın. Snapshot sayısı neden satır ekleyen snapshot sayısından fazla? Spark terminalinden `exit;` ile çıkın.

```
SELECT count(*) AS snapshot,
       count_if(summary['added-records'] IS NOT NULL) AS satir_ekleyen
FROM lake.gold.durak_alarm.snapshots;
```

- `count_if(...)`: koşulu sağlayan satırları sayar. `summary['added-records']`: snapshot'ın eklediği satır sayısı; satır eklemeyen snapshot'ta boştur.

## Sık Görülen Hatalar

| Görülen | Nedeni | Ne yapılır |
|---|---|---|
| `EKSİK: akis/u7_2_pencere.sql dosyasının 9. satırında doldurulmamış boşluk (___) var.` | Dosyada `___` kaldı ya da dosya kaydedilmedi | Boşluk doldurulur, dosya kaydedilir (Ctrl+S) |
| `SQL HATASI (akis/..., 9. satır): [UNRESOLVED_COLUMN.WITH_SUGGESTION] ...` | Satırdaki bir kolon adı yanlış yazıldı | Kolonlar: `olay_id`, `hat`, `durak`, `turnike`, `zaman`, `gelis_zamani` |
| `SQL HATASI (akis/..., 9. satır): [PARSE_SYNTAX_ERROR] Syntax error at or near ...` | Yazım hatası; çoğunlukla eksik virgül, tırnak ya da parantez | Satır bu dosyadaki sorguyla karşılaştırılır |
| `HATA: Sonuç append moduyla yazılacak, ama pencerenin ne zaman kapanacağı belli değil: sorguda WATERMARK yok.` | Tabloya yazan sorguda WATERMARK yok | İç sorgudaki `FROM gecisler` satırına Uygulama 3'teki WATERMARK eklenir |
| `SQL HATASI (akis/u7_2_pencere.sql, 14. satır): Multiple time/session window expressions ...` | İki boşluğa farklı kolon yazıldı | İki boşluğa aynı kolon yazılır |
| `HATA: WATERMARK gruplamadan sonra yazılmış.` | WATERMARK iç sorgunun dışına, parantezden sonra yazıldı | WATERMARK parantezin içine, `FROM gecisler` satırına taşınır |
| `EKSİK: Kafka başlamadı.` | Codespace'in belleği dolmuş olabilir | Açık Spark ve DuckDB terminalleri kapatılır; sorun sürerse Codespace github.com/codespaces sayfasından durdurulup yeniden açılır |
| `EKSİK: Spark'ın Kafka bağlayıcısı bulunamadı.` | Hazırlık çalışmadı ya da indirme yarıda kaldı | `bash oturumlar/07/hazirlik.sh` |
| `bash: oturumlar/07/akis.sh: No such file or directory` | Komut depo kökünde çalışmadı ya da paket inmedi | `cd /workspaces/<depo-adı>`, sonra `make oturum N=07` |
| Uygulama 4'te beklenmeyen satırlar ya da `UYARI: lake.gold.durak_alarm tablosu var ama akışın kaldığı yer kaydı (...) yok.` | Tablo ve kayıt birbirinden ayrıldı | Baştan almak için `bash oturumlar/07/hazirlik.sh sifirla`; Uygulama 4 ①'den yeniden yapılır |
| `Terminated` ya da `Killed` | Codespace'in belleği doldu | Codespace durdurulup yeniden açılır; hazırlık yeniden çalıştırılır |

`hazirlik.sh sifirla` bugünün her şeyini başa alır: deneme topic'ini, operasyon grubunu, alarm tablosunu ve akış kayıtlarını siler, `turnike` topic'ini 21.153 olayla yeniden kurar.

## Kapanış

Bugünkü dosyalarınızı deponuza gönderin. Komut terminalinde, depo kökünde:

```
git add -A
git commit -m "Kafka ve akış sorguları"
git push
```

Oturumdan sonra Codespace'i github.com/codespaces sayfasından durdurun.
