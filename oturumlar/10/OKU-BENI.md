# Oturum 10 | Çalışma Dosyası

Dokuz oturum boyunca bir veri platformu kurduk: veri iki kaynaktan geliyor, bronze, silver ve gold katmanlarından geçiyor ve bütün zincir her gece kendiliğinden çalışıyor. Bugün platformu yayına çıkarıyoruz. Oturumun sonunda herkese açık bir adreste canlı bir paneliniz, her gönderimde çalışan bir denetiminiz, zincir durunca telefonunuza gelen bir uyarınız ve platformu anlatan bir vitrininiz olacak.

Bugünün hikayesi: platformun cevapları bugüne kadar yalnızca Codespace'inizin içinde duruyordu. Bugün internette bir adresi olacak. İstanbul'da yaşayan biri hattının ne zaman sakin olduğunu orada bulacak; CV'nizdeki bağlantıya basan biri ne yaptığınızı orada görecek. Panel herkese açık olacağı için üç soruyu baştan çözüyoruz. Yanlış bir sayı yayına çıkmadan nasıl yakalanır? Anahtarlar nerede durur ve zincir gece durursa kim haberdar olur? Konuyu hiç bilmeyen biri panele bakınca ne anlar?

Uygulamayı bitiremezseniz: çözüm slaytından sonra eğitmen çözümü sohbete yapıştırır. Çözümü dosyaya yapıştırıp kaydedin ve sonraki uygulamaya geçin.

## Bugünün Dosyaları

| Yol | İçerik |
|---|---|
| `.github/workflows/yayin.yml` | GitHub'daki yayın hattı: denetim ve yayın |
| `panel/site` | Yayına çıkan klasör: panelin dört sayfası, `veri` klasörü, bulgunuz (`bulgum.js`) ve künyeniz (`kunye.json`) |
| `panel/dbt` | Panelin tabloları ve testleri |
| `panel/veri.sh` | Panelin tablolarını kurar, sınar ve verisini `panel/site/veri` klasörüne yazar |
| `panel/istek.md` | AI asistanına verilecek istek: Uygulama 3 |
| `panel/onizle.sh`, `panel/denetle.sh` | Panelin önizlemesi ve yayından önceki dört kontrol |
| `dags/uyari.py`, `dags/u10_2_uyari.py` | Telefona giden uyarı ve Uygulama 2'nin DAG'ı |
| `dags/platform.py` | Platformun bütün zinciri: Uygulama 4 |
| `RUNBOOK.md` | Uyarı gelince ne yapılacağı |
| `gece/dbt/models/gold/yolculuk_gunluk.sql` | Gece raporunun yolculuk tablosu: Uygulama 1 |

## Hazırlık

Komut terminalinde, depo kökünde:

```
make oturum N=10
bash oturumlar/10/hazirlik.sh
```

Hazırlık altı adımda çalışır:

- Lab servislerini sınar; kapalıysa başlatır.
- Gece zincirinin dosyalarını sınar; eksikse Oturum 9 paketini indirir.
- Yedi gecenin tablolarını sınar; eksikse kayıtlı dosyalardan kurar. Geçen oturumu ya da ödevi tamamlamadıysanız da bugün aynı noktadan başlarsınız.
- Panelin tablolarını sınar: Ocak-Mart 2024'ün yolculukları ve 2024'ün trafiği. Eksik ayı veri klasöründeki dosyasından yükler; Mart bugün ilk kez yüklenir.
- dbt'nin iki ortamını yazar: üretim ve geliştirme.
- Airflow'un veritabanını kurar ya da günceller.

Hazırlık bir iki dakika sürer. Son iki satır şöyledir:

```
HAZIR: yedi gecenin ve üç ayın tabloları tam, dbt'nin iki ortamı ve Airflow kuruldu
Sıradaki adım ikinci terminalde: bash oturumlar/10/airflow.sh
```

Son satırda `EKSİK` görürseniz o satırı sohbete kopyalayın.

Airflow ikinci terminalde açılır. Terminal panelinin sağ üstündeki `+` düğmesine basın ve yazın:

```
bash oturumlar/10/airflow.sh
```

`HAZIR: Airflow arayüzü ...` satırındaki bağlantıya Ctrl tuşu basılıyken tıklayın (Mac'te Cmd). Arayüzün Dag'ler sayfasında `platform` ve `u10_2_uyari` görünür. Airflow terminali oturum boyunca açık kalır; bu terminale komut yazılmaz.

Bugün tarayıcıda bir sekme daha açık kalır: GitHub'daki deponuz. Adresi `https://github.com/<kullanıcı-adınız>/istanbul-mobilite-veri-platformu`. Sayfada deponun adının yanında `Public` yazmalı. Ücretsiz hesapta canlı panel yalnızca Public bir depodan yayımlanır.

## Blok 1 | Yayına Hazırlık

Amaç: her gönderimde kendiliğinden çalışan bir denetim kurmak; denetimi geçmeyen hiçbir değişikliği yayına çıkarmamak.

- Ortam: platformun aynı kodla kurulmuş, birbirinden ayrı kopyaları. Bugün üç ortam var:

| Ortam | Nerede | Veri | Kim görür |
|---|---|---|---|
| Geliştirme | Codespace'iniz, `lake.dev_gold` | Gerçek veri | Yalnızca siz |
| Denetim | GitHub'ın geçici makinesi | Pakette duran örnek veri | Sonucu deponuzun Actions sayfasında |
| Üretim | `lake.gold` ve canlı panel | Gerçek veri | Herkes |

- dbt'de ortam: `--target dev` yazılırsa gold modelleri `lake.dev_gold`'a, yazılmazsa `lake.gold`'a kurulur. Ayrımı `gece/dbt/models/gold/gold.yml` dosyasındaki `schema` satırı yapar. Bozuk bir deneme `dev_gold`'da kalır; panel `gold`'u okur.
- CI (sürekli entegrasyon): her gönderimde kodun kendiliğinden denetlenmesi.
- CD (sürekli yayın): denetimi geçen sürümün kendiliğinden yayına çıkması.
- GitHub Actions: GitHub'ın bu işi yapan parçası. Deponuzdaki `.github/workflows/yayin.yml` dosyasını okur. Dosyada iki iş var: `denetim` ve `yayin`. `needs: denetim` satırı yüzünden denetim geçmezse yayın hiç başlamaz.
- GitHub Pages: depodaki bir klasörü web sayfası olarak yayımlayan ücretsiz hizmet. Panelinizin adresi: `https://<kullanıcı-adınız>.github.io/istanbul-mobilite-veri-platformu/`

Denetimin dört kontrolü (`bash panel/denetle.sh`):

| Kontrol | Sorduğu |
|---|---|
| Gizli bilgi | Depoya giden dosyalarda anahtar ya da parola var mı? |
| Python dosyaları | DAG dosyaları ve betikler hatasız derleniyor mu? |
| dbt modelleri | Modeller kuruluyor ve testleri geçiyor mu? Gold'daki sayı silver'ı tutuyor mu? |
| Panel | Veri dosyaları birbirini tutuyor mu? Bulgunuzdaki sayılar veriden mi hesaplanıyor? |

**Uygulama 1: Denetim Kırmızı (20 Dakika)**

Dosya: `gece/dbt/models/gold/yolculuk_gunluk.sql`. Gece gelen yolculukları gün gün toplayan bu modeli bir AI asistanı yazdı. Model hata vermeden çalışıyor ama sayısı yanlış. Nedenini denetimden okuyup düzelteceksiniz.

- GitHub'daki deponuzda Settings sekmesini açın. Soldaki menüden Pages'e girin. Build and deployment başlığının altındaki Source kutusunda "Deploy from a branch" yazar; kutuya tıklayıp GitHub Actions'ı seçin. Seçim kendiliğinden kaydedilir. Altta çıkan iki önerideki Configure düğmelerine basmayın; yayın hattı bugünün dosyaları arasında hazır.
- Komut terminalinde bugünün dosyalarını gönderin:

```
git add -A
git commit -m "Oturum 10: yayın hattı"
git push
```

- Deponuzda Actions sekmesini açın. "Oturum 10: yayın hattı" satırına tıklayın. İki iş görünür: `denetim` bir dakika içinde kırmızı biter, `yayin` atlanır. Bugün bunu bekliyoruz. GitHub kırmızı biten çalıştırmayı e-postayla da bildirebilir.
- `denetim` işine tıklayın. Kırmızı işaretli Denetim adımı açık gelir; HATA satırı hangi kontrolün geçmediğini yazar.
- Aynı denetimi Codespace'te gerçek veriyle çalıştırın:

```
bash panel/denetle.sh
```

- HATA satırının altında yedi günün iki sayısı var. Model dosyasını açın, silver tablosunun iki sayı kolonunu anlatan yorumu okuyun ve yanlış kolonu doğrusuyla değiştirin. Dosyayı kaydedin (Ctrl+S).
- Denetimi yeniden çalıştırın. Dört satır da TAMAM yazınca düzeltmeyi gönderin:

```
git add -A
git commit -m "Günlük yolculuk: yolculuk sayısı doğru kolondan"
git push
```

- Actions sayfasında yeni çalıştırma yeşil biter: önce `denetim`, sonra `yayin`. Panelin adresi çalıştırmanın sayfasında, `yayin` kutusunun içinde yazar. Adresi açın; sayfada "Yayın hattı çalışıyor" yazar. Panel üçüncü blokta bu adreste açılacak.

Sohbete: 5 Şubat'ın iki sayısı.

İleri görev: `lake.dev_gold.yolculuk_gunluk` ile `lake.gold.yolculuk_gunluk` tablolarını düşünün. Düzeltmeden önce denetimi çalıştırdığınızda hangi tabloya yanlış sayı yazıldı? Panel bu tabloyu okuyor mu?

## Blok 2 | Gizli Bilgi Ve İzleme

Amaç: anahtarları koddan ayrı tutmak ve zincir gece durursa telefona ne yapılacağını söyleyen bir mesaj göndermek.

- Gizli bilgi: bir kapıyı açan her değer. Parola, API anahtarı, bot anahtarı, veritabanı bağlantısı.
- Depoya giden anahtar artık gizli değildir. Satırı silip yeniden göndermek yetmez: eski hali deponun geçmişinde durur ve herkese açık depolar otomatik olarak taranır. Doğru sıra: anahtar iptal edilir, yenisi alınır, yenisi koddan ayrı bir yere konur.
- Bugünkü yer: `.lab/uyari.env`. `.gitignore` dosyası `.lab` klasörünü deponun dışında tutar; `git add -A` bu klasörü eklemez.
- Kod anahtarı dosyadan okur: `dags/uyari.py` içindeki `ayar()` fonksiyonu.
- `on_failure_callback`: Airflow'un, bir görevin son denemesi de başarısız olunca çağırdığı fonksiyon. İlk hatada değil, deneme hakkı bitince çalışır.
- İyi bir uyarı üç soruyu cevaplar: ne durdu, neden durdu, ne yapılacak?
- Runbook: uyarı gelince izlenecek adımların yazılı hali. `RUNBOOK.md` dosyasındaki tablo; uyarı mesajı tablonun hangi satırına bakılacağını söyler.

**Uygulama 2: Gece 03.12, Telefon Titredi (20 Dakika)**

Dosya: `dags/u10_2_uyari.py`. DAG, API'nin 4. sayfayı vermediği 12 Şubat gecesini çalıştırır.

Telegram botu:

- Telegram'da `@BotFather` hesabını arayın (adının yanında mavi onay işareti vardır) ve Başlat'a basın.
- `/newbot` yazın. BotFather önce botun görünen adını sorar, örneğin `Platform Uyarı`. Sonra kullanıcı adını sorar: İngilizce harf, rakam ve alt çizgiden oluşur, `bot` ile biter, örneğin `ayse_platform_bot`. Ad alınmışsa başka bir ad yazın.
- BotFather'ın mesajındaki anahtarı kopyalayın. Anahtar rakamlarla başlar, ortasında iki nokta üst üste vardır. Anahtarı kimseyle paylaşmayın, ekran görüntüsünü sohbete atmayın.
- Komut terminalinde kurulumu çalıştırın:

```
bash oturumlar/10/uyari_kur.sh
```

- `Anahtar:` satırında anahtarı yapıştırın ve Enter'a basın. Yapıştırdığınız anahtar ekranda görünmez.
- Komut botunuzun bağlantısını yazar. Botunuzu Telegram'da açın, Başlat'a basın ve bir mesaj yazın, örneğin `merhaba`. Bir bot, kendisine yazmayan birine mesaj gönderemez.
- Telefonunuza "Uyarı kanalı kuruldu" mesajı gelir.

Telegram kullanmıyorsanız `Anahtar:` satırında bir şey yazmadan Enter'a basın. Uyarılar `.lab/uyarilar.log` dosyasına yazılır; son uyarı `tail -8 .lab/uyarilar.log` ile okunur.

Uyarı:

- `dags/u10_2_uyari.py` dosyasında ① yorumunun altına, `default_args` sözlüğüne bir satır ekleyin: anahtar `"on_failure_callback"`, değer `uyari_gonder`. Satır üstündeki satırlarla aynı girintide başlar ve virgülle biter. Dosyayı kaydedin.
- 15 saniye bekleyin. Arayüzde `u10_2_uyari` DAG'ını açın; Tetikle, Tek Çalıştırma, Tetikle.
- `sayfa_indir` görevinin bir örneği üç kez denenir. Bir dakika içinde telefonunuza mesaj gelir.
- Mesajdaki satır numarasıyla `RUNBOOK.md` dosyasını açın ve yazan işi yapın: çalıştırmayı açın, sağdaki Temizle düğmesine (dönen ok simgesi) basın, Sadece başarısız görevleri temizle'yi seçin, Onayla.
- Gece yeşil biter. Yalnızca 4. sayfa yeniden iner.

Sohbete: mesajdaki `Hata:` satırı.

İleri görev: `dags/uyari.py` dosyasındaki `RUNBOOK` listesine bakın. `kalite` görevi "Eksik veriyle devam edilmez" yazıp dursaydı mesaj hangi satırı gösterirdi? O satırda yapılmaması istenen iş nedir?

## Blok 3 | Platformun Paneli

Amaç: platformu, konuyu hiç bilmeyen birinin de kullanabileceği bir panele dönüştürmek ve panele kendi bulgunuzu eklemek.

- Panele üç farklı kişi bakar: hattının sakin saatini arayan biri, CV'nizdeki bağlantıya basan bir işe alımcı ve işi bilen bir veri mühendisi. Panelin dört sayfası bu üç kişiye göre ayrılır:

| Sayfa | Kimin için | Ne var |
|---|---|---|
| Ana sayfa (`index.html`) | Herkes | Şehrin saat saat yoğunluğu, hat arama, sizin bulgunuz ve öne çıkan sonuçlar |
| Keşfet (`kesfet.html`) | Kendi hattını, istasyonunu, köprüsünü merak eden | 904 hat, 5 köprü ve trafik haritası; saat saat ve gün gün |
| Veri (`veri.html`) | Veriyle çalışmak isteyen | Yedi veri seti: önizleme, filtre, Excel ve Parquet olarak indirme |
| Nasıl Yapıldı (`nasil.html`) | İşi bilen | Dört adım, mimari, araçlar, testler ve kod |

- Statik site: sunucusu olmayan web sayfası. Tarayıcı dosyaları indirir ve sayfayı kendisi çizer. Bu yüzden ücretsiz yayımlanır ve Codespace kapalıyken de açık kalır.
- Sayfa veritabanına bağlanmaz. Verinin yolu: gold tabloları → `panel/veri.sh` → `panel/site/veri` → sayfalar → tarayıcı. Tablolarda 71 milyon satır duruyor; yayına çıkan veri klasörü 6 MB.
- `panel/site/veri` klasöründe iki tür dosya var. JSON dosyaları sayfaların okuduğu özetler. Parquet dosyaları ziyaretçinin indirebildiği veri setleri.
- Bir web sayfasının üç dili: HTML sayfada ne olduğunu, CSS nasıl göründüğünü, JavaScript ne yaptığını yazar.
- Dört sayfanın iskeleti pakette hazır geliyor. Sayıların hepsi sizin tablolarınızdan hesaplanıyor. Bulgu, künye ve notlar ise yalnızca sizin yazdıklarınız.
- Bulgu: verinin içinde olağandan ayrılan bir gün, saat ya da yer. Önce olağanı görürsünüz, sonra ondan ayrılanı, en son nedenini ararsınız.
- Neden kaynaktan doğrulanmadıysa metinde "olabilir" yazar. Doğrulandıysa kaynağı bölümün altında yer alır.

**Uygulama 3: Panele Kendi Bulgunuz (20 Dakika)**

Dosya: `panel/site/bulgum.js`. Ana sayfanın ilk bölümü bu dosyadan geliyor ve şu an boş. İçindeki bulguyu siz bulacaksınız, kodunu bir AI asistanına yazdıracaksınız, doğruluğunu siz kontrol edeceksiniz.

- Panelin verisini üretim tablolarından yazın. Yarım dakika ile bir dakika sürer:

```
bash panel/veri.sh
```

Son satır şöyledir:

```
HAZIR: panelin verisi yazıldı (6,0 MB). 644.870.949 yolculuk, 904 hat, 17 test geçti.
```

- Önizlemeyi açın. Bağlantıya Ctrl tuşu basılıyken tıklayın (Mac'te Cmd):

```
bash panel/onizle.sh
```

- Üst menüden Keşfet'e girin; kullandığınız hattı, istasyonu ya da köprüyü seçin. "Bu neden böyle?" dedirten bir yer arayın. Üç yere bakın: "Gün gün" grafiğinde ötekilerden ayrılan bir gün, "Saat saat" grafiğinde beklemediğiniz bir tepe, hafta içi ile hafta sonunun birbirine benzemediği bir hat. Kendi hattınızda bir şey bulamazsanız şu adreslerden biriyle başlayın:

| Adresin sonu | Nereye bakmalı |
|---|---|
| `kesfet.html#hat-M9` | Mart'ın ikinci yarısı |
| `kesfet.html#hat-M3` | 11 Mart ve sonrası |
| `kesfet.html#hat-M1:DTM – İstanbul Fuar Merkezi` | 7-10 Şubat |
| `kesfet.html#hat-MT-ADA` | 24 ve 25 Şubat |
| `kesfet.html#hat-TUNEL` | 23-27 Ocak |
| `kesfet.html#hat-TF2` | Hafta içi ile pazar |

- `panel/istek.md` dosyasını açın ve üç satırı doldurun. Örnek:

```
① Panelde baktığım sayfanın adresi: .../kesfet.html#hat-M2:Seyrantepe
② Orada gördüğüm şey: Olağan bir günde 12 bin geçiş var ama 11 gün 17 ile 28 bin arasına çıkmış.
③ Nedeni (tahminse "tahmin" yazdım, doğruladıysam kaynağını yazdım): O günlerde statta maç var. Kaynak: 2023-24 sezonunun fikstürü.
```

- Dosyanın tamamını seçip (Ctrl+A) kopyalayın (Ctrl+C) ve ücretsiz bir AI asistanına yapıştırın: ChatGPT, Gemini ya da Claude. Gelen kod kutusunun üstündeki kopyalama simgesine basın.
- `panel/site/bulgum.js` dosyasını açın, içindekileri silin (Ctrl+A, Delete), kodu yapıştırın ve kaydedin (Ctrl+S). Önizleme sekmesinde ana sayfaya dönüp F5'e basın: ilk bölümde başlığınız, metniniz ve grafiğiniz görünür.
- "Bulgu gösterilemedi" yazıyorsa altındaki satırı olduğu gibi asistana yapıştırın, gelen kodu aynı dosyaya koyun ve sekmeyi yenileyin.
- Metindeki bir sayıyı Keşfet'teki grafikle karşılaştırın: farenin ucunu ilgili günün ya da saatin üstüne getirin. Tutmuyorsa asistana iki sayıyı da yazıp düzelttirin.
- Denetleyin ve gönderin:

```
bash panel/denetle.sh
git add -A
git commit -m "Panel: ilk bulgum"
git push
```

- Actions yeşil bitince paneliniz adresinde açılır. Sekmede eski sayfa duruyorsa F5 ile yenileyin. Adresi telefonunuzda da açın.

Asistan takılırsa ya da ücretsiz mesaj hakkınız biterse hazır örnekle devam edin. Bitirme projesinde hazır örnek kabul edilmez; oturumdan sonra kendi bulgunuzu yazdırırsınız:

```
cp oturumlar/10/ornek_bulgum.js panel/site/bulgum.js
```

Sohbete: canlı panelinizin adresi.

İleri görev: `panel/site/bulgum.js` dosyasında `${...}` ile hesaplanan bir sayıyı silip yerine sayının kendisini yazın ve denetimi çalıştırın. Denetim ne söylüyor? Veri yarın yeniden hesaplansa bu cümleye ne olurdu? Denemeden sonra Ctrl+Z ile geri alın.

Oturumdan sonra kendi sorunuz için ikinci bir sayfa da yazdırabilirsiniz. Prompt kütüphanesindeki 7. prompt bunun için: doldurulmuş örneği, dosyaların konacağı klasör ve yayın komutları aynı yerde.

## Blok 4 | Bitirme Projesi

Amaç: platformu uçtan uca tek bir zincirde çalıştırmak, depoyu ve paneli sizi anlatan bir vitrine çevirmek ve bitirme projesini teslim etmek.

- `dags/platform.py`: iki kaynağı yan yana işleyen zincir. `trafik` kolu köprü raporunu, `toplu` kolu günlük yolculuğu kurar. İki kol da bitince panelin verisi yeniden hesaplanır, denetlenir ve depoya gönderilir; GitHub paneli yeniler.
- `TaskGroup`: bir kolun görevlerini Grafik'te tek kutuda toplar. Kutunun köşesindeki `+ 6 Görev` yazısına tıklanınca kutu açılır.
- İki vitrininiz var: deponun ilk sayfası `README.md` ve panelin künyesi `panel/site/kunye.json`. Adınız ve unvanınız panelin ilk ekranında, notlarınız Nasıl Yapıldı sayfasında görünür. İkisini de tek komut yazar. Lab'ın kurulum metni `lab/KURULUM.md` dosyasına taşınır.

**Uygulama 4: Uçtan Uca (20 Dakika)**

- `dags/platform.py` dosyasının sonunda, ① yorumunun altına iki kolu panele bağlayan satırı yazın: `kopru` ve `yolculuk` bitince `panel_verisi`, ardından `denetim`, ardından `yayin`. Satır dört boşlukla başlar. Dosyayı kaydedin.
- Arayüzde `platform` DAG'ını açın. Grafik'te iki kutudan çıkan oklar `panel_verisi` görevine gider.
- Tetikle, Geriye Dönük Çalıştırma: Başlangıç `2024/02/11`, Bitiş `2024/02/11`. Saatler kendiliğinden gelir. Kutuların altında `1 çalıştırma tetiklenecek.` yazar. Geriye Dönük Çalıştır düğmesine basın.
- Zincir bir iki dakikada biter ve telefonunuza "PANEL GÜNCELLENDİ" mesajı gelir. Actions yeşil bitince canlı panelin en altındaki "Son hesaplama" saati değişir.
- Zincir çalışırken vitrininizi yazın. Komut altı kısa soru sorar: adınız, unvanınız, LinkedIn adresiniz, platformun ne işe yaradığı, sizi en çok uğraştıran sorun ve verdiğiniz bir karar. Cevapları kendi cümlelerinizle yazın:

```
bash oturumlar/10/vitrin.sh
```

- "PANEL GÜNCELLENDİ" mesajı geldikten sonra gönderin ve bitirme projesini sınayın:

```
git add -A
git commit -m "Vitrin"
git push
make odev-kontrol N=10
```

Kontrol yedi adımı sınar: Denetim, Bulgu, Uyarı, Platform, Vitrin, Depo ve Canlı panel. Yedi satırda da TAMAM yazınca son satır kanıt kodunu verir. Oturumda bitiremezseniz proje belgesindeki adımlarla sonra tamamlarsınız.

Vitrine bir de adres ekleyin: deponuzun sayfasında sağdaki About başlığının yanındaki dişliye basın, "Use your GitHub Pages website" kutusunu işaretleyip Save changes ile kaydedin. Panelin adresi deponun üstünde görünür.

Sohbete: "yayında" ya da kontrolün HATA satırı.

İleri görev: Uygulama 1'in düzeltmesi yapılmasaydı bu zincir hangi görevde dururdu? Canlı panel o sabah neyi gösterirdi?

## Bitirme Projesinin Teslimi

Bitirme projesi sertifikanın şartıdır. Teslim edilen iki şey var:

- Kanıt kodu: `make odev-kontrol N=10` komutunun son satırı. Yedi adımın yedisi de TAMAM olunca gelir. Bir metin ya da Word dosyasına yazılır ve Airtable formundaki kanıt kodu alanına yüklenir.
- Deponuzun adresi: formun Çalışma Bağlantısı alanına yazılır. Kanıt kodu bu alana yazılmaz.

Son teslim tarihi 12 Ocak 2027 Salı. Form bir kez gönderilir. Adımların ayrıntısı ve kontrolün hata mesajları bitirme projesi belgesinde.

## Sık Görülen Hatalar

| Görülen | Nedeni | Ne yapılır |
|---|---|---|
| Settings sekmesi görünmüyor | Depo sizin hesabınızda değil: şablon depo ya da başkasının deposu açık | Adres satırında kendi kullanıcı adınız olmalı |
| Pages sayfasında "Upgrade or make this repository public" | Depo Private | Settings, General sayfasının en altında Change visibility ile depo Public yapılır |
| Actions sekmesinde "Get started with GitHub Actions" ve öneri kutuları | Yayın hattı dosyası depoya henüz gitmemiş | `git add -A`, `git commit -m "Oturum 10: yayın hattı"`, `git push` |
| Actions sekmesinde yeşil bir düğme ve "Workflows aren't being run on this forked repository" | Depo şablondan değil, fork ile oluşturulmuş | Yeşil düğmeye basılır; sonra küçük bir değişiklik gönderilir ya da Yayın sayfasında Run workflow'a basılır |
| `yayin` kırmızı: "Ensure GitHub Pages has been enabled" | Pages ayarında Source seçilmemiş | Settings, Pages, Source: GitHub Actions; ardından Actions sayfasında çalıştırma açılıp Re-run all jobs |
| `git push`: `rejected ... fetch first` | GitHub'da Codespace'te olmayan bir gönderim var | `git pull --rebase`, ardından `git push` |
| Panelin adresi 404 veriyor | İlk yayından sonra adresin açılması bir iki dakika sürebilir | Actions'ta `yayin` yeşilse beklenir ve sayfa yenilenir |
| Panel eski sayfayı gösteriyor | Yayın bitmemiş ya da tarayıcı eski dosyayı saklamış | Actions yeşil bitince F5; yetmezse Ctrl+F5 (Mac'te Cmd+Shift+R) |
| `uyari_kur.sh`: "Telegram bu anahtarı tanımadı" | Anahtar eksik kopyalandı | BotFather'ın mesajından baştan sona kopyalanır ve komut yeniden çalışır |
| `uyari_kur.sh`: "Üç dakikada mesaj gelmedi" | Bota mesaj yazılmadı | Botunuzda Başlat'a basılır, bir mesaj yazılır ve komut yeniden çalışır |
| Zincir durdu ama mesaj gelmedi | ① satırı kaydedilmedi ya da Airflow dosyayı henüz okumadı | Ctrl+S; 15 saniye beklenir, DAG yeniden tetiklenir |
| `NameError: name 'uyari_gonder' is not defined` | Dosyanın başındaki `from uyari import uyari_gonder` satırı silindi | Satır geri yazılır |
| Önizlemede ya da canlı adreste yalnızca "Yayın hattı çalışıyor" yazıyor | Panelin verisi henüz yazılmadı ya da gönderilmedi | `bash panel/veri.sh`; ardından önizlemede F5, canlı adres için `git add -A`, `git commit`, `git push` |
| `veri.sh`: "yolculuk_gunluk tablosunun testi geçmedi" | Uygulama 1'in düzeltmesi yapılmadı | Model düzeltilir, komut yeniden çalışır |
| Önizlemede "Bulgu gösterilemedi" | Asistanın yazdığı kod bu haliyle çalışmıyor | Altındaki satır olduğu gibi asistana yapıştırılır, gelen kod aynı dosyaya konur |
| Asistan "yardımcı olamıyorum" yazdı | İsteği yanlış yorumladı | Tekrar dene düğmesine basılır; yine olmazsa istek yeni bir sohbete ya da başka bir asistana yapıştırılır |
| Bulgu bölümü hiç görünmüyor | `panel/site/bulgum.js` kaydedilmedi | Ctrl+S, ardından F5 |
| Denetim: "dosya yarım kalmış" | Asistanın cevabı eksik kopyalandı | Kod kutusunun kopyalama simgesiyle yeniden kopyalanır; asistan yarıda kestiyse "dosyayı baştan, tek kod kutusunda ver" yazılır |
| Denetim: "elle yazılmış sayı" | Asistan metne hazır bir sayı yazdı | Asistana denetimin yazdığı satır yapıştırılır: "bu sayıyı veriden hesapla" |
| `platform`: `yolculuk` görevi kırmızı, mesajda "dbt testi geçmedi: yolculuk_toplami" | Uygulama 1'in düzeltmesi yapılmadı | Model düzeltilir, çalıştırma Sadece başarısız görevleri temizle ile tamamlanır |
| `platform`: `yayin` görevi kırmızı, "depoya gönderilemedi" | Codespace'te GitHub'a gönderim izni yok ya da GitHub'da yeni bir gönderim var | Komut terminalinde `git push` çalıştırılır; görev temizlenir |
| `Seçilen kriterlere uygun çalıştırma bulunamadı.` | 11 Şubat gecesi bu DAG'da daha önce açıldı | O çalıştırma açılıp Temizle ile yeniden çalıştırılır |
| `Terminated` ya da `Killed` | Codespace'in 8 GB belleği doldu | Fazladan açılan terminaller kapatılır; Airflow terminalinde Ctrl+C, sonra `bash oturumlar/10/airflow.sh` |

Baştan almak için: Airflow terminalinde Ctrl+C ile Airflow kapatılır, komut terminalinde `bash oturumlar/10/hazirlik.sh sifirla` çalışır. Komut panelin tablolarını ve verisini, uyarı kayıtlarını ve Airflow'un geçmişini siler; yazdığınız dosyalara, bulgunuza ve uyarı anahtarınıza dokunmaz.

## Kapanış

Airflow terminalinde Ctrl+C'ye basın; terminal `Airflow kapandı.` yazar. Codespace'i durdurun: github.com/codespaces sayfasında Codespace'in yanındaki `...` menüsünden "Stop codespace". Canlı paneliniz ve vitrininiz GitHub'da kalır; Codespace kapalıyken de açılır.
