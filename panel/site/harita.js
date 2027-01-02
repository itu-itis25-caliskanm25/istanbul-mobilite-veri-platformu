// Trafik haritası: 2.463 ölçüm noktası, günün 24 saati. Veri: veri/harita.json (araç sayısı) ve veri/harita_hiz.json (hız).
"use strict";

const YERLER = [    // haritada yolu bulmak için bilinen yerler: ad, enlem, boylam, önem (1: her zaman, 2: geniş haritada)
  ["Taksim", 41.037, 28.985, 1], ["Kadıköy", 40.990, 29.029, 1], ["Bakırköy", 40.980, 28.872, 1], ["İstanbul Havalimanı", 41.261, 28.742, 1], ["Silivri", 41.074, 28.246, 1],
  ["Pendik", 40.877, 29.235, 1], ["Sarıyer", 41.167, 29.050, 2], ["Beylikdüzü", 41.001, 28.642, 2], ["Ataşehir", 40.993, 29.124, 2], ["Sabiha Gökçen", 40.899, 29.309, 2],
  ["Çatalca", 41.144, 28.461, 2], ["Şile", 41.175, 29.612, 1], ["Yavuz Sultan Selim Köprüsü", 41.203, 29.112, 2], ["Üsküdar", 41.026, 29.016, 2]];
const TONLAR = { arac: ["#dbe7fa", "#b9d2f6", "#8db6f0", "#5e97e8", "#3478dc", "#1d57b4", "#123c84", "#0a2350"],
                 hiz: ["#6b1f05", "#9c3208", "#cf4a12", "#ee6d31", "#f59a6b", "#f9c0a0", "#fbdccb", "#fdeee5"] };

// secenek: { kumanda: düğme ve kaydırıcı, oynat: açılınca bir tur, secince: noktaya tıklanınca, genis: bütün yer adları }
async function trafikHaritasi(kutu, secenek = {}) {
  const veri = { ...(await yukle("harita")) }, n = veri.nokta.length;
  const durum = { saat: secenek.saat ?? 8, gun: "ici", olcu: "arac", secili: -1 };
  const enler = veri.nokta.map(p => p[0]), boylar = veri.nokta.map(p => p[1]);
  const [ya, yb, xa, xb] = [Math.min(...enler), Math.max(...enler), Math.min(...boylar), Math.max(...boylar)];
  const esikler = {};
  const esikHesapla = olcu => {    // renk sınırları bütün saatlerden çıkar: gece açık, sabah koyu görünür
    const hepsi = [...veri[olcu].ici, ...veri[olcu].sonu].filter(v => v !== null).sort((a, b) => a - b);
    esikler[olcu] = TONLAR[olcu].slice(1).map((_, i) => hepsi[Math.floor(hepsi.length * (i + 1) / TONLAR[olcu].length)]);
  };
  esikHesapla("arac");
  const tonu = v => { const e = esikler[durum.olcu], i = e.findIndex(x => v < x); return i < 0 ? e.length : i; };

  const tuval = el("canvas", { role: "img", ariaLabel: "İstanbul haritası: ölçüm noktalarında seçilen saatin trafiği" });
  const ipucu = el("div", { className: "harita-ipucu", hidden: true }), saatYazisi = el("output", { className: "harita-saat" });
  const oynat = el("button", { className: "dugme", type: "button" }, "Günü oynat");
  const kaydirici = el("input", { type: "range", min: 0, max: 23, value: durum.saat, ariaLabel: "Günün saati" });
  const aciklama = el("div", { className: "harita-aciklama" });
  kutu.classList.add("harita");
  kutu.replaceChildren(el("div", { className: "harita-cizim" }, tuval, saatYazisi, ipucu), el("div", { className: "harita-kumanda" }, oynat, kaydirici), aciklama);

  const c = tuval.getContext("2d");
  let en = 0, boy = 0, r = 3, sayac = null;
  const yer = (enlem, boylam) => [r + 6 + (boylam - xa) / (xb - xa) * (en - 2 * r - 12), boy - r - 8 - (enlem - ya) / (yb - ya) * (boy - 2 * r - 16)];
  const deger = i => veri[durum.olcu][durum.gun][i * 24 + durum.saat];

  function ciz() {
    kaydirici.value = durum.saat;
    saatYazisi.textContent = saat(durum.saat);
    aciklama.replaceChildren(...(durum.olcu === "arac" ? ["sakin", el("i", { style: `background:linear-gradient(90deg,${TONLAR.arac.join(",")})` }), "yoğun"]
      : ["yavaş", el("i", { style: `background:linear-gradient(90deg,${TONLAR.hiz.join(",")})` }), "hızlı"]),
      el("span", {}, `${sayi(n)} nokta, olağan bir ${durum.gun === "ici" ? "hafta içi" : "hafta sonu"} günü, 2024`));
    c.clearRect(0, 0, en, boy);
    const sirali = veri.nokta.map((_, i) => [i, deger(i)]).filter(x => x[1] !== null).sort((a, b) => (durum.olcu === "arac" ? a[1] - b[1] : b[1] - a[1]));
    for (const [i, v] of sirali) {
      const [x, y] = yer(...veri.nokta[i]);
      c.fillStyle = TONLAR[durum.olcu][tonu(v)];
      c.beginPath(); c.arc(x, y, r, 0, 7); c.fill();
    }
    c.font = `700 ${en < 560 ? 11 : 13}px Figtree, "Segoe UI", sans-serif`;
    c.lineJoin = "round"; c.lineWidth = 5; c.strokeStyle = "rgba(255,255,255,.94)"; c.fillStyle = "#10162e";
    const dolu = [];    // üst üste binen yer adlarından önce geleni yazılır
    for (const [ad, enlem, boylam, onem] of [...YERLER].sort((a, b) => a[3] - b[3])) {
      if (onem > (en > 700 ? 2 : 1)) continue;
      const [x, y] = yer(enlem, boylam), w = c.measureText(ad).width, sol = Math.min(Math.max(2, x - w / 2), en - w - 2);
      if (dolu.some(d => sol < d[0] + d[2] + 6 && d[0] < sol + w + 6 && Math.abs(d[1] - y) < 17)) continue;
      dolu.push([sol, y, w]);
      c.strokeText(ad, sol, y - 8); c.fillText(ad, sol, y - 8);
    }
    if (durum.secili >= 0) {
      const [x, y] = yer(...veri.nokta[durum.secili]);
      for (const [renk, kalin] of [["#fff", 7], ["#ee5a24", 3.5]]) { c.strokeStyle = renk; c.lineWidth = kalin; c.beginPath(); c.arc(x, y, r + 6, 0, 7); c.stroke(); }
    }
  }
  function olc() {
    en = tuval.parentElement.clientWidth;
    if (!en) return;
    r = Math.max(1.5, en / 300);
    boy = Math.round(en * (yb - ya) / ((xb - xa) * 0.755)) + 16;    // İstanbul'un enleminde bir boylam derecesi, enlem derecesinin 0,755'i kadardır
    const k = devicePixelRatio || 1;
    tuval.width = en * k; tuval.height = boy * k; tuval.style.height = `${boy}px`;
    c.setTransform(k, 0, 0, k, 0, 0);
    ciz();
  }
  new ResizeObserver(olc).observe(tuval.parentElement);
  document.fonts?.ready.then(ciz);

  const dur = () => { clearInterval(sayac); sayac = null; oynat.textContent = "Günü oynat"; };
  const basla = (tur = Infinity) => {
    let adim = 0;
    oynat.textContent = "Durdur";
    sayac = setInterval(() => {
      if (!kutu.isConnected || ++adim > tur) { dur(); return; }
      durum.saat = (durum.saat + 1) % 24;
      ciz();
    }, 650);
  };
  oynat.onclick = () => (sayac ? dur() : basla());
  kaydirici.oninput = () => { dur(); durum.saat = Number(kaydirici.value); ciz(); };

  const enYakin = o => {
    let bulunan = -1, uzak = 196;
    for (let i = 0; i < n; i++) { const [x, y] = yer(...veri.nokta[i]), d = (x - o.offsetX) ** 2 + (y - o.offsetY) ** 2; if (d < uzak) { uzak = d; bulunan = i; } }
    return bulunan;
  };
  tuval.onpointermove = o => {
    const i = enYakin(o), v = i < 0 ? null : deger(i);
    ipucu.hidden = v === null;
    tuval.style.cursor = v !== null && secenek.secince ? "pointer" : "default";
    if (v === null) return;
    const [x, y] = yer(...veri.nokta[i]);
    ipucu.textContent = durum.olcu === "arac" ? `${saat(durum.saat)}: ${sayi(v)} araç` : `${saat(durum.saat)}: ${sayi(v)} km/sa`;
    ipucu.style.left = `${Math.max(0, Math.min(x + 12, en - ipucu.offsetWidth))}px`;
    ipucu.style.top = `${Math.max(0, y - 44)}px`;
  };
  tuval.onpointerleave = () => { ipucu.hidden = true; };
  tuval.onclick = o => { const i = enYakin(o); if (i >= 0 && secenek.secince) { durum.secili = i; ciz(); secenek.secince(i, veri); } };
  if (secenek.sec) {    // açılışta seçili gelen nokta: verilen yere en yakın olan
    let uzak = 9;
    veri.nokta.forEach(([e, b], i) => { const d = Math.hypot(e - secenek.sec[0], (b - secenek.sec[1]) * 0.755); if (d < uzak) { uzak = d; durum.secili = i; } });
    secenek.secince?.(durum.secili, veri);
  }
  if (secenek.oynat && !matchMedia("(prefers-reduced-motion: reduce)").matches) basla(24);

  return {
    veri,
    async ayarla(yeni) {
      if (yeni.olcu === "hiz" && !veri.hiz) { veri.hiz = await yukle("harita_hiz"); esikHesapla("hiz"); }
      Object.assign(durum, yeni);
      ciz();
    },
  };
}
