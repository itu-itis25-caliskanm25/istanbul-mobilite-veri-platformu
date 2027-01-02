// ornek-bulgu: M2'nin Seyrantepe istasyonu. Sayıların hepsi veriden hesaplanır.
bulgu(async () => {
  const gunler = (await yukle("sehir")).gunler;                       // 91 gün: { gun: "2024-01-01", ad: "Pazartesi", ozel: "Yılbaşı" }
  const gecis = (await yukle("istasyon_gunluk")).M2.Seyrantepe;       // aynı sırayla 91 günün turnike geçişi

  // Galatasaray'ın kendi sahasındaki maçları, 2023-24 fikstüründen
  const maclar = ["2024-01-07", "2024-01-15", "2024-01-18", "2024-01-25", "2024-01-29", "2024-02-06", "2024-02-10", "2024-02-15", "2024-02-26", "2024-02-29", "2024-03-08"];
  const macVar = gunler.map(g => maclar.includes(g.gun));
  const olagan = ortanca(gecis.filter((n, i) => !macVar[i] && !["Cumartesi", "Pazar"].includes(gunler[i].ad)));
  const macGunleri = gecis.filter((n, i) => macVar[i]);
  const enCok = gecis.indexOf(Math.max(...gecis));

  return {
    baslik: "Turnikeler maç gününü biliyor",
    metin: [
      `M2'nin Seyrantepe istasyonu, Galatasaray'ın stadının yanında. Olağan bir hafta içi gününde turnikelerden ${okunur(olagan)} kez geçiliyor.`,
      `Üç ayın ${maclar.length} gününde bu sayı ${okunur(Math.min(...macGunleri))} ile ${okunur(Math.max(...macGunleri))} arasına çıktı ve hepsinde statta maç vardı. En kalabalık gün ${tarih(gunler[enCok].gun)}.`,
    ],
    cubuk: {
      etiketler: gunler.map(g => tarih(g.gun)),
      veri: gecis,
      birim: "geçiş",
      renk: macVar.map(m => (m ? RENK.karayolu : "#c3cbe0")),
      aciklama: [["Statta maç var", RENK.karayolu], ["Diğer günler", "#c3cbe0"]],
    },
    not: "Maç günleri 2023-24 sezonunun fikstüründen.",
  };
});
