// Nasıl Yapıldı sayfası: sayılar veri/teknik.json dosyasından gelir, mimari haritası tablolardan kendiliğinden çizilir.
"use strict";

const SUTUNLAR = [["kaynak", "Kaynak", ""], ["bronze", "Bronze", "geldiği gibi"], ["silver", "Silver", "temizlenmiş"], ["gold", "Gold", "sorulara hazır"], ["panel", "Kullanım", ""]];
const YOLLAR = {
  aylik: ["Aylık dosyalar", RENK.rayli, "Paneldeki bütün sayıların geldiği yol. Yeni ay, eski aylara dokunulmadan eklenir."],
  gece: ["Gece akışı", RENK.karayolu, "Airflow her gece bir günün verisini alır, denetler, raporu yeniler ve paneli yeniden yazar. İBB API'sinin kaydedilmiş yanıtlarıyla yedi gece çalıştırıldı."],
  akis: ["Olay akışı", RENK.deniz, "Turnike olayları dosya beklemeden, geldikçe işlenir. Olaylar sentetik: gerçek saatlik sayılardan üretildi, panelin sayılarına karışmaz."],
};
const acikYollar = t => Object.entries(YOLLAR).filter(([y]) => t.tablolar.some(x => x.yol === y));    // tablosu olmayan yol gösterilmez
const boyut = b => (b >= 1e6 ? `${sayi(b / 1e6)} MB` : `${sayi(Math.max(1, b / 1e3))} KB`);
const kutu = kimlik => document.getElementById(kimlik);

/* ---------- Üst bölüm ---------- */

function sayilar(t) {
  const satir = t.ham.yolculuk + t.ham.trafik, gecen = t.testler.filter(x => x.gecti).length;
  const metin = { dosya: t.ham.dosya, excel: sayi(satir / 1048576), yazim: t.adlar.yazim, istasyon: t.adlar.istasyon, test: t.testler.length, yol: ["", "bir", "iki", "üç"][acikYollar(t).length] };
  for (const s of document.querySelectorAll("[data-sayi]")) s.textContent = metin[s.dataset.sayi];
  kutu("olcek").append(...[[`${sayi(satir / 1e6)} milyon`, `satır ham kayıt, ${t.ham.dosya} dosyada`], [sayi(t.tablolar.length), "tablo, ham kayıttan panele kadar"],
    [`${gecen} / ${t.testler.length}`, `denetim geçti, ${tarih(t.aktarim, true)}`], [`${sayi(t.sure)} saniye`, "bütün panelin yeniden hesaplanması"]].map(([d, a]) => el("div", {}, el("dt", {}, d), el("dd", {}, a))));
  kutu("ham").append(...[["Bir Excel sayfasının sınırı", 1048576, RENK.gri], ["Trafik ölçümleri", t.ham.trafik, RENK.karayolu], ["Toplu ulaşım kayıtları", t.ham.yolculuk, RENK.rayli]]
    .map(([ad, n, renk]) => el("li", {}, el("div", {}, el("span", {}, ad), el("b", {}, `${sayi(n / 1e6)} milyon satır`)), el("i", { style: `width: ${100 * n / t.ham.yolculuk}%; background: ${renk}` }))));
  const satirlar = (kimlik, liste) => kutu(kimlik).append(...liste.map(([ad, deger, sonuc]) => el("div", { className: sonuc ? "sonuc" : "" }, el("dt", {}, ad), el("dd", {}, deger))));
  satirlar("hesap", [["Dosyalarda yazan yolculuk", sayi(t.toplam.dosyada)], ["İki kez bulunan üç günün ikinci kopyası", `−${sayi(t.toplam.kopya)}`], ["Panelde gösterilen yolculuk", sayi(t.toplam.panelde), true]]);
  satirlar("yayin", [["Bütün panelin yeniden hesaplanması", `${sayi(t.sure)} saniye`], ["İndirilebilen veri seti", sayi(t.setler)], ["Sürekli çalışan sunucu", "0"]]);
}

function denetimler(t) {
  const gecen = f => { const l = t.testler.filter(f); return l.every(x => x.gecti) ? `${l.length} denetim geçti` : "geçmeyen denetim var"; };
  const ozel = ["yolculuk_kaybolmadi", "tekrar_gun_yok", "bozuk_harf_yok"], esit = (a, b) => `${sayi(a)} ${a === b ? "=" : "≠"} ${sayi(b)}`;
  kutu("denetim-satirlari").append(...[
    ["Toplam yolculuk", "Temizlik sırasında kaybolan ya da iki kez sayılan yolculuk. Dosyalardaki toplam ile paneldeki toplam ay ay karşılaştırılır.", esit(t.toplam.dosyada - t.toplam.kopya, t.toplam.panelde)],
    ["İki yol, tek sonuç", `Gece akışı ile aylık dosya aynı ${t.gece.gun} günü ayrı ayrı sayar; iki sonuç eşit olmalı.`, esit(t.gece.gece, t.gece.aylik)],
    ["Tekrar eden gün", "Bir günün iki kez yüklenmesi. Bir gün, önceki ve sonraki haftanın aynı gününden yüzde 60 fazlaysa denetim geçmez.", "3 gün teke indirildi, denetim geçti"],
    ["Bozuk harf", "Karakter kodlaması bozulmuş hat adı: 11ÜS yerine 11ÃœS gibi.", "37 ad onarıldı, denetim geçti"],
    ["Boş ve tanınmayan değer", "Hattı ya da günü boş satır, listede olmayan hat, takvimde olmayan gün, 0-23 dışında saat.", gecen(x => !ozel.includes(x.ad))],
    ["Eksik sayfa", "Gece gelen satır sayısının, API'nin bildirdiği toplamdan az olması.", "Tutmazsa akış durur, rapor eksik veriyle kurulmaz"],
  ].map(s => el("tr", {}, s.map(h => el("td", {}, h)))));
}

/* ---------- Mimari haritası ---------- */

function dugumler(t) {
  const d = new Map();
  for (const x of t.tablolar) d.set(x.ad, { ...x, sutun: x.katman, alt: `${sayi(x.satir)} satır` });
  for (const [ad, k] of Object.entries(t.kaynaklar)) if (t.tablolar.some(x => x.ust.includes(ad))) d.set(ad, { ad, sutun: "kaynak", baslik: ad, alt: k.aciklama, ust: [], yol: k.yol });
  for (const [ad, k] of Object.entries(t.panel)) if (k.ust.some(u => d.has(u))) d.set(`panel:${ad}`, { ad: `panel:${ad}`, sutun: "panel", baslik: ad, alt: k.aciklama, ust: k.ust, yol: k.yol });
  for (const x of d.values()) x.ust = x.ust.filter(u => d.has(u));
  return d;
}

// Bir katmanı atlayan bağ, aradaki sütunda kendine ayrılan boşluktan (geçit) geçer. Her sütun, beslendiği düğümlerin sırasına göre dizilir.
function yerlestir(d) {
  const no = Object.fromEntries(SUTUNLAR.map(([s], i) => [s, i])), sutunlar = SUTUNLAR.map(([s]) => [...d.values()].filter(x => x.sutun === s));
  const yolSirasi = Object.keys(YOLLAR), baglar = [], onceki = new Map([...d.values()].map(x => [x.ad, []]));
  for (const x of d.values()) for (const u of x.ust) {
    const duraklar = [u];
    for (let c = no[d.get(u).sutun] + 1; c < no[x.sutun]; c++) {
      const g = `gecit:${u}:${c}`;
      if (!onceki.has(g)) { onceki.set(g, [duraklar.at(-1)]); sutunlar[c].push({ ad: g, gecit: true, ust: [], yol: d.get(u).yol }); }
      duraklar.push(g);
    }
    if (d.get(u).sutun !== x.sutun) onceki.get(x.ad).push(duraklar.at(-1));
    baglar.push({ nereden: u, nereye: x.ad, duraklar: [...duraklar, x.ad], yol: x.yol });
  }
  const yer = new Map();
  for (const liste of sutunlar) {
    const sira = new Map(liste.map((x, i) => { const o = onceki.get(x.ad); return [x, 10 * yolSirasi.indexOf(x.yol) + (o.length ? o.reduce((a, u) => a + yer.get(u), 0) / o.length : i / 100)]; }));
    liste.sort((a, b) => sira.get(a) - sira.get(b));
    for (const x of [...liste]) {    // aynı katmandaki bir tablodan beslenen tablo, onun hemen altına
      const komsu = x.ust.filter(u => d.get(u).sutun === x.sutun);
      if (!komsu.length) continue;
      liste.splice(liste.indexOf(x), 1);
      liste.splice(Math.max(...komsu.map(u => liste.indexOf(d.get(u)))) + 1, 0, x);
    }
    liste.forEach((x, i) => yer.set(x.ad, (i + 0.5) / liste.length));
  }
  return { sutunlar, baglar };
}

function mimari(t) {
  const d = dugumler(t), { sutunlar, baglar } = yerlestir(d), harita = kutu("harita"), ayrinti = kutu("ayrinti"), kutular = new Map(), dar = matchMedia("(max-width: 1000px)");
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("aria-hidden", "true");
  harita.append(svg);
  let secili = null;

  SUTUNLAR.forEach(([s, ad, anlam], c) => {
    const dizi = el("div", { className: "dizi" });
    for (const x of sutunlar[c]) {
      if (x.gecit) { kutular.set(x.ad, dizi.appendChild(el("div", { className: "gecit" }))); continue; }
      const tablo = !["kaynak", "panel"].includes(s), kaynagi = x.ust.length > 0 && el("small", { className: "nereden" }, `Kaynağı: ${x.ust.map(u => d.get(u).baslik).join(", ")}`);
      const k = el(tablo ? "button" : "div", { className: `dugum ${tablo ? "" : `uc ${s}`}` }, el("b", {}, x.baslik), el("small", {}, x.alt), kaynagi);
      if (tablo) { k.type = "button"; k.setAttribute("aria-pressed", "false"); k.onclick = () => sec(secili === x.ad ? null : x.ad, true); }
      kutular.set(x.ad, dizi.appendChild(k));
    }
    harita.append(el("div", { className: "sutun" }, el("h3", {}, ad, anlam && el("small", {}, anlam)), dizi));
  });
  for (const b of baglar) {
    b.cizgi = document.createElementNS("http://www.w3.org/2000/svg", "path");
    b.cizgi.style.stroke = YOLLAR[b.yol][1];
    svg.append(b.cizgi);
  }
  const ciz = () => {
    const h = harita.getBoundingClientRect(), yer = ad => { const k = kutular.get(ad).getBoundingClientRect(); return { sol: k.left - h.left, sag: k.right - h.left, orta: k.top + k.height / 2 - h.top }; };
    for (const b of baglar) {
      const [ilk, ...kalan] = b.duraklar.map(yer);
      let yol = `M${ilk.sag},${ilk.orta}`, a = ilk;
      for (const c of kalan) {
        const ayni = Math.abs(a.sol - c.sol) < 5, k = ayni ? 24 : (c.sol - a.sag) / 2;
        yol += ayni ? ` C${a.sag + k},${a.orta} ${c.sag + k},${c.orta} ${c.sag},${c.orta}` : ` C${a.sag + k},${a.orta} ${c.sol - k},${c.orta} ${c.sol},${c.orta}`;
        if (c !== kalan.at(-1)) yol += ` L${c.sag},${c.orta}`;
        a = c;
      }
      b.cizgi.setAttribute("d", yol);
    }
  };
  new ResizeObserver(ciz).observe(harita);

  // Seçilen tablonun geriye kaynağına, ileriye panele kadar bütün yolu
  function sec(ad, elle = false) {
    secili = ad;
    harita.classList.toggle("secili", elle && ad !== null);
    for (const [n, k] of kutular) k.setAttribute?.("aria-pressed", n === ad);
    if (dar.matches && ad && elle) kutular.get(ad).after(ayrinti); else harita.after(ayrinti);
    if (ad === null) { ayrinti.replaceChildren(el("p", { style: "margin: 0" }, "Bir tabloya tıklayın: ne işe yaradığı, nereden geldiği ve kodu burada açılır.")); return; }
    const yolda = new Set([ad]), isik = new Set();
    const gez = (n, ileri) => { for (const b of baglar.filter(x => (ileri ? x.nereden : x.nereye) === n)) { const s = ileri ? b.nereye : b.nereden; isik.add(b); if (!yolda.has(s)) { yolda.add(s); gez(s, ileri); } } };
    gez(ad, false); gez(ad, true);
    for (const [n, k] of kutular) k.classList.toggle("yolda", yolda.has(n));
    for (const b of baglar) b.cizgi.classList.toggle("yolda", isik.has(b));
    const x = d.get(ad), adlar = l => l.map(u => d.get(u).baslik).join(", ") || "-", bilgi = (a, b) => el("div", {}, el("dt", {}, a), el("dd", {}, b));
    ayrinti.replaceChildren(
      el("div", {}, el("h3", {}, x.baslik), el("code", { className: "soluk" }, `lake.${x.ad}`), el("p", {}, x.aciklama), x.dosya && el("p", {}, "Kodu: ", kod(x.dosya))),
      el("dl", {}, bilgi("Bir satırı", x.tane), bilgi("Boyutu", `${sayi(x.satir)} satır, ${x.kolon} kolon, ${boyut(x.boyut)}`), bilgi("Kuran araç", x.arac),
        bilgi("Kaynağı", x.ust.length ? adlar(x.ust) : "Kodda tanımlı"), bilgi("Beslediği", adlar(baglar.filter(b => b.nereden === ad).map(b => b.nereye))), bilgi("Sürüm sayısı", sayi(x.surum))));
  }
  const ac = kutu("harita-ac");    // yalnızca dar ekranda görünür
  ac.textContent = `${t.tablolar.length} tablonun yolunu aç`;
  ac.onclick = () => { harita.classList.add("acik"); ac.hidden = true; ciz(); };
  const adresten = () => {    // Veri sayfasındaki bağlantı: nasil.html#tablo-gold.hat_saatlik
    const istenen = decodeURIComponent(location.hash).match(/^#tablo-(.+)$/)?.[1];
    if (!d.has(istenen)) return false;
    ac.click();
    sec(istenen, true);
    (dar.matches ? kutular.get(istenen) : kutu("mimari")).scrollIntoView();
    return true;
  };
  addEventListener("hashchange", adresten);
  if (!adresten()) sec(d.has("gold.hat_saatlik") ? "gold.hat_saatlik" : null);
}

const kod = yol => (github ? el("a", { href: `${github}/${yol.includes(".") ? "blob" : "tree"}/main/${yol}` }, el("code", {}, yol)) : el("code", {}, yol));

/* ---------- Hazırlayanın kendi notları: kunye.json ---------- */

async function notlar() {
  const k = await fetch("kunye.json").then(y => (y.ok ? y.json() : {})), bolumler = [["Beni en çok uğraştıran", k.hata], ["Verdiğim bir karar", k.karar]].filter(x => x[1]);
  if (!bolumler.length) return;
  kutu("not-basligi").textContent = `${k.ad} anlatıyor`;
  kutu("not-metni").append(...bolumler.map(([baslik, metin]) => el("div", {}, el("h3", {}, baslik), el("p", {}, metin))));
  kutu("notlar").hidden = false;
}

document.addEventListener("DOMContentLoaded", async () => {
  notlar().catch(() => null);
  const t = await yukle("teknik");
  sayilar(t);
  denetimler(t);
  kutu("spark-isi").textContent = t.tablolar.some(x => x.ad === "gold.kopru_saatlik" && x.arac === "Spark") ? `${sayi(t.ham.trafik / 1e6)} milyon trafik ölçümünü beş köprünün saatlik özetine indirir.` : "Her gece gelen trafik ölçümlerinden beş köprünün raporunu kurar.";
  if (!t.tablolar.some(x => x.arac.includes("Kafka"))) kutu("akis-araci").remove();
  kutu("yollar").append(...acikYollar(t).map(([, [ad, renk, metin]]) => el("li", { style: `--renk: ${renk}` }, el("h3", {}, ad), el("p", {}, metin))));
  kutu("kodlar").append(...t.kod.map(([yol, ad]) => el("li", {}, el("b", {}, ad), kod(yol))));
  mimari(t);
});
