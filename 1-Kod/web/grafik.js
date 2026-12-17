// grafik.js - Dış kütüphane olmadan SVG çizgi ve çubuk grafikleri (çevrimdışı çalışır).
"use strict";
const SVGNS = "http://www.w3.org/2000/svg";
const sayiTR = (x, k = 0) => (x === null || x === undefined || isNaN(x)) ? "–" :
  Number(x).toLocaleString("tr-TR", { minimumFractionDigits: k, maximumFractionDigits: k });

function el(ad, oz = {}, metin) {
  const e = document.createElementNS(SVGNS, ad);
  for (const [k, v] of Object.entries(oz)) e.setAttribute(k, v);
  if (metin !== undefined) e.textContent = metin;
  return e;
}

// Eksen için "güzel" üst sınır ve aralık
function guzelOlcek(max, adim = 5) {
  if (!(max > 0)) max = 1;
  const ham = max / adim, us = Math.pow(10, Math.floor(Math.log10(ham)));
  const k = [1, 2, 2.5, 5, 10].find((c) => c * us >= ham) * us;
  return { ust: Math.ceil(max / k) * k, aralik: k };
}

function cerceve(kap, g, y) {
  kap.innerHTML = "";
  const svg = el("svg", { viewBox: `0 0 ${g} ${y}`, role: "img" });
  kap.appendChild(svg);
  return svg;
}

function lejant(svg, seriler, x, y) {
  let cx = x;
  for (const s of seriler) {
    svg.appendChild(el("rect", { x: cx, y: y - 9, width: 12, height: 12, rx: 2, fill: s.renk }));
    const t = el("text", { x: cx + 17, y: y + 1, "font-size": 12, fill: "#2D3748" }, s.ad);
    svg.appendChild(t);
    cx += 34 + s.ad.length * 7.2;
  }
}

/** Çizgi grafiği. x: sayılar ya da etiketler; kategorik=true ise eşit aralıklı. */
function cizgi(kap, o) {
  const G = 620, Y = 300, sol = 62, sag = 16, ust = 14, alt = 62;
  const svg = cerceve(kap, G, Y);
  const W = G - sol - sag, H = Y - ust - alt;
  const tum = o.seriler.flatMap((s) => s.y).filter((v) => v !== null && !isNaN(v));
  const { ust: yUst, aralik } = o.yMax ? { ust: o.yMax, aralik: o.yAralik || o.yMax / 5 } : guzelOlcek(Math.max(...tum, 0));
  const n = o.x.length;
  const xKonum = o.kategorik
    ? (i) => sol + (n === 1 ? W / 2 : (i * W) / (n - 1))
    : (() => { const a = Math.min(...o.x), b = Math.max(...o.x); return (i) => sol + ((o.x[i] - a) / (b - a || 1)) * W; })();
  const yKonum = (v) => ust + H - (v / yUst) * H;
  for (let v = 0; v <= yUst + 1e-9; v += aralik) {
    svg.appendChild(el("line", { x1: sol, x2: sol + W, y1: yKonum(v), y2: yKonum(v), stroke: "#D9DEE6", "stroke-width": 1 }));
    svg.appendChild(el("text", { x: sol - 6, y: yKonum(v) + 4, "text-anchor": "end", "font-size": 11, fill: "#4A5568" }, sayiTR(v)));
  }
  const etiketAdim = Math.max(1, Math.ceil(n / (o.enCokEtiket || 10)));
  o.x.forEach((xv, i) => {
    if (i % etiketAdim) return;
    svg.appendChild(el("text", { x: xKonum(i), y: ust + H + 16, "text-anchor": "middle", "font-size": 11, fill: "#4A5568" },
      o.xBicim ? o.xBicim(xv) : xv));
  });
  if (o.xBaslik) svg.appendChild(el("text", { x: sol + W / 2, y: ust + H + 34, "text-anchor": "middle", "font-size": 12, fill: "#4A5568" }, o.xBaslik));
  if (o.yBaslik) svg.appendChild(el("text", { x: 14, y: ust + H / 2, transform: `rotate(-90 14 ${ust + H / 2})`, "text-anchor": "middle", "font-size": 12, fill: "#4A5568" }, o.yBaslik));
  for (const s of o.seriler) {
    const nok = s.y.map((v, i) => (v === null || isNaN(v)) ? null : [xKonum(i), yKonum(v)]).filter(Boolean);
    if (!nok.length) continue;
    svg.appendChild(el("polyline", { points: nok.map((p) => p.join(",")).join(" "), fill: "none", stroke: s.renk,
      "stroke-width": s.kalin || 2.5, "stroke-dasharray": s.kesik ? "6 4" : "none", "stroke-linejoin": "round" }));
    if (!o.noktasiz) for (const [px, py] of nok) svg.appendChild(el("circle", { cx: px, cy: py, r: 4, fill: s.renk }));
  }
  lejant(svg, o.seriler, sol, Y - 8);
}

/** Gruplu çubuk grafiği. yatay=true ise çubuklar yatay çizilir. */
function cubuk(kap, o) {
  const yatay = !!o.yatay;
  const G = 620, Y = o.yukseklik || 300;
  const sol = yatay ? (o.solBosluk || 190) : 62, sag = 40, ust = 12, alt = yatay ? 40 : 62;
  const svg = cerceve(kap, G, Y);
  const W = G - sol - sag, H = Y - ust - alt;
  const tum = o.seriler.flatMap((s) => s.y).filter((v) => !isNaN(v));
  const { ust: dUst, aralik } = o.yMax ? { ust: o.yMax, aralik: o.yAralik || o.yMax / 5 } : guzelOlcek(Math.max(...tum, 0));
  const nk = o.kategoriler.length, ns = o.seriler.length;
  const uzun = yatay ? W : H, kisa = yatay ? H : W;
  const grup = kisa / nk, cub = (grup * 0.72) / ns;
  const deger = (v) => (v / dUst) * uzun;
  for (let v = 0; v <= dUst + 1e-9; v += aralik) {
    const p = yatay ? sol + deger(v) : ust + H - deger(v);
    svg.appendChild(yatay
      ? el("line", { x1: p, x2: p, y1: ust, y2: ust + H, stroke: "#D9DEE6" })
      : el("line", { x1: sol, x2: sol + W, y1: p, y2: p, stroke: "#D9DEE6" }));
    svg.appendChild(yatay
      ? el("text", { x: p, y: ust + H + 15, "text-anchor": "middle", "font-size": 11, fill: "#4A5568" }, sayiTR(v))
      : el("text", { x: sol - 6, y: p + 4, "text-anchor": "end", "font-size": 11, fill: "#4A5568" }, sayiTR(v)));
  }
  o.kategoriler.forEach((k, i) => {
    const merkez = (yatay ? ust : sol) + grup * i + grup / 2;
    svg.appendChild(yatay
      ? el("text", { x: sol - 8, y: merkez + 4, "text-anchor": "end", "font-size": 11.5, fill: "#2D3748" }, k)
      : el("text", { x: merkez, y: ust + H + 16, "text-anchor": "middle", "font-size": 11.5, fill: "#2D3748" }, k));
    o.seriler.forEach((s, j) => {
      const v = s.y[i]; if (v === null || isNaN(v)) return;
      const bas = merkez - (cub * ns) / 2 + j * cub, uz = Math.max(deger(v), 0.5);
      svg.appendChild(yatay
        ? el("rect", { x: sol, y: bas, width: uz, height: cub - 2, fill: s.renk, rx: 2 })
        : el("rect", { x: bas, y: ust + H - uz, width: cub - 2, height: uz, fill: s.renk, rx: 2 }));
      if (o.deger !== false) {
        const yazi = o.degerBicim ? o.degerBicim(v) : sayiTR(v);
        svg.appendChild(yatay
          ? el("text", { x: sol + uz + 4, y: bas + cub / 2 + 3, "font-size": 10.5, fill: "#2D3748" }, yazi)
          : el("text", { x: bas + (cub - 2) / 2, y: ust + H - uz - 4, "text-anchor": "middle", "font-size": 10.5, fill: "#2D3748" }, yazi));
      }
    });
  });
  if (o.yBaslik && !yatay) svg.appendChild(el("text", { x: 14, y: ust + H / 2, transform: `rotate(-90 14 ${ust + H / 2})`, "text-anchor": "middle", "font-size": 12, fill: "#4A5568" }, o.yBaslik));
  if (ns > 1 || o.lejant) lejant(svg, o.seriler, yatay ? sol : sol, Y - 8);
}
