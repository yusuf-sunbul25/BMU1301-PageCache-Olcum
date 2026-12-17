#!/usr/bin/env bash
# olc.sh - ANA ÖLÇÜM: dosya boyutu x yöntem x önbellek durumu x tekrar
#
#   soguk : her ölçümden önce drop_caches -> veri diskten gelir
#   sicak : ölçümden önce dosya bir kez okunup page cache'e alınır
#           (direct için de cache doludur, ama O_DIRECT onu atlar)
#
# Her ölçümden hemen önce dosyanın page cache'teki oranı (vmtouch) da
# kaydedilir: "soğuk" ölçümün gerçekten %0, "sıcak"ın %100 ile
# başladığının kanıtı.
#
# Çıktı: sonuclar/olcum.csv
source "$(dirname "$0")/ortak.sh"
kok_gerekli
ikili_gerekli
"$KOK/scripts/dosya_olustur.sh" >/dev/null
"$KOK/scripts/ortam_bilgisi.sh"

CSV="$SONUC/olcum.csv"
echo "tekrar,boyut_mb,yontem,durum,once_yerlesik_yuzde,blok_bayt,sure_s,mbps,minflt,majflt,inblock_kb,checksum" > "$CSV"

toplam=$(( TEKRAR * $(wc -w <<<"$BOYUTLAR") * 3 * 2 )); sayac=0
for t in $(seq 1 "$TEKRAR"); do
  for b in $BOYUTLAR; do
    f=$(dosya_adi "$b")
    for y in read mmap direct; do
      for d in soguk sicak; do
        sayac=$((sayac+1))
        cache_bosalt
        if [[ $d == sicak ]]; then
            cat "$f" > /dev/null          # dosyayı page cache'e al
        fi
        once=$(yerlesik_yuzde "$f")
        satir=$("$BIN/pcbench" -m "$y" -f "$f" -b "$BLOK")
        # satir: yontem,boyut,blok,sure,mbps,minflt,majflt,inblock,checksum
        IFS=, read -r _ _ blk sure mbps minf majf inb cs <<<"$satir"
        echo "$t,$b,$y,$d,$once,$blk,$sure,$mbps,$minf,$majf,$inb,$cs" >> "$CSV"
        printf '[%3d/%d] %5s MiB %-6s %-5s once=%5s%%  %9s MiB/s  majflt=%-6s disk=%s KiB\n' \
               "$sayac" "$toplam" "$b" "$y" "$d" "$once" "$mbps" "$majf" "$inb"
      done
    done
  done
done
echo "Bitti: $CSV  ($(($(wc -l < "$CSV")-1)) ölçüm)"
