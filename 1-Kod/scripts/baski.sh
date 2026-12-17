#!/usr/bin/env bash
# baski.sh - BELLEK BASKISINDA PAGE CACHE'İN BOŞALTILMASI (büküm 3)
#
# Deney, memory.max ile sınırlanmış ayrı bir cgroup v2 grubunda yapılır
# (varsayılan 768 MiB). Böylece baskı yalnızca bu gruba uygulanır, VM'nin
# geri kalanı (ve kendi kabuğunuz) OOM riskine girmez; sonuç RAM
# miktarından bağımsız ve tekrarlanabilir olur.
#
# Grup içinde iki dosya page cache'e alınır:
#   A ("sık")   : iki kez okunur  -> çekirdek onu "active" LRU listesine taşır
#   B ("seyrek"): bir kez okunur  -> "inactive" listede kalır
# Sonra memhog, aynı grupta anonim bellek ayırarak grubu adım adım sınıra
# dayar. Çekirdek grubun sınırını korumak için grubun page cache
# sayfalarını geri kazanır (reclaim). Örnekleyici her 0,25 sn'de iki
# dosyanın vmtouch yerleşikliğini ve grubun memory.stat sayaçlarını
# (file, active_file, inactive_file, pgscan, pgsteal) kaydeder.
#
# Ayarlar: DBOY (dosya MiB, 256), SINIR (grup sınırı, 768M),
#          KALAN (memhog'un sınıra bırakacağı pay MiB, 96), TEKRAR (5)
# Çıktılar: sonuclar/baski.csv (zaman serisi), sonuclar/baski_ozet.csv,
#           cikti/baski_cgroup_stat.txt
source "$(dirname "$0")/ortak.sh"
kok_gerekli; ikili_gerekli
DBOY="${DBOY:-256}"; SINIR="${SINIR:-768M}"; KALAN="${KALAN:-96}"
mkdir -p "$VERI"; fs_denetle
A="$VERI/baski_A_${DBOY}M.bin"; B="$VERI/baski_B_${DBOY}M.bin"
for f in "$A" "$B"; do
    [[ -f "$f" ]] || dd if=/dev/urandom of="$f" bs=1M count="$DBOY" status=none
done
cg_kur pcbench_baski "$SINIR"
sinir_mb=$CGSINIR_MB
trap cg_sil EXIT

CSV="$SONUC/baski.csv"; OZET="$SONUC/baski_ozet.csv"
echo "tekrar,zaman_s,memhog_mb,A_yuzde,B_yuzde,grup_file_mb,grup_anon_mb,active_file_mb,inactive_file_mb,pgscan,pgsteal" > "$CSV"
echo "tekrar,sinir_mb,hedef_mb,A_son_yuzde,B_son_yuzde,pgsteal_fark,pgscan_fark,B_yarilanma_s,A_yarilanma_s,A_sonra_okuma_s,A_sonra_disk_kb,oom_kill" > "$OZET"

for t in $(seq 1 "$TEKRAR"); do
    cache_bosalt; sleep 1
    grupta cat "$A" > /dev/null; grupta cat "$A" > /dev/null   # A: iki kez -> active
    grupta cat "$B" > /dev/null                                # B: bir kez -> inactive
    sleep 1
    hedef=$(( sinir_mb - KALAN ))
    oom0=$(cg_oom)
    echo "--- Tekrar $t: grup sınırı ${sinir_mb} MiB, memhog hedefi ${hedef} MiB (A=$(yerlesik_yuzde "$A")% B=$(yerlesik_yuzde "$B")%, active_file=$(( $(cst active_file)/1048576 )) MiB, inactive_file=$(( $(cst inactive_file)/1048576 )) MiB)"
    scan0=$(cst pgscan); steal0=$(cst pgsteal)
    HOGLOG=$(mktemp)
    grupta "$BIN/memhog" -m "$hedef" -a 32 -i 250 -t 3 > "$HOGLOG" &
    hog=$!
    t0=$(date +%s.%N)
    while :; do
        ts=$(awk -v a="$(date +%s.%N)" -v b="$t0" 'BEGIN{printf "%.2f", a-b}')
        mh=$(tail -n1 "$HOGLOG" 2>/dev/null | cut -d, -f2); mh=${mh:-0}
        echo "$t,$ts,$mh,$(yerlesik_yuzde "$A"),$(yerlesik_yuzde "$B"),$(( $(cst file)/1048576 )),$(( $(cst anon)/1048576 )),$(( $(cst active_file)/1048576 )),$(( $(cst inactive_file)/1048576 )),$(( $(cst pgscan)-scan0 )),$(( $(cst pgsteal)-steal0 ))" >> "$CSV"
        kill -0 "$hog" 2>/dev/null || break
        sleep 0.25
    done
    wait "$hog" || true
    rm -f "$HOGLOG"
    oom=$(( $(cg_oom) - oom0 ))
    aY=$(yerlesik_yuzde "$A"); bY=$(yerlesik_yuzde "$B")
    # Baskı sonrası A'yı yeniden okumak: geri kazanılan sayfalar diskten gelir
    IFS=, read -r _ _ _ asure _ _ _ ainb _ <<<"$("$BIN/pcbench" -m read -f "$A")"
    IFS=, read -r st sc bh ah <<<"$(awk -F, -v t="$t" '$1==t {
            if (b=="" && $5<50) b=$2; if (a=="" && $4<50) a=$2; sc=$10; st=$11 }
            END { printf "%s,%s,%s,%s", st, sc, (b==""?"NA":b), (a==""?"NA":a) }' "$CSV")"
    echo "$t,$sinir_mb,$hedef,$aY,$bY,$st,$sc,$bh,$ah,$asure,$ainb,$oom" >> "$OZET"
    echo "    son: A=${aY}% B=${bY}%  pgsteal=+$st sayfa  B<%50 @${bh}s  A<%50 @${ah}s  A yeniden okuma=${asure}s (diskten ${ainb} KiB)  oom_kill=$oom"
done
{ echo "cgroup v$CGSURUM $CG, sınır $sinir_mb MiB"; echo "oom_kill=$(cg_oom)"
  echo "== memory.stat"; cat "$CG/memory.stat"; } > "$CIKTI/baski_cgroup_stat.txt"
echo "Bitti: $CSV, $OZET"
