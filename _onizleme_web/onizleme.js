// onizleme.js - Sunucu olmadan çalışan önizleme: /api/* isteklerini kayıtlı gerçek ölçümlerle yanıtlar.
// Ölçümler yeniden yapılmaz; olcum.csv'deki kayıtlı tekrarlar sırayla oynatılır.
"use strict";
{
  const asilFetch = window.fetch.bind(window);
  const VERI = asilFetch("veri.json").then((r) => r.json());
  const BOY = [16, 64, 256, 1024];
  const cache = { 16: 0, 64: 0, 256: 0, 1024: 0 };      // dosyaların cache'teki oranı (%)
  const sira = {};                                      // her koşulda kaçıncı kayıtlı tekrar
  const uyu = (ms) => new Promise((r) => setTimeout(r, ms));
  const yanit = (j, kod = 200) => new Response(JSON.stringify(j), { status: kod, headers: { "Content-Type": "application/json" } });
  const yer = (b) => ({ sayfa: Math.round((cache[b] / 100) * b * 256), toplam: b * 256, yuzde: cache[b] });

  // Okuma sırasında cache'in yavaş yavaş dolmasını canlandırır
  async function doldur(b, ms) {
    const adim = 12, bas = cache[b];
    for (let i = 1; i <= adim; i++) { await uyu(ms / adim); cache[b] = Math.round((bas + ((100 - bas) * i) / adim) * 10) / 10; }
  }

  const ISLER = {
    async "/api/durum"(_, V) {
      return { root: true, cekirdek: V.cekirdek, vmtouch: true, pcbench: true, veri_dizini: "/var/tmp/pcbench",
        dosyalar: BOY.map((b) => ({ boyut: b, var: true, yerlesik: yer(b) })) };
    },
    async "/api/meminfo"(_, V) {
      const dosya = BOY.reduce((t, b) => t + (cache[b] / 100) * b, 0);
      const zemin = 140 + Math.random() * 4;
      return { t: Date.now() / 1000, MemTotal: V.ram, Cached: Math.round(zemin + dosya), MemFree: Math.round(V.ram - 520 - dosya),
        "Active(file)": Math.round(30 + dosya * 0.06), "Inactive(file)": Math.round(110 + dosya * 0.94), Dirty: 0, AnonPages: 95 };
    },
    async "/api/sonuclar"(_, V) {
      return { olcum: V.olcum, vmtouch: V.vmtouch, baski: V.baski_tum.filter((r) => r.tekrar === "1"), baski_ozet: V.baski_ozet, cgroup: V.cgroup };
    },
    async "/api/cache"(g) {
      await uyu(300);
      if (g.islem === "drop") { BOY.forEach((b) => (cache[b] = 0)); return { mesaj: "sync; echo 3 > /proc/sys/vm/drop_caches (önizleme)" }; }
      if (!BOY.includes(+g.boyut)) throw new Error("geçersiz seçim");
      if (g.islem === "bosalt") cache[g.boyut] = 0; else await doldur(+g.boyut, 600);
      return { mesaj: `vmtouch ${g.islem === "bosalt" ? "-e" : "-t"} test_${g.boyut}M.bin (önizleme)`, yerlesik: yer(+g.boyut) };
    },
    async "/api/olc"(g, V) {
      const b = +g.boyut, y = g.yontem, d = g.durum;
      if (!BOY.includes(b) || !["read", "mmap", "direct"].includes(y) || !["soguk", "sicak"].includes(d)) throw new Error("geçersiz seçim");
      const kayit = V.olcum.filter((r) => +r.boyut_mb === b && r.yontem === y && r.durum === d);
      const k = `${b}|${y}|${d}`; sira[k] = ((sira[k] || 0) % kayit.length) + 1;
      const r = kayit[sira[k] - 1];
      if (d === "soguk") BOY.forEach((x) => (cache[x] = 0)); else await doldur(b, 400);
      const once = yer(b), sure = Math.min(Math.max(+r.sure_s * 1000, 350), 2500);
      if (y === "direct") await uyu(sure); else await doldur(b, sure);
      return { boyut: b, durum: d, once, sonra: yer(b), komut: `bin/pcbench -m ${y} -f test_${b}M.bin (kayıttan, tekrar ${r.tekrar})`,
        olcum: { yontem: y, boyut_bayt: String(b * 1048576), blok_bayt: r.blok_bayt, sure_s: r.sure_s, mbps: r.mbps,
                 minflt: r.minflt, majflt: r.majflt, inblock_kb: r.inblock_kb, checksum: r.checksum } };
    },
    async "/api/baski"(_, V) {
      await uyu(2500);
      return { kod: 0, sure: 0, cikti: V.baski_log, seri: V.baski_tum.filter((r) => r.tekrar === "1"), ozet: V.baski_ozet.slice(0, 1) };
    },
    async "/api/hata"(_, V) { await uyu(1500); return { kod: 0, sure: 0, cikti: V.hata }; },
  };

  window.fetch = async (girdi, ayar = {}) => {
    const yol = typeof girdi === "string" ? girdi : girdi.url;
    if (!yol.startsWith("/api/")) return asilFetch(girdi, ayar);
    const is = ISLER[yol];
    if (!is) return yanit({ hata: "yok" }, 404);
    try { return yanit(await is(ayar.body ? JSON.parse(ayar.body) : {}, await VERI)); }
    catch (e) { return yanit({ hata: e.message }, 400); }
  };
}
