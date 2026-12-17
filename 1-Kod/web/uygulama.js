// uygulama.js - Panelin davranışı: sekmeler, API çağrıları, tablolar ve grafikler.
"use strict";
const RENK = { read: "#2A6FDB", mmap: "#E07B1F", direct: "#3A9E5C" };
const AD = { read: "read()", mmap: "mmap()", direct: "O_DIRECT" };
const DURUM = { soguk: "soğuk", sicak: "sıcak" };
const $ = (s) => document.querySelector(s);
const ort = (a) => a.reduce((x, y) => x + y, 0) / a.length;
const sapma = (a) => { if (a.length < 2) return 0; const m = ort(a); return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / (a.length - 1)); };

async function api(yol, govde) {
  const r = await fetch(yol, govde === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(govde) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.hata || r.statusText);
  return j;
}
function mesaj(kim, metin, tur = "") { const m = $(kim); m.textContent = metin; m.className = "mesaj " + tur; }
async function mesgul(dugmeler, kim, bekle, is) {
  dugmeler.forEach((d) => (d.disabled = true));
  mesaj(kim, bekle);
  try { await is(); } catch (e) { mesaj(kim, "HATA: " + e.message, "hata"); }
  finally { dugmeler.forEach((d) => (d.disabled = false)); }
}

// ---------------- Sekmeler ----------------
document.querySelectorAll(".sekme").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll(".sekme").forEach((x) => x.classList.toggle("etkin", x === b));
  document.querySelectorAll(".bolum").forEach((x) => x.classList.toggle("etkin", x.id === b.dataset.sekme));
  if (b.dataset.sekme === "sonuc" && !sonuclarYuklendi) sonuclariYukle();
}));

// ---------------- 1. Canlı panel ----------------
let DURUM_BILGI = null;
async function durumYukle() {
  const d = await api("/api/durum");
  DURUM_BILGI = d;
  $("#rozetler").innerHTML = [
    [d.root ? "root ✓" : "root değil: sudo ile başlatın", d.root ? "iyi" : "kotu"],
    [d.vmtouch ? "vmtouch ✓" : "vmtouch yok", d.vmtouch ? "iyi" : "kotu"],
    [d.pcbench ? "pcbench ✓" : "pcbench derlenmedi", d.pcbench ? "iyi" : "kotu"],
    ["Linux " + d.cekirdek, ""],
  ].map(([t, c]) => `<span class="rozet ${c}">${t}</span>`).join("");
  const satir = d.dosyalar.map((f) => {
    const y = f.yerlesik ? f.yerlesik.yuzde : 0;
    return `<tr><td>test_${f.boyut}M.bin</td>
      <td>${f.var ? `<div class="cubuk"><div style="width:${y}%"></div></div>` : "<i>dosya yok</i>"}</td>
      <td class="sayi">${f.var && f.yerlesik ? "%" + sayiTR(y, 1) : "–"}</td>
      <td>${f.var ? `<button class="kucuk" data-islem="bosalt" data-boyut="${f.boyut}">Boşalt</button>
                     <button class="kucuk" data-islem="yukle" data-boyut="${f.boyut}">Yükle</button>` : ""}</td></tr>`;
  }).join("");
  $("#dosya_tablo").innerHTML = `<tr><th>Dosya</th><th>Page cache’te</th><th></th><th>vmtouch</th></tr>${satir}`;
  $("#dosya_tablo").querySelectorAll("button").forEach((b) => b.addEventListener("click", () =>
    mesgul([b], "#panel_mesaj", "çalışıyor…", async () => {
      const r = await api("/api/cache", { islem: b.dataset.islem, boyut: +b.dataset.boyut });
      mesaj("#panel_mesaj", `${r.mesaj} → %${sayiTR(r.yerlesik ? r.yerlesik.yuzde : 0, 1)}`, "iyi");
      await durumYukle();
    })));
}
$("#yenile").addEventListener("click", () => durumYukle().catch((e) => mesaj("#panel_mesaj", "HATA: " + e.message, "hata")));
$("#drop").addEventListener("click", () => mesgul([$("#drop")], "#panel_mesaj", "drop_caches…", async () => {
  const r = await api("/api/cache", { islem: "drop" });
  mesaj("#panel_mesaj", r.mesaj, "iyi"); await durumYukle();
}));

const BELLEK = [];
async function bellekOku() {
  try {
    const m = await api("/api/meminfo");
    BELLEK.push(m); if (BELLEK.length > 90) BELLEK.shift();
    $("#bellek_kutular").innerHTML = [
      [m.Cached, "Page cache (Cached)"], [m.MemFree, "Boş bellek"],
      [m["Active(file)"], "Active(file)"], [m["Inactive(file)"], "Inactive(file)"],
    ].map(([v, t]) => `<div class="kutu"><b>${sayiTR(v)} MiB</b><span>${t}</span></div>`).join("");
    const t0 = BELLEK[0].t;
    cizgi($("#bellek_grafik"), {
      x: BELLEK.map((b) => b.t - t0), noktasiz: true, enCokEtiket: 8, xBicim: (v) => sayiTR(v) + " s", yBaslik: "MiB",
      seriler: [{ ad: "Cached (page cache)", renk: RENK.read, y: BELLEK.map((b) => b.Cached) },
                { ad: "Active(file)", renk: RENK.mmap, y: BELLEK.map((b) => b["Active(file)"]), kesik: true },
                { ad: "Inactive(file)", renk: RENK.direct, y: BELLEK.map((b) => b["Inactive(file)"]), kesik: true }],
    });
  } catch (e) { /* sunucu kapandıysa sessiz kal */ }
}
setInterval(bellekOku, 1000);

// ---------------- 2. Canlı ölçüm ----------------
const OTURUM = [];
function olcumCiz() {
  $("#olcum_tablo").innerHTML = `<tr><th>#</th><th>Boyut</th><th>Yöntem</th><th>Önbellek</th><th>Önce cache</th>
    <th>Hız (MiB/s)</th><th>Süre (ms)</th><th>Diskten (MiB)</th><th>minflt</th><th>majflt</th><th>Sonra cache</th></tr>` +
    OTURUM.map((r, i) => `<tr><td>${i + 1}</td><td>${r.boyut} MiB</td><td class="etiket-${r.olcum.yontem}">${AD[r.olcum.yontem]}</td>
      <td>${DURUM[r.durum]}</td><td class="sayi">%${sayiTR(r.once ? r.once.yuzde : NaN, 1)}</td>
      <td class="sayi"><b>${sayiTR(+r.olcum.mbps)}</b></td><td class="sayi">${sayiTR(+r.olcum.sure_s * 1000, 1)}</td>
      <td class="sayi">${sayiTR(+r.olcum.inblock_kb / 1024)}</td><td class="sayi">${sayiTR(+r.olcum.minflt)}</td>
      <td class="sayi">${sayiTR(+r.olcum.majflt)}</td><td class="sayi">%${sayiTR(r.sonra ? r.sonra.yuzde : NaN, 1)}</td></tr>`).join("");
  const kat = ["soguk", "sicak"];
  const seri = ["read", "mmap", "direct"].map((y) => ({ ad: AD[y], renk: RENK[y], y: kat.map((d) => {
    const a = OTURUM.filter((r) => r.olcum.yontem === y && r.durum === d).map((r) => +r.olcum.mbps);
    return a.length ? ort(a) : NaN; }) }));
  if (OTURUM.length) cubuk($("#olcum_grafik"), { kategoriler: ["Soğuk önbellek", "Sıcak önbellek"], seriler: seri, yBaslik: "MiB/s" });
  else $("#olcum_grafik").innerHTML = "<p class='not'>Henüz ölçüm yok.</p>";
}
async function tekOlcum(boyut, yontem, durum) {
  const r = await api("/api/olc", { boyut, yontem, durum });
  OTURUM.push(r); olcumCiz();
  mesaj("#olcum_mesaj", `${r.komut} → ${sayiTR(+r.olcum.mbps)} MiB/s, diskten ${sayiTR(+r.olcum.inblock_kb / 1024)} MiB`, "iyi");
}
const OD = () => [$("#o_tek"), $("#o_hepsi")];
$("#o_tek").addEventListener("click", () => mesgul(OD(), "#olcum_mesaj", "ölçülüyor…", () =>
  tekOlcum(+$("#o_boyut").value, $("#o_yontem").value, $("#o_durum").value).then(durumYukle)));
$("#o_hepsi").addEventListener("click", () => mesgul(OD(), "#olcum_mesaj", "6 koşul ölçülüyor…", async () => {
  for (const d of ["soguk", "sicak"]) for (const y of ["read", "mmap", "direct"]) {
    mesaj("#olcum_mesaj", `${AD[y]} · ${DURUM[d]} ölçülüyor…`);
    await tekOlcum(+$("#o_boyut").value, y, d);
  }
  await durumYukle();
}));
$("#o_temizle").addEventListener("click", () => { OTURUM.length = 0; olcumCiz(); });

// ---------------- 3. Kayıtlı sonuçlar ----------------
let sonuclarYuklendi = false;
async function sonuclariYukle() {
  const S = await api("/api/sonuclar");
  sonuclarYuklendi = true;
  if (!S.olcum.length) { $("#sonuc").insertAdjacentHTML("afterbegin", "<p class='mesaj hata'>sonuclar/olcum.csv yok: önce sudo ./scripts/hepsi.sh</p>"); return; }
  const grup = {};
  for (const r of S.olcum) (grup[`${r.boyut_mb}|${r.yontem}|${r.durum}`] ||= []).push(r);
  const boy = [...new Set(S.olcum.map((r) => +r.boyut_mb))].sort((a, b) => a - b);
  const al = (b, y, d, k) => (grup[`${b}|${y}|${d}`] || []).map((r) => +r[k]);
  for (const d of ["soguk", "sicak"]) cizgi($("#g_" + d), {
    x: boy.map(String), kategorik: true, xBaslik: "Dosya boyutu (MiB)", yBaslik: "MiB/s",
    seriler: ["read", "mmap", "direct"].map((y) => ({ ad: AD[y], renk: RENK[y], y: boy.map((b) => ort(al(b, y, d, "mbps"))) })),
  });
  const bm = boy[boy.length - 1];
  cubuk($("#g_disk"), { kategoriler: ["Soğuk önbellek", "Sıcak önbellek"], yBaslik: "MiB",
    seriler: ["read", "mmap", "direct"].map((y) => ({ ad: AD[y], renk: RENK[y], y: ["soguk", "sicak"].map((d) => ort(al(bm, y, d, "inblock_kb")) / 1024) })) });
  if (S.vmtouch.length) cubuk($("#g_vmt"), { yatay: true, yukseklik: 320, yMax: 100, yAralik: 20, solBosluk: 230,
    kategoriler: S.vmtouch.map((r) => `${r.adim}. ${r.aciklama.replace(/ \(.*\)/, "")}`),
    seriler: [{ ad: "cache’te (%)", renk: RENK.direct, y: S.vmtouch.map((r) => +r.yuzde) }], degerBicim: (v) => "%" + sayiTR(v, 1) });
  if (S.baski.length) {
    cizgi($("#g_baski"), { x: S.baski.map((r) => +r.zaman_s), noktasiz: true, yMax: 100, yAralik: 20, xBaslik: "baskı başlangıcından süre (s)", yBaslik: "%",
      xBicim: (v) => sayiTR(v, 1), enCokEtiket: 9,
      seriler: [{ ad: "A: 2 kez okundu (active)", renk: RENK.read, y: S.baski.map((r) => +r.A_yuzde) },
                { ad: "B: 1 kez okundu (inactive)", renk: RENK.mmap, y: S.baski.map((r) => +r.B_yuzde) }] });
    const o = S.baski_ozet, sy = (k) => o.map((r) => +r[k]).filter((v) => !isNaN(v));
    $("#baski_ozet_k").textContent = `n=${o.length}: B %50 altına ${sayiTR(ort(sy("B_yarilanma_s")), 2)} s, A ${sayiTR(ort(sy("A_yarilanma_s")), 2)} s; ` +
      `A sonda %${sayiTR(ort(sy("A_son_yuzde")), 1)}; OOM toplam ${sy("oom_kill").reduce((a, b) => a + b, 0)}.`;
  }
  if (S.cgroup.length) {
    const c = Object.fromEntries(S.cgroup.map((r) => [`${r.kosul}_${r.okuma}`, +r.mbps_ort]));
    cubuk($("#g_cg"), { kategoriler: ["sınırsız", "memory.max=128M"], yBaslik: "MiB/s",
      seriler: [{ ad: "1. okuma", renk: RENK.read, y: [c.sinirsiz_1, c.sinirli_1] }, { ad: "2. okuma", renk: RENK.mmap, y: [c.sinirsiz_2, c.sinirli_2] }] });
  }
  let t = "<tr><th>Boyut</th><th>Yöntem</th><th>Önbellek</th><th>n</th><th>Hız (MiB/s)</th><th>Diskten (MiB)</th><th>minflt</th><th>Sıcak/soğuk</th></tr>";
  for (const b of boy) for (const y of ["read", "mmap", "direct"]) for (const d of ["soguk", "sicak"]) {
    const h = al(b, y, d, "mbps");
    const oran = d === "sicak" ? sayiTR(ort(h) / ort(al(b, y, "soguk", "mbps")), 2) + "×" : "";
    t += `<tr><td>${b} MiB</td><td class="etiket-${y}">${AD[y]}</td><td>${DURUM[d]}</td><td class="sayi">${h.length}</td>
      <td class="sayi">${sayiTR(ort(h))} ± ${sayiTR(sapma(h))}</td><td class="sayi">${sayiTR(ort(al(b, y, d, "inblock_kb")) / 1024)}</td>
      <td class="sayi">${sayiTR(ort(al(b, y, d, "minflt")))}</td><td class="sayi">${oran}</td></tr>`;
  }
  $("#ozet_tablo").innerHTML = t;
}

// ---------------- 4. Bellek baskısı ----------------
$("#b_calistir").addEventListener("click", () => mesgul([$("#b_calistir")], "#baski_mesaj", "baski.sh çalışıyor (1 tekrar)…", async () => {
  const r = await api("/api/baski", {});
  $("#baski_cikti").textContent = r.cikti;
  if (!r.seri.length) throw new Error("betik veri üretmedi (çıkış kodu " + r.kod + ")");
  const x = r.seri.map((s) => +s.zaman_s);
  cizgi($("#b_grafik"), { x, noktasiz: true, yMax: 100, yAralik: 20, xBaslik: "süre (s)", yBaslik: "%", xBicim: (v) => sayiTR(v, 1), enCokEtiket: 9,
    seriler: [{ ad: "A (active)", renk: RENK.read, y: r.seri.map((s) => +s.A_yuzde) }, { ad: "B (inactive)", renk: RENK.mmap, y: r.seri.map((s) => +s.B_yuzde) }] });
  cizgi($("#b_grafik2"), { x, noktasiz: true, xBaslik: "süre (s)", yBaslik: "MiB", xBicim: (v) => sayiTR(v, 1), enCokEtiket: 9,
    seriler: [{ ad: "memhog", renk: "#C94F7B", y: r.seri.map((s) => +s.memhog_mb) },
              { ad: "active_file", renk: RENK.read, y: r.seri.map((s) => +s.active_file_mb), kesik: true },
              { ad: "inactive_file", renk: RENK.mmap, y: r.seri.map((s) => +s.inactive_file_mb), kesik: true }] });
  const o = r.ozet[0] || {};
  mesaj("#baski_mesaj", `${r.sure ? sayiTR(r.sure, 1) + " s sürdü" : "Kayıttan gösterildi"}. B %50 altına ${sayiTR(+o.B_yarilanma_s, 2)} s, A ${sayiTR(+o.A_yarilanma_s, 2)} s; A sonda %${sayiTR(+o.A_son_yuzde, 1)}; OOM ${o.oom_kill}.`, "iyi");
  durumYukle();
}));

// ---------------- 5. Hata testleri ----------------
$("#h_calistir").addEventListener("click", () => mesgul([$("#h_calistir")], "#hata_mesaj", "hata_testleri.sh çalışıyor…", async () => {
  const r = await api("/api/hata", {});
  $("#hata_cikti").textContent = r.cikti;
  mesaj("#hata_mesaj", `${r.sure ? sayiTR(r.sure, 1) + " s sürdü" : "Kayıttan gösterildi"}, betik çıkış kodu ${r.kod}.`, r.kod === 0 ? "iyi" : "hata");
  durumYukle();
}));

durumYukle().catch((e) => mesaj("#panel_mesaj", "Sunucuya ulaşılamadı: " + e.message, "hata"));
olcumCiz();
