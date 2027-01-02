// Keşfet sayfası: hatlar, köprüler ve trafik haritası. Adresin sonu açık olanı söyler: #hat-M2, #hat-M2:Seyrantepe, #kopru-1, #harita
"use strict";

const GUNLER = ["Hafta içi", "Cumartesi", "Pazar"];
const GUN_SERISI = [{ renk: RENK.rayli, kalin: 4.5 }, { renk: RENK.karayolu, etiketRengi: "#c8430f" }, { renk: RENK.gri, etiketRengi: "#59617a" }];
const saatEtiketi = SAATLER.map(i => String(i).padStart(2, "0"));
const arasi = i => `${saat(i)} - ${saat((i + 1) % 24)} arası`;
const topla = d => d.reduce((a, b) => a + b, 0);
const enBuyuk = (d, bas = 0, son = 23) => { let i = bas; for (let s = bas; s <= son; s++) if (d[s] !== null && (d[i] === null || d[s] > d[i])) i = s; return i; };
const enKucuk = (d, bas = 0, son = 23) => { let i = bas; for (let s = bas; s <= son; s++) if (d[s] !== null && (d[i] === null || d[s] < d[i])) i = s; return i; };
const gorunum = () => document.getElementById("gorunum");
const kalin = m => el("b", {}, m);

function secenekler(liste, secili, degisince) {
  const kutu = el("div", { className: "secenekler" });
  kutu.append(...liste.map(([deger, ad]) => {
    const b = el("button", { type: "button" }, ad);
    b.setAttribute("aria-pressed", deger === secili);
    b.onclick = () => { for (const x of kutu.children) x.setAttribute("aria-pressed", x === b); degisince(deger); };
    return b;
  }));
  return kutu;
}

/* ---------- Hatlar ---------- */

let hatlar, detay, istasyonlar, istasyonGunluk, sehir;

async function hatGoster(kod, istasyon) {
  [hatlar, detay, istasyonlar, istasyonGunluk, sehir] = await Promise.all([hatlar || yukle("hatlar"), detay || yukle("hat_detay"), istasyonlar || yukle("istasyonlar"), istasyonGunluk || yukle("istasyon_gunluk"), sehir || yukle("sehir")]);
  const h = hatlar.find(x => x.k === kod) || hatlar.find(x => x.k === "M2") || hatlar[0], d = detay[h.k], [ici, ct, pz] = d.s, gunluk = topla(ici);
  const arama = el("div", { id: "hat-arama" }), sira = hatlar.indexOf(h) + 1, liste = istasyonlar[h.k];
  const zirve = enBuyuk(ici), calisan = SAATLER.filter(s => ici[s] > Math.max(ici[zirve] * 0.02, 0.2) && s >= 5);

  // Olağan bir hafta içi günün en sakin iki saati: 07.00 ile 21.00 arasında
  let sakin = 9;
  for (let s = 7; s <= 19; s++) if (ici[s] + ici[s + 1] < ici[sakin] + ici[sakin + 1]) sakin = s;
  const cevap = el("p", { className: "cevap" });
  if (gunluk < 20) cevap.append("Bu hatta veride çok az yolculuk var; saatlere göre yorum yapmak doğru olmaz.");
  else cevap.append("Hafta içi en kalabalık saati ", kalin(saat(zirve)), ". Gündüz en sakin olduğu aralık ", kalin(`${saat(sakin)} - ${saat(sakin + 2)}`),
    `. Olağan bir hafta içi gününde ${okunur(gunluk)} yolculuk yapılıyor`, topla(pz) > 0 ? `; pazar günü bu sayı ${okunur(topla(pz))}.` : "; pazar günü sefer görünmüyor.");

  const grafikBasligi = el("h3", {}, "Saat saat"), gunBasligi = el("h3", {}, "Gün gün, Ocak-Mart 2024");
  gorunum().replaceChildren(
    el("div", { className: "hat-ustu" },
      el("div", {}, el("h2", {}, hatKodu(h), h.g), cevap, el("p", { className: "kucuk", style: "margin-top: 12px" }, `${h.t === h.a ? "" : `${h.t}. `}${sayi(hatlar.length)} hat arasında ${sayi(sira)}. sırada.`)),
      el("div", {}, el("p", { style: "font-weight: 700; margin-bottom: 8px" }, "Başka bir hat arayın"), arama)),
    el("div", { className: `panel-alani${liste ? " yan-yana" : ""}` },
      el("div", {}, el("div", { className: "ust-satir" }, grafikBasligi, el("span", { className: "kucuk" }, "olağan bir günün ortalaması")),
        el("div", { className: "grafik", style: "margin-top: 10px" }, el("canvas", { id: "saat-grafigi", role: "img", ariaLabel: `${h.a} hattının saat saat yolculuğu` }))),
      liste && el("div", {}, el("div", { className: "ust-satir" }, el("h3", {}, "İstasyonlar"), el("span", { className: "kucuk" }, "hafta içi günlük geçiş")), el("ul", { className: "istasyonlar", id: "istasyonlar" }))),
    el("div", { className: "panel-alani" }, el("div", { className: "ust-satir" }, gunBasligi, el("span", { className: "kucuk" }, "Renkli alanlar: yarıyıl tatili ve Ramazan")),
      el("div", { className: "grafik", style: "height: 260px; margin-top: 10px" }, el("canvas", { id: "gun-grafigi", role: "img", ariaLabel: `${h.a} hattının gün gün yolculuğu` })),
      el("p", { style: "margin-top: 18px" }, dugmeCsv(h, d)),
      el("p", { className: "kucuk", style: "margin-top: 18px" }, "Olağan gün: resmi tatil, yarıyıl tatili ve Ramazan dışında kalan gün. Yolculuk: kartın bir kez okutulması; aktarma yapan biri birden çok sayılır.")));
  document.title = `${h.a} ${h.g} | İstanbul Mobilite Veri Platformu`;
  hatArama(arama, hatlar, x => { location.hash = `hat-${encodeURIComponent(x.k)}`; });

  const hattinGrafigi = () => cizgi("saat-grafigi", { etiketler: saatEtiketi, birim: "yolculuk", baslik: arasi, seriler: d.s.map((v, i) => ({ ad: GUNLER[i], veri: v, ...GUN_SERISI[i], nokta: [zirve, 13, 15][i], kaydir: i === 2 ? 24 : -12 })).filter(s => topla(s.veri) > 0) });
  hattinGrafigi();
  gunGrafigi(d.g);
  if (!liste) return;
  const enCok = topla(liste[0].s[0]);
  let secili = null;
  document.getElementById("istasyonlar").append(...liste.map(i => {
    const b = el("button", { type: "button", title: `${i.a}: saat saat görmek için tıklayın` }, el("span", {}, i.a), el("i", { style: `width: ${Math.max(1, 100 * topla(i.s[0]) / enCok)}%` }), el("span", {}, okunur(topla(i.s[0]))));
    b.setAttribute("aria-pressed", "false");
    b.onclick = () => {
      secili = secili === i ? null : i;
      for (const x of document.querySelectorAll("#istasyonlar button")) x.setAttribute("aria-pressed", x === b && secili === i);
      grafikBasligi.textContent = secili ? `Saat saat: ${i.a}` : "Saat saat";
      gunBasligi.textContent = `Gün gün${secili ? `: ${i.a}` : ""}, Ocak-Mart 2024`;
      history.replaceState(null, "", `#hat-${encodeURIComponent(h.k)}${secili ? `:${encodeURIComponent(i.a)}` : ""}`);
      gunGrafigi(secili ? istasyonGunluk[h.k][i.a] : d.g, secili ? "geçiş" : "yolculuk");
      if (!secili) { hattinGrafigi(); return; }
      cizgi("saat-grafigi", { etiketler: saatEtiketi, birim: "geçiş", baslik: arasi, seriler: [{ ad: "Hafta içi", veri: i.s[0], ...GUN_SERISI[0], nokta: enBuyuk(i.s[0]) }, { ad: "Hafta sonu", veri: i.s[1], ...GUN_SERISI[1], nokta: 14 }] });
    };
    if (i.a === istasyon) setTimeout(() => { b.click(); b.scrollIntoView({ block: "nearest" }); });
    return el("li", {}, b);
  }));
}

// Gün gün yolculuk; özel dönemler arkada renkli alan
function gunGrafigi(gunler, birim = "yolculuk") {
  const g = sehir.gunler, alanlar = [];
  g.forEach((x, i) => { if (!x.ozel) return; const son = alanlar.at(-1); if (son && son.ad === x.ozel && son.z === i - 1) son.z = i; else alanlar.push({ ad: x.ozel, a: i, z: i }); });
  const alanCiz = { id: "alanlar", beforeDatasetsDraw(c) {
    const { ctx, chartArea: k, scales: { x } } = c, adim = x.getPixelForValue(1) - x.getPixelForValue(0);
    ctx.save();
    ctx.font = `700 12px ${Chart.defaults.font.family}`;
    for (const o of alanlar.filter(o => o.z > o.a)) {
      const sol = Math.max(k.left, x.getPixelForValue(o.a) - adim / 2), sag = Math.min(k.right, x.getPixelForValue(o.z) + adim / 2);
      ctx.fillStyle = o.ad === "Ramazan" ? "rgba(238, 90, 36, .12)" : "rgba(11, 143, 134, .12)"; ctx.fillRect(sol, k.top, sag - sol, k.bottom - k.top);
      ctx.fillStyle = o.ad === "Ramazan" ? "#a8380b" : "#07665f"; ctx.fillText(o.ad, sol + 6, k.top + 14);
    }
    ctx.restore();
  } };
  const kutu = document.getElementById("gun-grafigi");
  grafikAyarla();
  eskiGrafik(kutu);
  new Chart(kutu, { type: "bar", plugins: [alanCiz], data: { labels: g.map(x => tarih(x.gun)), datasets: [{ data: gunler, backgroundColor: g.map(x => (["Cumartesi", "Pazar"].includes(x.ad) ? "#9dbdf3" : RENK.rayli)), borderRadius: 2, categoryPercentage: 1, barPercentage: .78 }] },
    options: { layout: { padding: { top: 4 } }, scales: { x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 10 } }, y: { beginAtZero: true, grace: "12%", grid: { color: "#ebe8df" }, border: { display: false }, ticks: { maxTicksLimit: 5, callback: n => (n === 0 ? "0" : okunur(n)) } } },
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { display: false }, tooltip: { displayColors: false, padding: 12, backgroundColor: "#10162e", callbacks: { title: t => `${tarih(g[t[0].dataIndex].gun, true)}, ${g[t[0].dataIndex].ad}`, label: t => `${sayi(t.parsed.y)} ${birim}`, afterLabel: t => g[t.dataIndex].ozel || "" } } } } });
}

function dugmeCsv(h, d) {
  const b = el("button", { className: "dugme ikinci", type: "button" }, "Bu hattın gün gün yolculuğunu indir (Excel)");
  b.onclick = () => {
    const satirlar = [["Tarih", "Gün", "Hat", "Güzergah", "Yolculuk", "Özel gün"], ...sehir.gunler.map((g, i) => [`${g.gun.slice(8, 10)}.${g.gun.slice(5, 7)}.${g.gun.slice(0, 4)}`, g.ad, h.a, h.g, d.g[i], g.ozel || ""])];
    const a = el("a", { href: URL.createObjectURL(new Blob(["\ufeff" + satirlar.map(s => s.join(";")).join("\r\n")], { type: "text/csv" })), download: `${h.k.toLowerCase()}_gunluk_yolculuk.csv` });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  };
  return b;
}

/* ---------- Köprüler ---------- */

let kopruVerisi;
async function kopruGoster(no = 0, gun = 0) {
  kopruVerisi ||= await yukle("kopruler");
  const k = kopruVerisi[no] || kopruVerisi[0], hiz = k.hiz[gun], arac = k.arac[gun], yavas = enKucuk(hiz), hizli = enBuyuk(hiz), gunduz = enBuyuk(hiz, 7, 20);
  const kisa = ad => ad.replace(" Köprüsü", "");
  gorunum().replaceChildren(
    el("div", { className: "kopru-secimi" }, kopruVerisi.map((x, i) => {
      const b = el("button", { type: "button" }, kisa(x.ad), el("small", {}, `en yavaş ${saat(enKucuk(x.hiz[0]))}`));
      b.setAttribute("aria-pressed", x === k);
      b.onclick = () => { location.hash = `kopru-${i + 1}`; };
      return b;
    })),
    el("div", { style: "margin-top: 34px" }, el("div", { className: "ust-satir" }, el("h2", {}, k.ad), secenekler(GUNLER.map((g, i) => [i, g]), gun, g => kopruGoster(no, g))),
      el("p", { className: "cevap" }, `${GUNLER[gun] === "Hafta içi" ? "Hafta içi" : `${GUNLER[gun]} günü`} trafik en yavaş `, kalin(saatte(yavas)), " akıyor: ortalama ", kalin(`${hiz[yavas]} km/sa`),
        hizli === gunduz ? `. En hızlı saat ${saat(gunduz)}: ${hiz[gunduz]} km/sa.` : `. Gündüz en hızlı saat ${saat(gunduz)}, ${hiz[gunduz]} km/sa. Günün en yüksek hızı ise ${saatte(hizli)}: ${hiz[hizli]} km/sa.`)),
    el("div", { className: "panel-alani yan-yana esit" },
      el("div", {}, el("h3", {}, "Ortalama hız"), el("p", { className: "kucuk" }, "km/sa, saat saat"), el("div", { className: "grafik" }, el("canvas", { id: "hiz-grafigi", role: "img", ariaLabel: `${k.ad}: saat saat ortalama hız` }))),
      el("div", {}, el("h3", {}, "Araç sayısı"), el("p", { className: "kucuk" }, "köprü çevresindeki bir ölçüm noktasında, saatte"), el("div", { className: "grafik" }, el("canvas", { id: "arac-grafigi", role: "img", ariaLabel: `${k.ad}: saat saat araç sayısı` })))),
    el("div", { className: "panel-alani" }, el("h3", {}, "Yıl boyunca"), el("p", { className: "kucuk" }, "Hafta içi 07.00-20.00 arasının ortalama hızı, aylara göre, km/sa"),
      el("div", { className: "grafik", style: "height: 240px" }, el("canvas", { id: "ay-grafigi", role: "img", ariaLabel: `${k.ad}: aylara göre hız` }))),
    el("p", { className: "kucuk", style: "margin-top: 18px" }, "2024'ün ölçümleri. Her saatin değeri, yıl içindeki o saatlerin ortanca değeri; resmi tatiller dışarıda."));
  document.title = `${k.ad} | İstanbul Mobilite Veri Platformu`;
  cizgi("hiz-grafigi", { etiketler: saatEtiketi, birim: "km/sa", baslik: arasi, seriler: [{ ad: "", veri: hiz, renk: RENK.karayolu, kalin: 4.5 }] });
  cizgi("arac-grafigi", { etiketler: saatEtiketi, birim: "araç", baslik: arasi, seriler: [{ ad: "", veri: arac, renk: RENK.lacivert, kalin: 4.5 }] });
  cizgi("ay-grafigi", { etiketler: AYLAR, birim: "km/sa", tikSayisi: innerWidth < 700 ? 6 : 12, seriler: [{ ad: "", veri: k.ay, renk: RENK.karayolu, kalin: 4 }] });
}

/* ---------- Trafik haritası ---------- */

async function haritaGoster() {
  const kutu = el("div", { id: "harita" }), yan = el("div", {}, el("h3", {}, "Bir nokta seçin"), el("p", { className: "soluk", style: "margin-top: 8px" }, "Haritada bir noktaya tıklayınca oranın 24 saati burada açılır."));
  let harita, secili = -1, gun = "ici", olcu = "arac";
  const noktaYaz = () => {
    if (secili < 0) return;
    const v = harita.veri, al = o => v[o][gun].slice(secili * 24, secili * 24 + 24), arac = al("arac"), zirve = enBuyuk(arac), sakin = enKucuk(arac, 6, 22);
    const [enlem, boylam] = v.nokta[secili];
    yan.replaceChildren(el("h3", {}, "Seçilen nokta"), el("p", { className: "kucuk" }, "Haritada başka bir noktaya tıklayın."), el("p", { style: "margin-top: 8px" }, "En yoğun saati ", kalin(saat(zirve)), `: ${sayi(arac[zirve])} araç. 06.00 ile 22.00 arasında en sakin saati `, kalin(saat(sakin)), "."),
      el("div", { className: "grafik", style: "height: 240px; margin-top: 8px" }, el("canvas", { id: "nokta-grafigi", role: "img", ariaLabel: "Seçilen noktanın saat saat araç sayısı" })),
      el("p", { className: "kucuk", style: "margin-top: 10px" }, el("a", { href: `https://www.openstreetmap.org/?mlat=${enlem}&mlon=${boylam}#map=15/${enlem}/${boylam}` }, "Bu noktayı sokak haritasında aç")));
    cizgi("nokta-grafigi", { etiketler: saatEtiketi, birim: "araç", baslik: arasi, tikSayisi: 7, seriler: [{ ad: "", veri: arac, renk: RENK.rayli, kalin: 4 }] });
  };
  gorunum().replaceChildren(
    el("div", { className: "harita-ustu" }, secenekler([["ici", "Hafta içi"], ["sonu", "Hafta sonu"]], gun, g => { gun = g; harita?.ayarla({ gun }); noktaYaz(); }),
      secenekler([["arac", "Araç sayısı"], ["hiz", "Hız"]], olcu, o => { olcu = o; harita?.ayarla({ olcu }); })),
    el("div", { className: "harita-yan" }, kutu, yan));
  document.title = "Trafik haritası | İstanbul Mobilite Veri Platformu";
  harita = await trafikHaritasi(kutu, { genis: true, sec: [41.037, 28.985], secince: i => { secili = i; harita ? noktaYaz() : setTimeout(noktaYaz); } });
}

/* ---------- Sayfanın işleyişi ---------- */

function ac() {
  const [, sekme, ek, istasyon] = decodeURIComponent(location.hash.slice(1)).match(/^(hat|kopru|harita)(?:-([^:]+))?(?::(.+))?$/) || [0, "hat", "M2"];
  for (const b of document.querySelectorAll("#sekmeler button")) b.setAttribute("aria-pressed", b.dataset.sekme === sekme);
  const is = sekme === "kopru" ? kopruGoster(Number(ek || 1) - 1) : sekme === "harita" ? haritaGoster() : hatGoster(ek, istasyon);
  is.catch(hata => gorunum().replaceChildren(el("p", {}, `Veri okunamadı: ${hata.message}`)));
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("sekmeler").onclick = o => { if (o.target.dataset.sekme) location.hash = o.target.dataset.sekme; };
  addEventListener("hashchange", ac);
  ac();
});
