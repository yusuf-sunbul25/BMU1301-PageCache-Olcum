#!/usr/bin/env bash
# ortak.sh - Bütün betiklerin paylaştığı ayarlar ve yardımcı işlevler.
# Doğrudan çalıştırılmaz; diğer betikler "source" eder.
set -euo pipefail

KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN="$KOK/bin"
SONUC="${SONUC:-$KOK/sonuclar}"   # CSV ölçüm verileri
CIKTI="${CIKTI:-$KOK/cikti}"     # komut çıktıları (kanıt)
# Test dosyalarının yeri: GERÇEK diskte olmalı (ext4/xfs), tmpfs OLMAMALI.
VERI="${VERI:-/var/tmp/pcbench}"
# Dosya boyutları (MiB). Değiştirmek için: BOYUTLAR="16 64 256" ./olc.sh
BOYUTLAR="${BOYUTLAR:-16 64 256 1024}"
TEKRAR="${TEKRAR:-5}"      # her koşul için tekrar sayısı (en az 5)
BLOK="${BLOK:-1M}"         # read ve direct için blok boyutu

mkdir -p "$SONUC" "$CIKTI"

kok_gerekli() {
    if [[ $EUID -ne 0 ]]; then
        echo "HATA: bu betik root ister (drop_caches için). 'sudo $0' ile çalıştırın." >&2
        exit 1
    fi
}

ikili_gerekli() {
    [[ -x "$BIN/pcbench" && -x "$BIN/memhog" ]] || make -C "$KOK" >/dev/null
}

# Soğuk önbellek: kirli sayfaları diske yaz, sonra temiz page cache,
# dentry ve inode önbelleklerini boşalt.
cache_bosalt() {
    sync
    echo 3 > /proc/sys/vm/drop_caches
}

# Dosyanın page cache'teki oranı (%), vmtouch çıktısından.
yerlesik_yuzde() {
    vmtouch "$1" 2>/dev/null | awk '/Resident Pages/ {gsub("%","",$NF); print $NF}'
}

# Dosyanın page cache'teki sayfa sayısı
yerlesik_sayfa() {
    vmtouch "$1" 2>/dev/null | awk '/Resident Pages/ {split($3,a,"/"); print a[1]}'
}

meminfo() { awk -v k="$1:" '$1==k {print $2}' /proc/meminfo; }   # kB
vmstat_al() { awk -v k="$1" '$1==k {print $2}' /proc/vmstat; }

dosya_adi() { echo "$VERI/test_${1}M.bin"; }

# Dosya sistemi tmpfs ise O_DIRECT çalışmaz ve "disk" ölçülmez: uyar.
fs_denetle() {
    local fs
    fs=$(stat -f -c %T "$VERI")
    if [[ "$fs" == "tmpfs" || "$fs" == "ramfs" ]]; then
        echo "HATA: $VERI bir $fs. Gerçek disk üstünde bir dizin seçin: VERI=/var/tmp/pcbench" >&2
        exit 1
    fi
}

# ---- cgroup bellek grubu (v2 öncelikli, v1 yedek) ----
# cg_kur AD SINIR : grubu oluşturur, CG ve CGSURUM değişkenlerini ayarlar
cg_kur() {
    local ad=$1 sinir=$2
    if [[ -f /sys/fs/cgroup/cgroup.controllers ]]; then            # saf v2 (Ubuntu 22.04+)
        CGSURUM=2; CGKOK=/sys/fs/cgroup
    elif [[ -f /sys/fs/cgroup/unified/cgroup.controllers ]] && grep -qw memory /sys/fs/cgroup/unified/cgroup.controllers; then
        CGSURUM=2; CGKOK=/sys/fs/cgroup/unified                      # hibrit, memory v2'de
    elif [[ -d /sys/fs/cgroup/memory ]]; then
        CGSURUM=1; CGKOK=/sys/fs/cgroup/memory                       # eski v1
    else
        echo "HATA: bellek cgroup'u bulunamadı" >&2; exit 1
    fi
    CG="$CGKOK/$ad"
    mkdir -p "$CG"
    if [[ $CGSURUM == 2 ]]; then
        grep -qw memory "$CGKOK/cgroup.subtree_control" || echo +memory > "$CGKOK/cgroup.subtree_control"
        echo "$sinir" > "$CG/memory.max"
        echo 0 > "$CG/memory.swap.max" 2>/dev/null || true
        CGSINIR_MB=$(( $(cat "$CG/memory.max") / 1048576 ))
    else
        echo "$sinir" > "$CG/memory.limit_in_bytes"
        CGSINIR_MB=$(( $(cat "$CG/memory.limit_in_bytes") / 1048576 ))
        echo "UYARI: cgroup v1: pgscan/pgsteal sayaçları grupta yok (0 yazılır)." >&2
    fi
    echo "cgroup v$CGSURUM: $CG, sınır ${CGSINIR_MB} MiB" >&2
}
# grupta KOMUT... : komutu grubun içinde çalıştırır (page cache de gruba yazılır)
grupta() { bash -c 'echo $$ > "$0/cgroup.procs"; exec "$@"' "$CG" "$@"; }
# cst ANAHTAR : grubun memory.stat sayacı (bayt / sayfa). v2 adları kullanılır.
cst() {
    local k=$1
    if [[ $CGSURUM == 1 ]]; then
        case $k in file) k=cache;; anon) k=rss;; active_file|inactive_file) ;; *) echo 0; return;; esac
    fi
    awk -v k="$k" '$1==k {print $2; f=1} END {if(!f) print 0}' "$CG/memory.stat"
}
cg_oom() {
    if [[ $CGSURUM == 2 ]]; then awk '$1=="oom_kill" {print $2}' "$CG/memory.events"
    else awk '$1=="oom_kill" {print $2; f=1} END {if(!f) print 0}' "$CG/memory.oom_control"; fi
}
cg_sil() {
    [[ -n "${CG:-}" && -d "$CG" ]] || return 0
    for p in $(cat "$CG/cgroup.procs" 2>/dev/null); do kill "$p" 2>/dev/null || true; done
    sleep 0.5; rmdir "$CG" 2>/dev/null || true
}
