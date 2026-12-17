// sunum6.js VERI.json SEMA.png CIKTI.pptx  - 6 slaytlık kısa sınıf sunumu
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
const [VERI, SEMA, OUT] = process.argv.slice(2);
const V = JSON.parse(fs.readFileSync(VERI, "utf8"));

const THEME = {
  name: "PageCache",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "14213D", lt1: "FFFFFF", dk2: "1F3A5F", lt2: "EEF2F7",
    accent1: "2A6FDB", accent2: "E07B1F", accent3: "3A9E5C",
    accent4: "FCA311", accent5: "7B4FC9", accent6: "C94F7B",
    hlink: "2A6FDB", folHlink: "7B4FC9",
  },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.author = "Yusuf SÜNBÜL";
pres.title = "Page Cache'i Ölç: read, mmap, O_DIRECT";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const tr = (x, k = 1) => x.toFixed(k).replace(".", ",");
const bin = (x) => Math.round(x).toLocaleString("de-DE");

pres.defineSlideMaster({
  title: "KOYU", background: { color: C.text1 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.2, w: 8.8, h: 1.4,
    fontSize: 38, bold: true, color: C.background1, fontFace: "Cambria", valign: "bottom" }, text: "" } }],
});
pres.defineSlideMaster({
  title: "KOYU_UST", background: { color: C.text1 },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 8.8, h: 0.8,
    fontSize: 30, bold: true, color: C.background1, fontFace: "Cambria", valign: "middle", align: "left", margin: 0 }, text: "" } }],
});
pres.defineSlideMaster({
  title: "ICERIK", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.7,
      fontSize: 24, bold: true, color: C.text1, fontFace: "Cambria", valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "BMU1301 · No 24080410025 · Yusuf SÜNBÜL", options: { x: 0.5, y: 5.2, w: 5, h: 0.3, fontSize: 9, color: "7F8C9D", margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontSize: 9, color: "7F8C9D", align: "right" },
});

function kart(s, x, y, w, h, baslik, metin, renk, ad) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: C.background2 },
    line: { color: C.background2 }, objectName: ad + "_kutu" });
  s.addShape(pres.shapes.OVAL, { x: x + 0.18, y: y + 0.2, w: 0.32, h: 0.32, fill: { color: renk }, line: { color: renk }, objectName: ad + "_ikon" });
  s.addText(baslik, { x: x + 0.62, y: y + 0.12, w: w - 0.75, h: 0.48, fontSize: 15, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true, objectName: ad + "_baslik" });
  s.addText(metin, { x: x + 0.2, y: y + 0.65, w: w - 0.4, h: h - 0.75, fontSize: 12.5, color: C.text2, margin: 0, valign: "top", isTextBox: true, objectName: ad + "_metin" });
}
function stat(s, x, y, w, sayi, etiket, renk, ad) {
  s.addText(sayi, { x, y, w, h: 0.75, fontSize: 40, bold: true, color: renk, fontFace: "Cambria", margin: 0, isTextBox: true, objectName: ad + "_sayi" });
  s.addText(etiket, { x, y: y + 0.75, w, h: 0.5, fontSize: 11.5, color: C.text2, margin: 0, valign: "top", isTextBox: true, objectName: ad + "_etiket" });
}
const eksen = { catAxisLabelColor: "4A5568", valAxisLabelColor: "4A5568", catAxisLabelFontSize: 10, valAxisLabelFontSize: 10,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: "D9DEE6", size: 0.5 }, catGridLine: { style: "none" },
  titleFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontSize: 12, titleColor: "14213D", legendFontSize: 10 };

// ---- 1 Başlık
pres.addSection({ title: "Giriş" });
let s = pres.addSlide({ masterName: "KOYU", sectionTitle: "Giriş" });
s.addText("Page Cache’i Ölç: read, mmap, O_DIRECT", { placeholder: "title" });
s.addText("Aynı dosya, üç okuma yolu: çekirdeğin önbelleği hızı ne kadar değiştiriyor ve bellek azalınca neyi ilk atıyor?",
  { x: 0.6, y: 2.75, w: 8.4, h: 0.9, fontSize: 17, color: "CADCFC", italic: true, margin: 0, isTextBox: true, objectName: "alt_baslik" });
s.addText("Yusuf SÜNBÜL · 24080410025 · BMU1301 İşletim Sistemleri · 17 Aralık 2026",
  { x: 0.6, y: 4.6, w: 8.8, h: 0.4, fontSize: 12, color: "AEB8C8", margin: 0, isTextBox: true, objectName: "kimlik" });
s.addNotes("Problem: Linux okunan dosya sayfalarını boş RAM'de tutar; buna page cache denir. Ben aynı dosyayı read, mmap ve O_DIRECT ile okuyup, önbellek boşken ve doluyken hızı ölçtüm; sonra bellek baskısında çekirdeğin cache'i nasıl boşalttığına baktım.");

// ---- 2 Mekanizmalar
pres.addSection({ title: "Tasarım" });
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Tasarım" });
s.addText("Dokunduğum işletim sistemi mekanizmaları", { placeholder: "title" });
s.addImage({ path: SEMA, x: 0.5, y: 1.15, w: 5.4, h: 3.35, objectName: "mimari" });
kart(s, 6.15, 1.15, 3.35, 1.05, "read(2)", "page cache → kullanıcı tamponuna kopya", C.accent1, "k_read");
kart(s, 6.15, 2.3, 3.35, 1.05, "mmap(2)", "sayfa tablosuna eşleme, ilk erişimde page fault", C.accent2, "k_mmap");
kart(s, 6.15, 3.45, 3.35, 1.05, "O_DIRECT", "page cache atlanır, 4096 bayt hizalı DMA", C.accent3, "k_direct");
s.addText("Ayrıca: drop_caches · readahead · active/inactive LRU · reclaim · cgroup memory.max",
  { x: 0.5, y: 4.62, w: 9, h: 0.4, fontSize: 12, color: C.text2, margin: 0, isTextBox: true, objectName: "ayrica" });
s.addNotes("pcbench adlı C programım üç yöntemle okuyor; süreyi clock_gettime, page fault ve diskten okunan blokları getrusage ile ölçüyor. read kopyalar, mmap eşler ve page fault ile çalışır, O_DIRECT page cache'i hiç kullanmaz. Soğuk önbellek için drop_caches, yerleşiklik için vmtouch, baskı için memhog ve cgroup kullandım.");

// ---- 3 Büküm
pres.addSection({ title: "Büküm ve ölçüm" });
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Büküm ve ölçüm" });
s.addText("Büküm: üç ek görev, üç kanıt", { placeholder: "title" });
const v = V.vmt;
kart(s, 0.5, 1.2, 2.85, 1.95, "1 · Hız grafiği", `${V.boy.join(", ")} MiB × 3 yöntem × soğuk/sıcak × ${V.n} tekrar = ${V.boy.length * 6 * V.n} ölçüm, ortalama ± std. sapma`, C.accent1, "b1");
kart(s, 3.575, 1.2, 2.85, 1.95, "2 · vmtouch", `Yarım okuma → %${tr(v[1].yuzde)}\nO_DIRECT sonrası → %${tr(v[2].yuzde)} (değişmedi)\nread() sonrası → %${tr(v[3].yuzde, 0)}`, C.accent3, "b2");
kart(s, 6.65, 1.2, 2.85, 1.95, "3 · Bellek baskısı", `${V.baski.sinir} MiB sınırlı cgroup, memhog anonim bellek ister; çekirdek page cache’i geri kazanır`, C.accent2, "b3");
stat(s, 0.5, 3.5, 2.85, `${tr(V.oran.read)}×`, `sıcak/soğuk, read() (${V.bm} MiB)`, C.accent1, "s1");
stat(s, 3.575, 3.5, 2.85, `%${tr(v[2].yuzde)}`, "O_DIRECT page cache’e sayfa eklemedi", C.accent3, "s2");
stat(s, 6.65, 3.5, 2.85, `${V.baski.oom} OOM`, `${V.baski.n} tekrarda cache boşaldı, process ölmedi`, C.accent2, "s3");
s.addNotes("Katalogdaki üç büküm: dosya boyutuna göre hız grafiği, vmtouch ile cache'teki oran ve bellek baskısında boşaltma. vmtouch'ta en ilginç adım: dosyanın yarısı cache'teyken tamamını O_DIRECT ile okuyorum, oran değişmiyor. Yani O_DIRECT cache'e hiç dokunmuyor.");

// ---- 4 En önemli ölçüm
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Büküm ve ölçüm" });
s.addText("Sıcak önbellek read ve mmap’i hızlandırır, O_DIRECT’i değil", { placeholder: "title" });
const kat = V.boy.map(String);
for (const [i, d, ad] of [[0, "soguk", "Soğuk önbellek (MiB/s)"], [1, "sicak", "Sıcak önbellek (MiB/s)"]]) {
  s.addChart(pres.charts.LINE, [
    { name: "read()", labels: kat, values: V.hiz[d].read },
    { name: "mmap()", labels: kat, values: V.hiz[d].mmap },
    { name: "O_DIRECT", labels: kat, values: V.hiz[d].direct },
  ], { x: 0.5 + i * 3.25, y: 1.15, w: 3.15, h: 3.0, showTitle: true, title: ad, chartColors: [HEX.accent1, HEX.accent2, HEX.accent3],
    lineSize: 2.5, lineDataSymbolSize: 6, showLegend: true, legendPos: "b", valAxisMinVal: 0,
    catAxisTitle: "Dosya boyutu (MiB)", showCatAxisTitle: true, catAxisTitleFontSize: 10, catAxisTitleColor: "4A5568", catAxisTitleFontFace: "+mn-lt",
    ...eksen, objectName: "grafik_" + d });
}
stat(s, 7.2, 1.2, 2.3, `${tr(V.oran.mmap)}×`, "mmap sıcak/soğuk: kopya yok, yalnız sayfa tablosu", C.accent2, "o_mmap");
stat(s, 7.2, 2.6, 2.3, `${tr(V.oran.direct, 2)}×`, `O_DIRECT sıcak/soğuk: sıcakta da diskten ${bin(V.disk.direct_sicak)} MiB`, C.accent3, "o_dir");
s.addText(`Diskten okunan (${V.bm} MiB, sıcak): read ${bin(V.disk.read_sicak)} · mmap ${bin(V.disk.mmap_sicak)} · O_DIRECT ${bin(V.disk.direct_sicak)} MiB`,
  { x: 0.5, y: 4.35, w: 9, h: 0.45, fontSize: 13, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "disk_notu" });
s.addNotes("Kanıt diskten okunan veri: getrusage ru_inblock. Sıcak önbellekte read ve mmap diskten sıfır bayt okuyor, O_DIRECT her seferinde dosyanın tamamını. mmap sıcakta read'den hızlı çünkü kopyalamıyor; bedeli page fault, ama fault-around yüzünden bir fault onlarca sayfa eşliyor. Soğukta O_DIRECT yavaş çünkü readahead yok: her istek bir öncekinin bitmesini bekliyor.");

// ---- 5 Bellek baskısı
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Büküm ve ölçüm" });
s.addText("Bellek azalınca önce bir kez okunan dosya atılır", { placeholder: "title" });
const ad_t = V.baski.t.map((x) => tr(x));
s.addChart(pres.charts.LINE, [
  { name: "A: 2 kez okundu (active)", labels: ad_t, values: V.baski.A },
  { name: "B: 1 kez okundu (inactive)", labels: ad_t, values: V.baski.B },
], { x: 0.5, y: 1.15, w: 6.0, h: 3.6, showTitle: true, title: "Dosyanın page cache’teki oranı (%) — zaman (s)", chartColors: [HEX.accent1, HEX.accent2],
  lineSize: 2.5, lineDataSymbol: "none", showLegend: true, legendPos: "b", valAxisMinVal: 0, valAxisMaxVal: 100,
  catAxisLabelFrequency: Math.max(1, Math.round(ad_t.length / 8)), ...eksen, objectName: "grafik_baski" });
stat(s, 6.9, 1.2, 2.6, `${tr(V.baski.B_yari)} s`, "B (inactive) yarıya indi", C.accent2, "by");
stat(s, 6.9, 2.45, 2.6, `${tr(V.baski.A_yari)} s`, `A (active) yarıya indi; sonda %${tr(V.baski.A_son)} kaldı`, C.accent1, "ay");
stat(s, 6.9, 3.7, 2.6, `${V.baski.oom}`, `OOM olayı (${V.baski.n} tekrar): temiz sayfa yazılmadan atılır`, C.text1, "oom");
s.addNotes("memhog sınırlı grupta anonim bellek ayırdıkça çekirdek yer açmak için page cache'i geri kazanıyor. Swap yok, yani atılabilecek tek şey temiz dosya sayfaları. Sıra LRU'yu gösteriyor: bir kez okunan B önce gidiyor, iki kez okunan A ancak B bitince boşalmaya başlıyor.");

// ---- 6 Demo + kırılma
pres.addSection({ title: "Demo" });
s = pres.addSlide({ masterName: "KOYU_UST", sectionTitle: "Demo" });
s.addText("Canlı demo ve kırılma testi", { placeholder: "title" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 1.35, w: 4.25, h: 2.75, rectRadius: 0.08, fill: { color: "1F3A5F" }, line: { color: "1F3A5F" }, objectName: "demo_kutu" });
s.addText([
  { text: "Demo (2 dk)", options: { bold: true, fontSize: 16, color: "FCA311", breakLine: true } },
  { text: "sudo ./scripts/demo.sh", options: { fontFace: "Courier New", fontSize: 11.5, color: "FFFFFF", breakLine: true } },
  { text: "Enter ile adım adım: drop → yarım → O_DIRECT → read (vmtouch)", options: { fontSize: 12.5, color: "CADCFC", breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Sıcakta read / mmap / O_DIRECT", options: { bold: true, fontSize: 12.5, color: "FFFFFF", breakLine: true } },
  { text: "soğuk ve sıcak; inblock sütununa bak", options: { fontSize: 12.5, color: "CADCFC", breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Bellek baskısı (1 tekrar, ~10 sn)", options: { bold: true, fontSize: 12.5, color: "FFFFFF", breakLine: true } },
  { text: "B önce boşalır, A sonra", options: { fontSize: 12.5, color: "CADCFC" } },
], { x: 0.85, y: 1.5, w: 3.8, h: 2.5, margin: 0, valign: "top", isTextBox: true, objectName: "demo_metin" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.15, y: 1.35, w: 4.25, h: 2.75, rectRadius: 0.08, fill: { color: "1F3A5F" }, line: { color: "1F3A5F" }, objectName: "kirilma_kutu" });
s.addText([
  { text: "Kırılırsa ne olur? (hata_testleri.sh)", options: { bold: true, fontSize: 16, color: "FCA311", breakLine: true } },
  { text: "kill -9 okurken → cache kalır", options: { fontSize: 13, color: "FFFFFF", bullet: true, breakLine: true } },
  { text: "mmap + truncate → SIGBUS yakalanır, kod 3", options: { fontSize: 13, color: "FFFFFF", bullet: true, breakLine: true } },
  { text: "hizasız O_DIRECT → EINVAL, kod 2", options: { fontSize: 13, color: "FFFFFF", bullet: true, breakLine: true } },
  { text: "memory.max=128M → process ölmez, cache sınırda", options: { fontSize: 13, color: "FFFFFF", bullet: true, breakLine: true } },
  { text: "dolu disk → okuma etkilenmez", options: { fontSize: 13, color: "FFFFFF", bullet: true } },
], { x: 5.4, y: 1.5, w: 3.8, h: 2.5, margin: 0, valign: "top", paraSpaceAfter: 5, isTextBox: true, objectName: "kirilma_metin" });
s.addNotes("Demo öncesi VM'in anlık görüntüsünü aldım. demo.sh adımlarını canlı gösteriyorum; geçici dizine yazdığı için teslim edilen veriler değişmez. Kırılma testinde hocanın önerdiği hatayı da deneyebilirim: process öldürmek, belleği sınırlamak, diski doldurmak. Her birinin beklenen davranışı ve teşhisi raporda Tablo 5'te.");

pres.writeFile({ fileName: OUT }).then(async () => { await applyTheme(OUT, THEME); console.log("yazıldı", OUT); });
