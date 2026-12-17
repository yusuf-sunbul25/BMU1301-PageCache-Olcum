#!/usr/bin/env python3
"""grafik.py - Ölçüm CSV'lerinden özet tablolar ve grafikler üretir.

Girdi (../sonuclar):  olcum.csv, vmtouch_kanit.csv, baski.csv, baski_ozet.csv, cgroup.csv
Çıktı (../sonuclar):  ozet.csv, ozet.md, grafik_hiz.png, grafik_disk.png,
                      grafik_vmtouch.png, grafik_baski.png, cgroup_ozet.csv

Kullanım: python3 analiz/grafik.py   (eksik CSV'ler atlanır)
"""
import csv
import os
import statistics as st
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(KOK, "sonuclar")
YONTEM = ["read", "mmap", "direct"]
RENK = {"read": "#2a6fdb", "mmap": "#e07b1f", "direct": "#3a9e5c"}
ETIKET = {"read": "read()", "mmap": "mmap()", "direct": "O_DIRECT"}
DURUM = {"soguk": "Soğuk önbellek", "sicak": "Sıcak önbellek"}


def oku(ad):
    yol = os.path.join(S, ad)
    if not os.path.exists(yol):
        print(f"atlandı: {ad} yok")
        return None
    with open(yol, newline="") as f:
        return list(csv.DictReader(f))


def ort_sd(v):
    return (st.mean(v), st.stdev(v) if len(v) > 1 else 0.0)


def olcum():
    r = oku("olcum.csv")
    if not r:
        return
    g = defaultdict(lambda: defaultdict(list))
    for x in r:
        k = (int(x["boyut_mb"]), x["yontem"], x["durum"])
        for a in ("mbps", "sure_s", "majflt", "minflt", "inblock_kb", "once_yerlesik_yuzde"):
            g[k][a].append(float(x[a]))
    boyutlar = sorted({k[0] for k in g})
    satirlar = []
    for b in boyutlar:
        for y in YONTEM:
            for d in ("soguk", "sicak"):
                v = g.get((b, y, d))
                if not v:
                    continue
                m, s = ort_sd(v["mbps"])
                tm, ts = ort_sd(v["sure_s"])
                satirlar.append(dict(boyut_mb=b, yontem=y, durum=d, n=len(v["mbps"]),
                                     mbps_ort=round(m, 1), mbps_sd=round(s, 1),
                                     sure_ms_ort=round(tm * 1000, 2), sure_ms_sd=round(ts * 1000, 2),
                                     majflt_ort=round(st.mean(v["majflt"]), 1),
                                     minflt_ort=round(st.mean(v["minflt"]), 1),
                                     disk_mb_ort=round(st.mean(v["inblock_kb"]) / 1024, 1),
                                     once_cache_yuzde=round(st.mean(v["once_yerlesik_yuzde"]), 1)))
    with open(os.path.join(S, "ozet.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    with open(os.path.join(S, "ozet.md"), "w") as f:
        f.write("| Boyut (MiB) | Yöntem | Önbellek | n | Hız (MiB/s) ort ± sd | Süre (ms) ort ± sd "
                "| majflt | minflt | Diskten okunan (MiB) | Önce cache'te (%) |\n|" + "---|" * 10 + "\n")
        for x in satirlar:
            f.write(f"| {x['boyut_mb']} | {ETIKET[x['yontem']]} | {DURUM[x['durum']]} | {x['n']} | "
                    f"{x['mbps_ort']} ± {x['mbps_sd']} | {x['sure_ms_ort']} ± {x['sure_ms_sd']} | "
                    f"{x['majflt_ort']} | {x['minflt_ort']} | {x['disk_mb_ort']} | {x['once_cache_yuzde']} |\n")

    fig, eks = plt.subplots(1, 2, figsize=(11, 4.2), sharey=False)
    for ax, d in zip(eks, ("soguk", "sicak")):
        for y in YONTEM:
            xs, ms, ss = [], [], []
            for b in boyutlar:
                v = g.get((b, y, d))
                if v:
                    m, s = ort_sd(v["mbps"])
                    xs.append(b); ms.append(m); ss.append(s)
            ax.errorbar(xs, ms, yerr=ss, marker="o", capsize=4, color=RENK[y], label=ETIKET[y], lw=2)
        ax.set_xscale("log", base=2)
        ax.set_xticks(boyutlar)
        ax.set_xticklabels([str(b) for b in boyutlar])
        ax.set_xlabel("Dosya boyutu (MiB)")
        ax.set_ylabel("Okuma hızı (MiB/s)")
        ax.set_title(DURUM[d])
        ax.grid(alpha=.3)
        ax.legend()
    n = len(next(iter(g.values()))["mbps"])
    fig.suptitle(f"Dosya boyutuna göre üç yöntemin okuma hızı (ortalama ± std. sapma, n={n})")
    fig.tight_layout()
    fig.savefig(os.path.join(S, "grafik_hiz.png"), dpi=160)
    plt.close(fig)

    # Diskten okunan veri: page cache'in kanıtı
    fig, ax = plt.subplots(figsize=(7, 4))
    bmax = boyutlar[-1]
    lab, val, col = [], [], []
    for y in YONTEM:
        for d in ("soguk", "sicak"):
            v = g.get((bmax, y, d))
            if v:
                lab.append(f"{ETIKET[y]}\n{d.replace('soguk', 'soğuk').replace('sicak', 'sıcak')}")
                val.append(st.mean(v["inblock_kb"]) / 1024)
                col.append(RENK[y])
    ax.bar(lab, val, color=col)
    ax.set_ylabel("Diskten okunan (MiB, getrusage ru_inblock)")
    ax.set_title(f"{bmax} MiB dosya: diskten gerçekten okunan veri")
    ax.grid(axis="y", alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(S, "grafik_disk.png"), dpi=160)
    plt.close(fig)
    print("ozet.csv, ozet.md, grafik_hiz.png, grafik_disk.png")


def vmtouch():
    r = oku("vmtouch_kanit.csv")
    if not r:
        return
    fig, ax = plt.subplots(figsize=(9, 4))
    lab = [f"{x['adim']}. {x['aciklama']}" for x in r]
    val = [float(x["yuzde"]) for x in r]
    ax.barh(lab[::-1], val[::-1], color="#2a6fdb")
    for i, v in enumerate(val[::-1]):
        ax.text(v + 1, i, f"%{v:g}", va="center")
    ax.set_xlim(0, 110)
    ax.set_xlabel("Dosyanın page cache'teki oranı (%, vmtouch)")
    ax.set_title("vmtouch: adım adım page cache yerleşikliği")
    fig.tight_layout()
    fig.savefig(os.path.join(S, "grafik_vmtouch.png"), dpi=160)
    plt.close(fig)
    print("grafik_vmtouch.png")


def baski():
    r = oku("baski.csv")
    if not r:
        return
    t1 = [x for x in r if x["tekrar"] == "1"]
    z = [float(x["zaman_s"]) for x in t1]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(z, [float(x["A_yuzde"]) for x in t1], color="#2a6fdb", lw=2, label="A dosyası (2 kez okundu, active)")
    ax.plot(z, [float(x["B_yuzde"]) for x in t1], color="#e07b1f", lw=2, label="B dosyası (1 kez okundu, inactive)")
    ax.set_xlabel("Zaman (s)")
    ax.set_ylabel("Page cache'teki oran (%)")
    ax.set_ylim(-3, 105)
    ax.grid(alpha=.3)
    ax2 = ax.twinx()
    ax2.plot(z, [float(x["memhog_mb"]) for x in t1], color="#888", ls="--", label="memhog ayrılan (MiB)")
    ax2.plot(z, [float(x["grup_file_mb"]) for x in t1], color="#3a9e5c", ls=":", lw=2, label="Grubun page cache'i (MiB)")
    ax2.plot(z, [float(x["active_file_mb"]) for x in t1], color="#7b4fc9", ls="-.", lw=1.5, label="active_file (MiB)")
    ax2.plot(z, [float(x["inactive_file_mb"]) for x in t1], color="#c94f7b", ls="-.", lw=1.5, label="inactive_file (MiB)")
    ax2.set_ylabel("MiB")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, fontsize=8)
    ax.set_title("Bellek baskısında page cache'in boşaltılması (sınırlı cgroup, tekrar 1)")
    fig.tight_layout()
    fig.savefig(os.path.join(S, "grafik_baski.png"), dpi=160)
    plt.close(fig)
    print("grafik_baski.png")
    o = oku("baski_ozet.csv")
    if o:
        def sayi(a):
            return [float(x[a]) for x in o if x[a] not in ("NA", "")]
        for a in ("A_son_yuzde", "B_son_yuzde", "pgsteal_fark", "B_yarilanma_s", "A_yarilanma_s", "A_sonra_okuma_s",
                  "A_sonra_disk_kb", "oom_kill"):
            v = sayi(a)
            if v:
                m, s = ort_sd(v)
                print(f"  baskı {a}: {m:.2f} ± {s:.2f} (n={len(v)})")


def cgroup():
    r = oku("cgroup.csv")
    if not r:
        return
    g = defaultdict(lambda: defaultdict(list))
    for x in r:
        k = (x["kosul"], x["okuma"])
        for a in ("mbps", "inblock_kb", "yerlesik_yuzde", "cg_file_mb"):
            g[k][a].append(float(x[a]))
    with open(os.path.join(S, "cgroup_ozet.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kosul", "okuma", "n", "mbps_ort", "mbps_sd", "disk_mb_ort", "cache_yuzde_ort", "cg_file_mb_ort"])
        for k in sorted(g):
            v = g[k]
            m, s = ort_sd(v["mbps"])
            w.writerow([k[0], k[1], len(v["mbps"]), round(m, 1), round(s, 1),
                        round(st.mean(v["inblock_kb"]) / 1024, 1), round(st.mean(v["yerlesik_yuzde"]), 1),
                        round(st.mean(v["cg_file_mb"]), 1)])
    print("cgroup_ozet.csv")


if __name__ == "__main__":
    if not os.path.isdir(S):
        sys.exit("sonuclar/ dizini yok: önce scripts/olc.sh çalıştırın")
    olcum()
    vmtouch()
    baski()
    cgroup()
