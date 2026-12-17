#!/usr/bin/env python3
"""sunum_veri.py VERI_DIZINI CIKTI.json - sunum için sayıları CSV'lerden çıkarır"""
import csv, json, os, statistics as st, sys
from collections import defaultdict
V = sys.argv[1]; S = os.path.join(V, "sonuclar")
def oku(a): return list(csv.DictReader(open(os.path.join(S, a))))
G = defaultdict(list); D = defaultdict(list)
for r in oku("olcum.csv"):
    k = (int(r["boyut_mb"]), r["yontem"], r["durum"]); G[k].append(float(r["mbps"])); D[k].append(float(r["inblock_kb"]) / 1024)
boy = sorted({k[0] for k in G}); bm = boy[-1]
m = lambda k: st.mean(G[k])
hiz = {d: {y: [round(m((b, y, d))) for b in boy] for y in ("read", "mmap", "direct")} for d in ("soguk", "sicak")}
disk = {f"{y}_{d}": round(st.mean(D[(bm, y, d)])) for y in ("read", "mmap", "direct") for d in ("soguk", "sicak")}
oran = {y: round(m((bm, y, "sicak")) / m((bm, y, "soguk")), 2) for y in ("read", "mmap", "direct")}
bo = oku("baski_ozet.csv")
def bm_(a):
    v = [float(x[a]) for x in bo if x[a] not in ("", "NA")]; return round(st.mean(v), 2)
t1 = [x for x in oku("baski.csv") if x["tekrar"] == "1"]
vmt = [{"adim": x["aciklama"], "yuzde": float(x["yuzde"])} for x in oku("vmtouch_kanit.csv")]
cg = defaultdict(list)
for r in oku("cgroup.csv"): cg[(r["kosul"], r["okuma"])].append(float(r["mbps"]))
out = dict(boy=boy, bm=bm, n=len(G[(bm, "read", "soguk")]), hiz=hiz, disk=disk, oran=oran,
           baski=dict(B_yari=bm_("B_yarilanma_s"), A_yari=bm_("A_yarilanma_s"), A_son=bm_("A_son_yuzde"),
                      oom=sum(int(float(x["oom_kill"])) for x in bo), n=len(bo), sinir=int(bo[0]["sinir_mb"]),
                      t=[float(x["zaman_s"]) for x in t1], A=[float(x["A_yuzde"]) for x in t1],
                      B=[float(x["B_yuzde"]) for x in t1], hog=[float(x["memhog_mb"]) for x in t1]),
           vmt=vmt, cg={f"{k[0]}_{k[1]}": round(st.mean(v)) for k, v in cg.items()})

import re
C = os.path.join(V, "cikti")
def st_say(ad, cagri=None):
    y = os.path.join(C, ad)
    if not os.path.exists(y): return None
    for sat in open(y):
        q = sat.split()
        if cagri and len(q) >= 5 and q[-1] == cagri: return int(q[3])
        if not cagri and q and q[-1] == "total": return int(q[2])
    return None
ortam = open(os.path.join(C, "ortam.txt")).read() if os.path.exists(os.path.join(C, "ortam.txt")) else ""
def oal(b):
    mm = re.search(rf"== {b}\n(.*?)\n", ortam); return mm.group(1).strip() if mm else ""
def rx(p, d="?"):
    mm = re.search(p, ortam, re.M); return mm.group(1).strip() if mm else d
F = defaultdict(list)
for r in oku("olcum.csv"):
    F[(int(r["boyut_mb"]), r["yontem"], r["durum"])].append(float(r["minflt"]))
tablo = [dict(y=y, d=d, ort=round(m((bm, y, d))), sd=round(st.stdev(G[(bm, y, d)])),
              disk=round(st.mean(D[(bm, y, d)])), flt=round(st.mean(F[(bm, y, d)])))
         for y in ("read", "mmap", "direct") for d in ("soguk", "sicak")]
oran_min = {y: round(min(m((b, y, "sicak")) / m((b, y, "soguk")) for b in boy), 2) for y in ("read", "mmap", "direct")}
cgo = {f"{r['kosul']}_{r['okuma']}": {k: float(v) for k, v in r.items() if k not in ("kosul", "okuma")} for r in oku("cgroup_ozet.csv")}
ht = open(os.path.join(C, "hata_testleri.txt")).read()
k9 = re.search(r"Test 4.*?Resident Pages:.*?([\d.]+)%", ht, re.S)
out.update(strace=dict(r4k=st_say("strace_read_4K.txt", "read"), r1m=st_say("strace_read_1M.txt", "read"),
                       mmap_top=st_say("strace_mmap_0.txt"), dir1m=st_say("strace_direct_1M.txt", "read")),
           ortam=dict(dagitim=oal("Dağıtım").replace("PRETTY_NAME=", "").strip('"'),
                      cekirdek=(oal("Çekirdek").split() + ["?"] * 3)[2], ncpu=rx(r"^CPU\(s\):\s+(\d+)"),
                      ram=rx(r"Mem:\s+(\d+)", "0"), ra=rx(r"read_ahead_kb: (\d+)"),
                      fs=rx(r"== Veri dizini ve dosya sistemi\n.*\n\S+\s+(\S+)")),
           tablo=tablo, oran_min=oran_min, cgo=cgo, kill9=float(k9.group(1)) if k9 else None,
           A_disk=round(st.mean(float(x["A_sonra_disk_kb"]) for x in bo) / 1024))
json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
print("yazıldı", sys.argv[2])
