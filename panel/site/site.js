// Bütün sayfaların ortak betiği: üst menü, alt bilgi, sayı ve saat yazımı, hat arama kutusu, çizgi ve çubuk grafikler.
"use strict";

const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
const RENK = { rayli: "#1f62d8", karayolu: "#ee5a24", deniz: "#0b8f86", gri: "#a3a9ba", lacivert: "#161c4e" };
const KOYU = { "#ee5a24": "#c8430f", "#0b8f86": "#07665f", "#a3a9ba": "#59617a", "#c3cbe0": "#59617a" };    // açık renkli çizginin yazısı, okunacak kadar koyu
const SAATLER = Array.from({ length: 24 }, (_, i) => i);

const sayi = (n, basamak = 0) => Number(n).toLocaleString("tr-TR", { maximumFractionDigits: basamak });
const okunur = n => (n >= 1e6 ? `${sayi(n / 1e6, 1)} milyon` : n >= 1e4 ? `${sayi(n / 1e3)} bin` : n >= 1e3 ? sayi(Math.round(n / 10) * 10) : sayi(n));   // 545229 -> 545 bin
const saat = s => `${String(s).padStart(2, "0")}.00`;
const EKLER = "da de de te te te da de de da da de de te te te da de de da de de de te".split(" ");
const saatte = s => `${saat(s)}'${EKLER[s]}`;                                                                                                           // 18 -> 18.00'de, 4 -> 04.00'te
const tarih = (t, yil = false) => `${Number(t.slice(8, 10))} ${AYLAR[t.slice(5, 7) - 1]}${yil ? ` ${t.slice(0, 4)}` : ""}`;                         // 2024-03-11 -> 11 Mart
const yukle = ad => fetch(`veri/${ad}.json`).then(y => { if (!y.ok) throw new Error(`veri/${ad}.json okunamadı`); return y.json(); });
const sade = m => String(m).toLocaleLowerCase("tr").replaceAll("ı", "i").normalize("NFD").replace(/[\u0300-\u036f]/g, "");                          // arama: şişli = sisli
const ortanca = d => { const s = [...d].sort((a, b) => a - b), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };    // ortadaki değer (medyan)
const toplam = d => d.reduce((a, b) => a + b, 0);
const ortalama = d => toplam(d) / d.length;
const turSinifi = t => (["Otobüs", "Metrobüs"].includes(t) ? "karayolu" : t === "Vapur" ? "deniz" : "rayli");

function el(ad, ozellik = {}, ...icerik) {
  const e = Object.assign(document.createElement(ad), ozellik);
  e.append(...icerik.flat().filter(i => i !== null && i !== undefined && i !== false));
  return e;
}

/* ---------- Üst menü, alt bilgi ve hazırlayan ---------- */

const github = (() => {    // GitHub Pages adresinden depo adresi: ad.github.io/depo -> github.com/ad/depo
  const [ad] = location.hostname.split("."), depo = location.pathname.split("/")[1];
  return location.hostname.endsWith(".github.io") ? `https://github.com/${ad}/${depo}` : "";
})();

function cerceve() {
  const acik = (location.pathname.split("/").pop() || "index").replace(".html", "");
  const sayfalar = [["kesfet.html", "Keşfet"], ["veri.html", "Veri"], ["nasil.html", "Nasıl Yapıldı"]];
  document.body.prepend(el("header", { className: "ust" }, el("div", { className: "kap" },
    el("a", { className: "ad", href: "index.html" }, el("i", { ariaHidden: "true" }), "İstanbul Mobilite Veri Platformu"),
    el("nav", { ariaLabel: "Sayfalar" }, sayfalar.map(([adres, ad]) => {
      const a = el("a", { href: adres }, ad);
      if (adres === `${acik}.html`) a.setAttribute("aria-current", "page");
      return a;
    })))));
  document.body.append(el("footer", { className: "alt" }, el("div", { className: "kap" },
    el("div", {},
      el("p", {}, "Kaynak: İstanbul Büyükşehir Belediyesi Açık Veri Portalı (data.ibb.gov.tr), İBB Açık Veri Lisansı."),
      el("p", { className: "soluk" }, "Toplu ulaşım verisi Ocak-Mart 2024'ü, trafik verisi 2024'ün tamamını kapsar. Panel canlı veri göstermez."),
      el("p", { className: "soluk", id: "aktarim" })),
    el("div", { id: "alt-kunye" }, el("p", {}, el("a", { href: "nasil.html" }, "Platform nasıl yapıldı?"), " ", github && el("a", { href: github }, "Kaynak kod"))))));
}

// kunye.json: platformu hazırlayanın adı ve bağlantıları. Dosya yoksa ad hiçbir yerde görünmez.
async function kunye() {
  const yanit = await fetch("kunye.json");
  if (!yanit.ok) return null;
  const k = await yanit.json(), bag = [];
  if (k.linkedin) bag.push(el("a", { href: k.linkedin }, "LinkedIn"));
  if (k.github || github) bag.push(el("a", { href: k.github || github }, "GitHub"));
  for (const kutu of document.querySelectorAll("[data-kunye]")) {
    kutu.replaceChildren(el("span", {}, "Hazırlayan: ", el("b", {}, k.ad), k.unvan ? `, ${k.unvan}` : ""), ...bag.flatMap(b => [" · ", b.cloneNode(true)]));
    kutu.hidden = false;
  }
  document.getElementById("alt-kunye")?.prepend(el("p", {}, "Hazırlayan: ", el("b", {}, k.ad)));
  return k;
}

// Panelin son hesaplandığı an: gece akışı her çalıştığında yenilenir. Panelin verisi henüz yoksa sayfada tek bir cümle durur.
async function aktarim() {
  const yanit = await fetch("veri/aktarim.json");
  if (yanit.status === 404) {
    document.querySelector("main").replaceChildren(el("section", { className: "kap bos-panel" },
      el("h1", {}, "Yayın hattı çalışıyor"), el("p", { className: "giris" }, "Denetim geçti ve bu sayfa yayına çıktı. Panel, verisi yazıldığında burada açılacak.")));
    return;
  }
  const { zaman } = await yanit.json();
  document.getElementById("aktarim").textContent = `Son hesaplama: ${tarih(zaman, true)}, ${zaman.slice(11).replace(":", ".")}.`;
}

/* ---------- Kişisel bulgu: bulgum.js ---------- */

// bulgum.js tek bir çağrıdan oluşur: bulgu(async () => ({ baslik, metin: ["...", "..."], cubuk: { ... } ya da cizgi: { ... }, not }))
// Bir hata olursa nedeni yalnızca önizlemede yazar; canlı panelde bölüm gizli kalır.
const onizleme = /^(localhost|127\.0\.0\.1)$|\.app\.github\.dev$/.test(location.hostname);
async function bulgu(hazirla) {
  const bolum = document.getElementById("bulgum");
  try {
    const b = await hazirla(), metinler = [b.metin].flat().filter(Boolean), kisi = await fetch("kunye.json").then(y => y.json()).catch(() => ({}));
    const bozuk = [b.baslik, b.not, ...metinler].filter(Boolean).find(m => /undefined|NaN|\[object/.test(m));
    if (!b.baslik || !metinler.length) throw new Error("başlık ya da metin boş");
    if (bozuk) throw new Error(`metinde hesaplanamayan bir değer var: "${bozuk}"`);
    if (!b.cubuk && !b.cizgi) throw new Error("grafik yok: cubuk ya da cizgi verilmeli");
    bolum.replaceChildren(el("div", { className: "ikili" },
      el("div", {}, el("h2", {}, b.baslik), metinler.map(m => el("p", {}, m)), el("p", { className: "kucuk" }, kisi.ad && el("span", {}, "Bulguyu hazırlayan: ", el("b", {}, kisi.ad), ". "), b.not || "")),
      el("div", { className: "grafik" }, el("canvas", { id: "bulgum-grafigi", role: "img", ariaLabel: b.baslik }))));
    bolum.hidden = false;
    if (b.cubuk) cubuk("bulgum-grafigi", b.cubuk); else cizgi("bulgum-grafigi", { ...b.cizgi, kesik: true });
  } catch (hata) { bulguHatasi(hata.message); }
}
function bulguHatasi(mesaj) {
  const bolum = document.getElementById("bulgum");
  if (!onizleme) { bolum.hidden = true; return; }
  bolum.replaceChildren(el("h2", {}, "Bulgu gösterilemedi"), el("p", { style: "margin-top: 14px" }, "panel/site/bulgum.js: ", el("b", {}, mesaj)), el("p", { className: "kucuk", style: "margin-top: 8px" }, "Bu satırı AI asistanınıza yapıştırın. Mesaj yalnızca önizlemede görünür."));
  bolum.hidden = false;
}
addEventListener("error", o => { if (/bulgum\.js/.test(o.filename)) bulguHatasi(`${o.message}, ${o.lineno}. satır`); });

/* ---------- Hat arama kutusu ---------- */

// kutu: boş bir div. secince(hat) seçilen hattın kaydıyla çağrılır. Hat kodu, güzergah ya da tür yazılabilir.
function hatArama(kutu, hatlar, secince, yer = "Hat kodu ya da durak: M2, Kadıköy, metrobüs") {
  const liste = el("ul", { id: `${kutu.id}-liste`, role: "listbox", hidden: true });
  const giris = el("input", { type: "text", placeholder: yer, autocomplete: "off", spellcheck: false, role: "combobox", ariaLabel: "Hat ara" });
  giris.setAttribute("aria-controls", liste.id);
  giris.setAttribute("aria-expanded", "false");
  const aranacak = hatlar.map(h => sade(`${h.a} ${h.k} ${h.g} ${h.t}`));
  let sonuc = [], sira = 0;
  const kapat = () => { liste.hidden = true; giris.setAttribute("aria-expanded", "false"); };
  const sec = h => { giris.value = ""; giris.blur(); kapat(); secince(h); };
  const goster = () => {
    const m = sade(giris.value.trim());
    sonuc = hatlar.map((h, i) => [h, sade(h.a) === m || sade(h.k) === m ? 0 : sade(h.a).startsWith(m) ? 1 : aranacak[i].split(/[\s/()-]+/).some(p => p.startsWith(m)) ? 2 : aranacak[i].includes(m) ? 3 : 9])
      .filter(x => x[1] < 9).sort((a, b) => a[1] - b[1]).slice(0, 8).map(x => x[0]);
    sira = 0;
    ciz();
    liste.hidden = false;
    giris.setAttribute("aria-expanded", "true");
  };
  const ciz = () => liste.replaceChildren(...(sonuc.length ? sonuc.map((h, i) => {
    const li = el("li", { role: "option" }, hatKodu(h), el("span", {}, h.g, " ", el("span", { className: "kucuk" }, h.a === h.t ? "" : h.t)));
    li.setAttribute("aria-selected", i === sira);
    li.onpointerdown = o => { o.preventDefault(); sec(h); };
    return li;
  }) : [el("li", {}, "Bu adla bir hat yok. Kodu ya da güzergahtaki bir yeri deneyin.")]));
  giris.oninput = giris.onfocus = goster;
  giris.onblur = () => setTimeout(kapat, 120);
  giris.onkeydown = o => {
    if (o.key === "ArrowDown" || o.key === "ArrowUp") { o.preventDefault(); sira = (sira + (o.key === "ArrowDown" ? 1 : sonuc.length - 1)) % Math.max(1, sonuc.length); ciz(); }
    else if (o.key === "Enter" && sonuc[sira]) { o.preventDefault(); sec(sonuc[sira]); }
    else if (o.key === "Escape") kapat();
  };
  kutu.classList.add("arama");
  kutu.replaceChildren(giris, liste);
  return giris;
}
const hatKodu = h => el("span", { className: `kod ${turSinifi(h.t || h.tur)}` }, h.a || h.ad);
const hatAdresi = h => `kesfet.html#hat-${encodeURIComponent(h.k || h.hat)}`;

/* ---------- Grafikler (Chart.js) ---------- */

// Serinin adını çizginin yanına yazar; ayrı bir renk açıklaması gerekmez. Yer verilmezse ad, çizginin en yüksek noktasına gider;
// orada başka bir çizgi daha yukarıdaysa altına iner.
const ucEtiketi = {
  id: "ucEtiketi",
  afterDatasetsDraw(grafik) {
    const { ctx, chartArea: alan } = grafik, seriler = grafik.data.datasets, yazilan = [];
    if (!grafik.options.plugins.ucEtiketi?.acik) return;
    ctx.save();
    ctx.font = `700 13px ${Chart.defaults.font.family}`;
    seriler.forEach((s, i) => {
      if (!s.label || !grafik.isDatasetVisible(i)) return;
      const no = s.etiketNoktasi ?? s.data.indexOf(Math.max(...s.data)), n = grafik.getDatasetMeta(i).data[no];
      if (!n) return;
      const altta = s.etiketNoktasi === undefined && seriler.some((d, j) => j !== i && d.data[no] > s.data[no]);
      const w = ctx.measureText(s.label).width, x = Math.min(Math.max(alan.left, n.x - w / 2), alan.right - w);
      let y = n.y + (s.etiketKaydir ?? (altta ? 24 : -12));
      while (yazilan.some(o => Math.abs(o.y - y) < 16 && x < o.x + o.w && o.x < x + w)) y += 17;
      yazilan.push({ x, y, w });
      ctx.lineWidth = 5; ctx.strokeStyle = "#fff"; ctx.lineJoin = "round"; ctx.strokeText(s.label, x, y);
      ctx.fillStyle = s.etiketRengi || s.borderColor; ctx.fillText(s.label, x, y);
    });
    ctx.restore();
  },
};

function grafikAyarla() {
  Chart.defaults.font.family = 'Figtree, "Segoe UI", system-ui, sans-serif';
  Chart.defaults.font.size = 13;
  Chart.defaults.color = "#59617a";
  Chart.defaults.maintainAspectRatio = false;
  Chart.defaults.animation = false;
}
const eskiGrafik = kutu => { Chart.getChart(kutu)?.destroy(); };
// Grafiğin üstündeki renk açıklaması: [["ad", renk], ...]
const renkAciklamasi = ogeler => ({ display: ogeler.length > 0, align: "start", onClick: null, labels: { boxWidth: 14, boxHeight: 14, padding: 14,
  generateLabels: () => ogeler.map(([text, r]) => ({ text, fillStyle: r, strokeStyle: r, lineWidth: 0, fontColor: "#10162e" })) } });

// cizgi("kimlik", { etiketler, seriler: [{ ad, veri, renk, kalin, nokta }], birim: "yolculuk", baslik: i => "..." })
// kesik (bulgum.js): değeri boş (null) olan saatte çizgi kesilir, iki yanı boş kalan değer nokta olarak görünür; sonraki seri öncekinin
// üstüne çizilir. Birden çok seri varsa adları çizgilerin yanında değil, grafiğin üstünde durur.
function cizgi(kimlik, { etiketler, seriler, birim = "", baslik, enAz, tikSayisi = innerWidth < 700 ? 6 : 9, kesik = false }) {
  grafikAyarla();
  const kutu = document.getElementById(kimlik), ustte = kesik && seriler.length > 1 ? seriler.filter(s => s.ad).map(s => [s.ad, s.renk]) : [];
  eskiGrafik(kutu);
  return new Chart(kutu, {
    type: "line", plugins: [ucEtiketi],
    data: { labels: etiketler, datasets: seriler.map((s, sira) => ({ label: s.ad, order: kesik ? -sira : 0, data: s.veri, borderColor: s.renk, backgroundColor: s.renk, borderWidth: s.kalin ?? 3.5, pointHoverRadius: 6,
      pointRadius: ({ dataIndex: i }) => (kesik && [s.veri[i - 1], s.veri[i + 1]].every(n => n === null || n === undefined) ? 6 : 0),
      cubicInterpolationMode: "monotone", spanGaps: !kesik, etiketNoktasi: s.nokta, etiketKaydir: s.kaydir, etiketRengi: s.etiketRengi ?? KOYU[s.renk] })) },
    options: { interaction: { mode: "index", intersect: false }, layout: { padding: { top: ustte.length ? 4 : 18 } },
      scales: { x: { grid: { display: false }, border: { color: "#c9c5b9" }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: tikSayisi } },
                y: { beginAtZero: enAz === undefined, min: enAz, grid: { color: "#ebe8df" }, border: { display: false }, ticks: { maxTicksLimit: 6, callback: n => (n === 0 ? "0" : okunur(n)) } } },
      plugins: { ucEtiketi: { acik: !ustte.length }, legend: renkAciklamasi(ustte),
        tooltip: { displayColors: seriler.length > 1, padding: 12, backgroundColor: "#10162e", titleFont: { weight: 700 },
          callbacks: { title: t => (baslik ? baslik(t[0].dataIndex) : t[0].label), label: t => `${seriler.length > 1 ? `${t.dataset.label}: ` : ""}${sayi(t.parsed.y, t.parsed.y < 100 ? 1 : 0)} ${birim}`.trim() } } } },
  });
}

// cubuk("kimlik", { etiketler, veri, renk: "#1f62d8" ya da her çubuğa bir renk, birim: "geçiş", aciklama: [["ad", renk]], not: i => "..." })
function cubuk(kimlik, { etiketler, veri, renk = RENK.rayli, birim = "", aciklama = [], not = () => "", tikSayisi = 8 }) {
  grafikAyarla();
  const kutu = document.getElementById(kimlik);
  eskiGrafik(kutu);
  return new Chart(kutu, {
    type: "bar",
    data: { labels: etiketler, datasets: [{ data: veri, backgroundColor: renk, borderRadius: 2, categoryPercentage: 1, barPercentage: .8 }] },
    options: { interaction: { mode: "index", intersect: false }, layout: { padding: { top: 4 } },
      scales: { x: { grid: { display: false }, border: { color: "#c9c5b9" }, ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: tikSayisi } },
                y: { beginAtZero: true, grid: { color: "#ebe8df" }, border: { display: false }, ticks: { maxTicksLimit: 6, callback: n => (n === 0 ? "0" : okunur(n)) } } },
      plugins: {
        legend: renkAciklamasi(aciklama),
        tooltip: { displayColors: false, padding: 12, backgroundColor: "#10162e", callbacks: { label: t => `${sayi(t.parsed.y)} ${birim}`.trim(), afterLabel: t => not(t.dataIndex) } } } },
  });
}

document.addEventListener("DOMContentLoaded", () => { cerceve(); kunye().catch(() => null); aktarim().catch(() => null); });
