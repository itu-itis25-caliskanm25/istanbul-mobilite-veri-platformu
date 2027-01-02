// Ana sayfa: veri/sehir.json dosyasındaki sayılardan metinler ve grafikler. Hiçbir sayı sayfaya elle yazılmaz.
"use strict";

const enBuyuk = (dizi, bas = 0, son = 23) => { let i = bas; for (let s = bas; s <= son; s++) if (dizi[s] > dizi[i]) i = s; return i; };

document.addEventListener("DOMContentLoaded", async () => {
  trafikHaritasi(document.getElementById("harita"), { oynat: true, saat: 18 }).catch(() => { document.getElementById("harita").hidden = true; });
  const [s, hatlar] = await Promise.all([yukle("sehir"), yukle("hatlar")]);
  const kutu = kimlik => document.getElementById(kimlik), git = h => { location.href = hatAdresi(h); };

  hatArama(kutu("hat-ara"), hatlar, git);
  kutu("oneri").append(...["M2", "MARMARAY", "METROBUS", "T1", "500T"].map(k => hatlar.find(h => h.k === k)).filter(Boolean).map(h => el("a", { href: hatAdresi(h) }, hatKodu(h))));

  kutu("olcek").append(...[
    [`${sayi(s.toplam.yolculuk / 1e6)} milyon`, "yolculuk, Ocak-Mart 2024"],
    [sayi(s.toplam.hat), "metro, tramvay, otobüs ve vapur hattı"],
    [sayi(s.toplam.istasyon), "raylı sistem istasyonu"],
    [sayi(s.toplam.trafik_noktasi), "trafik ölçüm noktası, 2024 boyunca"],
  ].map(([deger, ad]) => el("div", {}, el("dt", {}, deger), el("dd", {}, ad))));

  // Şehrin bir günü
  const ici = s.saatlik["Hafta içi"], ct = s.saatlik.Cumartesi, pz = s.saatlik.Pazar, sabah = enBuyuk(ici, 5, 11), aksam = enBuyuk(ici, 13, 22), sonu = enBuyuk(ct, 9, 21);
  kutu("gun-metni").textContent = `Olağan bir hafta içi gününde ${okunur(s.gunluk_ortalama["Hafta içi"])} yolculuk yapılıyor ve kalabalık ${saat(sabah)} ile ${saatte(aksam)} doruğa çıkıyor. ` +
    `Hafta sonu sabah kalabalığı kayboluyor: yolculuklar öğleden sonra artıp ${saatte(sonu)} en yüksek noktaya geliyor. Pazar günleri hafta içine göre yüzde ${sayi(100 - 100 * s.gunluk_ortalama.Pazar / s.gunluk_ortalama["Hafta içi"])} daha az yolculuk var.`;
  const saatEtiketi = SAATLER.map(i => String(i).padStart(2, "0"));
  cizgi("gun-grafigi", { etiketler: saatEtiketi, birim: "yolculuk", baslik: i => `${saat(i)} - ${saat((i + 1) % 24)} arası`, seriler: [
    { ad: "Hafta içi", veri: ici, renk: RENK.rayli, kalin: 4.5, nokta: sabah }, { ad: "Cumartesi", veri: ct, renk: RENK.karayolu, nokta: 13, etiketRengi: "#c8430f" },
    { ad: "Pazar", veri: pz, renk: RENK.gri, nokta: 15, kaydir: 24, etiketRengi: "#59617a" }] });

  // Ramazan
  const { once, ramazan } = s.ramazan, r17 = Math.round(100 * (ramazan[17] / once[17] - 1));
  kutu("ramazan-metni").textContent = `Ramazan'ın ilk üç haftasında ${saat(19)} ile ${saat(20)} arasındaki yolculuklar ${okunur(once[19])}den ${okunur(ramazan[19])}e indi. ` +
    `Eve dönüş kalabalığı öne kaydı: ${saatte(17)} yolculuk yüzde ${r17} arttı. Gece yarısından sonra ise şehir her zamankinden hareketli.`;
  cizgi("ramazan-grafigi", { etiketler: saatEtiketi, birim: "yolculuk", baslik: i => `${saat(i)} - ${saat((i + 1) % 24)} arası`, seriler: [
    { ad: "Önceki üç hafta", veri: once, renk: RENK.gri, nokta: 8, etiketRengi: "#59617a" }, { ad: "Ramazan", veri: ramazan, renk: RENK.karayolu, kalin: 4.5, nokta: 17, etiketRengi: "#c8430f" }] });

  // Köprüler: her satır kendi en hızlı ve en yavaş saatine göre renklenir
  for (const k of s.kopruler) {
    const [az, cok] = [Math.min(...k.hiz), Math.max(...k.hiz)], yavas = k.hiz.indexOf(az);
    kutu("kopruler").append(el("div", { className: "kopru-satir" },
      el("div", {}, el("b", {}, k.ad), el("span", { className: "kucuk" }, `en yavaş ${saat(yavas)}, ${az} km/sa`)),
      el("div", { className: "saatler" }, k.hiz.map((h, i) => el("span", { title: `${saat(i)}: ortalama ${h} km/sa`, style: `background: color-mix(in srgb, #a5380b ${Math.round(100 * (cok - h) / (cok - az))}%, #fdeee5)` })))));
  }
  kutu("kopruler").append(el("div", { className: "kopru-satir" }, el("div"), el("div", { className: "saatler eksen" }, SAATLER.map(i => el("span", {}, i % 6 === 0 ? saat(i) : "")))));

  // En kalabalık hatlar
  const [birinci, ikinci, ucuncu] = s.hatlar, pay = 100 * hatlar.find(h => h.k === birinci.hat).y / s.toplam.yolculuk;
  kutu("hat-basligi").textContent = `En kalabalık hat: ${birinci.hat === "METROBUS" ? "metrobüs" : birinci.ad}`;
  kutu("hat-metni").textContent = `Bütün yolculuklar içinde ${birinci.hat === "METROBUS" ? "metrobüsün" : `${birinci.ad} hattının`} payı yüzde ${sayi(pay, 1)}. ` +
    `Olağan bir hafta içi gününde ${okunur(birinci.gunluk)} yolculukla ilk sırada; ardından ${ikinci.ad} ve ${ucuncu.ad} geliyor. Bir hatta tıklayınca saat saat yoğunluğu açılır.`;
  kutu("siralama").append(...s.hatlar.map(h => el("li", {}, el("a", { href: hatAdresi(h), title: h.guzergah }, hatKodu(h),
    el("div", { className: `cubuk ${turSinifi(h.tur)}`, style: `width: ${100 * h.gunluk / birinci.gunluk}%` }), el("b", {}, okunur(h.gunluk))))));
});
