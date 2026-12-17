#!/usr/bin/env bash
# hata_testleri.sh - DAYANIKLILIK: sistemi hata altında dener.
#   1. O_DIRECT + hizasız blok (1000 bayt)       -> read() EINVAL, temiz hata
#   2. O_DIRECT + tmpfs (/dev/shm)               -> çekirdek <6.6: open() EINVAL;
#      >=6.6: kabul edilir ama etkisizdir (tmpfs'in kendisi page cache'tir)
#   3. mmap okurken dosya kısaltılıyor (truncate) -> SIGBUS yakalanır
#   4. okuma ortasında process kill -9           -> page cache çekirdeğindir, kalır
#   5. olmayan dosya                              -> ENOENT
#   6. dolan disk: küçük bir loop dosya sistemi doldurulur, sonra okuma
#      ölçümü hâlâ çalışır mı? (yazma ENOSPC, okuma etkilenmez)
# Bellek sınırı testi ayrı: baski_cgroup.sh. Bellek baskısı: baski.sh.
# Çıktı: cikti/hata_testleri.txt
source "$(dirname "$0")/ortak.sh"
kok_gerekli; ikili_gerekli
BOY=256; BOYUTLAR="$BOY" "$KOK/scripts/dosya_olustur.sh" >/dev/null
f=$(dosya_adi "$BOY")
OUT="$CIKTI/hata_testleri.txt"; : > "$OUT"
log() { echo "$*" | tee -a "$OUT"; }
calis() { log "\$ $*"; set +e; "$@" >>"$OUT" 2>&1; rc=$?; set -e; log "çıkış kodu: $rc"; log ""; }

log "### Test 1: O_DIRECT, hizasız blok (1000 bayt)"
calis "$BIN/pcbench" -m direct -f "$f" -b 1000

log "### Test 2: O_DIRECT, tmpfs üstündeki dosya"
dd if=/dev/urandom of=/dev/shm/pc_tmpfs.bin bs=1M count=8 status=none
log "çekirdek: $(uname -r)"
calis "$BIN/pcbench" -m direct -f /dev/shm/pc_tmpfs.bin
log "tmpfs dosyası O_DIRECT okumadan sonra da bellekte (diskten okunan 0 KiB):"
vmtouch /dev/shm/pc_tmpfs.bin | grep Resident | tee -a "$OUT"; log ""
rm -f /dev/shm/pc_tmpfs.bin

log "### Test 3: mmap ile okurken dosya kısaltılıyor"
k="$VERI/kisalan.bin"; cp "$f" "$k"; cache_bosalt
set +e
"$BIN/pcbench" -m mmap -f "$k" -w 20000 >>"$OUT" 2>&1 &   # MiB başına 20 ms: ~5 sn sürer
p=$!; sleep 1; truncate -s 4M "$k"; log "(1. saniyede dosya 4 MiB'ye kısaltıldı)"
wait $p; rc=$?; set -e
log "çıkış kodu: $rc (3 = SIGBUS yakalandı)"; log ""; rm -f "$k"

log "### Test 4: okuma ortasında kill -9; page cache'te ne kaldı?"
cache_bosalt
set +e; "$BIN/pcbench" -m read -f "$f" -w 20000 >/dev/null 2>&1 & p=$!; set -e
sleep 2; kill -9 $p; wait $p 2>/dev/null || true
log "process $p SIGKILL ile öldürüldü. Dosyanın page cache'teki kısmı:"
vmtouch "$f" | tee -a "$OUT"
log "Sonuç: okunan sayfalar process ölse de cache'te kalır (sahibi çekirdek)."
log "Hemen ardından aynı dosyayı yeniden okuma:"
"$BIN/pcbench" -H -m read -f "$f" | tee -a "$OUT"; log ""

log "### Test 5: olmayan dosya"
calis "$BIN/pcbench" -m read -f "$VERI/yok.bin"

log "### Test 6: dolu disk"
img="$VERI/kucuk_fs.img"; mnt="$VERI/kucuk_mnt"
truncate -s 64M "$img"; mkfs.ext4 -q -F "$img"; mkdir -p "$mnt"; mount -o loop "$img" "$mnt"
dd if=/dev/urandom of="$mnt/veri.bin" bs=1M count=16 status=none
set +e; dd if=/dev/zero of="$mnt/doldur.bin" bs=1M status=none 2>>"$OUT"; set -e
log "Disk doluluğu:"; df -h "$mnt" | tee -a "$OUT"
for y in read mmap direct; do cache_bosalt; calis "$BIN/pcbench" -m "$y" -f "$mnt/veri.bin"; done
umount "$mnt"; rm -rf "$img" "$mnt"
log "Bitti: $OUT"
