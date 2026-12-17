#!/usr/bin/env bash
# temizle.sh - Test dosyalarını (/var/tmp/pcbench) siler. Zip'e girmezler.
source "$(dirname "$0")/ortak.sh"
rm -rf "$VERI" && echo "silindi: $VERI"
