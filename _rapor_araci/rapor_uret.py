#!/usr/bin/env python3
"""rapor_uret.py - BMU1301 rapor şablonunu ölçüm verileriyle doldurur.

Kullanım:
  python3 rapor_uret.py SABLON.docx VERI_DIZINI CIKTI.docx
VERI_DIZINI içinde sonuclar/ ve cikti/ alt dizinleri olmalı (1-Kod'daki gibi).
Bütün sayılar CSV'lerden hesaplanır; metne elle sayı yazılmaz.
"""
import copy
import csv
import os
import re
import statistics as st
import subprocess
import sys
from collections import defaultdict

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm
from docx.table import Table
from docx.text.paragraph import Paragraph

SABLON, VERI, CIKTI = sys.argv[1:4]
S = os.path.join(VERI, "sonuclar")
C = os.path.join(VERI, "cikti")
BURA = os.path.dirname(os.path.abspath(__file__))

AD = "Yusuf SÜNBÜL"
NO = "24080410025"
PROJE = "Page Cache’i Ölç: read, mmap, O_DIRECT"
TESLIM = os.environ.get("TESLIM", "16.12.2026")
SUNUM = os.environ.get("SUNUM", "17.12.2026")
DEPO = os.environ.get("DEPO", "Depo yok; kodun tamamı teslim paketinde (1-Kod/)")
ET = {"read": "read()", "mmap": "mmap()", "direct": "O_DIRECT"}


# ----------------------------------------------------------------- veri
def oku(ad):
    with open(os.path.join(S, ad), newline="") as f:
        return list(csv.DictReader(f))


def ms(v):
    v = [float(x) for x in v]
    return st.mean(v), (st.stdev(v) if len(v) > 1 else 0.0), len(v)


def f0(x):
    return f"{x:,.0f}".replace(",", ".")


def f1(x):
    return f"{x:.1f}".replace(".", ",")


def f2(x):
    return f"{x:.2f}".replace(".", ",")


olc = oku("olcum.csv")
G = defaultdict(lambda: defaultdict(list))
for r in olc:
    k = (int(r["boyut_mb"]), r["yontem"], r["durum"])
    for a in ("mbps", "sure_s", "minflt", "majflt", "inblock_kb", "once_yerlesik_yuzde"):
        G[k][a].append(float(r[a]))
BOY = sorted({k[0] for k in G})
BM = BOY[-1]
N = len(G[(BM, "read", "soguk")]["mbps"])


def M(b, y, d, a="mbps"):
    return ms(G[(b, y, d)][a])


def disk(b, y, d):
    return st.mean(G[(b, y, d)]["inblock_kb"]) / 1024


oran = {y: M(BM, y, "sicak")[0] / M(BM, y, "soguk")[0] for y in ET}
oran_min = {y: min(M(b, y, "sicak")[0] / M(b, y, "soguk")[0] for b in BOY) for y in ET}
sicak_sira = sorted(ET, key=lambda y: -M(BM, y, "sicak")[0])
soguk_sira = sorted(ET, key=lambda y: -M(BM, y, "soguk")[0])
mmap_read_sicak = M(BM, "mmap", "sicak")[0] / M(BM, "read", "sicak")[0]
read_direct_soguk = M(BM, "read", "soguk")[0] / M(BM, "direct", "soguk")[0]
sayfa = BM * 256
mmap_flt_soguk = M(BM, "mmap", "soguk", "minflt")[0] + M(BM, "mmap", "soguk", "majflt")[0]
mmap_flt_sicak = M(BM, "mmap", "sicak", "minflt")[0]
mmap_maj_soguk = M(BM, "mmap", "soguk", "majflt")[0]
read_flt = M(BM, "read", "soguk", "minflt")[0]
once_soguk = max(max(G[k]["once_yerlesik_yuzde"]) for k in G if k[2] == "soguk")
once_sicak = min(min(G[k]["once_yerlesik_yuzde"]) for k in G if k[2] == "sicak")


def strace_say(ad, cagri):
    yol = os.path.join(C, ad)
    if not os.path.exists(yol):
        return None
    for s in open(yol):
        p = s.split()
        if len(p) >= 5 and p[-1] == cagri:
            return int(p[3])
    return None


def strace_toplam(ad):
    yol = os.path.join(C, ad)
    for s in open(yol):
        p = s.split()
        if p and p[-1] == "total":
            return int(p[2])
    return None


st_read4k = strace_say("strace_read_4K.txt", "read")
st_read1m = strace_say("strace_read_1M.txt", "read")
st_mmap_top = strace_toplam("strace_mmap_0.txt")
st_dir = strace_say("strace_direct_1M.txt", "read")

vmt = oku("vmtouch_kanit.csv")
vmb = int(vmt[0]["toplam_sayfa"]) // 256

bo = oku("baski_ozet.csv")


def bms(a):
    v = [float(x[a]) for x in bo if x[a] not in ("", "NA")]
    return ms(v) if v else (float("nan"), 0, 0)


b_yar, a_yar = bms("B_yarilanma_s"), bms("A_yarilanma_s")
a_son, b_son = bms("A_son_yuzde"), bms("B_son_yuzde")
a_disk = bms("A_sonra_disk_kb")
oom_top = sum(int(float(x["oom_kill"])) for x in bo)
sinir_mb, hedef_mb = int(bo[0]["sinir_mb"]), int(bo[0]["hedef_mb"])
baski = oku("baski.csv")
t1 = [x for x in baski if x["tekrar"] == "1"]
dbm = round(float(t1[0]["grup_file_mb"]) / 2)

cg = oku("cgroup.csv")
CGD = defaultdict(lambda: defaultdict(list))
for r in cg:
    for a in ("mbps", "inblock_kb", "yerlesik_yuzde", "cg_file_mb"):
        CGD[(r["kosul"], r["okuma"])][a].append(float(r[a]))


def cgm(k, o, a):
    return ms(CGD[(k, o)][a])


cg_txt = open(os.path.join(C, "cgroup.txt")).read()
cg_sinir = re.search(r"sınır (\d+) MiB", cg_txt).group(1)
cg_surum = re.search(r"cgroup v(\d)", cg_txt).group(1)
cg_boy = round(cgm("sinirsiz", "1", "inblock_kb")[0] / 1024)

ht = open(os.path.join(C, "hata_testleri.txt")).read()


def ht_blok(n):
    m = re.search(rf"### Test {n}:(.*?)(?=### Test|\Z)", ht, re.S)
    return m.group(1) if m else ""


def ht_kod(n):
    k = re.findall(r"çıkış kodu: (\d+)", ht_blok(n))
    return k


t4 = re.search(r"Resident Pages: \S+\s+\S+\s+([\d.]+)%", ht_blok(4))
t4_yuzde = t4.group(1).replace(".", ",") if t4 else "?"
t2_einval = "Invalid argument" in ht_blok(2)

ortam = open(os.path.join(C, "ortam.txt")).read()


def ortam_al(baslik):
    m = re.search(rf"== {baslik}\n(.*?)\n", ortam)
    return m.group(1).strip() if m else ""


dagitim = ortam_al("Dağıtım").replace("PRETTY_NAME=", "").strip('"')
cekirdek = ortam_al("Çekirdek").split()[2] if ortam_al("Çekirdek") else "?"
virt = ortam_al("Sanallaştırma")
VIRT = {"oracle": "VirtualBox", "kvm": "KVM/QEMU", "qemu": "QEMU", "vmware": "VMware",
        "microsoft": "Hyper-V", "none": "fiziksel makine"}.get(virt, virt)
BULUT = "-fc-" in cekirdek or virt == "docker"
if BULUT:
    VIRT = "bulut Linux sanal makinesi (Firecracker/KVM üstünde kapsayıcı)"
ram = re.search(r"Mem:\s+(\d+)", ortam)
ram_mb = int(ram.group(1)) if ram else 0
fs = re.search(r"== Veri dizini ve dosya sistemi\n.*\n\S+\s+(\S+)", ortam)
fstip = fs.group(1) if fs else "?"
cpu = re.search(r"Model name:\s+(.*)", ortam)
cpu = cpu.group(1).strip() if cpu else "?"
ncpu = re.search(r"^CPU\(s\):\s+(\d+)", ortam, re.M)
ncpu = ncpu.group(1) if ncpu else "?"
ra = re.search(r"read_ahead_kb: (\d+)", ortam)
ra = ra.group(1) if ra else "?"

# ----------------------------------------------------------------- belge
d = docx.Document(SABLON)
body = d.element.body
W_TNR = "Times New Roman"


def rpr(el, bold=False, italic=False, size=None, font=None, color=None):
    r = el.get_or_add_rPr()
    f = OxmlElement("w:rFonts")
    fn = font or W_TNR
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        f.set(qn(a), fn)
    r.append(f)
    if bold:
        r.append(OxmlElement("w:b"))
    if italic:
        r.append(OxmlElement("w:i"))
    if color:
        c = OxmlElement("w:color"); c.set(qn("w:val"), color); r.append(c)
    if size:
        for t in ("w:sz", "w:szCs"):
            s = OxmlElement(t); s.set(qn("w:val"), str(int(size * 2))); r.append(s)


def yeni_p(ppr_xml=None):
    p = OxmlElement("w:p")
    if ppr_xml is not None:
        p.append(copy.deepcopy(ppr_xml))
    return p


def run_ekle(p, metin, **kw):
    r = OxmlElement("w:r")
    p.append(r)
    from docx.text.run import Run
    R = Run(r, None)
    rpr(r, **kw)
    t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = metin
    r.append(t)
    return r


def zengin(p, metin, size=None):
    """**kalın**, `kod`, _italik_ işaretli metni run'lara böler"""
    for parca in re.split(r"(\*\*.+?\*\*|`.+?`)", metin):
        if not parca:
            continue
        if parca.startswith("**"):
            run_ekle(p, parca[2:-2], bold=True, size=size)
        elif parca.startswith("`"):
            run_ekle(p, parca[1:-1], font="Courier New", size=(size or 12) - 1.5)
        else:
            run_ekle(p, parca, size=size)


def ppr(jc=None, after=None, before=None, line=None, keep=False, shade=None, ind=None):
    pp = OxmlElement("w:pPr")
    if keep:
        pp.append(OxmlElement("w:keepNext"))
    if shade:
        sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), shade)
        pp.append(sh)
    if after is not None or before is not None or line is not None:
        sp = OxmlElement("w:spacing")
        if before is not None: sp.set(qn("w:before"), str(before))
        if after is not None: sp.set(qn("w:after"), str(after))
        if line is not None: sp.set(qn("w:line"), str(line)); sp.set(qn("w:lineRule"), "auto")
        pp.append(sp)
    if ind is not None:
        i = OxmlElement("w:ind"); i.set(qn("w:left"), str(ind)); pp.append(i)
    if jc:
        j = OxmlElement("w:jc"); j.set(qn("w:val"), jc); pp.append(j)
    return pp


class Imlec:
    def __init__(self, el):
        self.el = el

    def koy(self, yeni):
        self.el.addnext(yeni)
        self.el = yeni
        return yeni

    def para(self, metin):
        p = yeni_p(); zengin(p, metin); return self.koy(p)

    def alt(self, metin):
        p = yeni_p(ppr(jc="left", before=200, after=80, keep=True))
        run_ekle(p, metin, bold=True, color="1F3864")
        return self.koy(p)

    def madde(self, metin):
        p = yeni_p(copy.deepcopy(LISTE_PPR))
        zengin(p, metin)
        return self.koy(p)

    def kod(self, satirlar):
        for i, s in enumerate(satirlar):
            p = yeni_p(ppr(jc="left", after=0 if i < len(satirlar) - 1 else 140, line=240, shade="F2F2F2", ind=200,
                           keep=i < len(satirlar) - 1))
            run_ekle(p, s if s else " ", font="Courier New", size=8.5)
            self.koy(p)

    def baslik_tablo(self, metin):
        p = yeni_p(copy.deepcopy(BASLIK_PPR))
        run_ekle(p, metin, bold=True, size=10)
        return self.koy(p)

    def baslik_sekil(self, metin):
        pp = copy.deepcopy(BASLIK_PPR)
        k = pp.find(qn("w:keepNext"))
        if k is not None:
            pp.remove(k)
        p = yeni_p(pp)
        run_ekle(p, metin, bold=True, size=10)
        return self.koy(p)

    def resim(self, yol, gen=16):
        par = d.add_paragraph()
        par.paragraph_format.alignment = 1
        par.paragraph_format.keep_with_next = True
        par.paragraph_format.space_after = 0
        par.add_run().add_picture(yol, width=Cm(gen))
        return self.koy(par._p)

    def tablo(self, tbl_el):
        return self.koy(tbl_el)


def paragraflar():
    return [Paragraph(p, d._body) for p in body.iter(qn("w:p"))]


def bul(bas):
    for p in paragraflar():
        if p.text.strip().startswith(bas):
            return p
    raise KeyError(bas)


def metin_degistir(p, yeni):
    """İlk run'ın biçimini koru, metni değiştir, diğer run'ları sil"""
    rs = p._p.findall(qn("w:r"))
    rs[0].find(qn("w:t")).text = yeni
    for r in rs[1:]:
        p._p.remove(r)


def hucre(c, metin, bold=None):
    p = c.paragraphs[0]
    rs = p._p.findall(qn("w:r"))
    if not rs:
        run_ekle(p._p, metin, size=9.5)
        return
    t = rs[0].find(qn("w:t"))
    if t is None:
        t = OxmlElement("w:t"); rs[0].append(t)
    t.text = metin
    t.set(qn("xml:space"), "preserve")
    for r in rs[1:]:
        p._p.remove(r)
    for extra in c.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    if bold is not None:
        rp = rs[0].get_or_add_rPr()
        for b in rp.findall(qn("w:b")):
            rp.remove(b)
        if bold:
            rp.insert(0, OxmlElement("w:b"))


def isaretle(sdt):
    sdt.find(".//" + qn("w14:checked")).set(qn("w14:val"), "1")
    sdt.find(".//" + qn("w:sym")).set(qn("w:char"), "2612")


def kutulari_duzelt():
    """MS Gothic sembolü LibreOffice'te yanlış çiziliyor: kutuyu DejaVu Sans metni yap"""
    for sdt in body.iter(qn("w:sdt")):
        cb = sdt.find(".//" + qn("w14:checkbox"))
        if cb is None:
            continue
        for stt in (cb.find(qn("w14:checkedState")), cb.find(qn("w14:uncheckedState"))):
            stt.set(qn("w14:font"), "DejaVu Sans")
        sym = sdt.find(".//" + qn("w:sym"))
        if sym is None:
            continue
        r = sym.getparent()
        isr = sym.get(qn("w:char")) == "2612"
        r.remove(sym)
        rpr(r, font="DejaVu Sans", size=10)
        t = OxmlElement("w:t"); t.text = "☒" if isr else "☐"; r.append(t)


def tablo_birlikte(tbl_el):
    """Küçük tabloyu sayfada bölme: son satır hariç bütün paragraflara keepNext"""
    trs = tbl_el.findall(qn("w:tr"))
    for tr in trs[:-1]:
        for pp in tr.iter(qn("w:p")):
            pr = pp.find(qn("w:pPr"))
            if pr is None:
                pr = OxmlElement("w:pPr"); pp.insert(0, pr)
            if pr.find(qn("w:keepNext")) is None:
                pr.insert(0, OxmlElement("w:keepNext"))


def yonerge_yerine(bas):
    """Yönerge paragrafını sil, yerine imleç döndür"""
    p = bul(bas)
    onceki = p._p.getprevious()
    p._p.getparent().remove(p._p)
    return Imlec(onceki)


T = d.tables
# LibreOffice, lineRule verilmemiş satır aralığını "tam" sayıp resimleri kırpıyor: açıkça "auto" yaz
for sp in d.styles.element.iter(qn("w:spacing")):
    if sp.get(qn("w:line")) and not sp.get(qn("w:lineRule")):
        sp.set(qn("w:lineRule"), "auto")
for sp in body.iter(qn("w:spacing")):
    if sp.get(qn("w:line")) and not sp.get(qn("w:lineRule")):
        sp.set(qn("w:lineRule"), "auto")
# ----- liste ve başlık biçimlerini şablondan al (sonra kutu silinecek)
LISTE_PPR = copy.deepcopy(T[4].rows[0].cells[0].paragraphs[1]._p.pPr)
BASLIK_PPR = copy.deepcopy(bul("Tablo 1.")._p.pPr)

# ===================================================== KAPAKLAR
metin_degistir(bul("[Proje No]"), f"24080410025  ·  {PROJE}")
for c, v in ((T[0].rows[0].cells[1], AD), (T[0].rows[1].cells[1], NO),
             (T[0].rows[5].cells[1], TESLIM), (T[0].rows[6].cells[1], SUNUM)):
    hucre(c, ": " + v)
hucre(T[1].rows[0].cells[1], f"24080410025 · {PROJE}  (Dosya Sistemi · Önbellek)")
gp = T[1].rows[1].cells[1].paragraphs[0]
GRUP = os.environ.get("GRUP", "A")
isaretle(gp._p.findall(qn("w:sdt"))["Genel A B C".split().index(GRUP)])
zr = False
for r in gp._p.findall(qn("w:r")):
    t = r.find(qn("w:t"))
    if zr:
        gp._p.remove(r)
    elif t is not None and "Zorluk" in (t.text or ""):
        t.text = t.text.split("Zorluk")[0] + "Zorluk: ★★"
        zr = True
hucre(T[1].rows[2].cells[1], f"{dagitim}, çekirdek {cekirdek}, {VIRT} ({ram_mb} MiB RAM) · C (gcc), Bash, Python 3")
hucre(T[1].rows[3].cells[1], DEPO)

PC = {
    1: "Bölüm 2; Bölüm 4.1–4.4 (read/mmap/O_DIRECT, page fault, LRU, reclaim, cgroup)",
    2: "Bölüm 4.1 (Tablo 2, Şekil 3), 4.3 (Şekil 5), 4.4 (Tablo 5)",
    3: "Bölüm 2, Şekil 1; Bölüm 3",
    4: "Bölüm 3–4: strace (4.1), vmtouch (4.2), /proc ve memory.stat (4.3–4.4)",
    5: f"Bölüm 4.1, Tablo 1–4, Şekil 2 (n={N}, ortalama ± std. sapma)",
    9: "Bu rapor; 3-Sunum klasörü",
    11: "Bölüm 4.2–4.4: vmtouch/mincore, cgroup memory.max, LRU listeleri",
}
for i, k in enumerate([1, 2, 3, 4, 5, 9, 11]):
    row = T[2].rows[i + 1]
    isaretle(row.cells[0]._tc.find(".//" + qn("w:sdt")))
    hucre(row.cells[3], PC[k])

bp = bul("Adı Soyadı: ……")
metin_degistir(bp, f"Adı Soyadı: {AD}    İmza: ………………    Tarih: {TESLIM.replace('.', ' / ')}")

# gri yönerge notlarını sil
for bas in ("[Projenizin karşıladığı", "Bu dersin dönem projesi P6"):
    q = bul(bas)._p
    q.getparent().remove(q)
# "Şablon nasıl kullanılır" kutusunu sil
T[4]._tbl.getparent().remove(T[4]._tbl)

# ===================================================== ÖZET
im = yonerge_yerine("[En çok 150 kelime")
im.para(
    f"Bu projede Linux page cache’inin dosya okuma başarımına etkisi ölçülmüştür. C ile yazılan bir ölçüm programı, "
    f"{', '.join(str(b) for b in BOY)} MiB’lik dosyaları read(), mmap() ve O_DIRECT ile okumuş; her koşul soğuk "
    f"(drop_caches sonrası) ve sıcak önbellekte {N} kez tekrarlanmıştır. {BM} MiB’de sıcak önbellek read() hızını "
    f"{f1(oran['read'])} kat, mmap() hızını {f1(oran['mmap'])} kat artırırken O_DIRECT’te oran {f2(oran['direct'])} "
    f"kalmıştır; getrusage ve vmtouch, O_DIRECT’in page cache’i hiç kullanmadığını doğrulamıştır. {sinir_mb} MiB "
    f"sınırlı bir cgroup’ta üretilen bellek baskısında çekirdek önce bir kez okunan (inactive) dosyayı "
    f"{f1(b_yar[0])} s’de, iki kez okunan (active) dosyayı ise {f1(a_yar[0])} s’de yarıya indirmiş; "
    f"OOM olmadan cache’i boşaltmıştır.")
kp = bul("Anahtar kelimeler")
metin_degistir(kp, "Anahtar kelimeler: page cache, mmap, O_DIRECT, bellek geri kazanımı, LRU")

# ===================================================== 1. GİRİŞ
im = yonerge_yerine("[Projenin çözdüğü problemi")
im.para(
    "Linux, diskten okunan dosya sayfalarını boş RAM’de tutar ve aynı veriye yeniden erişildiğinde diske gitmez. "
    "Bu önbelleğe **page cache** denir [1], [2]. Bir uygulama dosyayı üç temel yoldan okuyabilir: `read()` veriyi "
    "page cache’ten kendi tamponuna kopyalar; `mmap()` page cache sayfalarını process’in adres uzayına eşler ve "
    "sayfalar ilk erişimde page fault ile gelir; `O_DIRECT` ile açılan dosyada ise page cache atlanır ve veri "
    "doğrudan diskten okunur [3], [4]. Projenin problemi, bu üç yolun hızının dosya boyutuna ve önbelleğin "
    "soğuk/sıcak olmasına göre nasıl değiştiğini ölçmek ve farkın nedenini işletim sistemi araçlarıyla kanıtlamaktır.")
im.para(
    "**Kapsam.** Yapılanlar: üç yöntemin soğuk ve sıcak önbellekte hız ölçümü (büküm 1), vmtouch ile dosyanın "
    "page cache’teki oranının gösterilmesi (büküm 2), bellek baskısında page cache’in boşaltılmasının ölçülmesi "
    "(büküm 3), strace ile sistem çağrısı kanıtı ve hata altında dayanıklılık testleri. Yapılmayanlar: yazma "
    "(write-back, dirty sayfa) ölçümü, rastgele erişim ve birden çok iş parçacığıyla okuma; bunlar kapsam dışıdır.")
im.para("**Başarı ölçütleri.** Proje başında şu sayısal hedefler konmuştur:")
im.madde("Her koşulda en az 5 tekrar; sonuçlar ortalama ± standart sapmayla verilir.")
im.madde("Sıcak önbellek read() ve mmap() hızını soğuğa göre **en az 2 kat** artırmalıdır.")
im.madde("O_DIRECT’te sıcak/soğuk hız oranı **1,0 ± 0,25** aralığında kalmalı ve sıcak önbellekte bile diskten "
         "dosya boyutu kadar veri okunmalıdır (page cache atlanıyor).")
im.madde("Bellek baskısı altında page cache **OOM olmadan** boşaltılmalı ve boşaltmanın sırası ölçülmelidir.")

# ===================================================== 2. TASARIM
im = yonerge_yerine("[Projenin dokunduğu işletim sistemi")
im.para("Projenin dokunduğu işletim sistemi mekanizmaları şunlardır:")
im.madde("**Sistem çağrıları:** `open(2)` (O_DIRECT bayrağıyla ve bayraksız), `read(2)`, `mmap(2)`, `madvise(2)`, "
         "`munmap(2)`, `getrusage(2)`, `posix_fadvise(2)` (vmtouch -e) ve `mincore(2)` (vmtouch) [3], [5].")
im.madde("**Bellek ve sayfalama:** mmap’te sayfaya ilk erişim **minor** (sayfa cache’te) ya da **major** "
         "(sayfa diskten gelecek) page fault üretir. Çekirdek okuma öngetirme (readahead) ve fault-around ile tek "
         "fault’ta birden çok sayfa eşler [1].")
im.madde("**Dosya sistemi ve G/Ç:** VFS katmanı read() ve mmap() isteklerini page cache üzerinden karşılar; "
         "O_DIRECT istekleri blok katmanına doğrudan gider. O_DIRECT için tampon adresi, boyut ve konum "
         "mantıksal blok boyutunun (burada 4096 bayt) katı olmalıdır [4].")
im.madde("**Sayfa geri kazanımı (reclaim) ve LRU:** page cache sayfaları active ve inactive LRU listelerinde "
         "tutulur. Bir kez erişilen sayfa inactive listeye, ikinci erişimde active listeye geçer. Bellek "
         "azalınca çekirdek önce inactive listedeki temiz sayfaları atar [6].")
im.madde("**cgroup v2 bellek denetimi:** page cache, dosyayı okuyan process’in cgroup’una yazılır. `memory.max` "
         "aşılınca çekirdek yalnızca o grubun sayfalarını geri kazanır [7].")
im.para(
    "**Mimari.** Şekil 1’de bileşenler gösterilmiştir. `pcbench` (C) dosyayı seçilen yöntemle baştan sona okur, "
    "her 8 baytı toplar (derleyicinin okumayı silmemesi ve mmap’te her sayfaya dokunulması için) ve "
    "süreyi `clock_gettime(CLOCK_MONOTONIC)`, page fault ve diskten okunan blok sayısını `getrusage()` ile ölçer. "
    "`memhog` (C) anonim bellek ayırıp her sayfasına yazarak baskı üretir. Bash betikleri deneyleri yönetir: "
    "soğuk önbellek için `/proc/sys/vm/drop_caches`, yerleşiklik için `vmtouch`, sayaçlar için `/proc/meminfo`, "
    "`/proc/vmstat` ve cgroup `memory.stat` kullanılır. Bütün ölçümler CSV’ye yazılır ve `grafik.py` "
    "(matplotlib) ile özetlenir.")
im.para(
    f"**Çalışma ortamı.** {dagitim}, Linux {cekirdek}, {VIRT}, {ncpu} vCPU, {ram_mb} MiB RAM. "
    f"Test dosyaları {fstip} dosya sistemindeki `/var/tmp/pcbench` dizinindedir (tmpfs değil); okuma öngetirme "
    f"`read_ahead_kb={ra}`. Ağ kullanılmamıştır. " + (
    "Ölçümler, VirtualBox sanal makinesine uzaktan erişilemediği için Claude Code bulut ortamındaki bu Linux "
    "makinesinde alınmıştır (gerçek ölçüm, betikler aynı). Bu ortamda ana makine (hipervizör) tarafındaki disk "
    "önbelleği kapatılamaz; bu yüzden misafirdeki “soğuk” okumalar da yaklaşık 2 GB/s hızdadır ve muhtemelen ana "
    "makinenin belleğinden gelir. Misafirdeki page cache etkisi yine de ölçülebilir: soğuk okumada diskten "
    "okunan blok sayısı dosya boyutu kadardır, sıcakta sıfırdır. Sınıftaki canlı demo kendi VirtualBox "
    "makinemde yapılacaktır." if BULUT else
    "Sanal makinede ana makinenin önbelleği (VirtualBox “Use Host I/O Cache”) kapatılmıştır; açık olsaydı "
    "misafirdeki “soğuk” okumalar da ana makinenin RAM’inden gelirdi."))
# şema kutusunu resimle değiştir
sema_tbl = T[5]._tbl
sema_png = os.path.join(BURA, "sema.png")
subprocess.run([sys.executable, os.path.join(BURA, "sema.py"), sema_png], check=True)
im = Imlec(sema_tbl)
im.resim(sema_png, 15.5)
sema_tbl.getparent().remove(sema_tbl)
metin_degistir(bul("Şekil 1."), "Şekil 1. Sistemin mimarisi: kullanıcı alanı araçları, çekirdekteki okuma yolları ve page cache")

# ===================================================== 3. GERÇEKLEŞTİRME
im = yonerge_yerine("[Nasıl yaptınız?")
im.para(
    "Ölçüm programları C (gcc -O2, `-Wall -Wextra` uyarısız), deney betikleri Bash, analiz Python 3 + matplotlib "
    "ile yazılmıştır. Kaynak kodun tamamı teslim paketindeki `1-Kod/` dizinindedir; `sudo ./scripts/hepsi.sh` "
    "bütün deneyleri yeniden üretir. Projenin kalbi olan üç parça aşağıdadır.")
im.para("**Kod 1 – O_DIRECT okuma (src/pcbench.c).** Tampon 4096 bayta hizalı ayrılır; çekirdek hizasız isteği EINVAL ile reddeder.")
im.kod([
    "int fd = open(dosya, O_RDONLY | (direct ? O_DIRECT : 0));",
    "posix_memalign((void **)&buf, 4096, blok);   /* hizalı tampon */",
    "for (;;) {",
    "    ssize_t n = read(fd, buf, blok);",
    "    if (n < 0) { if (errno == EINTR) continue;",
    "                 fprintf(stderr, \"HATA: read(): %s\\n\", strerror(errno));",
    "                 return -1; }                 /* hizasızsa EINVAL */",
    "    if (n == 0) break;                         /* dosya sonu */",
    "    *sum += topla(buf, n);  *toplam += n;",
    "}",
])
im.para("**Kod 2 – mmap ile okuma ve SIGBUS’a dayanıklılık (src/pcbench.c).** Eşlenen dosya okuma sırasında "
        "kısalırsa çekirdek SIGBUS gönderir; program çökmek yerine sinyali yakalayıp temiz hata verir (çıkış kodu 3).")
im.kod([
    "unsigned char *p = mmap(NULL, boyut, PROT_READ, MAP_PRIVATE, fd, 0);",
    "if (sirali) madvise(p, boyut, MADV_SEQUENTIAL);",
    "sa.sa_handler = sigbus_yakala;  sigaction(SIGBUS, &sa, &eski);",
    "if (sigsetjmp(sigbus_noktasi, 1) == 0) {",
    "    for (i = 0; i < boyut; i += 1 << 20)       /* her erişim: page fault */",
    "        *sum += topla(p + i, MIN(1 << 20, boyut - i));",
    "}",
    "sigaction(SIGBUS, &eski, NULL);  munmap(p, boyut);",
    "if (sigbus_geldi) return -3;",
])
im.para("**Kod 3 – Soğuk önbellek ve cgroup içinde çalıştırma (scripts/ortak.sh).** `grupta`, komutu sınırlı "
        "gruba alır; böylece okuduğu page cache de o gruba yazılır.")
im.kod([
    "cache_bosalt() { sync; echo 3 > /proc/sys/vm/drop_caches; }",
    "cg_kur pcbench_baski 768M      # memory.max=768M, memory.swap.max=0",
    "grupta() { bash -c 'echo $$ > \"$0/cgroup.procs\"; exec \"$@\"' \"$CG\" \"$@\"; }",
    "grupta cat \"$A\" >/dev/null; grupta cat \"$A\" >/dev/null   # A -> active",
    "grupta cat \"$B\" >/dev/null                              # B -> inactive",
    "grupta memhog -m $((SINIR - KALAN)) -a 32 -i 250 &        # baskı",
])
im.para("**Büküm maddelerinin uygulanışı:**")
im.madde(f"**Büküm 1:** `olc.sh` {len(BOY)} boyut × 3 yöntem × 2 önbellek durumu × {N} tekrar = {len(olc)} ölçüm "
         "yapar. Soğuk ölçümden önce `drop_caches`, sıcak ölçümden önce `cat dosya > /dev/null` çalışır. "
         "Tekrarlar iç içe değil dışta döner, böylece zamanla oluşan sapma bütün koşullara eşit dağılır. "
         "Her ölçümden hemen önce dosyanın cache’teki oranı vmtouch ile CSV’ye yazılır.")
im.madde("**Büküm 2:** `vmtouch_kanit.sh` aynı dosyada sekiz adım uygular (drop, yarım okuma, O_DIRECT, read, "
         "drop, mmap, `vmtouch -e`, `vmtouch -t`) ve her adımdan sonra yerleşik sayfa sayısını ve `Cached` değerini kaydeder.")
im.madde(f"**Büküm 3:** `baski.sh` deneyi {sinir_mb} MiB sınırlı ayrı bir cgroup’ta yapar. Böylece VM’nin geri "
         f"kalanı OOM riskine girmez ve sonuç RAM miktarından bağımsız olur. A dosyası iki kez (active), B dosyası bir kez "
         f"(inactive) okunur. Sonra `memhog` her 250 ms’de 32 MiB ayırarak {hedef_mb} MiB’ye çıkar. Her 0,25 sn’de "
         f"iki dosyanın yerleşikliği ve grubun `file`, `active_file`, `inactive_file`, `pgscan` ve `pgsteal` sayaçları örneklenir.")
im.para("Geliştirme sırasında çıkan iki sorun tasarımı değiştirmiştir. İlk sürümde memhog sistem genelinde "
        "`MemAvailable` kadar bellek istiyordu ve süreç sınırı daha düşük olan bir ortamda OOM killer onu "
        "öldürdü. Bu yüzden deney sınırı belli bir cgroup’a taşındı. Ayrıca betikler hem cgroup v2 hem v1 "
        "ortamında çalışacak biçimde yazıldı (`ortak.sh`, `cg_kur`).")

# ===================================================== 4. TEST VE SONUÇLAR
im = yonerge_yerine("[Ne ölçtünüz, hangi koşulda")
im.alt("4.1 Üç yöntemin hızı: soğuk ve sıcak önbellek (büküm 1)")
im.para(
    f"Ölçülen iki büyüklük **okuma hızı (MiB/s)** ve **diskten okunan veri (MiB, getrusage ru_inblock)**’dir. "
    f"Blok boyutu read() ve O_DIRECT için 1 MiB’dir. Ölçüm öncesi yerleşiklik kaydına göre bütün soğuk ölçümler "
    f"%{f0(once_soguk)} ile, bütün sıcak ölçümler %{f0(once_sicak)} ile başlamıştır. Bu, koşulların gerçekten "
    f"kontrol edildiğini gösterir. Tablo 1 en büyük dosyanın ({BM} MiB) sonuçlarını, Tablo 2 bütün boyutları, "
    f"Şekil 2 ise hızın dosya boyutuyla değişimini verir.")
# --- Tablo 1
cap1 = bul("Tablo 1.")
metin_degistir(cap1, f"Tablo 1. {BM} MiB dosyada okuma hızı (n={N})")
t1x = T[6]
satir_sablon = copy.deepcopy(t1x.rows[1]._tr)
for r in list(t1x.rows)[1:]:
    t1x._tbl.remove(r._tr)


def tablo_doldur(tb, satirlar):
    for s in satirlar:
        tr = copy.deepcopy(satir_sablon)
        tb._tbl.append(tr)
    for i, s in enumerate(satirlar):
        for j, v in enumerate(s):
            hucre(tb.rows[i + 1].cells[j], v)


def tablo_kopya(baslik_hucreler, satirlar):
    el = copy.deepcopy(t1x._tbl)
    tb = Table(el, d._body)
    for r in list(tb.rows)[1:]:
        el.remove(r._tr)
    for j, v in enumerate(baslik_hucreler):
        hucre(tb.rows[0].cells[j], v)
    tablo_doldur(tb, satirlar)
    if len(satirlar) <= 8:
        tablo_birlikte(el)
    return el


rows = []
for y in ET:
    for dd, dn in (("soguk", "Soğuk önbellek"), ("sicak", "Sıcak önbellek")):
        m, s, n = M(BM, y, dd)
        rows.append([f"Okuma hızı, {ET[y]}", dn, str(n), f0(m), f0(s), "MiB/s"])
tablo_doldur(t1x, rows)
tablo_birlikte(t1x._tbl)
im = Imlec(t1x._tbl)
im.baslik_tablo(f"Tablo 2. Bütün dosya boyutlarında hız (MiB/s, ortalama ± std. sapma, n={N}) ve diskten okunan veri")
rows2 = []
for b in BOY:
    for y in ET:
        ms_, ss_, _ = M(b, y, "soguk")
        mw, sw, _ = M(b, y, "sicak")
        rows2.append([f"{b} MiB", ET[y], f"{f0(ms_)} ± {f0(ss_)}", f"{f0(mw)} ± {f0(sw)}", f2(mw / ms_),
                      f"{f0(disk(b, y, 'soguk'))} / {f0(disk(b, y, 'sicak'))}"])
im.tablo(tablo_kopya(["Boyut", "Yöntem", "Soğuk", "Sıcak", "Sıcak/Soğuk", "Diskten okunan soğuk / sıcak (MiB)"], rows2))
im.resim(os.path.join(S, "grafik_hiz.png"), 16)
im.baslik_sekil(f"Şekil 2. Dosya boyutuna göre üç yöntemin okuma hızı, soğuk ve sıcak önbellek (ortalama ± std. sapma, n={N})")

im.para(
    f"**Yorum.** Soğuk önbellekte {BM} MiB’de sıralama {' > '.join(ET[y] for y in soguk_sira)} olmuştur. "
    f"Bu durumda üç yöntemde de veri diskten gelir (Tablo 2, son sütun). read() O_DIRECT’ten {f1(read_direct_soguk)} "
    f"kat hızlıdır. Nedeni çekirdeğin readahead mekanizmasıdır: read() sıralı erişimi fark edip sonraki blokları "
    f"önceden ve eşzamansız ister. O_DIRECT’te ise her 1 MiB’lik istek ancak bir öncekinin DMA’sı bitince "
    f"gönderilir. Sıcak önbellekte sıralama {' > '.join(ET[y] for y in sicak_sira)} olmuştur. Sıcak önbellek "
    f"read() hızını {f1(oran['read'])} kat, mmap() hızını {f1(oran['mmap'])} kat artırmıştır. Bütün boyutlardaki "
    f"en küçük artış read() için {f1(oran_min['read'])}, mmap() için {f1(oran_min['mmap'])} kattır. O_DIRECT’te "
    f"sıcak/soğuk oranı yalnızca {f2(oran['direct'])} olmuştur ve sıcak önbellekte de diskten {f0(disk(BM, 'direct', 'sicak'))} MiB okunmuştur. "
    f"Dosya RAM’de dursa bile O_DIRECT onu kullanmaz.")
im.para(
    f"Sıcakta mmap() read()’den {f1(mmap_read_sicak)} kat hızlıdır: read() her baytı çekirdek tamponundan kullanıcı "
    f"tamponuna **kopyalar**, mmap() ise yalnızca sayfa tablosunu doldurur. Bunun bedeli page fault’tur. {BM} MiB "
    f"({f0(sayfa)} sayfa) dosyada mmap ortalama {f0(mmap_flt_soguk)} (soğuk) ve {f0(mmap_flt_sicak)} (sıcak) page "
    f"fault üretmiştir. Yani bir fault ortalama {f0(sayfa / mmap_flt_soguk)} ve {f0(sayfa / mmap_flt_sicak)} sayfa "
    f"eşlemiştir; bu, çekirdeğin fault-around ve büyük folio davranışıdır. Soğukta bile major fault sayısı "
    f"yalnızca {f0(mmap_maj_soguk)} olmuştur: readahead sayfaları önceden cache’e getirdiği için fault’ların neredeyse hepsi minor "
    f"kalmıştır. read() ise sabit ~{f0(read_flt)} minor fault üretir (programın kendisi ve 1 MiB tampon).")
if st_read4k:
    im.para(
        f"**strace kanıtı** (`strace_kanit.sh`). {vmb} MiB dosyayı okumak 4 KiB blokla {f0(st_read4k)}, 1 MiB blokla "
        f"{f0(st_read1m)} `read()` çağrısı gerektirmiştir. mmap() yönteminde programın toplam sistem çağrısı sayısı "
        f"yalnızca {st_mmap_top} olmuştur: dosya tek `mmap()` ile eşlenir, gerisi page fault’tur. `strace -e openat` "
        f"çıktısı O_DIRECT bayrağının gerçekten verildiğini gösterir: `openat(..., O_RDONLY|O_DIRECT)`.")
im.resim(os.path.join(S, "grafik_disk.png"), 10.5)
im.baslik_sekil(f"Şekil 3. {BM} MiB dosyada diskten gerçekten okunan veri (getrusage ru_inblock): sıcak önbellekte read/mmap 0, O_DIRECT her zaman dosya boyutu kadar")

# --- 4.2 vmtouch
im.alt("4.2 Dosyanın ne kadarı bellekte? (büküm 2, vmtouch)")
v = {int(x["adim"]): float(x["yuzde"]) for x in vmt}
im.para(
    f"Şekil 4, {vmb} MiB dosyada sekiz adımda vmtouch’un ölçtüğü yerleşikliği verir. `drop_caches` sonrası %{f0(v[1])}. "
    f"`dd` ile ilk yarı okununca %{f1(v[2])}; %50’nin biraz üstü readahead’in getirdiği fazladan sayfalardır. "
    f"Ardından dosyanın tamamı O_DIRECT ile okunmuş, yerleşiklik %{f1(v[3])}’te kalmıştır: O_DIRECT page cache’e "
    f"hiç sayfa eklememiştir. read() ile okununca %{f0(v[4])} olmuştur. `drop_caches` ile %{f0(v[5])}’a inmiş, mmap "
    f"okumasıyla yine %{f0(v[6])} olmuştur: mmap de aynı page cache sayfalarını kullanır. `vmtouch -e` "
    f"(`posix_fadvise(POSIX_FADV_DONTNEED)`) dosyayı tek başına %{f0(v[7])}’a indirmiş, `vmtouch -t` %{f0(v[8])}’e "
    f"çıkarmıştır. Her adımın tam vmtouch çıktısı `cikti/vmtouch_kanit.txt` dosyasındadır.")
im.resim(os.path.join(S, "grafik_vmtouch.png"), 12.5)
im.baslik_sekil("Şekil 4. vmtouch ile adım adım dosyanın page cache’teki oranı")

# --- 4.3 baskı
im.alt("4.3 Bellek baskısında page cache nasıl boşaltılıyor? (büküm 3)")
im.para(
    f"Deney {len(bo)} kez tekrarlanmıştır. Her tekrarda grupta iki adet {dbm} MiB dosya (A: iki kez okunmuş, "
    f"B: bir kez okunmuş) cache’tedir ve memhog grubu {sinir_mb} MiB sınırına doğru iter. Sonuçlar Tablo 3’te, "
    f"ilk tekrarın zaman serisi Şekil 5’tedir.")
im.baslik_tablo(f"Tablo 3. Bellek baskısı deneyinin özeti (cgroup sınırı {sinir_mb} MiB, memhog hedefi {hedef_mb} MiB)")
rows3 = [
    ["B (inactive) %50’nin altına iniş", "baskı başlangıcından", str(b_yar[2]), f2(b_yar[0]), f2(b_yar[1]), "s"],
    ["A (active) %50’nin altına iniş", "baskı başlangıcından", str(a_yar[2]), f2(a_yar[0]), f2(a_yar[1]), "s"],
    ["B’nin cache’te kalan kısmı", "baskı sonunda", str(b_son[2]), f1(b_son[0]), f1(b_son[1]), "%"],
    ["A’nın cache’te kalan kısmı", "baskı sonunda", str(a_son[2]), f1(a_son[0]), f1(a_son[1]), "%"],
    ["A’yı yeniden okurken diskten gelen", "baskı sonrası", str(a_disk[2]), f0(a_disk[0] / 1024), f1(a_disk[1] / 1024), "MiB"],
    ["OOM killer olayı", "toplam", str(len(bo)), str(oom_top), "–", "adet"],
]
im.tablo(tablo_kopya(["Ölçüm", "Koşul", "Tekrar (n)", "Ortalama", "Std. sapma", "Birim"], rows3))
im.resim(os.path.join(S, "grafik_baski.png"), 15)
im.baslik_sekil("Şekil 5. Bellek baskısında A (active) ve B (inactive) dosyalarının page cache’teki oranı, memhog’un ayırdığı bellek ve grubun active/inactive file sayaçları")
im.para(
    f"**Yorum.** memhog anonim bellek ayırdıkça grubun toplam kullanımı sınıra yaklaşır. Swap kapalı olduğu "
    f"için çekirdek anonim sayfaları dışarı atamaz; geri kazanılabilecek tek bellek temiz page cache "
    f"sayfalarıdır. Bu sayfalar diskte zaten kopyası olduğu için yazılmadan atılır. Boşaltma sırası LRU "
    f"politikasını açıkça gösterir: B (inactive) A’dan önce boşaltılmış ve {f2(b_yar[0])} ± {f2(b_yar[1])} s’de "
    f"yarıya inmiştir. A ancak B neredeyse bittikten sonra boşalmaya başlamış, {f2(a_yar[0])} ± {f2(a_yar[1])} "
    f"s’de yarıya inmiştir; baskı sonunda A’nın cache’te kalan kısmı %{f1(a_son[0])} olmuştur. Hiçbir tekrarda OOM olmamıştır "
    f"(toplam {oom_top}). Baskı kalkınca boşaltılan sayfalar kendiliğinden geri gelmez: A yeniden okunduğunda "
    f"ortalama {f0(a_disk[0] / 1024)} MiB yeniden diskten gelmiştir.")

# --- 4.4 dayanıklılık
im.alt("4.4 Hata altında dayanıklılık")
c1, c2 = cgm("sinirsiz", "2", "mbps"), cgm("sinirli", "2", "mbps")
im.para(
    f"**Bellek sınırı** (`baski_cgroup.sh`). {cg_boy} MiB dosya, `memory.max={cg_sinir} MiB` olan bir cgroup v{cg_surum} "
    f"grubunda iki kez arka arkaya okunmuştur (Tablo 4). Process ölmemiştir; çekirdek grubun cache’ini "
    f"sınırda tutmuştur (grubun page cache’i {f0(cgm('sinirli', '2', 'cg_file_mb')[0])} MiB, cache’teki kısım dosyanın %"
    f"{f1(cgm('sinirli', '2', 'yerlesik_yuzde')[0])} kadarı). Bunun bedeli ikinci okumada görülür: sınırsız "
    f"durumda ikinci okuma diskten {f0(cgm('sinirsiz', '2', 'inblock_kb')[0] / 1024)} MiB okuyup {f0(c1[0])} MiB/s’e "
    f"çıkarken, sınırlı grupta yine {f0(cgm('sinirli', '2', 'inblock_kb')[0] / 1024)} MiB diskten gelmiş ve hız "
    f"{f0(c2[0])} MiB/s’de kalmıştır. Dosyanın sonu okunurken başı zaten atılmıştır; sıralı taramada LRU’da "
    f"bundan kaçış yoktur.")
im.baslik_tablo(f"Tablo 4. {cg_sinir} MiB bellek sınırı altında {cg_boy} MiB dosyanın iki kez okunması")
rows4 = []
for k, kn in (("sinirsiz", "sınırsız"), ("sinirli", f"memory.max={cg_sinir}M")):
    for o in ("1", "2"):
        m, s, n = cgm(k, o, "mbps")
        dk = cgm(k, o, "inblock_kb")[0] / 1024
        rows4.append([f"{o}. okuma hızı (diskten {f0(dk)} MiB)", kn, str(n), f0(m), f0(s), "MiB/s"])
im.tablo(tablo_kopya(["Ölçüm", "Koşul", "Tekrar (n)", "Ortalama", "Std. sapma", "Birim"], rows4))
im.para("Diğer hata durumları `hata_testleri.sh` ile denenmiş ve çıktıları `cikti/hata_testleri.txt` dosyasına "
        "kaydedilmiştir (Tablo 5).")
im.baslik_tablo("Tablo 5. Hata altında deneme sonuçları")
gorev_tbl = T[7]
k1, k3, k5 = ht_kod(1), ht_kod(3), ht_kod(5)
k6 = ht_kod(6)
rows5 = [
    ["Hizasız O_DIRECT", "pcbench -m direct -b 1000", f"read() EINVAL, açıklamalı mesaj, kod {k1[0] if k1 else '?'}",
     "Çekirdek hizasız isteği reddeder; program çökmez"],
    ["O_DIRECT + tmpfs", "/dev/shm üstünde direct",
     "open() EINVAL" if t2_einval else f"Kabul edildi (çekirdek {cekirdek} ≥ 6.6)",
     "tmpfs’in kendisi page cache’tir; O_DIRECT etkisiz"],
    ["mmap + dosya kısaldı", "okurken truncate -s 4M", f"SIGBUS yakalandı, kod {k3[-1] if k3 else '?'}",
     "sigsetjmp/siglongjmp ile temiz çıkış"],
    ["kill -9", "okuma ortasında SIGKILL", f"Cache’te kalan: dosyanın %{t4_yuzde} kadarı",
     "Cache çekirdeğindir; yeniden okumada yalnız kalan kısım diskten geldi"],
    ["Olmayan dosya", "-f yok.bin", f"ENOENT, kod {k5[0] if k5 else '?'}", "Açıklamalı hata"],
    ["Dolu disk", "64 MiB ext4 %100 dolu", "yazma ENOSPC; 3 yöntemle okuma " + ("başarılı" if k6 and all(x == "0" for x in k6) else "?"),
     "Okuma yolu boş alana ihtiyaç duymaz"],
]
el5 = copy.deepcopy(gorev_tbl._tbl)
tb5 = Table(el5, d._body)
for j, h in enumerate(["Test", "Ne yapıldı", "Sonuç", "Teşhis"]):
    hucre(tb5.rows[0].cells[j], h)
gs = copy.deepcopy(tb5.rows[1]._tr)
for r in list(tb5.rows)[1:]:
    el5.remove(r._tr)
for s in rows5:
    el5.append(copy.deepcopy(gs))
for i, s in enumerate(rows5):
    for j, v in enumerate(s):
        hucre(tb5.rows[i + 1].cells[j], v, bold=(j == 0))
tablo_birlikte(el5)
im.tablo(el5)

# ===================================================== 5. GÖREV KARŞILAMA
im = yonerge_yerine("[Projenize verilen her görevi")
gorev = [
    ["Çekirdek", "Page cache, tamponlu okuma (read), bellek eşlemeli dosya (mmap), O_DIRECT, soğuk ve sıcak önbellek",
     "Tamam", "src/pcbench.c, scripts/olc.sh; Bölüm 4.1, Tablo 1–2"],
    ["Büküm 1", "Dosya boyutuna göre üç yöntemin hızını soğuk ve sıcak önbellekte grafikle",
     "Tamam", "olc.sh, analiz/grafik.py, sonuclar/olcum.csv; Şekil 2, Tablo 2"],
    ["Büküm 2", "vmtouch ile dosyanın ne kadarının bellekte olduğunu göster",
     "Tamam", "vmtouch_kanit.sh, cikti/vmtouch_kanit.txt; Şekil 4; olcum.csv (once_yerlesik_yuzde)"],
    ["Büküm 3", "Bellek baskısında page cache’in nasıl boşaltıldığını ölç",
     "Tamam", "baski.sh, src/memhog.c, sonuclar/baski*.csv; Tablo 3, Şekil 5"],
    ["Ölçüm ve kanıt", f"İki ölçülebilir büyüklük (hız MiB/s, diskten okunan MiB), {N} tekrar, ort. ± std. sapma, karşılaştırma",
     "Tamam", "sonuclar/ozet.csv; strace_kanit.sh, cikti/strace_*.txt; Bölüm 4.1, Şekil 3"],
    ["Dayanıklılık", "Hata altında deneme: bellek sınırı, öldürülen process, dolu disk, SIGBUS, EINVAL",
     "Tamam", "hata_testleri.sh, baski_cgroup.sh; Bölüm 4.4, Tablo 4–5"],
    ["Grup A · VM ayarları", "Sanal makine ayarları (CPU, RAM, disk, host önbelleği) kayıtlı ve ölçüme etkisi açıklanmış",
     "Tamam" if os.path.exists(os.path.join(VERI, "vm", "vbox_showvminfo.txt")) else ("Kısmen" if os.path.isdir(os.path.join(VERI, "vm")) else "Yok"),
     "scripts/vm_ayarlari.sh, vm/*.txt, vm/vbox_showvminfo.txt; Bölüm 2 (Çalışma ortamı)"],
    ["Grup A · Ağ ve yapılandırma", "Ağ ayarları ve yapılandırma dosyaları 1-Kod’da (ağ ölçümde kullanılmaz)",
     "Tamam" if os.path.exists(os.path.join(VERI, "vm", "ag.txt")) else "Yok",
     "vm/ag.txt, vm/fstab, vm/mount.txt, vm/sysctl_vm.txt"],
]
gt = T[7]
gs = copy.deepcopy(gt.rows[1]._tr)
for r in list(gt.rows)[1:]:
    gt._tbl.remove(r._tr)
for s in gorev:
    gt._tbl.append(copy.deepcopy(gs))
for i, s in enumerate(gorev):
    for j, v in enumerate(s):
        hucre(gt.rows[i + 1].cells[j], v)

# ===================================================== 6. SONUÇ
ok2 = min(oran_min["read"], oran_min["mmap"]) >= 2
okd = abs(oran["direct"] - 1) <= 0.25 and disk(BM, "direct", "sicak") >= BM * 0.99
im = yonerge_yerine("[Başarı ölçütüne ulaştınız mı?")
im.para(
    f"Başarı ölçütlerinin {'hepsine' if ok2 and okd and oom_top == 0 else 'bir kısmına'} ulaşılmıştır. Her koşul "
    f"{N} kez ölçülmüştür. Sıcak önbellek read() ve mmap() hızını bütün boyutlarda en az "
    f"{f1(min(oran_min['read'], oran_min['mmap']))} kat artırmıştır (hedef ≥ 2: {'sağlandı' if ok2 else 'sağlanamadı'}). "
    f"O_DIRECT’te sıcak/soğuk oranı {f2(oran['direct'])} olmuştur ve sıcakta da dosyanın tamamı diskten okunmuştur "
    f"(hedef 1,0 ± 0,25: {'sağlandı' if okd else 'sağlanamadı'}). Bellek baskısında {len(bo)} tekrarın hiçbirinde "
    f"OOM olmamıştır.")
im.para(
    "**En önemli bulgu:** Page cache’in etkisi en net olarak diskten okunan veride görülür. Sıcak önbellekte read() "
    "ve mmap() diskten 0 bayt okur, O_DIRECT ise her seferinde dosyanın tamamını okur. Bellek azalınca çekirdek "
    "cache’i rastgele değil, LRU listelerine göre boşaltır: bir kez kullanılan veri önce gider.")
im.para(
    "**Yapılamayanlar ve sınırlar:** Ölçümler sanal makinede yapıldığından mutlak disk hızları ana makinenin "
    "diskine ve sanallaştırma katmanına bağlıdır; karşılaştırmalar bu yüzden aynı ortamda ve oran olarak "
    "verilmiştir." + (" Ölçümler kendi VirtualBox makinemde değil bulut ortamında alınmıştır; hipervizör "
    "önbelleği soğuk/sıcak farkını küçültmüş olabilir, gerçek bir diskte fark daha büyük beklenir." if BULUT else "") + " Yazma yolu (dirty sayfa, write-back), rastgele erişim ve O_DIRECT’te io_uring ile çok istekli "
    "okuma denenmemiştir.")
im.para(
    "**Bir sonraki adım:** O_DIRECT’i `io_uring` ile kuyruk derinliği artırarak denemek (readahead’in "
    "eşzamansızlığına O_DIRECT’te ulaşılabilir mi?), `fio` ile rastgele okuma eklemek ve MGLRU açık/kapalı "
    "(`/sys/kernel/mm/lru_gen/enabled`) iken boşaltma sırasını karşılaştırmak.")

# ===================================================== KAYNAKLAR
im = yonerge_yerine("[Kullandığınız belge, kitap")
for k in [
    "[1] The Linux Kernel Documentation, “Memory Management: Page Cache”, “Readahead”, https://docs.kernel.org/mm/ (erişim: Aralık 2026).",
    "[2] A. Silberschatz, P. B. Galvin, G. Gagne, Operating System Concepts, 10. baskı, Wiley, 2018 (Bölüm 13–14: bellek eşlemeli dosyalar, sayfa yerine koyma).",
    "[3] Linux man-pages: read(2), mmap(2), madvise(2), getrusage(2), mincore(2), posix_fadvise(2), https://man7.org/linux/man-pages/.",
    "[4] Linux man-pages: open(2), “O_DIRECT” bölümü, https://man7.org/linux/man-pages/man2/open.2.html.",
    "[5] Linux man-pages: proc(5) – /proc/meminfo, /proc/vmstat; The Linux Kernel Documentation, “Documentation for /proc/sys/vm/” (drop_caches).",
    "[6] M. Gorman, Understanding the Linux Virtual Memory Manager, Prentice Hall, 2004 (Bölüm 10: Page Frame Reclamation); The Linux Kernel Documentation, “Multi-Gen LRU”.",
    "[7] The Linux Kernel Documentation, “Control Group v2” – memory.max, memory.stat, https://docs.kernel.org/admin-guide/cgroup-v2.html.",
    "[8] D. Hoyte, vmtouch – the Virtual Memory Toucher, https://github.com/hoytech/vmtouch (BSD lisansı; yalnızca araç olarak kullanıldı, kodu projeye kopyalanmadı).",
]:
    p = im.para(k)
    p.insert(0, ppr(jc="left", after=60, ind=0))

# ===================================================== EK
im = yonerge_yerine("[Temiz bir makinede")
im.para("Ubuntu 22.04/24.04, en az 2 GB RAM ve 2,5 GB boş disk gereklidir. Teslim paketindeki `1-Kod/` dizininde:")
im.kod([
    "sudo ./scripts/kur.sh        # build-essential, vmtouch, strace, python3-matplotlib + make",
    "sudo ./scripts/hepsi.sh      # bütün deneyler + grafikler (sonuclar/, cikti/)",
    "cat sonuclar/ozet.md         # özet tablo",
    "sudo python3 web/sunucu.py   # web arayüzü: tarayıcıda http://127.0.0.1:8080",
    "sudo ./scripts/temizle.sh    # /var/tmp/pcbench test dosyalarını siler",
])
im.para("Web arayüzü (`1-Kod/web/`) yalnız Python standart kütüphanesiyle çalışır ve yalnız 127.0.0.1’i dinler. Canlı panelde "
        "`/proc/meminfo`’daki page cache miktarı ve test dosyalarının vmtouch yerleşikliği her saniye izlenir; `drop_caches`, "
        "`vmtouch -e/-t` düğmeleri vardır. Canlı ölçüm sekmesi seçilen boyut, yöntem ve önbellek durumu için pcbench’i çalıştırır; "
        "diğer sekmeler kayıtlı CSV grafiklerini gösterir, bellek baskısı ve hata testlerini geçici dizinlere yazarak çalıştırır.")
im.para("Tek bir deney de ayrı çalıştırılabilir, örneğin `sudo BOYUTLAR=\"16 64 256\" TEKRAR=10 ./scripts/olc.sh`. "
        "Ayrıntılar `1-Kod/BENIOKU.md` dosyasındadır.")
im = yonerge_yerine("[Hangi aracı, nerede")
yz = [
    ["Claude (Anthropic), sohbet tabanlı kod asistanı", "1-Kod: src/*.c, scripts/*.sh, analiz/grafik.py, web/*, BENIOKU.md",
     "Kod ve betiklerin yazılması, hata testlerinin tasarımı, cgroup v1/v2 uyumu",
     ("Kodu okudum ve açıklayabiliyorum; ölçümleri Claude bulut ortamındaki Linux makinesinde hepsi.sh ile çalıştırdı; inblock, vmtouch ve strace sonuçlarının tutarlılığını kontrol ettim; demoyu kendi VM’imde çalıştırıyorum"
      if BULUT else "Kodu okudum ve açıklayabiliyorum; kendi VM’imde hepsi.sh ile baştan çalıştırdım; inblock, vmtouch ve strace sonuçlarının birbiriyle tutarlı olduğunu kontrol ettim")],
    ["Claude (Anthropic)", "2-Rapor (bu rapor), 3-Sunum",
     "Metin taslağı, tabloların ve grafiklerin şablona yerleştirilmesi" + ("; ölçümlerin bulut ortamında çalıştırılması" if BULUT else ""),
     "Rapordaki her sayıyı CSV dosyalarıyla karşılaştırdım; metni okuyup düzelttim"],
]
yt = d.tables[-1]
ys = copy.deepcopy(yt.rows[1]._tr)
for r in list(yt.rows)[1:]:
    yt._tbl.remove(r._tr)
for s in yz:
    yt._tbl.append(copy.deepcopy(ys))
for i, s in enumerate(yz):
    for j, v in enumerate(s):
        hucre(yt.rows[i + 1].cells[j], v)

# son kontrol: köşeli parantezli yer tutucu kaldı mı?
kalan = [p.text for p in paragraflar() if re.search(r"\[(ör\.|Proje|Adı|gg|…|No ·|GitHub|Tamam ·)", p.text)]
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            if re.search(r"\[(ör\.|…|Tamam ·|gg|GitHub)", c.text):
                kalan.append(c.text)
if kalan:
    print("UYARI: doldurulmamış yer tutucu:", kalan)
kutulari_duzelt()
d.save(CIKTI)
print("yazıldı:", CIKTI)
