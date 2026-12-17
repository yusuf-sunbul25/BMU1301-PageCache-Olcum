#!/usr/bin/env bash
# vmtouch_kanit.sh - Dosyanın ne kadarının page cache'te olduğunu adım adım
# gösterir (büküm 2). Her adımdan sonra vmtouch ve /proc/meminfo "Cached".
#
# Çıktılar: sonuclar/vmtouch_kanit.csv, cikti/vmtouch_kanit.txt
source "$(dirname "$0")/ortak.sh"
kok_gerekli; ikili_gerekli
BOY="${BOY:-256}"
BOYUTLAR="$BOY" "$KOK/scripts/dosya_olustur.sh" >/dev/null
f=$(dosya_adi "$BOY")
CSV="$SONUC/vmtouch_kanit.csv"; TXT="$CIKTI/vmtouch_kanit.txt"
echo "adim,aciklama,yerlesik_sayfa,toplam_sayfa,yuzde,cached_mb" > "$CSV"
: > "$TXT"
toplam_sayfa=$(( $(stat -c %s "$f") / 4096 ))
n=0
kaydet() {
    n=$((n+1))
    local s y c
    s=$(yerlesik_sayfa "$f"); y=$(yerlesik_yuzde "$f"); c=$(( $(meminfo Cached) / 1024 ))
    echo "$n,\"$1\",$s,$toplam_sayfa,$y,$c" >> "$CSV"
    { echo "### Adım $n: $1"; echo "\$ vmtouch -v $f"; vmtouch -v "$f"; echo "Cached: $c MiB"; echo; } >> "$TXT"
    printf 'Adım %d: %-55s %6s%%  (%s/%s sayfa)  Cached=%s MiB\n' "$n" "$1" "$y" "$s" "$toplam_sayfa" "$c"
}

cache_bosalt;                                        kaydet "drop_caches sonrası (soğuk)"
dd if="$f" of=/dev/null bs=1M count=$((BOY/2)) status=none
                                                     kaydet "dd ile ilk yarı okundu"
"$BIN/pcbench" -m direct -f "$f" >/dev/null;         kaydet "O_DIRECT ile tamamı okundu"
"$BIN/pcbench" -m read -f "$f" >/dev/null;           kaydet "read() ile tamamı okundu"
cache_bosalt;                                        kaydet "tekrar drop_caches"
"$BIN/pcbench" -m mmap -f "$f" >/dev/null;           kaydet "mmap ile tamamı okundu"
vmtouch -e "$f" >/dev/null;                          kaydet "vmtouch -e (posix_fadvise DONTNEED)"
vmtouch -t "$f" >/dev/null;                          kaydet "vmtouch -t (tamamı belleğe)"
echo "Bitti: $CSV, $TXT"
