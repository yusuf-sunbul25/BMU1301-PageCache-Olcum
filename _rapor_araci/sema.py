#!/usr/bin/env python3
"""Mimari şema (Şekil 1) -> sema.png"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

out = sys.argv[1] if len(sys.argv) > 1 else "sema.png"
fig, ax = plt.subplots(figsize=(10, 6.2))
ax.set_xlim(0, 100); ax.set_ylim(0, 64); ax.axis("off")

def kutu(x, y, w, h, metin, renk, kalin=False, fs=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc=renk, ec="#333", lw=1.6 if kalin else 1))
    ax.text(x + w / 2, y + h / 2, metin, ha="center", va="center", fontsize=fs,
            fontweight="bold" if kalin else "normal")

def ok(x1, y1, x2, y2, etiket="", renk="#333", ls="-", fs=7.5, dx=0, dy=0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12,
                                 color=renk, lw=1.4, ls=ls))
    if etiket:
        ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, etiket, fontsize=fs, color=renk,
                ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.6))

# bölge çizgisi
ax.axhline(41.5, color="#999", ls="--", lw=1)
ax.text(1, 43, "KULLANICI ALANI", fontsize=8, color="#666")
ax.text(1, 39.2, "ÇEKİRDEK", fontsize=8, color="#666")

# kullanıcı alanı
kutu(3, 47, 44, 14, "pcbench (C)\n-m read  |  -m mmap  |  -m direct\nsüre: clock_gettime · fault/disk: getrusage\n\nolc.sh · baski.sh · hata_testleri.sh … → CSV → grafik.py", "#dbe8fb", True, fs=8.5)
kutu(52, 49, 21, 9, "vmtouch\nmincore(): sayfa\ncache'te mi?", "#e4f3e8")
kutu(77, 49, 21, 9, "memhog (C)\nanonim bellek\nbaskısı", "#fde3cc")

# çekirdek
kutu(3, 28, 30, 8, "VFS\nread(2) · mmap(2) + page fault\nopen(O_DIRECT)", "#eeeeee")
kutu(38, 18, 34, 18, "", "#fff6d6", True)
ax.text(55, 33.5, "PAGE CACHE", ha="center", fontsize=10, fontweight="bold")
kutu(40, 24, 14, 6.5, "active\nLRU", "#fbe9a6", fs=8.5)
kutu(56, 24, 14, 6.5, "inactive\nLRU", "#fbe9a6", fs=8.5)
ax.text(55, 20.5, "readahead · fault-around", ha="center", fontsize=7.5, color="#555")
kutu(77, 22, 21, 14, "Bellek yönetimi\nreclaim (kswapd /\ndoğrudan geri kazanım)\ncgroup memory.max", "#fde3cc")
kutu(3, 6, 30, 7, "Blok katmanı + sürücü\n(DMA)", "#eeeeee")
kutu(38, 1, 34, 9, "DİSK (VM sanal diski)\n/var/tmp/pcbench/test_*.bin", "#d9d9d9", True)
kutu(77, 4, 21, 9, "/proc/sys/vm/drop_caches\n/proc/meminfo · vmstat\nmemory.stat", "#e4f3e8", fs=8)

ok(18, 47, 18, 36.5, "sistem çağrıları", dx=8)
ok(33, 32, 38, 30, "read / mmap", renk="#2a6fdb", dy=2.3)
ok(18, 28, 18, 13.5, "O_DIRECT: page cache atlanır", renk="#3a9e5c", dx=-0.5)
ok(33, 9.5, 38, 6, "", renk="#3a9e5c")
ok(55, 18, 55, 10.5, "soğuk: miss → diskten oku", renk="#2a6fdb", dx=0)
ok(56, 24, 54, 24, "", renk="#555")
ok(77, 29, 72.6, 29, "sayfa boşalt", renk="#e07b1f", dy=2)
ok(87.5, 49, 87.5, 36.5, "anonim sayfa ister", renk="#e07b1f", ls="--", dy=1)
ok(62.5, 49, 62.5, 36.5, "yerleşiklik sorgusu", renk="#2e7d4f", ls=":", dy=1)
ok(87.5, 13.5, 72.6, 20, "", renk="#2e7d4f", ls=":")
ax.text(47, 1 - 0.0, "", fontsize=1)
fig.tight_layout()
fig.savefig(out, dpi=180)
