İstanbul'un toplu ulaşım ve trafik verisini gösteren bir web panelim var. Ana sayfanın ilk bölümüne, verinin içinde kendi bulduğum bir şeyi koymak istiyorum. Bu bölümü yazan bulgum.js dosyasını hazırla.

## Bulgum

① Panelde baktığım sayfanın adresi: https://ominous-space-zebra-4jpw655q6q5pcj5jr-8000.app.github.dev/kesfet.html#hat-M2:Seyrantepe
② Orada gördüğüm şey: 1 Ocak ile 31 Mart arası gün gün geçişleri gösteren bar graphta 15, 18, 25, 29 Ocak; 6, 10, 15, 26, 29 Şubat ve 8 Mart günleri diğer tüm günlerden yaklaşık iki kat geçiş yapılmış M2 Yenikapı-Hacıosman hattındaki Seyrantepe istasyonunda. Bunun yanı sıra olağan bir günün ortalamasını gösteren grafikte çoğu istasyonlardaki gibi hafta içi saat 08.00 - 09.00 arası ile 17.00 - 18.00 civarı arası geçiş artışlarının yanı sıra diğer hiçbir istasyonda olmayan Seyrantepe istasyonu için hafta içleri saat 22.00 - 23.00 arası en fazla geçiş oluyor, ortalama hafta içi değer olarak 1880 geçiş olduğu o saat aralığında gözlemledim. Ortalama hafta içi Seyrantepe istasyonundan 15 bin geçiş günlük olduğunu düşünürsek, 22.00 - 23.00 arası hafta içi ortalama gün geçişlerin yaklaşık yüzde 13'ü sadece bu saatte gerçekleşiyor.
③ Nedeni (tahminse "tahmin" yazdım, doğruladıysam kaynağını yazdım): Seyrantepe istasyonunun gece 22.00–23.00 saatlerinde yoğunlaşması, istasyonun yakınındaki etkinlik ve organizasyon alanlarıyla ilişkili olabilir. Özellikle stadyumda düzenlenen futbol maçları ve konserler, bu saatlerde yolcu talebini artırabilecek etkenlerdir. Ancak elimizdeki ulaşım verileri tek başına bu yoğunluğun nedenini kesin olarak kanıtlamamaktadır. Bu nedenle etkinlik takvimi ve maç günleriyle karşılaştırma yapılması gerekir. "tahmin"

Adresin sonu neye baktığımı söyler: #hat-M2 M2 hattı, #hat-M2:Taksim M2'nin Taksim istasyonu, #kopru-1 köprüler listesindeki ilk köprü. Adresteki %C5%9F gibi parçalar kodlanmış Türkçe harflerdir.

## Bölümde olacaklar

- Başlık: bulguyu söyleyen kısa bir cümle, en çok altı yedi kelime.
- Metin: iki kısa paragraf, kısa cümleler. Konuyu hiç bilmeyen biri okuyunca anlasın; teknik terim ve dosya adı geçmesin. "Ortanca" ya da "medyan" yerine "olağan bir günde" yaz.
- Neden: ③'te kaynak yazıyorsa nedeni kesin bir cümleyle anlat ve kaynağı not satırına ekle. Kaynak yoksa "olabilir" diye yaz. ③ boşsa neden yazma, tahmin de yürütme.
- Grafik: bulguyu en iyi gösteren tek grafik. Gün gün değişim için çubuk, saat saat değişim için çizgi. Bulguyu anlatan günleri ya da saatleri farklı renkle göster.

## Veri

Dosyaları yukle("ad") getirir. Gün listeleri 1 Ocak 2024'ten 31 Mart 2024'e 91 gün, saat listeleri 0'dan 23'e 24 saat.

- yukle("sehir") -> { gunler: [{ gun: "2024-01-01", ad: "Pazartesi", yolculuk: 5484652, ozel: "Yılbaşı" }, ...91 gün] }. ozel: "Yılbaşı", "Yarıyıl tatili", "Ramazan" ya da null. yolculuk: bütün şehrin o günkü toplamı.
- yukle("hatlar") -> [{ k: "500T", a: "500T", g: "Tuzla – Topkapı", t: "Otobüs" }, ...]. k: adresteki hat kodu, a: okunur adı, g: güzergahı, t: türü.
- yukle("hat_detay") -> { "M2": { s: [[24 sayı], [24 sayı], [24 sayı]], g: [91 sayı] }, ... }. s: olağan bir hafta içi, cumartesi ve pazar gününün saat saat yolculuğu. g: gün gün yolculuk. Anahtar, adresteki hat kodu. Olağan gün: resmi tatil, yarıyıl tatili ve Ramazan dışındaki gün.
- yukle("istasyonlar") -> { "M2": [{ a: "Seyrantepe", s: [[24 sayı], [24 sayı]] }, ...] }. s: olağan bir hafta içi ve hafta sonu gününün saat saat geçişi. Yalnızca raylı hatlar.
- yukle("istasyon_gunluk") -> { "M2": { "Seyrantepe": [91 sayı], ... }, ... }. Gün gün geçiş. Yalnızca raylı hatlar.
- yukle("kopruler") -> [{ ad: "15 Temmuz Şehitler Köprüsü", hiz: [[24], [24], [24]], arac: [[24], [24], [24]], ay: [12 sayı] }, ...5 köprü]. hiz: km/sa, arac: araç sayısı; hafta içi, cumartesi, pazar. ay: hafta içi gündüz hızı, aylara göre.

## Hazır işlevler

- okunur(545229) -> "545 bin". sayi(545229) -> "545.229". sayi(2.53, 1) -> "2,5". saat(8) -> "08.00". saatte(18) -> "18.00'de". tarih("2024-03-11") -> "11 Mart".
- toplam([..]), ortalama([..]), ortanca([..]). SAATLER: 0'dan 23'e liste.
- Bir hattın olağan günü: hafta içi toplam(hat.s[0]), cumartesi toplam(hat.s[1]), pazar toplam(hat.s[2]). Panelimde bu sayılar yazıyor; metinde de bunları kullan, olağan günü başka türlü hesaplama.
- Renkler: RENK.rayli (mavi), RENK.karayolu (turuncu), RENK.deniz (yeşil), RENK.gri, "#c3cbe0" (soluk mavi).

## Dosyanın biçimi

Dosya tek bir bulgu(...) çağrısından oluşur, dışında kod bulunmaz. Sayfayı, yazı tipini ve grafiği panel çizer. Çalışan bir örnek:

```js
bulgu(async () => {
  const gunler = (await yukle("sehir")).gunler;
  const gecis = (await yukle("istasyon_gunluk")).M2.Taksim;
  const pazar = gunler.map(g => g.ad === "Pazar");
  const olagan = ortanca(gecis.filter((n, i) => !pazar[i]));
  const enCok = gecis.indexOf(Math.max(...gecis));

  return {
    baslik: "Taksim'in en kalabalık günü",
    metin: [
      `M2'nin Taksim istasyonunda pazar dışında olağan bir günde ${okunur(olagan)} geçiş yapılıyor.`,
      `Üç ayın en kalabalık günü ${tarih(gunler[enCok].gun)}: ${okunur(gecis[enCok])} geçiş.`,
    ],
    cubuk: {
      etiketler: gunler.map(g => tarih(g.gun)),
      veri: gecis,
      birim: "geçiş",
      renk: gecis.map((n, i) => (i === enCok ? RENK.karayolu : "#c3cbe0")),
      aciklama: [["En kalabalık gün", RENK.karayolu], ["Diğer günler", "#c3cbe0"]],
    },
    not: "Ocak-Mart 2024, turnike geçişleri.",
  };
});
```

Çizgi grafik istersen cubuk yerine: cizgi: { etiketler: SAATLER.map(saat), birim: "yolculuk", seriler: [{ ad: "Hafta içi", veri: [24 sayı], renk: RENK.rayli }, { ad: "Pazar", veri: [24 sayı], renk: RENK.gri }] }. Köprü hızı gibi sıfırdan uzak değerlerde eksenin alt sınırı için enAz: 60 ekle. Birkaç saati öne çıkarmak için ikinci bir seri ver; o saatlerin dışında null olsun.

## Kurallar

- Metindeki her sayıyı veriden hesapla ve ${...} ile yaz. "12 bin", "yüzde 40" gibi sayıları elle yazma. Hesaplanan sayıya ek getirme: "yüzde ${x}'ine" yerine "yüzde ${x} kadarı".
- Başlık ve metin yalnızca ②'de yazdığımı ve veriden hesaplananı söylesin. Başka bir iddia ekleme.
- Dışarıdan dosya yükleme, sayfaya HTML yazma. Yalnızca yukarıdaki işlevleri ve düz JavaScript kullan.
- Bütün yazılar Türkçe olsun.
- Cevabında yalnızca bulgum.js dosyasının tamamını, tek bir kod kutusunda ver.
