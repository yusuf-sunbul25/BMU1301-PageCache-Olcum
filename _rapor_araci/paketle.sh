#!/usr/bin/env bash
# paketle.sh VERI_DIZINI [CIKTI_DIZINI]
# VERI_DIZINI: VM'de hepsi.sh çalıştıktan sonraki 1-Kod (sonuclar/ ve cikti/ dolu)
# Rapor (docx+pdf) ve sunumu (pptx) bu verilerle üretir, teslim zip'ini kurar.
set -euo pipefail
BURA="$(cd "$(dirname "$0")" && pwd)"
VERI="$(cd "$1" && pwd)"
PROJ="$(cd "$BURA/.." && pwd)"
OUT="${2:-$PROJ}"
SABLON="${SABLON:-$BURA/sablon.docx}"
SK=/root/.claude/skills/synced/8dc1bf39-1406-4013-8281-1bb19dcc8d0b_9874f744-e4e0-40ee-81cf-775618fdb4fe/pptx
AD=BMU1301_24080410025_PageCacheOlcum
for f in olcum.csv vmtouch_kanit.csv baski.csv baski_ozet.csv cgroup.csv grafik_hiz.png; do
    [[ -f "$VERI/sonuclar/$f" ]] || { echo "EKSİK: $VERI/sonuclar/$f" >&2; exit 1; }
done
T=$(mktemp -d)
python3 "$BURA/rapor_uret.py" "$SABLON" "$VERI" "$T/$AD.docx"
(cd "$T" && soffice --headless --convert-to pdf "$AD.docx" >/dev/null 2>&1)
python3 "$BURA/sunum_veri.py" "$VERI" "$T/sunum.json"
NODE_PATH="$BURA/node_modules" PPTX_SKILL="$SK" node "$BURA/sunum.js" "$T/sunum.json" "$BURA/sema.png" "$T/BMU1301_24080410025_Sunum.pptx" "$VERI/web/ekran"
NODE_PATH="$BURA/node_modules" PPTX_SKILL="$SK" node "$BURA/sunum6.js" "$T/sunum.json" "$BURA/sema.png" "$T/BMU1301_24080410025_Sunum_kisa_6slayt.pptx"
Z="$T/BMU1301_24080410025"; mkdir -p "$Z/1-Kod" "$Z/2-Rapor" "$Z/3-Sunum"
# 1-Kod: kaynak + veriler; derleme çıktısı (bin/) ve VM diskleri hariç
cp -a "$VERI/." "$Z/1-Kod/"
rm -rf "$Z/1-Kod/bin"
find "$Z/1-Kod" \( -name '*.vdi' -o -name '*.vmdk' -o -name '*.qcow2' -o -name '*.ova' -o -name '*.iso' -o -name '.gitkeep' -o -name '__pycache__' \) -prune -exec rm -rf {} +
cp "$T/$AD.pdf" "$Z/2-Rapor/"
cp "$T/BMU1301_24080410025_Sunum.pptx" "$Z/3-Sunum/"
(cd "$Z" && zip -qr "$T/BMU1301_24080410025.zip" 1-Kod 2-Rapor 3-Sunum)
cp "$T/BMU1301_24080410025_Sunum_kisa_6slayt.pptx" "$OUT/"
cp "$T/$AD.docx" "$T/$AD.pdf" "$T/BMU1301_24080410025_Sunum.pptx" "$T/BMU1301_24080410025.zip" "$OUT/"
unzip -l "$OUT/BMU1301_24080410025.zip" | tail -n +1 | awk '{print $4}' | grep -v '^$' | head -60
du -h "$OUT/BMU1301_24080410025.zip"
rm -rf "$T"
