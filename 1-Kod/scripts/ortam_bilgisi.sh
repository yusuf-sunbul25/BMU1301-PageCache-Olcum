#!/usr/bin/env bash
# ortam_bilgisi.sh - Ölçümün yapıldığı ortamı kaydeder (yeniden üretilebilirlik).
source "$(dirname "$0")/ortak.sh"
mkdir -p "$VERI"
{
  echo "== Tarih";            date -Is
  echo "== Çekirdek";         uname -a
  echo "== Dağıtım";          grep PRETTY_NAME /etc/os-release || true
  echo "== Sanallaştırma";    systemd-detect-virt 2>/dev/null || echo bilinmiyor
  echo "== CPU";              lscpu | grep -E 'Model name|^CPU\(s\)' || true
  echo "== Bellek";           free -m
  echo "== Veri dizini ve dosya sistemi"; df -hT "$VERI"
  echo "== Disk";             lsblk -d -o NAME,SIZE,ROTA,MODEL 2>/dev/null || true
  echo "== Okuma öngetirme (read_ahead_kb)"
  for q in /sys/block/*/queue/read_ahead_kb; do echo "$q: $(cat "$q")"; done 2>/dev/null
  echo "== VM ayarları"
  for k in swappiness vfs_cache_pressure dirty_ratio dirty_background_ratio min_free_kbytes; do
      echo "vm.$k = $(cat /proc/sys/vm/$k)"; done
  echo "== Swap";             swapon --show 2>/dev/null || true
  echo "== Ayarlar: BOYUTLAR=$BOYUTLAR TEKRAR=$TEKRAR BLOK=$BLOK VERI=$VERI"
} > "$CIKTI/ortam.txt" 2>&1
echo "Ortam bilgisi: $CIKTI/ortam.txt"
