#!/usr/bin/env bash
# baski_cgroup.sh - BELLEK SINIRI ALTINDA PAGE CACHE (cgroup v2, dayanıklılık)
#
# Page cache, dosyayı okuyan process'in cgroup'una yazılır (charge).
# memory.max ile sınırlanmış bir cgroup'ta büyük bir dosya okunduğunda
# çekirdek sistemin geri kalanına dokunmadan YALNIZCA o cgroup'un
# sayfalarını geri kazanır. Process ölmez (temiz sayfalar atılabilir);
# ama ikinci okuma da diskten gelir.
#
# Çıktılar: sonuclar/cgroup.csv, cikti/cgroup.txt
source "$(dirname "$0")/ortak.sh"
kok_gerekli; ikili_gerekli
SINIR="${SINIR:-128M}"
BOY="${BOY:-1024}"
BOYUTLAR="$BOY" "$KOK/scripts/dosya_olustur.sh" >/dev/null
f=$(dosya_adi "$BOY")
cg_kur pcbench_sinir "$SINIR"
trap cg_sil EXIT

CSV="$SONUC/cgroup.csv"; TXT="$CIKTI/cgroup.txt"
echo "tekrar,kosul,okuma,sure_s,mbps,inblock_kb,yerlesik_yuzde,cg_file_mb" > "$CSV"
: > "$TXT"
calistir() {   # $1=sinirli|sinirsiz  -> pcbench'i cgroup içinde ya da dışında çalıştırır
    if [[ $1 == sinirli ]]; then
        grupta "$BIN/pcbench" -m read -f "$f"
    else
        "$BIN/pcbench" -m read -f "$f"
    fi
}
for t in $(seq 1 "$TEKRAR"); do
  for k in sinirsiz sinirli; do
    cache_bosalt
    for o in 1 2; do       # 1: soğuk okuma, 2: hemen ardından ikinci okuma
        IFS=, read -r _ _ _ sure mbps _ _ inb _ <<<"$(calistir $k)"
        y=$(yerlesik_yuzde "$f")
        cgf=$(( $(cst file) / 1048576 ))
        echo "$t,$k,$o,$sure,$mbps,$inb,$y,$cgf" >> "$CSV"
        printf 'T%d %-8s okuma%d: %8s MiB/s disk=%8s KiB  cache'"'"'te=%5s%%  cgroup file=%s MiB\n' "$t" "$k" "$o" "$mbps" "$inb" "$y" "$cgf"
    done
  done
done
{ echo "cgroup v$CGSURUM $CG, sınır $CGSINIR_MB MiB"; echo "oom_kill=$(cg_oom)"
  echo "== memory.stat (seçme)"; grep -E '^(file|cache|anon|rss|active_file|inactive_file|pgscan|pgsteal|workingset_refault_file) ' "$CG/memory.stat"; } > "$TXT"
cat "$TXT"
echo "Bitti: $CSV, $TXT"
