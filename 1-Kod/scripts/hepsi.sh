#!/usr/bin/env bash
# hepsi.sh - Bütün deneyleri sırayla çalıştırır ve grafikleri üretir.
# Süre: varsayılan ayarlarla (4 boyut, 5 tekrar) VM'de yaklaşık 10-20 dk.
source "$(dirname "$0")/ortak.sh"
kok_gerekli; ikili_gerekli
S="$KOK/scripts"
"$S/vm_ayarlari.sh"    2>&1 | tee "$CIKTI/vm_log.txt"
"$S/olc.sh"            2>&1 | tee "$CIKTI/olc_log.txt"
"$S/vmtouch_kanit.sh"  2>&1 | tee "$CIKTI/vmtouch_log.txt"
"$S/strace_kanit.sh"   2>&1 | tee "$CIKTI/strace_log.txt"
"$S/baski.sh"          2>&1 | tee "$CIKTI/baski_log.txt"
"$S/baski_cgroup.sh"   2>&1 | tee "$CIKTI/cgroup_log.txt"
"$S/hata_testleri.sh"  2>&1 | tee "$CIKTI/hata_log.txt"
python3 "$KOK/analiz/grafik.py" 2>&1 | tee "$CIKTI/analiz_log.txt"
# root olarak üretilen dosyaları sudo'yu çağıran kullanıcıya geri ver
[[ -n "${SUDO_USER:-}" ]] && chown -R "$SUDO_USER": "$SONUC" "$CIKTI" "$KOK/bin" "$KOK/vm" || true
echo "TAMAM. Veriler: $SONUC   Kanıtlar: $CIKTI"
