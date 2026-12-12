# Oturum 5 | Çalışma Dosyası

Bugün tabloları elle çalıştırılan SQL dosyalarıyla değil, dbt adlı bir araçla kuracaksınız. dbt projesi deponuzun `dbt` klasöründe. Uygulamalarda projenin dosyalarına yazacaksınız: bir model dosyasına SELECT, bir YAML dosyasına test ya da ayar. Her uygulama aynı beş adımla yapılır:

1. Dosyayı soldaki gezginde açın.
2. Dosyadaki yorumun anlattığı görevi yapın; görevin birden çok adımı varsa adımlar numaralıdır (①, ②, ③). SQL dosyalarında yorum satırı `--` ile, YAML dosyalarında `#` ile başlar. Kalıplar bu dosyada, her uygulamanın altında.
3. Dosyayı Ctrl+S (Mac'te Cmd+S) ile kaydedin.
4. dbt terminalinde uygulamanın komutunu çalıştırın.
5. Çıktıyı okuyun ve kontrolü yapın.

Uygulamayı bitiremezseniz: çözüm slaytından sonra eğitmen çözümü sohbete yapıştırır. Dosyanıza koyup aynı komutu çalıştırın ve sonraki uygulamaya geçin.

## İki Terminal

| Terminal | Nasıl açılır | Buraya yazılanlar |
|---|---|---|
| dbt terminali | Hazırlığı yaptığınız terminal; `cd dbt` ile proje klasörüne geçer | `dbt-core` komutları, `git` komutları |
| DuckDB terminali | Yeni bir terminalde `make sql`; satırın başında `calisma D` görünür | SQL sorguları, `.read` ve `.quit` |

- Yeni terminal, terminal panelinin sağ üstündeki `+` işaretiyle açılır. Terminaller panelin sağındaki listede durur.
- dbt komutları yalnızca `dbt` klasöründe çalışır. `make` ve `bash` komutları depo kökünde çalışır: dbt terminalinde önce `cd ..` yazılır.
- Komut tireyle yazılır: `dbt-core`. Tiresiz `dbt` dbt'nin yeni sürümüdür ve yalnızca Blok 2'deki statik analiz denemesinde kullanılır. Lab'da iki sürüm kurulu olduğu için komutun adı tirelidir; işyerinde tek bir dbt kurulu olur ve komutlar `dbt run`, `dbt test`, `dbt build` diye yazılır.
- Codespace durup yeniden açıldıysa terminaller depo kökünde açılır: dbt terminalinde yeniden `cd dbt`, DuckDB terminalinde yeniden `make sql`.

## Hazırlık

Terminalde, depo kökünde:

```
make oturum N=05
bash oturumlar/05/hazirlik.sh
```

Son satır `HAZIR: bronze toplu ulaşım 34.241.461 satır, trafik bronze tablosunda Ocak 957.453 satır, dbt kataloğa bağlı` yazar. Hazırlık dört adımda çalışır: lab servislerine bakar, iki bronze tablosunu sınar ve eksikse dosyalardan yeniden kurar, dbt'nin bağlantı dosyasını yazar ve bağlantıyı dener. Bağlantı dosyası `~/.dbt/profiles.yml` ev klasörünüzdedir; lab kataloğunun şifresini taşıdığı için depoya girmez. Son satırda `EKSİK` görürseniz o satırı sohbete kopyalayın.

## Blok 1 | dbt İle Dönüşüm: Model, ref Ve Sıra

Amaç: silver ve gold tablolarını kuran SQL'leri, kurulma sırasını kendisi bulan bir projeye dönüştürmek.

- dbt, SQL dosyalarından tablo kuran bir komut satırı aracıdır. Her tablo için bir SQL dosyası yazılır; dbt dosyaları doğru sırayla DuckDB'de çalıştırır ve sonuçları lab kataloğuna yazar. Veriyi bir yerden bir yere taşımaz.
- Model: bir tablonun nasıl hesaplanacağını söyleyen tek bir SELECT. `CREATE TABLE` ve sondaki noktalı virgül yazılmaz: dbt SELECT'i kendi `CREATE TABLE ... AS ( ... )` ifadesinin içine yerleştirir.
- `{{ ref('toplu_ulasim') }}`: başka bir modelin tablosu. dbt her `ref`'ten bir bağ çıkarır ve okunan tabloyu önce kurar. Çift süslü parantezi dbt doldurur; DuckDB gerçek tablo adını görür.
- `{{ source('bronze', 'toplu_ulasim') }}`: dbt'nin kurmadığı, dışarıdan hazır gelen tablo. Kaynakların listesi `dbt/models/kaynaklar.yml` dosyasında.
- Bağ haritası: modellerin birbirini okuma ilişkisi. dbt bu haritaya DAG der ve sırayı ondan çıkarır.
- Tablo, SELECT'in sonucunu saklar. Görünüm (view) yalnızca SELECT'i saklar; her okunuşta SELECT çalışır. Seçim modelin ilk satırında yazar: `{{ config(materialized='view') }}`. Bu satır olmayan model tablo olur.

İlk dbt komutu. Terminalde proje klasörüne geçin:

```
cd dbt
```

dbt terminalinde iki modeli kurun; adlar bilerek ters sırada:

```
dbt-core run --select dim_hat toplu_ulasim
```

dbt önce silver toplu ulaşımı, sonra hat boyutunu kurar. Son satır `Done. PASS=2` yazar: iki model başarıyla kuruldu. dbt'nin çalıştırdığı SQL `dbt/target/run` klasöründe durur. Kurulan tabloya DuckDB terminalinde bakın:

```
SELECT * FROM lake.gold.dim_hat ORDER BY hat LIMIT 5;
```

**Uygulama 1: en yoğun saat (15 dakika)**

İstanbul Mobilite Veri Platformu'nun veri ekibindesiniz. Toplu ulaşım planlama ekibi ek seferleri hangi saatlere koyacağına karar verecek ve platformdan tek bir cevap bekliyor: günün en yoğun saati hangisi, o saatte kaç yolculuk yapılıyor? Cevabı yeni bir gold modeli verecek. Verinin hangi modelde durduğunu siz bulacaksınız.

- Dosya: `dbt/models/gold/saatlik_yolculuk.sql`. Dosyada henüz SQL yok; başındaki yorum isteği ve modelin iki kolonunu anlatır: `saat` ve `yolculuk`.
- Önce saat bilgisinin hangi modelde durduğunu bulun. Modellerin dosyaları `dbt/models` klasöründe; bir modelin kolonlarını dosyasındaki SELECT gösterir.
- Bulduğunuz modeli `ref` ile okuyun ve yolculukları saate göre toplayın. Tek `ref`'li bir modelin kalıbı:

```
select <kolon> as <yeni_ad>,
       sum(<kolon>) as <yeni_ad>
from {{ ref('<model_adı>') }}
group by <kolon>
```

- Model yalnızca SELECT'tir: `CREATE TABLE` ve sondaki noktalı virgül yazılmaz.
- Dosyayı kaydedin. Çalıştırma, dbt terminalinde:

```
dbt-core run --select toplu_ulasim+
```

- Model adının sonundaki `+`: bu model ve ondan sonra gelen bütün modeller. Komut silver modelini ve ona bağlı modelleri sırayla kurar, toplam beş model; sizinki de aralarında. Yalnızca kendi modelinizi kurmak için `--select saatlik_yolculuk` da yeterdi; artı işaretiyle dbt'nin yeni modelinizi zincirde silver'dan sonra kendisi sıraladığını görürsünüz.
- Kontrol, DuckDB terminalinde:

```
.read oturumlar/05/u5_1_kontrol.sql
```

- İlk sorgu saat sayısını ve iki toplamı yazar: 24 saat olmalı ve modelinizin toplamı fact tablosununkine eşit çıkmalı. İkinci sorgu en yoğun üç saati yazar.
- Sohbete: en yoğun saat ve o saatteki yolculuk sayısı.
- İleri görev: Hafta sonu da en yoğun saat aynı mı? Hafta sonu bilgisini taşıyan modeli bulun, modelinize `JOIN` ile ekleyin ve yolculukları saate ve hafta sonuna göre toplayın. Çalıştırma: `dbt-core run --select saatlik_yolculuk`. Sonuç DuckDB'de: `SELECT * FROM lake.gold.saatlik_yolculuk ORDER BY yolculuk DESC LIMIT 6;`

## Blok 2 | Artımlı Modeller Ve Statik Analiz

Amaç: her gece gelen yeni ölçümleri tabloyu baştan kurmadan eklemek ve geç gelen ölçümü düzeltmek.

- Tablo modeli her çalıştırmada bütün yanıt dosyalarını okur ve tabloyu baştan kurar. Artımlı model (incremental) ilk gece tabloyu kurar; sonraki gecelerde yalnızca tablodaki en son çekimden sonra gelen dosyaları okur.
- `{% if is_incremental() %}` ... `{% endif %}`: "tablo zaten var mı?" sorusu. Cevap evetse aradaki satır sorguya eklenir. `{{ this }}` modelin kendi tablosudur.
- Geç gelen ölçüm: aynı ölçüm (aynı saat, aynı sensör) ikinci çekimde düzeltilmiş değerle gelir. `unique_key=['DATE_TIME', 'GEOHASH']` bir ölçümü tanımlayan kolonlardır. `incremental_strategy='merge'`: anahtar tabloda varsa satır güncellenir, yoksa eklenir.
- Dört strateji: `append` yalnızca ekler, `merge` eşleşeni günceller ve yeniyi ekler, `delete+insert` eşleşeni siler ve gelenlerin hepsini ekler, `microbatch` zamanı günlere böler ve her günü ayrı işler.
- `var("gece")`: modelin hangi gecenin çekimine kadar okuyacağı; komut satırında `--vars` ile verilir. `--full-refresh` artımlı modeli baştan kurar.
- Statik analiz: SQL çalıştırılmadan okunur ve kolon ya da tip hatası veritabanına gidilmeden bulunur.

**Statik analiz denemesi (3 dakika)**

dbt terminalinde, tiresiz `dbt` ile:

```
dbt compile --static-analysis strict --project-dir ../oturumlar/05/statik
```

`compile` modelleri SQL'e çevirir ama çalıştırmaz. `--static-analysis strict` en sıkı denetim düzeyidir: varsayılan düzeyde bazı kolon hataları ancak model çalışınca görünür. `--project-dir` denetlenecek projenin klasörüdür.

İki hata çıkar: `hat_toplam.sql` var olmayan bir kolonu okur, `hat_gun_sayisi.sql` tarih kolonunu `sum` ile toplar. İki dosya `oturumlar/05/statik/models` klasöründedir. İki dosyayı düzeltin ve komutu yeniden çalıştırın; son satır `Finished 'compile' successfully` yazar.

**Uygulama 2: gece işi uzuyor (15 dakika)**

Platformun gece işi trafik tablosunu her gece baştan kuruyor; yanıt dosyaları çoğaldıkça iş uzuyor. Platform ekibi modelin her gece yalnızca yeni gelen çekimleri işlemesini istiyor. Rapor ekibinin bir şartı var: API geç gelen ölçümleri ertesi gece yeniden gönderiyor ve aynı ölçüm iki kez sayılmamalı. Modeli artımlı yapacaksınız; kararlar sizin.

- Dosya: `dbt/models/silver/trafik_api.sql`
- Üç karar verin:
  - Yeniden gelen bir ölçüm tabloya yeni satır olarak mı eklenmeli, yoksa var olan satırı mı güncellemeli? Buna göre strateji seçilir; stratejiler slayttaki tabloda.
  - Bir ölçümü hangi iki kolon birlikte tanımlar? Bu iki kolon modelin anahtarıdır.
  - Her gece hangi kayıtlar okunmalı? Filtre hangi zamana bakmalı: ölçümün zamanına (`DATE_TIME`) mı, kaydın geldiği çekimin zamanına (`_cekim_zamani`) mı?
- ① `config`'in içine, `partitioned_by` satırının hemen üstüne. Boşluklar kararlarınız:

```
    materialized='___',
    unique_key=['___', '___'],
    incremental_strategy='___',
```

- ② `WHERE` satırının hemen altına:

```
{% if is_incremental() %}
  and ___ > (select max(___) from {{ this }})
{% endif %}
```

- Dosyayı kaydedin. İlk iki geceyi dbt terminalinde çalıştırın:

```
dbt-core run --select trafik_api --full-refresh --vars '{gece: "2024-02-02T01-10"}'
dbt-core run --select trafik_api --vars '{gece: "2024-02-03T01-10"}'
```

- DuckDB terminalinde kontrolü çalıştırın:

```
.read oturumlar/05/u5_2_kontrol.sql
```

- Kontrolün son sorgusuna bakın. `sxk3xe` sensörünün 1 Şubat 21.00 ölçümü ilk çekimde 605 araçla geldi, ikinci çekimde 757 olarak düzeltildi. Doğru model bu ölçümü tek satırda, 757 olarak tutar. Sonuç farklıysa kararlarınızı gözden geçirin ve iki geceyi yeniden çalıştırın.
- Sohbete: o ölçümün satır ve araç sayısı.
- Takılırsanız: `append` gelen her kaydı yeni satır olarak ekler, `merge` anahtarı tutan satırı günceller. Geç gelen bir ölçümün ölçüm zamanı eski, çekim zamanı yenidir.
- İleri görev: üçüncü geceyi iki kez çalıştırın ve her seferinde kontrole bakın. İkinci çalıştırmada satır sayısı değişmemeli:

```
dbt-core run --select trafik_api --vars '{gece: "2024-02-04T01-10"}'
```

## Blok 3 | Veri Testleri, Unit Test Ve Model Sözleşmesi

Amaç: tablolardaki kusurları her çalıştırmada yakalayan testler yazmak ve hangi kusurun pipeline'ı durduracağına karar vermek.

- Pipeline: verinin kaynaktan rapora kadar geçtiği adımların zinciri.
- Veri testi hatalı satırları arayan bir SELECT'tir: satır dönmezse test geçer. Dört hazır test: `unique`, `not_null`, `accepted_values`, `relationships`. Testler YAML dosyasında kolonun altına yazılır.
- Kendi kuralınız için `tests` klasörüne bir SQL dosyası yazılır: tekil test.
- Önem derecesi (`severity`): `error` (varsayılan) ya da `warn`. `dbt-core build` modelleri kurar ve testlerini hemen ardından çalıştırır; `error` düzeyinde başarısız bir test, ona bağlı modelleri durdurur (SKIP).
- Unit test bir modelin kuralını elle yazılmış birkaç satırla sınar; gerçek veri okunmaz.
- Model sözleşmesi (contract) bir modelin kolonlarını ve tiplerini garanti eder; tutmazsa model kurulmaz.

Örnek komut, dbt terminalinde:

```
dbt-core test --select dim_hat toplu_ulasim
```

Son satır `Done. PASS=6 WARN=1 ERROR=0` yazar. WARN, ilçe kolonunun `not_null` testidir: 390.709 satır.

**Uygulama 3: raporda güzergahı boş satırlar (15 dakika)**

Rapor ekibi aylık raporda bazı satırların güzergahını boş görüyor. Hat boyutunda olmayan bir hat fact tablosuna girerse rapor o hattın güzergahını bulamaz ve satırı güzergahsız gösterir. Ekip böyle bir satırın her gece kendiliğinden yakalanmasını istiyor; çıkarsa pipeline durmalı.

- Dosya: `dbt/models/gold/gold.yml`. Testin yeri, fact tablosunun `hat` kolonunun altında yorumla işaretli.
- ① Bu kusuru hangi test yakalar? Karar verin:

| Test | Neyi yakalar |
|---|---|
| `not_null` | Boş değer |
| `unique` | Aynı değerin iki kez geçmesi |
| `accepted_values` | Listede olmayan değer |
| `relationships` | Başka bir modelde karşılığı olmayan değer |

- ② Aynı dosyada, fact tablosunun `gun` kolonunda bu türden bir test zaten var: her günün tarih boyutunda karşılığı olmalı. Onu örnek alıp `hat` kolonuna yazın. Hangi modele (`to`) ve o modelin hangi kolonuna (`field`) bakılacağını siz bulacaksınız. Dosyayı kaydedin.
- ③ dbt terminalinde testi çalıştırın. Tabloda şu an böyle bir hat yok; test geçmeli:

```
dbt-core test --select fact_hat_gunluk
```

- Testin gerçekten çalıştığını görmek için kusuru kendiniz yaratın. DuckDB terminalinde fact tablosuna hat boyutunda olmayan bir hat ekleyin:

```
INSERT INTO lake.gold.fact_hat_gunluk VALUES (DATE '2024-01-15', 'HAYALET', 1, 1);
```

- Dört değer fact tablosunun dört kolonudur: gün, hat, yolculuk ve yolcu. İşyerinde gold tablosuna elle satır eklenmez; testlerin sınaması geliştirme ortamında yapılır. Burada kusuru, testin çalıştığını görmek için siz yaratıyorsunuz.
- dbt terminalinde testi yeniden çalıştırın. Testiniz doğruysa HAYALET hattını yakalar.
- Sohbete: HAYALET'ten sonra testin sonucu.
- Takılırsanız: hat boyutu `dim_hat` modelidir; hat adları o modelin `hat` kolonunda durur.
- İleri görev: model sözleşmesi bu dosyada açık. `fact_hat_gunluk.sql` dosyasında bir kolonun adını değiştirin, dbt terminalinde `dbt-core run --select fact_hat_gunluk` çalıştırın ve sözleşmenin hatasını okuyun. Sonra adı geri alın ve dosyayı kaydedin.

## Blok 4 | Veri Sözleşmesi, Tazelik, Hacim Ve Lineage

Amaç: tabloyu kullanan ekiple yapılan anlaşmanın maddelerini ölçmek ve bir sayının kaynağını izlemek.

- Veri sözleşmesi, tabloyu üreten ekip ile kullanan ekip arasındaki yazılı anlaşmadır: `oturumlar/05/veri_sozlesmesi.yml`. Her maddesi ya bir dbt kontrolüyle ölçülür ya da bir süreci tarif eder.
- Tazelik bir kaynağa en son ne zaman veri geldiğini, hacim ne kadar veri geldiğini ölçer.
- Lineage verinin soy ağacıdır: her tablonun ve her kolonun nereden geldiği. OpenLineage bu bilgiyi her araç için aynı biçimde yazan açık standarttır: her iş başladığında ve bittiğinde bir olay yazar; olay işi, çalıştırmayı ve okunan, yazılan tabloları taşır.

**Olayları üretmek: eğitmenle birlikte**

dbt terminalinde iki komut çalışır:

```
dbt-core build
python ../lab/lineage.py
```

- `dbt-core build` projeyi baştan kurar ve testleri çalıştırır. dbt her komuttan sonra `target` klasörüne bir kayıt bırakır: hangi model çalıştı, hangi tabloları okudu, hangi tabloyu yazdı. Olaylar bu kayıttan üretilir; kayıt bütün projeyi anlatsın diye proje baştan kurulur. Build bir dakika kadar sürer.
- `python ../lab/lineage.py` lab için yazılmış bir betiği çalıştırır. Betik dbt'nin kaydını OpenLineage olaylarına çevirir ve `target/openlineage.json` dosyasına yazar. Son satırda kaç olay yazıldığı görünür: `26 OpenLineage olayı yazıldı`.
- İşyerinde bu iki komutun yerine tek komut yazılır: `dbt-ol build`. OpenLineage'in dbt aracı projeyi kurar ve olayları Marquez gibi bir sunucuya gönderir. Lab'da böyle bir sunucu olmadığı için olaylar dosyaya yazılır.

**Uygulama 4: denetçinin sorusu (15 dakika)**

Aylık raporda 34 hattı için Ocak'ta 20.609.720 yolculuk yazıyor. Denetçi bu sayının hangi tablolardan ve kolonlardan geçerek geldiğini soruyor. Cevabı OpenLineage olaylarından bulacaksınız. Bu uygulamada yalnızca DuckDB terminalini kullanacaksınız.

- ① Kolon kökeni dosyasını çalıştırın. Dosya olayları `kolon_kokeni` tablosuna çevirir: her satırda bir tablonun bir kolonu ve o kolonun geldiği tablo ile kolon durur. Dosya sonunda bir örnek gösterir: hat boyutunun `guzergah` kolonu silver'ın `line` kolonundan gelir.

```
.read oturumlar/05/u5_4_kolon_kokeni.sql
```

- ② Başlangıç noktasını bulun: rapordaki sayı hangi tablonun hangi kolonunda duruyor? Boşlukları doldurup sorguyu çalıştırın. Tablo adı örnekteki gibi tam yazılır: `lake.gold.dim_hat`.

```
SELECT * FROM kolon_kokeni WHERE tablo = '___' AND kolon = '___';
```

- ③ Sonuçtaki `kaynak_tablo` ve `kaynak_kolon` bir adım gerideki kaynağı gösterir. Onları sorguya yazıp yeniden çalıştırın ve sonuç boş gelene kadar devam edin. Yukarı ok tuşu son sorguyu geri getirir; yalnızca adlar değişir.
- Sohbete: zincirin en altındaki tablo ve kolonlar.
- Takılırsanız: aylık rapor `lake.gold.hat_aylik` görünümünü okur; sayı o görünümün `yolculuk` kolonunda durur.
- İleri görev: silver'daki yolculuk kolonunun kuralı değişirse hangi kolonlar etkilenir? Aynı sorguyu ters yönde yazın: zincirdeki silver adımının tablo ve kolon adı bu kez `kaynak_tablo` ve `kaynak_kolon` koşuluna yazılır. Sonuç boş gelene kadar aynı şekilde devam edin.

```
SELECT * FROM kolon_kokeni WHERE kaynak_tablo = '___' AND kaynak_kolon = '___';
```

## Sık Görülen Hatalar

| Görülen hata | Nedeni | Ne yapılır |
|---|---|---|
| `No dbt_project.yml found at expected path` | Komut `dbt` klasörünün dışında | Önce `cd dbt` |
| `Could not find profile named 'lab'` | Hazırlığın bağlantı dosyası yok | `cd ..` ile depo köküne dönülür, `bash oturumlar/05/hazirlik.sh` çalışır, ardından yeniden `cd dbt` |
| `make: *** No rule to make target` | `make` komutu `dbt` klasöründe yazıldı | Önce `cd ..` |
| `Parser Error: syntax error at or near ")"` | Model dosyası boş ya da kaydedilmedi | SELECT yazılır, Ctrl+S |
| `Parser Error: syntax error at or near ";"` | Modelin sonunda noktalı virgül var | Noktalı virgül silinir |
| `Parser Error: syntax error at or near "{"` | `ref` tek süslü parantezle yazıldı | `{{ ref('toplu_ulasim') }}` |
| `Binder Error: Referenced column "transition_hour" not found in FROM clause!` | Okunan modelde saat kolonu yok; mesajın altındaki `Candidate bindings` o modelin bir kolonunu önerir | Saat bilgisini taşıyan model bulunur |
| `Binder Error: column "transition_hour" must appear in the GROUP BY clause` | `GROUP BY` satırı yok ya da saat orada değil | Saat kolonu `GROUP BY`'a yazılır |
| `Catalog Error: Table with name toplu_ulasim does not exist!` | Model adı `ref` olmadan yazıldı | `{{ ref('toplu_ulasim') }}` |
| `expected token ',', got ...` | `config` satırlarından birinin sonunda virgül yok | Virgül eklenir |
| `Invalid value for '--vars': ... is not valid YAML` | Tırnaklar karıştı | Komut bu dosyadan kopyalanır |
| `Parsing Error ... Syntax error near line ...` | YAML girintisi bozuk | Satır, üstündeki kardeş satırla aynı hizaya getirilir; iki boşluk bir seviye |
| `This model has an enforced contract that failed` | Model sözleşmeye uymuyor | Hata tablosundaki kolon ve tip düzeltilir |
| `IO Error: No files found that match the pattern "dbt/target/openlineage.json"` | Olaylar yazılmadı | dbt terminalinde `dbt-core build` ve `python ../lab/lineage.py` çalışır, ardından `.read` yeniden çalışır |
| `Catalog Error: Table with name kolon_kokeni does not exist!` | Kolon kökeni dosyası çalışmadı | Önce `.read oturumlar/05/u5_4_kolon_kokeni.sql` |
| Sorgu `0 rows` yazıyor | Tablo adı kısa yazıldı ya da zincirin sonuna gelindi | Tablo adı `lake.` ile başlar: `lake.gold.dim_hat`. Ad doğruysa zincirin sonuna gelinmiştir |

## Kapanış

Bugünkü dosyalarınızı deponuza gönderin. dbt terminalinde:

```
git add -A
git commit -m "dbt projesi"
git push
```

git komutları `dbt` klasöründen de bütün depoyu gönderir. Oturumdan sonra Codespace'i github.com/codespaces sayfasından durdurun.
