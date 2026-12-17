#!/usr/bin/env bash
# kur.sh - Gerekli paketleri kurar ve C programlarını derler (Ubuntu/Debian).
set -euo pipefail
KOK="$(cd "$(dirname "$0")/.." && pwd)"
if [[ $EUID -ne 0 ]]; then echo "sudo ile çalıştırın: sudo $0" >&2; exit 1; fi
apt-get update
apt-get install -y build-essential vmtouch strace python3 python3-matplotlib e2fsprogs util-linux
# perf isteğe bağlı: çekirdek sürümüne uygun paket yoksa atlanır
apt-get install -y "linux-tools-$(uname -r)" linux-tools-common 2>/dev/null || \
    echo "UYARI: perf kurulamadı; strace_kanit.sh perf adımını atlar."
make -C "$KOK"
echo "Kurulum tamam. Sıradaki adım: sudo $KOK/scripts/hepsi.sh"
