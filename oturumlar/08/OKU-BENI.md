# Oturum 8 | Çalışma Dosyası

Platform yedi oturum boyunca lab'da, tek bir makinede çalıştı: veri `lakehouse` klasöründe, katalog Polaris'te, sorgular DuckDB ve Spark'ta, olaylar Kafka'da. Bugün aynı platformun bulutta neye dönüştüğüne bakacağız. Bulut hesabı açmayacağız; her uygulama lab'da çalışır. Uygulamaların dosyaları `bulut` klasöründe.

Bugünün hikayesi: İstanbul Mobilite Veri Platformu'nun veri ekibindesiniz. Platform iki ihtiyacı karşılıyor: aylık hat raporu ve en geç 5 dakikada güncellenen durak yoğunluğu ve alarm. Yönetim platformu buluta taşımayı düşünüyor ve üç soru soruyor:

1. Lab'daki her parça bulutta hangi servise dönüşür?
2. Platform ayda kaça mal olur?
3. Turnike olaylarına kart numarası eklenince bu veri nerede işlenir ve bir AI ajanı hangi tablolara erişir?

Veri, Oturum 7'de kullandığımız turnike olayları: M2'nin 16 Ocak 2024 Salı sabahı 08.00-08.30 arasındaki geçişleri. Bu kez her olayda kart numarası ve kart türü de var: `lake.bronze.kart_gecis`, 21.153 satır. Kart numarası ve kart türü eğitim için üretildi; gerçek bir kişiye ya da karta ait değil. Herkesin tablosu aynıdır; sonuçlar herkeste aynı çıkar.

Uygulamayı bitiremezseniz: çözüm slaytından sonra eğitmen çözümü sohbete yapıştırır. Çözümü dosyaya yapıştırıp kaydedin ve sonraki uygulamaya geçin.

## İki Terminal

| Satırın başı ya da sonu | Terminal | Buraya yazılanlar |
|---|---|---|
| `$` ile biter | Komut terminali | `make`, `bash` ve `git` komutları |
| `D` ile başlar | DuckDB terminali | SQL sorguları, `.read` ve `.quit` |

- DuckDB terminalini komut terminalinde `make sql` açar. İkinci bir terminal için terminal panelinin sağ üstündeki `+` düğmesine basılır; bugün ikisi de açık kalır.
- `.read bulut/<dosya>.sql` dosyadaki sorguları sırayla çalıştırır. Dosyada değişiklik yaptıktan sonra önce kaydedin (Ctrl+S), sonra `.read` yazın.
- DuckDB hata mesajındaki `LINE` numarası, sorgunun kendi içindeki satırdır, dosyanın satırı değil. Hatalı yer mesajın altında `^^^` işaretiyle görünür.

## Hazırlık

Komut terminalinde, depo kökünde:

```
make oturum N=08
bash oturumlar/08/hazirlik.sh
```

Son satır `HAZIR: lake.bronze.kart_gecis 21.153 satır, lake.gold.durak_yogunluk 96 satır; ajan gold'u okuyor, bronze'u okuyamıyor` yazar. Hazırlık dört adımda çalışır:

- Lab servislerini sınar; kapalıysa başlatır. Bugün Kafka ve Spark gerekmez.
- Oturum 7'de kullandığımız olayları kart numarası ve kart türüyle birlikte `lake.bronze.kart_gecis` tablosuna yazar. Tablo doğruysa dokunmaz.
- `lake.gold.durak_yogunluk` tablosunu kurar: her durağın 5 dakikalık pencerelerdeki tekrarsız geçişi. AI ajanı için ayrı bir kimlik açar; bu kimlik yalnızca gold katmanını okuyabilir.
- Ajanın kimliğiyle gold tablosunu okur, bronze tablosunu okumayı dener ve reddedildiğini görür.

Son satırda `EKSİK` görürseniz o satırı sohbete kopyalayın.

Ardından ikinci bir terminal açın ve DuckDB terminalini başlatın:

```
make sql
```

Yeni klasörler: `oturumlar/08` bugünün betikleri, `bulut` uygulamaların dosyaları.

## Blok 1 | Lab'ın Buluttaki Karşılığı

Amaç: lab'daki her parçanın bulutta hangi servise dönüştüğünü ve neden ayrı servislere bölündüğünü görmek; bir AI asistanının taşıma önerisini denetlemek.

- Bulut: başka bir şirketin veri merkezindeki makineleri, diskleri ve servisleri kiralamak. Saat, GB ya da sorgu başına ödenir. Bu eğitimdeki Codespace de bir bulut makinesi: Microsoft Azure üzerinde, 2 çekirdek ve 8 GB bellekle çalışan bir sanal makine.
- Bölge (region): bulut sağlayıcısının bir şehirdeki veri merkezleri grubu, örneğin AWS'nin Frankfurt bölgesi. Verinin hangi ülkede durduğunu bölge belirler.
- Nesne depolama (object storage): dosyaları sunucudan bağımsız saklayan depolama. Amazon S3 bunun örneği. Birçok motor aynı dosyaları aynı anda okuyabilir; sunucu kapansa da dosyalar durur. Lab'daki `lakehouse` klasörü bulutta nesne depolamaya dönüşür.
- Sunucu diski (blok depolama): tek bir sunucuya takılan disk, örneğin Amazon EBS. Sunucuyla birlikte çalışır; başka bir sunucunun motoru aynı diski okuyamaz.
- Depolama ile hesaplamanın ayrılması: veri tek yerde durur, motorlar gerektiğinde açılır ve kapanır. Faturası da ayrıdır: depolama her ay, motor yalnızca çalıştığı saatler için ödenir.
- Yönetilen servis (managed service): kurulumunu, güncellemesini ve yedeğini sağlayıcının yaptığı servis. Lab'da Kafka'yı ve Polaris'i biz çalıştırıyoruz; bulutta bunlar yönetilen servis olarak kiralanabilir.
- Bulut üstü platform: üç bulutun hepsinde çalışan veri platformu; Snowflake ve Databricks bunun örneği.
- Açık format: kuralları açıkça yayımlanmış ve birçok motorun okuyabildiği veri biçimi. Parquet bir dosya biçimi, Iceberg bir tablo biçimidir. Tablolar Iceberg olarak kaldıkça DuckDB, Spark, Athena ya da Snowflake aynı tabloyu okur; platform bir sağlayıcıya kilitlenmez.

| Lab'daki parça | AWS | Google Cloud | Azure |
|---|---|---|---|
| `lakehouse` klasörü | Amazon S3 | Cloud Storage | Azure Data Lake Storage, OneLake |
| Polaris kataloğu | AWS Glue Data Catalog | Lakehouse runtime catalog (eski adı BigLake metastore) | OneLake catalog (Microsoft Fabric) |
| DuckDB ile SQL | Amazon Athena | BigQuery | Fabric Warehouse |
| Spark | Amazon EMR | Managed Service for Apache Spark (eski adı Dataproc) | Azure Databricks, Fabric Spark |
| Kafka | Amazon MSK | Managed Service for Apache Kafka | Azure Event Hubs (Kafka uyumlu) |

Servis adları sık değişir: Google 2026'da BigLake'in adını Lakehouse, Dataproc'un adını Managed Service for Apache Spark yaptı. Parçaların görevi değişmez.

**Uygulama 1: AI Asistanının Taşıma Önerisi (15 Dakika)**

Bir AI asistanından lab'daki platformu AWS'ye taşımak için öneri istendi. Altı satırlık cevap `bulut/tasima_onerisi.md` dosyasında ve üç satırı yanlış. Bu cevap eğitim için hazırlandı, gerçek bir asistanın çıktısı değil.

- ① Dosyayı soldaki gezginde açın. Sağ üstteki önizleme düğmesi tabloyu okunur gösterir.
- ② Bir iddiayı lab'da sınayın. DuckDB terminalinde:

```
SELECT count(*) FROM lake.bronze.kart_gecis;
```

Bu bir Iceberg tablosu ve sorguyu Spark değil, DuckDB çalıştırıyor. Öneride hangi satır bununla çelişiyor?

- ③ Öteki iki yanlış satırı bulun. Oturum 7'de Kafka'da gördüklerinizi ve bugün anlatılan depolama türlerini düşünün.

Sohbete: yanlış üç satırın numarası; her biri için yanlışın nedeni ve doğru servis.

İleri görev: aynı öneriyi Google Cloud için yazın. Eşleme tablosundan yararlanın; Kafka satırı için hangi servis?

## Blok 2 | Projenin Aylık Faturası

Amaç: platformun aylık bulut faturasını kalem kalem hesaplamak ve faturayı en çok neyin büyüttüğünü bulmak.

- Faturanın üç kalemi: depolama, hesaplama ve veri çıkışı.
- Depolama GB-ay ile ödenir: bir GB veri bir ay boyunca saklanırsa bir GB-ay.
- Hesaplama iki biçimde ödenir. Sunucu kiralanırsa açık kaldığı saat başına ödenir; boşta beklediği saatler de faturaya yazılır. Sorgu servisi kullanılırsa okunan veri başına; BigQuery'de okunan her TiB için 6,25 dolar.
- Veri çıkışı (egress): buluttan dışarı, internete giden veri. Buluta gelen veri ücretsizdir; giden veri GB başına ödenir.
- Taahhütsüz fiyat (on-demand): kullanılan kadar ödenir. Bir ya da üç yıllık kullanım taahhüdüyle saat fiyatı düşer; karşılığında kullanılmayan saatler de ödenir.
- Fiyatlar bölgeye göre değişir. Faturalar dolar üzerinden yazılır; TL karşılığı kura göre değişir.

| Kalem | Fiyat (AWS, Aralık 2026) |
|---|---|
| Depolama, Amazon S3, Frankfurt | GB-ay başına 0,0245 dolar |
| Sunucu, m7i.large: 2 çekirdek, 8 GB, Frankfurt | Saat başına 0,1207 dolar |
| Aynı sunucu, İstanbul Local Zone | Saat başına 0,1268 dolar |
| Veri çıkışı, internete | Ayda ilk 100 GB ücretsiz, sonra GB başına 0,09 dolar |
| Kur | 1 dolar = 51,2 TL (11 Aralık 2026) |

m7i.large, Codespace'inizle aynı boyutta bir sunucu: 2 çekirdek, 8 GB bellek.

**Uygulama 2: Projenin Aylık Faturası (20 Dakika)**

Dosya: `bulut/u8_2_fatura.sql`. Dosyada iki sorgu var.

- Birinci sorgu faturanın dört kalemini hesaplar.
  - `olay`: bir kart olayının diskte kapladığı yer. Iceberg her yazımda bir snapshot kaydeder; `iceberg_snapshots` bu kayıtları listeler. Son snapshot'ın özeti tablonun dosya boyutunu (`total-files-size`) ve satır sayısını (`total-records`) taşır. Boyut bölü satır, bir olayın bayt cinsinden yeri.
  - `kalem`: dört kalemin miktarı, birimi ve dolar fiyatı. Depolamanın miktarı iki sayıdan hesaplanır: lab'da ölçülen olay başına bayt ve bir yılın olay sayısı. İstanbul'da hafta içi bir günde 7-8 milyon yolculuk yapılıyor; hesapta üst sınır kullanılır: 8 milyon x 365.
  - Son `SELECT` her kalemin aylık TL tutarını ve faturadaki yüzdesini yazar. `sum(...) OVER ()` bütün kalemlerin toplamı: satırları gruplamadan toplayan pencere fonksiyonu.
- İkinci sorgu, sunucu yalnızca metro çalışırken açık kalırsa ayda kaç saat çalışacağını ve kaç TL tasarruf edileceğini hesaplar.

Adımlar:

- ① Kafka ve alarm işi aynı sunucuda, 7/24 çalışıyor. AWS bir ayı 730 saat sayar. Boşluğa sunucunun aylık saatini yazın ve dosyayı çalıştırın:

```
.read bulut/u8_2_fatura.sql
```

Faturanın en büyük kalemi hangisi, yüzde kaçı? Depolama yüzde kaç? Sonucun altındaki `Binder Error` ikinci sorgudan gelir: boşluk ② henüz boş.

- ② Sunucu yalnızca metro çalışırken açık kalsın. Metro pazartesi-perşembe ve pazar 06.00-24.00 arası, günde 18 saat çalışıyor; cuma ve cumartesi gece metrosuyla 24 saat: o iki günün seferleri ertesi sabah 06.00'ya kadar sürer. Boşluğa bir haftanın saatini çarpımlarla yazın, haftayı aya çevirin: bir ay 52 / 12 hafta. Hesabı SQL yapar. Dosyayı yeniden çalıştırın.

Sohbete: 7/24 sunucunun faturadaki yüzdesi; metro saatleriyle aylık tasarruf.

İleri görev: kart olaylarını işleyen sunucu İstanbul Local Zone'a taşınır ve metro saatlerinde açık kalırsa sunucunun aylık faturası kaç TL olur? Tablolar Frankfurt'taki S3'te kalırsa veri Türkiye'de kalmış olur mu?

## Blok 3 | KVKK Ve Kart Verisi

Amaç: kart verisinde kişisel veriyi bulmak ve gold katmanına kişisel veri taşımayan bir tablo yazmak.

- KVKK: 6698 sayılı Kişisel Verilerin Korunması Kanunu.
- Kişisel veri: kimliği belirli ya da belirlenebilir gerçek kişiye ilişkin her türlü bilgi. Öğrenci, öğretmen, 65 yaş ve engelli kartları sahibinin adına kayıtlıdır; kart numarası kişiye götürür.
- Özel nitelikli kişisel veri: sağlık, din, etnik köken, biyometrik veri gibi daha sıkı korunan veriler. Engelli kartı kart sahibinin sağlık durumunu ele verir.
- Anonim hale getirme: veriyi başka verilerle eşleştirilse bile hiçbir kişiye bağlanamayacak hale getirmek. Anonim veri kişisel veri sayılmaz.
- Takma ad (pseudonymization): kişiyi doğrudan gösteren bir alanı, örneğin kart numarasını, bir özetle ya da kodla değiştirmek. Aynı kart her yerde aynı kodu taşır; kişiye geri bağlanabilir. Takma ad verilen veri kişisel veri olarak kalır.
- Veri en aza indirme: amaç için gerekmeyen veri toplanmaz ve taşınmaz. Durak yoğunluğu ve aylık rapor için kart numarası gerekmez.
- Küçük grup: bir durakta yarım saatte yalnızca 4 engelli kartı geçişi varsa, o saatte o durağı kullanan engelli bir tanıdığı olan kişi, bu geçişlerden birinin kime ait olduğunu tahmin edebilir. Analiz ekibinin kuralı: 5'ten az geçişi olan grup yayımlanmaz.
- Yurt dışına aktarım: kişisel veri Türkiye dışında işlenecekse KVKK'nın 9. maddesi uygulanır. Kişisel Verileri Koruma Kurulu henüz hiçbir ülke için yeterlilik kararı yayımlamadı; uygulamada en çok standart sözleşme kullanılıyor ve sözleşme imzadan sonra 5 iş günü içinde Kişisel Verileri Koruma Kurumu'na bildiriliyor. Bulutun Frankfurt bölgesi yurt dışıdır.
- Türkiye'de işlemek: AWS'nin İstanbul Local Zone'u Mayıs 2026'dan beri açık; sunucu ve depolama servislerinin bir kısmı orada kullanılabiliyor. Google Cloud'un Türkiye bölgesinin 2028-2029'da açılması planlanıyor.

**Uygulama 3: Kart Türüne Göre Durak Yoğunluğu (15 Dakika)**

Analiz ekibi sabah 08.00-08.30 arasında her durakta hangi kart türüyle kaç geçiş olduğunu istiyor. Tablo gold katmanına yazılacak ve AI ajanı da bu katmanı okuyor; tabloda kişisel veri olmamalı.

Dosya: `bulut/u8_3_kart_turu.sql`. Tablo `DROP TABLE IF EXISTS` ile silinip `CREATE TABLE ... AS SELECT` ile yeniden kurulur; DuckDB Iceberg tablolarında `CREATE OR REPLACE` yazılamıyor. Tabloya yalnızca durak, kart türü ve geçiş sayısı girer; kart numarası girmez.

- Boşluk ①: aynı olay iki kez gelmişse bir kez sayılır. Oturum 7'de hangi kolonla tekrarsız saymıştık?
- Boşluk ②: 5'ten az geçişi olan gruplar tabloya girmez. `HAVING` gruplar oluştuktan sonra çalışan süzgeçtir; koşulu bir grubun sayısına koyar.

Dosyayı kaydedin ve DuckDB terminalinde çalıştırın:

```
.read bulut/u8_3_kart_turu.sql
```

Denetim satırına bakın: tablo kaç satır, en küçük grup kaç, toplam geçiş kaç? Bronze tablosunda 21.107 tekrarsız olay var; fark nereden geliyor?

Sohbete: tablonun satır sayısı ve toplam geçişi; tabloya girmeyen grup.

İleri görev: takma adı deneyin. `sha256(kart_no)` kart numarasını 64 karakterlik bir özete çevirir. Özetli kolon kişisel veri olmaktan çıkar mı? Kart numarası K harfi ve 9 rakamdan oluşuyor; bir milyar olası numaranın özetini hesaplamak ne kadar zor?

## Blok 4 | AI Ajanına Açılan Tablolar

Amaç: bir AI ajanının yazdığı sorguyu gold tablosuyla doğrulamak ve ajanın kimliğinin neleri okuyabildiğini görmek.

- AI ajanı: bir soruyu kendi başına adımlara bölen ve araç kullanan AI programı. Veri sorularında kullandığı araç SQL'dir: ajan sorguyu yazar, bir bağlantıyla çalıştırır, sonucu okuyup cevaplar.
- MCP (Model Context Protocol): AI uygulamalarını veritabanları ve servisler gibi dış sistemlere bağlayan açık protokol. Son kararlı sürümü 28 Temmuz 2026'da yayımlandı.
- Ajanın kimliği: ajan sorguyu kendi kimliğiyle çalıştırır; o kimliğin okuyabildiği tablolar ajanın göreceği her şeydir. Hazırlık lab'da `ajan` adında bir kimlik açtı: yalnızca gold katmanını okuyabilir.
- En az yetki: kimliğe işi için gereken en dar erişim verilir. Ajanın sorusu ne olursa olsun bronze tablosu açılmaz; kararı ajan değil katalog verir.
- Bağlam: ajanın doğru tabloyu ve kolonu seçmesi için verilen tablo ve kolon açıklamaları ile metrik tanımları. dbt'nin `hat_aylik` modelinin başındaki yorumu hatırlayın: "Raporlar ve AI asistanları bu görünümden okur."
- Doğrulama: ajanın cevabı bilinen bir sayıyla karşılaştırılır. Gold tabloları doğrulanmış sayıları taşır.

**Uygulama 4: AI Ajanının Sorguları (15 Dakika)**

Dosya: `bulut/u8_4_ajan.sql`. İlk iki sorgu, ajanın iki soruya yazdığı cevapları gösteriyor; ikisi de eğitim için hazırlandı. Üçüncü sorgu, Soru 1'in cevabını gold tablosundan alıyor.

- ① Boşluğa durak yoğunluğunu taşıyan gold tablosunun tam adını yazın ve dosyayı kaydedin. Tablonun adı hazırlığın son satırında geçiyor.
- ② Dosyayı kendi kimliğinizle, DuckDB terminalinde çalıştırın:

```
.read bulut/u8_4_ajan.sql
```

Soru 1'in iki cevabı neden farklı? Fark kaç geçiş ve hangi turnikeden? Soru 2'nin cevabı hangi bilgiyi açığa çıkardı?

- ③ Aynı dosyayı ajanın kimliğiyle, komut terminalinde çalıştırın:

```
bash oturumlar/08/ajan.sh bulut/u8_4_ajan.sql
```

Hangi sorgular `ERİŞİM YOK` verdi, hangisi cevap döndü?

Sohbete: Soru 1'in iki cevabı ve aradaki farkın nedeni; ajanın kimliğiyle cevap veren sorgu.

İleri görev: Soru 1'i ve `lake.gold.durak_yogunluk` tablosunun kolonlarını kullandığınız bir AI asistanına verin. Asistanın yazdığı SQL'i bir dosyaya kaydedip `ajan.sh` ile çalıştırın; asistan 4.193'ü buluyor mu?

## Sık Görülen Hatalar

| Görülen | Nedeni | Ne yapılır |
|---|---|---|
| `Binder Error: ... "___" ...` | Dosyada boşluk kaldı ya da dosya kaydedilmedi | Boşluk doldurulur, dosya kaydedilir: Ctrl+S |
| `Catalog Error: Table with name ___ does not exist!` | Uygulama 4'teki tablo adı boşluğu doldurulmadı | Gold tablosunun tam adı yazılır: `lake.gold...` |
| `EKSİK: ... doldurulmamış boşluk (___) var` | `ajan.sh` dosyada boşluk buldu | Boşluk doldurulur, dosya kaydedilir, komut yeniden çalışır |
| `ERİŞİM YOK: ajanın kimliği ... okuyamaz` | Uygulama 4'te beklenen sonuç: ajan bronze'u okuyamaz | Hata değil; ajanın yetkisi böyle kuruldu |
| `Not implemented Error: CREATE OR REPLACE not supported` | DuckDB Iceberg tablolarında `CREATE OR REPLACE` yazılamaz | Önce `DROP TABLE IF EXISTS`, sonra `CREATE TABLE ... AS` |
| `Table with name durak_kart_turu does not exist` | Uygulama 3 çalıştırılmadı | DuckDB terminalinde `.read bulut/u8_3_kart_turu.sql` |
| `No such file or directory` | Komut depo kökünde çalışmadı ya da paket inmedi | `cd /workspaces/<depo-adı>`, sonra `make oturum N=08` |
| `EKSİK: lab servisleri başlamadı` | Codespace yeniden açıldı ve servisler kapalı | `make baslat`, sonra komut yeniden çalışır |
| `Terminated` ya da `Killed` | Codespace'in 8 GB belleği doldu | Fazladan açılan terminaller kapatılır; sorun sürerse Codespace durdurulup yeniden açılır |

Hazırlığı baştan almak için, komut terminalinde: `bash oturumlar/08/hazirlik.sh sifirla`. Komut Uygulama 3'ün tablosunu siler, kart tablosunu yeniden kurar.

## Kapanış

DuckDB terminalini `.quit` ile kapatın. Komut terminalinde bugünkü dosyalarınızı deponuza gönderin:

```
git add -A
git commit -m "Bulut, maliyet, KVKK ve ajan"
git push
```

Bu oturumun ödevi yok; eğitimin son ödevi 23 Aralık Çarşamba oturumunda verilecek.

Son olarak Codespace'i durdurun: github.com/codespaces sayfasında Codespace'in yanındaki `...` menüsünden "Stop codespace".
