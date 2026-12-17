#!/usr/bin/env bash
# dosya_olustur.sh - Ölçümde okunacak test dosyalarını üretir.
# Rastgele veri kullanılır (sıkıştırma/sıfır sayfası etkisi olmasın).
source "$(dirname "$0")/ortak.sh"

mkdir -p "$VERI"
fs_denetle
ram_mb=$(( $(meminfo MemTotal) / 1024 ))
for b in $BOYUTLAR; do
    f=$(dosya_adi "$b")
    if [[ -f "$f" && $(stat -c %s "$f") -eq $(( b * 1024 * 1024 )) ]]; then
        echo "var: $f"
        continue
    fi
    if (( b * 2 > ram_mb )); then
        echo "UYARI: ${b} MiB dosya RAM'in (${ram_mb} MiB) yarısından büyük; sıcak önbellek ölçümü anlamsız olabilir." >&2
    fi
    echo "üretiliyor: $f (${b} MiB)"
    dd if=/dev/urandom of="$f" bs=1M count="$b" status=none
done
sync
ls -lh "$VERI"
