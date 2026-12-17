/*
 * pcbench.c - Page cache ölçüm aracı (BMU1301 Dönem Projesi, No 005)
 *
 * Bir dosyayı üç yoldan baştan sona okur ve süreyi ölçer:
 *   read   : read(2) ile tamponlu okuma. Veri page cache'ten kullanıcı
 *            tamponuna kopyalanır.
 *   mmap   : mmap(2) ile dosya adres uzayına eşlenir. Sayfalar ilk
 *            erişimde page fault ile page cache'ten eşlenir (kopya yok).
 *   direct : open(O_DIRECT) + read(2). Page cache atlanır, veri DMA ile
 *            doğrudan diskten hizalı kullanıcı tamponuna gelir.
 *
 * Üç yöntemde de okunan her 8 baytlık sözcük toplanır (checksum). Böylece
 * derleyici okumayı silemez ve mmap'teki her sayfaya gerçekten dokunulur.
 *
 * Çıktı: tek satır CSV (stdout)
 *   yontem,boyut_bayt,blok_bayt,sure_s,mbps,minflt,majflt,inblock_kb,checksum
 *   minflt/majflt : getrusage() küçük/büyük page fault farkı
 *   inblock_kb    : getrusage() ru_inblock farkı (diskten okunan, KiB)
 *
 * Çıkış kodları: 0 başarı, 1 kullanım hatası, 2 sistem çağrısı hatası,
 *                3 SIGBUS (mmap edilen dosya okuma sırasında kısaldı)
 *
 * Derleme: make   (gcc -O2 -Wall -Wextra -o pcbench pcbench.c)
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <setjmp.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define HIZA 4096 /* O_DIRECT tampon ve blok hizası */

static sigjmp_buf sigbus_noktasi;
static volatile sig_atomic_t sigbus_geldi = 0;

static void sigbus_yakala(int sig)
{
    (void)sig;
    sigbus_geldi = 1;
    siglongjmp(sigbus_noktasi, 1);
}

static double simdi(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

static void kullanim(const char *ad)
{
    fprintf(stderr,
            "Kullanım: %s -m read|mmap|direct -f DOSYA [-b BLOK] [-s] [-w USN] [-H]\n"
            "  -m  okuma yöntemi\n"
            "  -f  okunacak dosya\n"
            "  -b  blok boyutu (bayt; K/M eki olur), varsayılan 1M\n"
            "      (direct için 4096'nın katı olmalı)\n"
            "  -s  mmap için madvise(MADV_SEQUENTIAL)\n"
            "  -w  her MiB'den sonra USN mikrosaniye bekle (hata testleri için yavaşlatma)\n"
            "  -H  CSV başlık satırını da yaz\n",
            ad);
}

static long long boyut_coz(const char *s)
{
    char *son;
    long long v = strtoll(s, &son, 10);
    if (*son == 'K' || *son == 'k') v *= 1024LL;
    else if (*son == 'M' || *son == 'm') v *= 1024LL * 1024;
    else if (*son == 'G' || *son == 'g') v *= 1024LL * 1024 * 1024;
    else if (*son != '\0') return -1;
    return v;
}

static inline uint64_t topla(const unsigned char *p, size_t n)
{
    uint64_t t = 0;
    size_t i = 0;
    for (; i + 8 <= n; i += 8) {
        uint64_t w;
        memcpy(&w, p + i, 8);
        t += w;
    }
    for (; i < n; i++) t += p[i];
    return t;
}

/* read ve direct: aynı döngü, yalnızca açılış bayrağı ve tampon hizası farklı */
static int oku_read(int fd, size_t blok, useconds_t bekle, uint64_t *sum, off_t *toplam)
{
    unsigned char *buf;
    if (posix_memalign((void **)&buf, HIZA, blok) != 0) {
        fprintf(stderr, "HATA: tampon ayrılamadı (%zu bayt)\n", blok);
        return -1;
    }
    off_t sonraki_bekleme = 1 << 20;
    for (;;) {
        ssize_t n = read(fd, buf, blok);
        if (n < 0) {
            if (errno == EINTR) continue;
            fprintf(stderr, "HATA: read(): %s (errno=%d)\n", strerror(errno), errno);
            if (errno == EINVAL)
                fprintf(stderr, "  ipucu: O_DIRECT tampon adresi, blok boyutu ve "
                                "dosya konumu %d baytın katı olmalı\n", HIZA);
            free(buf);
            return -1;
        }
        if (n == 0) break;
        *sum += topla(buf, (size_t)n);
        *toplam += n;
        if (bekle && *toplam >= sonraki_bekleme) {
            usleep(bekle);
            sonraki_bekleme += 1 << 20;
        }
    }
    free(buf);
    return 0;
}

static int oku_mmap(int fd, off_t boyut, int sirali, useconds_t bekle, uint64_t *sum, off_t *toplam)
{
    if (boyut == 0) return 0;
    unsigned char *p = mmap(NULL, (size_t)boyut, PROT_READ, MAP_PRIVATE, fd, 0);
    if (p == MAP_FAILED) {
        fprintf(stderr, "HATA: mmap(): %s\n", strerror(errno));
        return -1;
    }
    if (sirali && madvise(p, (size_t)boyut, MADV_SEQUENTIAL) != 0)
        fprintf(stderr, "UYARI: madvise(): %s\n", strerror(errno));

    struct sigaction sa, eski;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = sigbus_yakala;
    sigaction(SIGBUS, &sa, &eski);

    volatile off_t i = 0;
    if (sigsetjmp(sigbus_noktasi, 1) == 0) {
        const size_t parca = 1 << 20;
        for (i = 0; i < boyut; i += parca) {
            size_t n = (size_t)((boyut - i) < (off_t)parca ? (boyut - i) : (off_t)parca);
            *sum += topla(p + i, n);
            *toplam += n;
            if (bekle) usleep(bekle);
        }
    }
    sigaction(SIGBUS, &eski, NULL);
    munmap(p, (size_t)boyut);
    if (sigbus_geldi) {
        fprintf(stderr, "HATA: SIGBUS: eşlenen dosya okuma sırasında kısaldı "
                        "(konum ~%lld bayt). Eşlenen sayfanın dosyada karşılığı yok.\n",
                (long long)i);
        return -3;
    }
    return 0;
}

int main(int argc, char **argv)
{
    const char *yontem = NULL, *dosya = NULL;
    long long blok = 1 << 20;
    int sirali = 0, baslik = 0, c;
    useconds_t bekle = 0;

    while ((c = getopt(argc, argv, "m:f:b:sw:H")) != -1) {
        switch (c) {
        case 'm': yontem = optarg; break;
        case 'f': dosya = optarg; break;
        case 'b': blok = boyut_coz(optarg); break;
        case 's': sirali = 1; break;
        case 'w': bekle = (useconds_t)atoi(optarg); break;
        case 'H': baslik = 1; break;
        default: kullanim(argv[0]); return 1;
        }
    }
    if (!yontem || !dosya || blok <= 0) {
        kullanim(argv[0]);
        return 1;
    }
    int direct = strcmp(yontem, "direct") == 0;
    int mm = strcmp(yontem, "mmap") == 0;
    if (!direct && !mm && strcmp(yontem, "read") != 0) {
        fprintf(stderr, "HATA: bilinmeyen yöntem '%s'\n", yontem);
        return 1;
    }

    struct rusage r0, r1;
    getrusage(RUSAGE_SELF, &r0);
    double t0 = simdi();

    int fd = open(dosya, O_RDONLY | (direct ? O_DIRECT : 0));
    if (fd < 0) {
        fprintf(stderr, "HATA: open(%s%s): %s (errno=%d)\n", dosya,
                direct ? ", O_DIRECT" : "", strerror(errno), errno);
        if (direct && errno == EINVAL)
            fprintf(stderr, "  ipucu: bu dosya sistemi O_DIRECT desteklemiyor "
                            "(ör. 6.6 öncesi çekirdekte tmpfs). Dosyayı ext4/xfs üstüne koyun.\n");
        return 2;
    }
    struct stat st;
    if (fstat(fd, &st) != 0) {
        fprintf(stderr, "HATA: fstat(): %s\n", strerror(errno));
        close(fd);
        return 2;
    }

    uint64_t sum = 0;
    off_t toplam = 0;
    int rc;
    if (mm) rc = oku_mmap(fd, st.st_size, sirali, bekle, &sum, &toplam);
    else rc = oku_read(fd, (size_t)blok, bekle, &sum, &toplam);
    close(fd);

    double t1 = simdi();
    getrusage(RUSAGE_SELF, &r1);
    if (rc == -3) return 3;
    if (rc != 0) return 2;

    double sure = t1 - t0;
    double mbps = sure > 0 ? (toplam / (1024.0 * 1024.0)) / sure : 0;
    if (baslik)
        printf("yontem,boyut_bayt,blok_bayt,sure_s,mbps,minflt,majflt,inblock_kb,checksum\n");
    printf("%s,%lld,%lld,%.6f,%.1f,%ld,%ld,%ld,%016" PRIx64 "\n", yontem,
           (long long)toplam, mm ? 0LL : blok, sure, mbps,
           r1.ru_minflt - r0.ru_minflt, r1.ru_majflt - r0.ru_majflt,
           (r1.ru_inblock - r0.ru_inblock) / 2, sum);
    return 0;
}
