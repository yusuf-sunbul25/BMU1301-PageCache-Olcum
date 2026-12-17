#!/usr/bin/env bash
# strace_kanit.sh - Üç yöntemin sistem çağrısı ve page fault farkını kanıtlar.
#   strace -c  : kaç read()/mmap() çağrısı yapıldı
#   strace -e  : O_DIRECT bayrağının open'da gerçekten verildiği
#   perf stat  : page-faults, major-faults (perf kuruluysa)
# Çıktı: cikti/strace_*.txt, cikti/perf_stat.txt
source "$(dirname "$0")/ortak.sh"
kok_gerekli; ikili_gerekli
BOY="${BOY:-256}"
BOYUTLAR="$BOY" "$KOK/scripts/dosya_olustur.sh" >/dev/null
f=$(dosya_adi "$BOY")

for kos in "read 4K" "read 1M" "mmap 0" "direct 1M"; do
    set -- $kos; y=$1; b=$2; ad="strace_${y}_${b}.txt"
    cache_bosalt
    strace -c -o "$CIKTI/$ad" "$BIN/pcbench" -m "$y" -f "$f" -b "${b/0/1M}" > /dev/null
    echo "== $y (blok $b) =="; head -n 12 "$CIKTI/$ad"
done
strace -e trace=openat -o "$CIKTI/strace_direct_openat.txt" "$BIN/pcbench" -m direct -f "$f" >/dev/null
strace -e trace=openat,mmap,madvise,munmap -o "$CIKTI/strace_mmap_cagrilar.txt" "$BIN/pcbench" -m mmap -s -f "$f" >/dev/null
grep -h "$f" "$CIKTI/strace_direct_openat.txt" "$CIKTI/strace_mmap_cagrilar.txt" || true

if command -v perf >/dev/null && perf stat -e page-faults true >/dev/null 2>&1; then
    : > "$CIKTI/perf_stat.txt"
    for y in read mmap direct; do for d in soguk sicak; do
        cache_bosalt; [[ $d == sicak ]] && cat "$f" > /dev/null
        echo "### $y $d" >> "$CIKTI/perf_stat.txt"
        perf stat -e task-clock,page-faults,major-faults,minor-faults,context-switches \
            "$BIN/pcbench" -m "$y" -f "$f" >> "$CIKTI/perf_stat.txt" 2>&1
    done; done
    echo "perf: $CIKTI/perf_stat.txt"
else
    echo "UYARI: perf yok ya da izin yok; perf ölçümü atlandı (getrusage değerleri olcum.csv'de)."
fi
