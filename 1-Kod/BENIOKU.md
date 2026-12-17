# Page Cache'i Ölç: read, mmap, O_DIRECT

BMU1301 İşletim Sistemleri · Dönem Projesi · **No 24080410025** (Dosya Sistemi · Önbellek, ★★)
Yusuf SÜNBÜL · 24080410025

Bir dosya Linux'ta üç yoldan okunur ve süresi ölçülür:

| Yöntem | Ne yapar | Page cache ile ilişkisi |
|---|---|---|
| `read()` | Tamponlu okuma | Veri page cache'ten kullanıcı tamponuna **kopyalanır** |
| `mmap()` | Bellek eşlemeli dosya | Page cache sayfaları process'in adres uzayına **eşlenir**, kopya yapılmaz. Sayfalar ilk erişimde page fault ile gelir |
| `O_DIRECT` | Doğrudan G/Ç | Page cache **atlanır**, veri diskten hizalı tampona DMA ile gelir |

Her yöntem iki önbellek durumunda ölçülür:

- **Soğuk:** ölçümden önce `drop_caches`, veri diskten gelir.
- **Sıcak:** dosya önceden okunmuş, veri RAM'den gelir.

Ölçüm dosya boyutuna göre (16, 64, 256 ve 1024 MiB) ve her koşulda 5 tekrarla yapılır.

## Büküm maddeleri ve karşıladığı betikler

| Madde | Betik | Çıktı |
|---|---|---|
| 1. Dosya boyutuna göre üç yöntemin hızını soğuk ve sıcak önbellekte grafikle | `scripts/olc.sh` + `analiz/grafik.py` | `sonuclar/olcum.csv`, `ozet.csv`, `ozet.md`, `grafik_hiz.png`, `grafik_disk.png` |
| 2. vmtouch ile dosyanın ne kadarının bellekte olduğunu göster | `scripts/vmtouch_kanit.sh` (ayrıca `olc.sh` her ölçümden önce yerleşikliği kaydeder) | `sonuclar/vmtouch_kanit.csv`, `grafik_vmtouch.png`, `cikti/vmtouch_kanit.txt` |
| 3. Bellek baskısında page cache'in nasıl boşaltıldığını ölç | `scripts/baski.sh` (memhog + sınırlı cgroup, active/inactive LRU) | `sonuclar/baski.csv`, `baski_ozet.csv`, `grafik_baski.png` |
| Ek kanıt: sistem çağrısı ve page fault | `scripts/strace_kanit.sh` | `cikti/strace_*.txt`, `cikti/perf_stat.txt` |
| Dayanıklılık (hata altında) | `scripts/hata_testleri.sh`, `scripts/baski_cgroup.sh` | `cikti/hata_testleri.txt`, `sonuclar/cgroup.csv`, `cikti/cgroup.txt` |

## Dizinler

```
1-Kod/
├─ BENIOKU.md
├─ Makefile
├─ src/pcbench.c        üç yöntemle okuyan ölçüm programı (C)
├─ src/memhog.c         bellek baskısı üretici (C)
├─ scripts/
│  ├─ kur.sh            paket kurulumu + derleme
│  ├─ hepsi.sh          bütün deneyler + grafikler (tek komut)
│  ├─ ortak.sh          ortak ayarlar ve yardımcılar (cgroup v1/v2)
│  ├─ dosya_olustur.sh  test dosyaları (/var/tmp/pcbench)
│  ├─ ortam_bilgisi.sh  çekirdek, RAM, disk, vm.* ayarları -> cikti/ortam.txt
│  ├─ vm_ayarlari.sh    A grubu: VM/ağ ayarları -> vm/
│  ├─ olc.sh            ana ölçüm (büküm 1)
│  ├─ vmtouch_kanit.sh  büküm 2
│  ├─ baski.sh          büküm 3
│  ├─ baski_cgroup.sh   bellek sınırı altında okuma
│  ├─ strace_kanit.sh   strace/perf kanıtları
│  ├─ hata_testleri.sh  dayanıklılık testleri
│  ├─ demo.sh           sınıftaki canlı demo (adım adım, veriye dokunmaz)
│  └─ temizle.sh        test dosyalarını siler
├─ analiz/grafik.py     CSV -> özet tablo + PNG grafikler
├─ web/                 web arayüzü: sunucu.py (Python standart kütüphanesi),
│                       index.html, uygulama.js, grafik.js, stil.css, ekran/ (görüntüler)
├─ vm/                  A grubu: VM ve ağ ayarları, yapılandırma dosyaları
├─ sonuclar/            ölçüm verileri (CSV) ve grafikler
└─ cikti/               komut çıktıları (kanıt), günlükler
```

## Gereksinimler

- Linux. Proje Ubuntu 24.04 (çekirdek 6.x) üstünde denendi.
- root yetkisi (`sudo`). `drop_caches` ve cgroup oluşturmak için gerekir.
- Test dosyaları için yaklaşık **2,5 GB boş disk**.
- RAM en az **2 GB**: 1 GiB'lik dosyanın sıcak önbellek ölçümü için. Daha az RAM varsa `BOYUTLAR="16 64 256"` kullanın.
- Test dizini (`/var/tmp/pcbench`) gerçek bir disk üstünde (ext4 ya da xfs) olmalı, **tmpfs olmamalı**. Betik bunu denetler.

### Sanal makine ayarı (önemli)

VirtualBox'ta *Ayarlar → Depolama → denetleyici → "Use Host I/O Cache"* seçeneği **kapalı** olmalı. Açıksa ana makinenin kendi önbelleği devreye girer: misafirdeki "soğuk" okumalar da RAM hızına çıkar ve soğuk ile sıcak arasındaki fark küçülür. QEMU/KVM'de aynı etki için diske `cache=none` verilir.

## Çalıştırma (adım adım)

1. Kurulum ve derleme:

```bash
sudo ./scripts/kur.sh
```

2. Bütün deneyleri çalıştırıp grafikleri üretin. Varsayılan ayarlarla 2–20 dakika sürer; süre diskin hızına bağlıdır.

```bash
sudo ./scripts/hepsi.sh
```

3. Sonuçlara bakın:

```bash
cat sonuclar/ozet.md
```

```bash
ls sonuclar/*.png cikti/
```

4. Canlı demo (her adımda Enter bekler, `sonuclar/` klasörüne yazmaz):

```bash
sudo ./scripts/demo.sh
```

5. Web arayüzü (isteğe bağlı; ek kurulum gerektirmez, internet bağlantısı istemez):

```bash
sudo python3 web/sunucu.py
```

Tarayıcıda `http://127.0.0.1:8080` adresini açın. Beş sekme vardır:

| Sekme | Ne gösterir / ne yapar |
|---|---|
| Canlı panel | `/proc/meminfo`'dan page cache (Cached, Active/Inactive file) grafiği, her saniye; test dosyalarının vmtouch ile cache'teki oranı; `drop_caches`, `vmtouch -e`, `vmtouch -t` düğmeleri |
| Canlı ölçüm | Boyut, yöntem (read/mmap/O_DIRECT) ve soğuk/sıcak seçilip `pcbench` çalıştırılır; hız, diskten okunan MiB, page fault ve önce/sonra cache oranı tabloya ve grafiğe eklenir |
| Kayıtlı sonuçlar | `sonuclar/*.csv` verilerinden hız, disk, vmtouch, bellek baskısı ve cgroup grafikleri ile özet tablo |
| Bellek baskısı | `baski.sh`'yi 1 tekrar çalıştırır; A/B dosyalarının boşalmasını ve grubun sayaçlarını çizer |
| Hata testleri | `hata_testleri.sh`'yi çalıştırıp çıktısını gösterir |

Sunucu yalnız `127.0.0.1`'i dinler (`--port`, `--adres` ile değiştirilebilir). Tarayıcıdan gelen değerler kabuğa verilmez: boyut ve yöntem sabit listelerden seçilir, komutlar argüman listesiyle çalıştırılır, aynı anda tek ölçüm yapılır. Bellek baskısı ve hata testleri geçici dizinlere yazar; teslim edilen `sonuclar/` ve `cikti/` değişmez. Root olmadan başlatılırsa salt okunur sekmeler çalışır, `drop_caches` gerektiren düğmeler açıklamalı hata verir.

6. İş bitince test dosyalarını silin:

```bash
sudo ./scripts/temizle.sh
```

### Tek tek çalıştırma ve ayarlar

Her betik tek başına da çalışır. Ayarlar ortam değişkeniyle verilir:

```bash
sudo BOYUTLAR="16 64 256" TEKRAR=10 BLOK=4K ./scripts/olc.sh
```

```bash
sudo SINIR=512M DBOY=192 ./scripts/baski.sh
```

```bash
sudo SINIR=128M BOY=1024 ./scripts/baski_cgroup.sh
```

```bash
python3 analiz/grafik.py
```

| Değişken | Varsayılan | Anlamı |
|---|---|---|
| `BOYUTLAR` | `16 64 256 1024` | Test dosyası boyutları (MiB) |
| `TEKRAR` | `5` | Her koşulun tekrar sayısı |
| `BLOK` | `1M` | read/direct blok boyutu |
| `VERI` | `/var/tmp/pcbench` | Test dosyalarının dizini |
| `SINIR`, `DBOY`, `KALAN` | `768M`, `256`, `96` | baski.sh: cgroup sınırı, dosya boyutu, memhog payı |

### pcbench'i elle kullanma

```bash
./bin/pcbench -H -m read -f /var/tmp/pcbench/test_256M.bin -b 1M
```

```bash
./bin/pcbench -H -m mmap -f /var/tmp/pcbench/test_256M.bin -s
```

```bash
./bin/pcbench -H -m direct -f /var/tmp/pcbench/test_256M.bin -b 1M
```

Çıktı CSV biçimindedir: `yontem,boyut_bayt,blok_bayt,sure_s,mbps,minflt,majflt,inblock_kb,checksum`.

- `minflt` ve `majflt`: `getrusage()` ile ölçülen küçük ve büyük page fault sayısı.
- `inblock_kb`: diskten gerçekten okunan veri. Sıcak önbellekte read ve mmap için 0, O_DIRECT için her zaman dosya boyutu kadardır. Bu sütun, page cache'in kullanılıp kullanılmadığının doğrudan kanıtıdır.

Çıkış kodları:

| Kod | Anlamı |
|---|---|
| 0 | Başarılı |
| 1 | Kullanım hatası |
| 2 | Sistem çağrısı hatası (örn. EINVAL, ENOENT) |
| 3 | SIGBUS: mmap okuması sırasında dosya kısaldı |

## A grubu: sanal makine ve ağ ayarları

`scripts/vm_ayarlari.sh` (hepsi.sh içinde ilk adım) misafir tarafındaki ayarları `vm/` altına kaydeder:

| Dosya | İçerik |
|---|---|
| `sanallastirma.txt`, `dmi.txt` | Sanallaştırma türü ve sanal donanım |
| `cpu.txt`, `bellek.txt` | vCPU, RAM, swap |
| `disk.txt`, `mount.txt`, `fstab` | Sanal disk, G/Ç zamanlayıcı, `read_ahead_kb`, bağlama seçenekleri |
| `ag.txt` | Ağ arayüzleri, yönlendirme, DNS, netplan (deneyler ağ kullanmaz) |
| `cekirdek.txt`, `sysctl_vm.txt`, `cgroup.txt` | Çekirdek, MGLRU/THP, `vm.*` ayarları, cgroup sürümü |

Ana makine (host) tarafındaki VirtualBox ayarlarını da ekleyin. VM adını `VBoxManage list vms` ile öğrenin, sonra ana makinede çalıştırın:

```bash
VBoxManage showvminfo "VM_ADI" --machinereadable > vbox_showvminfo.txt
```

Oluşan dosyayı `1-Kod/vm/` içine kopyalayın. Ölçüm açısından önemli satırlar `memory`, `cpus`, `storagecontrollerhostiocache` ("off" olmalı) ve `nic1`'dir.

## Dayanıklılık testleri (`hata_testleri.sh`)

| Test | Beklenen davranış |
|---|---|
| O_DIRECT + hizasız blok (1000 bayt) | `read()` EINVAL döner, açıklamalı hata mesajı, kod 2 |
| O_DIRECT + tmpfs | Çekirdek < 6.6'da `open()` EINVAL. 6.6 ve sonrasında kabul edilir ama etkisizdir, çünkü tmpfs'in kendisi page cache'tir |
| mmap okurken dosya kısaltılıyor | SIGBUS yakalanır, temiz hata, kod 3 |
| Okuma ortasında `kill -9` | Okunmuş sayfalar page cache'te kalır (vmtouch ile gösterilir), yeniden okumada yalnızca eksik kısım diskten gelir |
| Olmayan dosya | ENOENT, kod 2 |
| Dolu disk (64 MiB loop ext4) | Yazma ENOSPC verir, okuma ölçümleri etkilenmez |
| Bellek sınırı (`baski_cgroup.sh`, 128 MiB cgroup) | 1 GiB dosya okunur, process ölmez. Cache gruba yazılır ve sınırda tutulur. İkinci okuma da diskten gelir |
| Bellek baskısı (`baski.sh`) | memhog grubu sınıra dayar. Önce inactive (B), sonra active (A) dosyanın sayfaları geri kazanılır, OOM olmaz |

`baski.sh` ve `baski_cgroup.sh` deneyi ayrı ve sınırlı bir cgroup içinde yapar. Böylece VM'nin geri kalanı OOM riskine girmez. Betikler hem cgroup v2 (Ubuntu 22.04+) hem v1 (eski sistemler) ile çalışır. v1'de grup için `pgscan` ve `pgsteal` sayaçları yoktur, bu sütunlara 0 yazılır.

## Kullanılan hazır kodlar ve kaynaklar

Hazır kod kopyalanmadı. Bütün C ve betik kodu bu proje için yazıldı. Kullanılan araçlar ve belgeler:

- `vmtouch` (Hoyte, BSD lisansı): sayfa yerleşikliği. https://github.com/hoytech/vmtouch
- `strace`, `perf`, `dd`, `mkfs.ext4`, `util-linux`: Ubuntu paketleri.
- Linux çekirdek belgeleri:
  - `Documentation/admin-guide/sysctl/vm.rst` (`drop_caches`)
  - `Documentation/admin-guide/cgroup-v2.rst` (`memory.max`, `memory.stat`)
  - `Documentation/admin-guide/mm/multigen_lru.rst`
- Man sayfaları: `read(2)`, `mmap(2)`, `open(2)` (O_DIRECT bölümü), `madvise(2)`, `getrusage(2)`, `posix_fadvise(2)`, `proc(5)`.
- A. Silberschatz, P. B. Galvin, G. Gagne, *Operating System Concepts*, 10. baskı, Wiley, 2018: bellek eşlemeli dosyalar, sayfa yerine koyma.
- M. Gorman, *Understanding the Linux Virtual Memory Manager*, Prentice Hall, 2004: page cache ve LRU listeleri.

## Yapay zekâ kullanım beyanı

| Araç | Bölüm ya da dosya | Ne için kullanıldı | Nasıl doğrulandı |
|---|---|---|---|
| Claude (Anthropic), sohbet ve kod asistanı | `src/*.c`, `scripts/*.sh`, `analiz/grafik.py`, `web/*`, bu BENIOKU | Kod iskeleti, betiklerin yazımı, hata testlerinin tasarımı, Türkçe açıklamalar | Kodu satır satır okudum ve açıklayabiliyorum. Sonuçların kanıtlarla tutarlı olduğunu kontrol ettim: `inblock_kb`, vmtouch yüzdeleri, strace çağrı sayıları |
| Claude (Anthropic), bulut ortamı | `sonuclar/`, `cikti/`, `vm/` | Ölçümlerin çalıştırılması | VirtualBox makineme uzaktan erişim kurulamadığı için `hepsi.sh`, Claude Code bulut ortamındaki bir Linux sanal makinesinde (Ubuntu 24.04, Firecracker/KVM üstünde kapsayıcı) çalıştırıldı. `vm/` ve `cikti/ortam.txt` o ortamı gösterir. Canlı demo kendi VirtualBox makinemde yapılır |

Ölçüm verileri (`sonuclar/`, `cikti/`) bu betiklerin gerçek çıktısıdır. Elle değiştirilmiş ya da uydurulmuş değer yoktur. Bulut ortamında hipervizör tarafındaki disk önbelleği kapatılamadığı için soğuk okuma hızları gerçek bir diskten yüksektir. Kendi makinenizde `sudo ./scripts/hepsi.sh` ile aynı ölçümler yeniden üretilebilir.
