# Page Cache'i Ölç: read, mmap, O_DIRECT

BMU1301 İşletim Sistemleri dönem projesi · Yusuf SÜNBÜL (24080410025) · Bitlis Eren Üniversitesi

Linux'ta aynı dosyayı üç yoldan (`read()`, `mmap()`, `O_DIRECT`) okuyup soğuk ve sıcak page cache'te hızı ve diskten gerçekten okunan veriyi ölçer; vmtouch ile dosyanın ne kadarının bellekte olduğunu gösterir; sınırlı bir cgroup'ta bellek baskısı uygulayıp çekirdeğin page cache'i hangi sırayla boşalttığını ölçer.

| Klasör | İçerik |
|---|---|
| [`1-Kod/`](1-Kod/) | C programları (`pcbench`, `memhog`), ölçüm betikleri, CSV verileri, komut çıktıları, web arayüzü. Ayrıntılar: [`1-Kod/BENIOKU.md`](1-Kod/BENIOKU.md) |
| [`2-Rapor/`](2-Rapor/) | Proje raporu (PDF) |
| [`3-Sunum/`](3-Sunum/) | Sunum (PPTX) |
| [`_rapor_araci/`](_rapor_araci/) | Raporu, sunumu ve teslim zip'ini CSV verilerinden üreten betikler |
| [`_onizleme_web/`](_onizleme_web/) | Web arayüzünün sunucusuz, kayıtlı verilerle çalışan önizlemesi |

## Hızlı başlangıç (Ubuntu 22.04/24.04)

```bash
cd 1-Kod
sudo ./scripts/kur.sh      # paketler + derleme
sudo ./scripts/hepsi.sh    # bütün deneyler ve grafikler
sudo python3 web/sunucu.py # web arayüzü: http://127.0.0.1:8080
```

## Öne çıkan sonuçlar (1024 MiB dosya, n=5)

| Yöntem | Soğuk (MiB/s) | Sıcak (MiB/s) | Sıcak/soğuk | Sıcakta diskten okunan |
|---|---|---|---|---|
| read() | 1.659 ± 909 | 4.998 ± 366 | 3,0× | 0 MiB |
| mmap() | 1.935 ± 101 | 7.374 ± 802 | 3,8× | 0 MiB |
| O_DIRECT | 1.170 ± 79 | 1.222 ± 86 | 1,04× | 1.024 MiB |

Ölçümler bulut ortamındaki bir Linux sanal makinesinde alınmıştır (Ubuntu 24.04, 4 vCPU, 16 GB RAM, ext4); ayrıntı ve sınırlar raporda ve BENIOKU'da yazılıdır.

## Yapay zekâ kullanımı

Kodun, betiklerin ve raporun hazırlanmasında Claude (Anthropic) kullanılmıştır; beyan `1-Kod/BENIOKU.md` ve raporun ekindedir.
