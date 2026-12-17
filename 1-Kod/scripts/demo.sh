#!/usr/bin/env bash
# demo.sh - Sınıftaki 2 dakikalık canlı demo. Her adımdan sonra Enter bekler.
#   sudo ./scripts/demo.sh
# Demo, asıl ölçüm verilerinin (sonuclar/, cikti/) üstüne yazmasın
export SONUC="$(mktemp -d)" CIKTI="$(mktemp -d)"
source "$(dirname "$0")/ortak.sh"
kok_gerekli; ikili_gerekli
BOYUTLAR="256" "$KOK/scripts/dosya_olustur.sh" >/dev/null
f=$(dosya_adi 256)
dur() { echo; read -rp "--- Enter: $1 " _; }
goster() { vmtouch "$f" | grep Resident; }
yontem() { "$BIN/pcbench" -H -m "$1" -f "$f" | awk -F, '{printf "%-7s %10s %9s %9s %7s %7s %11s\n", $1, $2, $4, $5, $6, $7, $8}'; }

echo "== 1. Soğuk önbellek: drop_caches"; cache_bosalt; goster
dur "dosyanın ilk yarısını oku"
dd if="$f" of=/dev/null bs=1M count=128 status=none; goster
dur "tamamını O_DIRECT ile oku (cache değişmemeli)"
yontem direct; goster
dur "tamamını read() ile oku (cache %100 olmalı)"
yontem read; goster
dur "sıcak önbellekte read() ve mmap() (inblock_kb = 0 olmalı)"
yontem read; yontem mmap
dur "sıcak önbellekte O_DIRECT (inblock_kb = dosya boyutu)"
yontem direct
dur "bellek baskısı (1 tekrar, ~10 sn)"
TEKRAR=1 "$KOK/scripts/baski.sh" | grep -E "Tekrar|son:"
echo; echo "Demo bitti."
