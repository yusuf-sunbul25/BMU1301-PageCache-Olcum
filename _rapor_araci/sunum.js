// sunum.js VERI.json SEMA.png CIKTI.pptx [EKRAN_DIZINI]  - 17 slaytlık ayrıntılı sınıf sunumu
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
const [VERI, SEMA, OUT, EKRAN] = process.argv.slice(2);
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


const BAS = { bold: true, color: "FFFFFF", fill: { color: "1F3A5F" }, fontSize: 12, valign: "middle" };
function tablo(s, satirlar, opt) {
  const rows = satirlar.map((r, i) => r.map((h) => (typeof h === "object" ? h : { text: String(h),
    options: i === 0 ? BAS : { fontSize: 11.5, color: "14213D", fill: { color: i % 2 ? "FFFFFF" : "EEF2F7" }, valign: "middle" } })));
  s.addTable(rows, { border: { type: "solid", pt: 0.5, color: "D9DEE6" }, margin: 0.06, fontFace: "Calibri", ...opt });
}
function maddeler(s, liste, opt) {
  s.addText(liste.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < liste.length - 1 } })),
    { fontSize: 14, color: "2D3748", margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true, ...opt });
}
const ET = { read: "read()", mmap: "mmap()", direct: "O_DIRECT" };
const DT = { soguk: "soğuk", sicak: "sıcak" };

// ---- 1 Başlık
pres.addSection({ title: "Giriş" });
let s = pres.addSlide({ masterName: "KOYU", sectionTitle: "Giriş" });
s.addText("Page Cache’i Ölç: read, mmap, O_DIRECT", { placeholder: "title" });
s.addText("Aynı dosya, üç okuma yolu: çekirdeğin önbelleği hızı ne kadar değiştiriyor ve bellek azalınca neyi ilk atıyor?",
  { x: 0.6, y: 2.75, w: 8.4, h: 0.9, fontSize: 17, color: "CADCFC", italic: true, margin: 0, isTextBox: true, objectName: "alt_baslik" });
s.addText("Yusuf SÜNBÜL · 24080410025 · BMU1301 İşletim Sistemleri · 17 Aralık 2026",
  { x: 0.6, y: 4.6, w: 8.8, h: 0.4, fontSize: 12, color: "AEB8C8", margin: 0, isTextBox: true, objectName: "kimlik" });
s.addNotes("Problem: Linux okunan dosya sayfalarını boş RAM'de tutar; buna page cache denir. Ben aynı dosyayı read, mmap ve O_DIRECT ile okuyup, önbellek boşken ve doluyken hızı ölçtüm; sonra bellek baskısında çekirdeğin cache'i nasıl boşalttığına baktım.");


// ---- 2 Problem ve hedef
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Giriş" });
s.addText("Problem, sorular ve başarı ölçütleri", { placeholder: "title" });
kart(s, 0.5, 1.15, 4.4, 3.6, "Neden önemli?",
  "Disk, RAM’den yüzlerce kat yavaştır. Linux bu yüzden okunan dosya sayfalarını boş RAM’de tutar: page cache.\n\n" +
  "Aynı dosya üç farklı yoldan okunabilir. Hangisi önbellekten ne kadar yararlanıyor, bellek azalınca çekirdek neyi önce atıyor? " +
  "Veritabanları O_DIRECT, derleyiciler ve kütüphaneler mmap, sıradan programlar read kullanır.", C.accent1, "neden");
kart(s, 5.1, 1.15, 4.4, 3.6, "Başarı ölçütleri (önceden yazıldı)",
  `• Her koşul ≥ 5 tekrar, ortalama ± std. sapma\n` +
  `• Sıcak önbellek read/mmap’i ≥ 2× hızlandırmalı → en az ${tr(V.oran_min.read)}× ✓\n` +
  `• O_DIRECT sıcak/soğuk 1,0 ± 0,25 → ${tr(V.oran.direct, 2)} ✓\n` +
  `• Bellek baskısında OOM olmadan cache boşalmalı → ${V.baski.oom} OOM ✓`, C.accent3, "olcut");
s.addNotes("Projenin sorusu: aynı dosyayı üç yoldan okuduğumda page cache hızı ne kadar değiştiriyor ve bellek azalınca çekirdek neyi önce atıyor. Ölçütleri ölçümden önce yazdım; dördü de sağlandı.");

// ---- 3 Mekanizmalar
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


// ---- 4 Üç okuma yolu karşılaştırması
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Tasarım" });
s.addText("Üç okuma yolu çekirdekte nasıl ilerler?", { placeholder: "title" });
tablo(s, [
  ["", "read()", "mmap()", "O_DIRECT"],
  ["Veri nereden gelir?", "page cache", "page cache", "doğrudan disk (DMA)"],
  ["Kullanıcıya kopya", "var (çekirdek → tampon)", "yok, sayfa eşlenir", "yok, DMA tampona yazar"],
  ["Page fault", "yalnız program/tampon", "her yeni sayfa bölgesinde", "yok"],
  ["Readahead", "var (sıralı erişim)", "var + fault-around", "yok"],
  ["Hizalama şartı", "yok", "sayfa (offset)", "4096 bayt: adres, boyut, konum"],
  ["Cache’e sayfa ekler mi?", "evet", "evet", "hayır"],
  ["Tipik kullanıcı", "cat, cp, çoğu program", "ld.so, veritabanı indeksleri", "PostgreSQL/Oracle, QEMU"],
], { x: 0.5, y: 1.15, w: 9, colW: [2.1, 2.3, 2.3, 2.3], rowH: 0.42 });
s.addNotes("Fark çekirdeğin içinde. read sayfayı cache'ten kullanıcı tamponuna kopyalar. mmap kopyalamaz, sayfayı süreç adres alanına eşler; ilk dokunuşta page fault olur. O_DIRECT cache'i atlar, veriyi diskten doğrudan tampona DMA ile alır; bu yüzden tampon, boyut ve konum 4096'nın katı olmalı.");


// ---- 5 Araçlar
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Tasarım" });
s.addText("Yazdığım araçlar ve ölçtüğüm büyüklükler", { placeholder: "title" });
tablo(s, [
  ["Bileşen", "Ne yapar?"],
  ["src/pcbench.c", "Dosyayı read / mmap / O_DIRECT ile okur; süre (clock_gettime), page fault ve diskten okunan blok (getrusage) yazar"],
  ["src/memhog.c", "Anonim belleği adım adım ayırıp doldurur: bellek baskısı üretir"],
  ["scripts/olc.sh", `${V.boy.length} boyut × 3 yöntem × 2 durum × ${V.n} tekrar → olcum.csv`],
  ["vmtouch_kanit.sh", "8 adımda dosyanın cache’teki oranını vmtouch (mincore) ile ölçer"],
  ["baski.sh / baski_cgroup.sh", "Sınırlı cgroup içinde memhog + dosyalar; boşaltma sırası ve memory.max etkisi"],
  ["hata_testleri.sh", "6 kırılma senaryosu: EINVAL, tmpfs, SIGBUS, kill -9, ENOENT, dolu disk"],
  ["analiz/grafik.py", "CSV → ortalama ± std. sapma tabloları ve grafikler (matplotlib)"],
], { x: 0.5, y: 1.15, w: 9, colW: [2.4, 6.6], rowH: 0.4 });
s.addText("Ölçülen iki büyüklük: okuma hızı (MiB/s) ve diskten gerçekten okunan veri (MiB, ru_inblock)",
  { x: 0.5, y: 4.6, w: 9, h: 0.4, fontSize: 13, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "buyukluk" });
s.addNotes("Bütün kod 1-Kod klasöründe. Hepsini hepsi.sh tek komutla çalıştırıyor. Hız tek başına yanıltıcı olabilir; o yüzden ikinci büyüklük olarak diskten gerçekten okunan veriyi ölçtüm. Bu, cache'in kullanılıp kullanılmadığının doğrudan kanıtı.");

// ---- 6 Deney düzeni
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Tasarım" });
s.addText("Deney düzeni: soğuk ve sıcak önbellek nasıl sağlandı?", { placeholder: "title" });
const O = V.ortam;
kart(s, 0.5, 1.15, 4.4, 3.6, "Ortam",
  `${O.dagitim}\nLinux ${O.cekirdek}\n${O.ncpu} vCPU · ${bin(+O.ram)} MiB RAM\n${O.fs} · read_ahead_kb=${O.ra}\nSwap kapalı · ağ kullanılmadı\n\n` +
  "Ölçümler bulut Linux sanal makinesinde alındı (raporda açıkça yazılı).", C.accent2, "ortam");
kart(s, 5.1, 1.15, 4.4, 3.6, "Yöntem",
  "Soğuk: sync; echo 3 > /proc/sys/vm/drop_caches, ardından vmtouch ile %0 doğrulandı\n\n" +
  "Sıcak: aynı dosya bir kez okunup ölçüm tekrarlandı (%100 cache’te)\n\n" +
  `Dosyalar: ${V.boy.join(", ")} MiB, /var/tmp (tmpfs değil); blok 1 MiB`, C.accent1, "yontem");
s.addNotes("Her soğuk ölçümden önce cache'i boşalttım ve gerçekten boşaldığını vmtouch ile kaydettim; olcum.csv'de once_yerlesik_yuzde sütunu bunu gösteriyor. Dosyalar tmpfs'te değil, gerçek ext4 diskte.");

// ---- 7 Büküm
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

// ---- 8 En önemli ölçüm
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


// ---- 9 1024 MiB tablo
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Büküm ve ölçüm" });
s.addText(`${V.bm} MiB dosyada ayrıntılı sonuçlar (n=${V.n})`, { placeholder: "title" });
const sat = [["Yöntem", "Önbellek", "Hız (MiB/s)", "Diskten (MiB)", "minor fault"]];
for (const t of V.tablo) sat.push([ET[t.y], DT[t.d], `${bin(t.ort)} ± ${bin(t.sd)}`, bin(t.disk), bin(t.flt)]);
tablo(s, sat, { x: 0.5, y: 1.15, w: 6.0, colW: [1.2, 1.0, 1.5, 1.2, 1.1], rowH: 0.42 });
stat(s, 6.9, 1.2, 2.6, `${tr(V.oran.read)}×`, "read sıcak/soğuk", C.accent1, "t_r");
stat(s, 6.9, 2.4, 2.6, `${tr(V.oran.mmap)}×`, "mmap sıcak/soğuk", C.accent2, "t_m");
stat(s, 6.9, 3.6, 2.6, `${tr(V.oran.direct, 2)}×`, "O_DIRECT sıcak/soğuk", C.accent3, "t_d");
s.addText("Soğuk read’in büyük sapması: hipervizör önbelleği bazı tekrarları hızlandırdı (raporda sınır olarak yazılı).",
  { x: 0.5, y: 4.3, w: 6.0, h: 0.5, fontSize: 11, italic: true, color: C.text2, margin: 0, isTextBox: true, objectName: "sapma" });
s.addNotes("Tablo grafikteki en büyük boyutun sayıları. Diskten sütunu en net kanıt: sıcakta read ve mmap sıfır, O_DIRECT yine 1024 MiB. Soğuk read'in sapması büyük; bulut makinesinde alt katmandaki önbellek bazı tekrarları hızlandırdı. Bunu raporda sınır olarak yazdım.");

// ---- 10 mmap fault + strace
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Büküm ve ölçüm" });
s.addText("Kopya mı, page fault mu? strace ve getrusage kanıtı", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "sistem çağrısı", labels: ["read 4 KiB blok", "read 1 MiB blok", "O_DIRECT 1 MiB", "mmap (toplam)"],
  values: [V.strace.r4k, V.strace.r1m, V.strace.dir1m, V.strace.mmap_top] }],
  { x: 0.5, y: 1.15, w: 5.2, h: 3.5, barDir: "bar", showTitle: true, title: "256 MiB dosya için sistem çağrısı sayısı (strace -c)",
    chartColors: [HEX.accent1], showValue: true, dataLabelFontSize: 10, dataLabelFormatCode: "#,##0", valAxisLogScaleBase: 10, ...eksen, objectName: "strace_grafik" });
const sayfa = V.bm * 256;
const mfs = V.tablo.find((t) => t.y === "mmap" && t.d === "soguk").flt, mfh = V.tablo.find((t) => t.y === "mmap" && t.d === "sicak").flt;
kart(s, 6.0, 1.15, 3.5, 3.5, "mmap’in bedeli",
  `${bin(sayfa)} sayfalık dosyada ${bin(mfs)} (soğuk) ve ${bin(mfh)} (sıcak) minor fault.\n\n` +
  `Bir fault ≈ ${Math.round(sayfa / mfs)} / ${Math.round(sayfa / mfh)} sayfa eşler: fault-around ve büyük folio.\n\n` +
  `strace: openat(..., O_RDONLY|O_DIRECT) bayrak gerçekten verildi.`, C.accent2, "fault");
s.addNotes("Küçük blokla read 65 bin çağrı yapıyor, 1 MiB blokla 258. mmap ise toplam 19 sistem çağrısıyla bitiyor; geri kalan iş page fault. Fault sayısı sayfa sayısından çok az, çünkü çekirdek bir fault'ta komşu sayfaları da eşliyor.");

// ---- 11 vmtouch adımları
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Büküm ve ölçüm" });
s.addText("vmtouch: 256 MiB dosyanın ne kadarı bellekte?", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "cache’te (%)", labels: V.vmt.map((x, i) => `${i + 1}. ${x.adim.replace(/ \(.*\)/, "")}`), values: V.vmt.map((x) => x.yuzde) }],
  { x: 0.5, y: 1.1, w: 6.2, h: 3.75, barDir: "bar", showTitle: false, chartColors: [HEX.accent3], showValue: true, dataLabelFontSize: 10, dataLabelFormatCode: "General",
    valAxisMinVal: 0, valAxisMaxVal: 100, catAxisOrientation: "maxMin", catAxisLabelFontSize: 9.5, ...eksen, catAxisLabelFontSize: 9.5, objectName: "vmt_grafik" });
kart(s, 6.95, 1.15, 2.55, 3.6, "Okuma",
  `Yarım okuma %${tr(V.vmt[1].yuzde)}: fazlası readahead.\n\nO_DIRECT sonrası değişmedi: cache’e sayfa eklemez.\n\nmmap de aynı cache’i kullanır.\n\nvmtouch -e: posix_fadvise ile tek dosya boşaltılır.`, C.accent3, "vmt_yorum");
s.addNotes("Sekiz adım. En önemlisi üçüncü: yarısı cache'teyken tamamını O_DIRECT ile okuyorum ve oran yüzde 50,4'te kalıyor. Altıncı adım mmap'in de aynı page cache'i doldurduğunu, yedinci adım tek bir dosyanın drop_caches olmadan da boşaltılabildiğini gösteriyor.");

// ---- 12 Bellek baskısı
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


// ---- 13 cgroup sınırı
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Büküm ve ölçüm" });
s.addText("memory.max=128M: process ölmez, cache sınırda tutulur", { placeholder: "title" });
const G2 = V.cgo;
s.addChart(pres.charts.BAR, [
  { name: "1. okuma", labels: ["sınırsız", "memory.max=128M"], values: [G2.sinirsiz_1.mbps_ort, G2.sinirli_1.mbps_ort] },
  { name: "2. okuma", labels: ["sınırsız", "memory.max=128M"], values: [G2.sinirsiz_2.mbps_ort, G2.sinirli_2.mbps_ort] },
], { x: 0.5, y: 1.15, w: 5.4, h: 3.55, barDir: "col", barGrouping: "clustered", showTitle: true, title: "1024 MiB dosya, iki ardışık okuma (MiB/s)",
  chartColors: [HEX.accent1, HEX.accent2], showValue: true, dataLabelFontSize: 10, dataLabelFormatCode: "#,##0", showLegend: true, legendPos: "b", valAxisMinVal: 0, ...eksen, objectName: "cg_grafik" });
kart(s, 6.2, 1.15, 3.3, 3.55, "Ne oldu?",
  `Sınırsız: 2. okuma diskten ${bin(G2.sinirsiz_2.disk_mb_ort)} MiB → ${bin(G2.sinirsiz_2.mbps_ort)} MiB/s.\n\n` +
  `Sınırlı: grubun cache’i ${bin(G2.sinirli_2.cg_file_mb_ort)} MiB, dosyanın %${tr(G2.sinirli_2.cache_yuzde_ort)}’ü kaldı; 2. okuma yine diskten ${bin(G2.sinirli_2.disk_mb_ort)} MiB.\n\n` +
  "Sıralı taramada dosyanın başı, sonu okunurken atılır.", C.accent2, "cg_yorum");
s.addNotes("Bu deneyde dosya sınırdan sekiz kat büyük. Process ölmüyor çünkü cache her zaman geri kazanılabilir. Ama ikinci okumanın hızlanması mümkün değil: LRU en eski sayfayı atıyor, en eski sayfa da tam ihtiyaç duyulacak olan.");

// ---- 14 Dayanıklılık
pres.addSection({ title: "Dayanıklılık" });
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Dayanıklılık" });
s.addText("Hata altında deneme: hata_testleri.sh", { placeholder: "title" });
tablo(s, [
  ["Test", "Ne yapıldı", "Sonuç", "Teşhis"],
  ["Hizasız O_DIRECT", "-b 1000", "EINVAL, çıkış kodu 2", "Çekirdek isteği reddeder; açıklamalı mesaj"],
  ["O_DIRECT + tmpfs", "/dev/shm üstünde", "kabul edildi (çekirdek ≥ 6.6)", "tmpfs zaten bellekte, etkisiz"],
  ["mmap + truncate", "okurken 4 MiB’ye kısalt", "SIGBUS yakalandı, kod 3", "sigsetjmp/siglongjmp ile temiz çıkış"],
  ["kill -9", "okuma ortasında", `%${V.kill9 === null ? "?" : tr(V.kill9)} cache’te kaldı`, "Cache sürecin değil, çekirdeğin"],
  ["Olmayan dosya", "-f yok.bin", "ENOENT, kod 2", "Açıklamalı hata"],
  ["Dolu disk", "64 MiB ext4 %100", "yazma ENOSPC, okuma başarılı", "Okuma yolu boş alana ihtiyaç duymaz"],
], { x: 0.5, y: 1.15, w: 9, colW: [1.7, 1.9, 2.4, 3.0], rowH: 0.48 });
s.addNotes("Her hata için beklenen davranışı önceden yazıp sonra denedim. Programın çökmesine izin vermedim: her hata açıklamalı mesaj ve anlamlı bir çıkış koduyla bitiyor. kill -9 testi page cache'in sahibinin süreç değil çekirdek olduğunu gösteriyor.");


// ---- 15 Web arayüzü
if (EKRAN && fs.existsSync(EKRAN + "/web_panel.png")) {
  pres.addSection({ title: "Web arayüzü" });
  s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Web arayüzü" });
  s.addText("Web arayüzü: ölçümleri tarayıcıdan çalıştır ve izle", { placeholder: "title" });
  const iw = 4.4, ih = iw * 1640 / 2720;
  s.addImage({ path: EKRAN + "/web_panel.png", x: 0.5, y: 1.1, w: iw, h: ih, objectName: "web_panel" });
  s.addImage({ path: EKRAN + "/web_olcum.png", x: 5.1, y: 1.1, w: iw, h: ih, objectName: "web_olcum" });
  s.addText("Canlı panel: 1 GiB dosya okunurken Cached ve inactive LRU yükseliyor", { x: 0.5, y: 1.15 + ih, w: iw, h: 0.35, fontSize: 10.5, italic: true, color: C.text2, margin: 0, isTextBox: true, objectName: "web_al1" });
  s.addText("Canlı ölçüm: 256 MiB, 6 koşul; sıcakta O_DIRECT yine diskten okur", { x: 5.1, y: 1.15 + ih, w: iw, h: 0.35, fontSize: 10.5, italic: true, color: C.text2, margin: 0, isTextBox: true, objectName: "web_al2" });
  s.addText([
    { text: "sudo python3 web/sunucu.py", options: { fontFace: "Courier New", bold: true, color: C.text1 } },
    { text: "  → http://127.0.0.1:8080 · yalnız Python standart kütüphanesi · 5 sekme: canlı panel, canlı ölçüm, kayıtlı sonuçlar, bellek baskısı, hata testleri", options: { color: C.text2 } },
  ], { x: 0.5, y: 4.3, w: 9, h: 0.6, fontSize: 12, margin: 0, valign: "top", isTextBox: true, objectName: "web_komut" });
  s.addNotes("Ölçümleri tarayıcıdan da çalıştırabilen bir web arayüzü yazdım. Sunucu Python'un standart kütüphanesiyle yazıldı, ek kurulum istemiyor ve yalnız kendi makineyi dinliyor. Solda canlı panel: 1 GiB dosyayı okurken page cache'in saniye saniye büyüdüğü görülüyor. Sağda canlı ölçüm: seçilen boyutta altı koşulu tek düğmeyle ölçüyor. Tarayıcıdan gelen değerler kabuğa verilmiyor, sabit listelerden seçiliyor.");
}

// ---- 16 Demo + kırılma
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
  { text: "B önce boşalır, A sonra", options: { fontSize: 12.5, color: "CADCFC", breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Aynısı tarayıcıdan: sudo python3 web/sunucu.py", options: { fontSize: 12, color: "FCA311" } },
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


// ---- 17 Sonuç
pres.addSection({ title: "Sonuç" });
s = pres.addSlide({ masterName: "ICERIK", sectionTitle: "Sonuç" });
s.addText("Sonuç, sınırlar ve sonraki adım", { placeholder: "title" });
kart(s, 0.5, 1.15, 2.9, 3.6, "Öğrendiklerim",
  `Page cache’in etkisi en net diskten okunan veride görülür: sıcakta read/mmap 0, O_DIRECT hep ${bin(V.disk.direct_sicak)} MiB.\n\n` +
  "mmap kopyayı kaldırır, bedeli page fault.\n\nBellek azalınca bir kez okunan veri önce gider (LRU).", C.accent1, "ogr");
kart(s, 3.55, 1.15, 2.9, 3.6, "Sınırlar",
  "Ölçümler bulut sanal makinesinde; hipervizör önbelleği soğuk farkı küçültmüş olabilir.\n\n" +
  "Yazma yolu (dirty sayfa), rastgele erişim denenmedi.", C.accent2, "sinir");
kart(s, 6.6, 1.15, 2.9, 3.6, "Sonraki adım",
  "O_DIRECT’i io_uring ile kuyruk derinliği artırarak denemek.\n\nfio ile rastgele okuma.\n\nMGLRU açık/kapalı boşaltma sırasını karşılaştırmak.", C.accent3, "sonra");
s.addNotes("Kısaca: page cache read ve mmap'i 3-4 kat hızlandırıyor, O_DIRECT'e hiç dokunmuyor ve bellek azalınca çekirdek LRU sırasıyla, OOM olmadan boşaltıyor. Sorularınızı alabilirim.");

pres.writeFile({ fileName: OUT }).then(async () => { await applyTheme(OUT, THEME); console.log("yazıldı", OUT); });
