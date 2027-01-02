bulgu(async () => {
  const gunler = (await yukle("sehir")).gunler;
  const istasyonlar = (await yukle("istasyonlar")).M2;
  const gecisler = (await yukle("istasyon_gunluk")).M2.Seyrantepe;

  const istasyon = istasyonlar.find(i => i.a === "Seyrantepe");
  const haftaIci = istasyon.s[0];

  const zirveTarihler = new Set([
    "2024-01-15",
    "2024-01-18",
    "2024-01-25",
    "2024-01-29",
    "2024-02-06",
    "2024-02-10",
    "2024-02-15",
    "2024-02-26",
    "2024-02-29",
    "2024-03-08"
  ]);

  const zirveGunler = gunler
    .map((g, i) => ({ ...g, gecis: gecisler[i] }))
    .filter(g => zirveTarihler.has(g.gun));

  const digerGunler = gunler
    .map((g, i) => ({ ...g, gecis: gecisler[i] }))
    .filter(g => !zirveTarihler.has(g.gun));

  const zirveOrtalamasi = ortalama(zirveGunler.map(g => g.gecis));
  const digerOrtalama = ortalama(digerGunler.map(g => g.gecis));
  const kat = zirveOrtalamasi / digerOrtalama;

  const gunlukToplam = toplam(haftaIci);
  const geceGecisi = haftaIci[22];
  const geceOrani = Math.round((geceGecisi / gunlukToplam) * 100);

  return {
    baslik: "Seyrantepe'de gece yoğunluğu",

    metin: [
      `M2 Yenikapı-Hacıosman hattındaki Seyrantepe istasyonunda bazı günlerde geçiş sayısı belirgin biçimde artıyor. ${zirveGunler.map(g => tarih(g.gun)).join(", ")} tarihlerindeki günlük geçiş ortalaması, diğer günlerin ortalamasının yaklaşık ${sayi(kat, 1)} katı.`,
      `Seyrantepe'nin olağan bir hafta içi gününde toplam ${okunur(gunlukToplam)} geçiş yapılıyor. En yoğun saat ise diğer istasyonlardan farklı olarak 22.00–23.00 arası. Bu saatte ortalama ${sayi(geceGecisi)} geçiş gerçekleşiyor; bu da günlük geçişlerin yaklaşık yüzde ${geceOrani} kadarı.`
    ],

    neden: "Tahmin: Seyrantepe istasyonunun gece 22.00–23.00 saatlerinde yoğunlaşması, yakındaki stadyumda düzenlenen futbol maçları ve konserler gibi etkinliklerle ilişkili olabilir. Bu ilişkiyi doğrulamak için etkinlik takvimiyle karşılaştırma yapılması gerekir.",

    cubuk: {
      etiketler: gunler.map(g => tarih(g.gun)),
      veri: gecisler,
      birim: "geçiş",
      renk: gunler.map(g =>
        zirveTarihler.has(g.gun) ? RENK.karayolu : "#c3cbe0"
      ),
      aciklama: [
        ["Belirgin yoğunluk günleri", RENK.karayolu],
        ["Diğer günler", "#c3cbe0"]
      ]
    },

    not: "İBB ulaşım verileri, Ocak-Mart 2024. M2 Yenikapı-Hacıosman hattı, Seyrantepe istasyonu. Günlük turnike geçişleri ve olağan hafta içi saatlik geçiş ortalamaları."
  };
});