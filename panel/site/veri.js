// Veri sayfası: indirilebilen veri setleri. Dosyalar Parquet biçiminde; satırları tarayıcı okur, filtreler ve sıralar.
// 1,2 milyon satırlık dosya bütünüyle inmez: seçilen hattın bulunduğu parçalar (row group) okunur.
"use strict";

const SAYFA = 25, AZ_DEGER = 40;
const siralayici = new Intl.Collator("tr", { numeric: true });
let setler, hatlar, acik, veri = null, filtreler = {}, sira = null, sayfaNo = 0, gorunen = [], istek = 0;

/* ---------- Okuma ---------- */

async function oku(set, hat) {
  const adres = `veri/${set.ad}.parquet`;
  try { return await satirlariOku(hyparquet.cachedAsyncBuffer(await hyparquet.asyncBufferFromUrl({ url: adres, byteLength: set.boyut })), set, hat); }
  catch { return satirlariOku(await fetch(adres).then(y => y.arrayBuffer()), set, hat); }    // sunucu parça vermiyorsa dosyanın bütünü okunur
}

async function satirlariOku(dosya, set, hat) {
  const ust = await hyparquet.parquetMetadataAsync(dosya, { initialFetchSize: 65536 }), parcalar = [];    // dosyanın sonu: hangi parça nerede
  let bas = 0;
  for (const g of ust.row_groups) {    // her parçanın ilk ve son hat kodu dosyanın sonunda yazar
    const n = Number(g.num_rows), s = g.columns[0].meta_data.statistics;
    if (!hat || (s.min_value <= hat && hat <= s.max_value)) parcalar.push([bas, bas + n]);
    bas += n;
  }
  const satirlar = [];
  for (const [rowStart, rowEnd] of parcalar) {
    await hyparquet.parquetRead({ file: dosya, metadata: ust, rowStart, rowEnd, columns: set.kolonlar.map(k => k.ad), onComplete: s => { for (const x of s) if (!hat || x[0] === hat) satirlar.push(x); } });
  }
  set.kolonlar.forEach((k, i) => {
    for (const s of satirlar) if (s[i] !== null && s[i] !== undefined) s[i] = k.tip === "gun" ? s[i].toISOString().slice(0, 10) : k.tip === "sayi" ? Number(s[i]) : typeof s[i] === "boolean" ? (s[i] ? "evet" : "hayır") : s[i];
  });
  return satirlar;
}

const goster = (d, k) => (d === null || d === undefined ? "" : k.tip === "gun" ? `${d.slice(8, 10)}.${d.slice(5, 7)}.${d.slice(0, 4)}` : k.ad === "saat" ? saat(d) : k.tip === "sayi" ? sayi(d, ["enlem", "boylam"].includes(k.ad) ? 4 : 1) : d);

/* ---------- Filtre ve sıralama ---------- */

function suz() {
  const kosullar = Object.entries(filtreler).map(([i, f]) => [Number(i), f]);
  gorunen = kosullar.length ? veri.filter(s => kosullar.every(([i, f]) => f(s[i]))) : veri;
  if (sira) {
    const { i, azalan } = sira, yon = azalan ? -1 : 1;
    gorunen = [...gorunen].sort((a, b) => (a[i] === null ? 1 : b[i] === null ? -1 : yon * (typeof a[i] === "number" ? a[i] - b[i] : siralayici.compare(a[i], b[i]))));
  }
}

function filtreKutusu(k, i) {
  const farkli = new Set();
  for (const s of veri) { farkli.add(s[i]); if (farkli.size > AZ_DEGER) break; }
  const uygula = (kutu, f) => { if (f) filtreler[i] = f; else delete filtreler[i]; kutu.classList.toggle("dolu", !!f); sayfaNo = 0; suz(); satirlariYaz(); };
  if (farkli.size <= 1) return null;
  if (farkli.size <= AZ_DEGER && (k.tip !== "sayi" || k.ad === "saat")) {
    const degerler = [...farkli].sort((a, b) => (typeof a === "number" ? a - b : siralayici.compare(a ?? "", b ?? "")));
    const s = el("select", { ariaLabel: `${k.baslik} filtresi` }, el("option", { value: "" }, "Hepsi"), degerler.map((d, j) => el("option", { value: j }, goster(d, k) || "boş")));
    s.onchange = () => { const d = degerler[s.value]; uygula(s, s.value === "" ? null : v => v === d); };
    return s;
  }
  if (k.tip === "gun") {
    const g = el("input", { type: "date", ariaLabel: `${k.baslik} filtresi` });
    g.onchange = () => uygula(g, g.value ? v => v === g.value : null);
    return g;
  }
  const g = el("input", { type: "text", placeholder: k.tip === "sayi" ? "örneğin >1000" : "ara", ariaLabel: `${k.baslik} filtresi` });
  let bekle;
  g.oninput = () => {
    clearTimeout(bekle);
    bekle = setTimeout(() => {
      const m = g.value.trim();
      if (!m) { uygula(g, null); return; }
      if (k.tip !== "sayi") { const a = sade(m); uygula(g, v => v !== null && sade(v).includes(a)); return; }
      const p = m.replaceAll(".", "").replace(",", ".").match(/^(>=|<=|>|<)?\s*(-?[\d.]+)$/);
      if (!p) return;
      const n = Number(p[2]);
      uygula(g, { ">": v => v > n, "<": v => v < n, ">=": v => v >= n, "<=": v => v <= n }[p[1]] || (v => v === n));
    }, 250);
  };
  return g;
}

function satirlariYaz() {
  const son = Math.max(1, Math.ceil(gorunen.length / SAYFA)), k = acik.kolonlar, $ = x => document.getElementById(x);
  $("satirlar").replaceChildren(...(gorunen.length ? gorunen.slice(sayfaNo * SAYFA, (sayfaNo + 1) * SAYFA).map(s => el("tr", {}, s.map((d, i) => el("td", { className: k[i].tip === "sayi" ? "sag" : "" }, goster(d, k[i])))))
    : [el("tr", {}, el("td", { colSpan: k.length }, "Bu filtreye uyan satır yok."))]));
  $("durum").textContent = `${sayi(gorunen.length)} satır${Object.keys(filtreler).length ? " filtreye uyuyor" : ""}`;
  $("no").textContent = `${sayi(sayfaNo + 1)} / ${sayi(son)}`;
  $("geri").disabled = sayfaNo === 0;
  $("ileri").disabled = sayfaNo + 1 >= son;
}

/* ---------- Veri setinin sayfası ---------- */

async function setAc(set, hat) {
  const no = ++istek, buyuk = set.ad === "hatlarin_saatlik_yolculugu", kutu = document.getElementById("set");
  acik = set; veri = null; filtreler = {}; sira = null; sayfaNo = 0;
  if (buyuk) hat ||= "M2";
  for (const b of document.querySelectorAll("#liste button")) b.setAttribute("aria-pressed", b.dataset.ad === set.ad);
  const csv = el("button", { className: "dugme", type: "button", disabled: true }, "Excel için indir (CSV)"), tablo = el("div", {}, el("p", { style: "margin-top: 26px" }, "Satırlar okunuyor..."));
  const arama = el("div", { id: "hat-arama" }), kayit = buyuk && hatlar.find(h => h.k === hat || (h.k === "METROBUS" && hat === "34"));
  kutu.replaceChildren(el("h2", {}, set.baslik), el("p", { style: "margin-top: 10px" }, set.aciklama),
    el("p", { className: "kucuk", style: "margin-top: 8px" }, `${set.donem}. ${sayi(set.satir)} satır, ${sayi(set.boyut / 1e6, 1) === "0" ? `${sayi(set.boyut / 1e3)} KB` : `${sayi(set.boyut / 1e6, 1)} MB`}.`),
    el("div", { className: "indir" }, csv, el("a", { className: "dugme ikinci", href: `veri/${set.ad}.parquet`, download: "" }, "Bütün dosyayı indir (Parquet)")),
    ...(buyuk ? [el("div", { className: "hat-sec" }, el("p", { style: "font-weight: 700; margin-bottom: 8px" }, "Gösterilen hat: ", hatKodu(kayit), " ", kayit.g), arama)] : []),
    tablo,
    el("h3", { style: "margin-top: 34px" }, "Kolonlar"),
    el("dl", { className: "kolonlar" }, set.kolonlar.flatMap(k => [el("dt", {}, k.baslik), el("dd", {}, `${k.aciklama}. `, el("code", {}, k.ad))])),
    el("p", { className: "kucuk", style: "margin-top: 18px" }, "Platformdaki tablo: ", el("code", {}, set.tablo), ". ", el("a", { href: `nasil.html#tablo-${set.tablo.split(",")[0]}` }, "Nasıl üretildiğine bakın")));
  if (buyuk) hatArama(arama, hatlar, h => setAc(set, h.k === "METROBUS" ? "34" : h.k), "Başka bir hat arayın");
  let satirlar;
  try { satirlar = await oku(set, buyuk ? hat : null); } catch (hata) { if (no === istek) tablo.replaceChildren(el("p", {}, `Dosya okunamadı: ${hata.message}`)); return; }
  if (no !== istek) return;
  veri = satirlar;
  suz();
  const basliklar = set.kolonlar.map((k, i) => {
    const b = el("button", { type: "button", title: k.aciklama }, k.baslik), th = el("th", { className: k.tip === "sayi" ? "sag" : "" }, b, filtreKutusu(k, i));
    b.onclick = () => {
      sira = sira?.i !== i ? { i, azalan: true } : sira.azalan ? { i, azalan: false } : null;
      for (const x of tablo.querySelectorAll("th")) x.removeAttribute("aria-sort");
      if (sira) th.setAttribute("aria-sort", sira.azalan ? "descending" : "ascending");
      sayfaNo = 0; suz(); satirlariYaz();
    };
    return th;
  });
  const geri = el("button", { id: "geri", type: "button" }, "Önceki"), ileri = el("button", { id: "ileri", type: "button" }, "Sonraki");
  geri.onclick = () => { sayfaNo--; satirlariYaz(); };
  ileri.onclick = () => { sayfaNo++; satirlariYaz(); };
  tablo.replaceChildren(el("div", { className: "cubuk" }, el("b", { id: "durum", role: "status" }), el("span", { className: "sona" }, geri, el("span", { id: "no", className: "soluk" }), ileri)),
    el("div", { className: "tablo" }, el("table", {}, el("thead", {}, el("tr", {}, basliklar)), el("tbody", { id: "satirlar" }))));
  satirlariYaz();
  csv.disabled = false;
  csv.onclick = csvIndir;
}

// Noktalı virgül ve ondalık virgülle yazılır; Türkçe Excel dosyayı doğrudan açar. Filtrelenmiş satırlar iner.
function csvIndir() {
  const hucre = (d, k) => { const m = d === null || d === undefined ? "" : k.tip === "gun" ? goster(d, k) : typeof d === "number" ? String(d).replace(".", ",") : String(d); return /[;"\n]/.test(m) ? `"${m.replaceAll('"', '""')}"` : m; };
  const metin = "\ufeff" + [acik.kolonlar.map(k => k.baslik).join(";"), ...gorunen.map(s => s.map((d, i) => hucre(d, acik.kolonlar[i])).join(";"))].join("\r\n");
  const a = el("a", { href: URL.createObjectURL(new Blob([metin], { type: "text/csv" })), download: `${acik.ad}.csv` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}

document.addEventListener("DOMContentLoaded", async () => {
  [setler, hatlar] = await Promise.all([yukle("setler"), yukle("hatlar")]);
  document.getElementById("liste").append(...setler.map(s => {
    const b = el("button", { type: "button" }, s.baslik, el("small", {}, `${s.donem}, ${sayi(s.satir)} satır`));
    b.dataset.ad = s.ad;
    b.onclick = () => { location.hash = s.ad; };
    return b;
  }));
  const ac = () => setAc(setler.find(s => s.ad === location.hash.slice(1)) || setler[0]);
  addEventListener("hashchange", ac);
  ac();
});
