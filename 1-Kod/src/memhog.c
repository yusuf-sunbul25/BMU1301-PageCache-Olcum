/*
 * memhog.c - Bellek baskısı üretici (BMU1301 Dönem Projesi, No 005)
 *
 * Anonim bellek ayırıp her sayfasına yazarak (gerçek fiziksel sayfa
 * kullanımı) sistemi bellek baskısına sokar. Çekirdek bu bellek için yer
 * açmak üzere page cache'teki temiz sayfaları geri kazanır (reclaim).
 *
 * Kullanım: memhog -m HEDEF_MB [-a ADIM_MB] [-i ADIM_ARASI_MS] [-t TUTMA_SN]
 *   -m  toplam ayrılacak bellek (MiB)
 *   -a  her adımda ayrılacak miktar (MiB), varsayılan 64
 *   -i  adımlar arası bekleme (ms), varsayılan 500
 *   -t  hedefe ulaşınca belleği tutma süresi (sn), varsayılan 5
 *
 * Her adımda stdout'a "zaman_s,ayrilan_mb" satırı yazar. SIGTERM/SIGINT
 * gelirse belleği bırakıp temiz çıkar.
 */
#define _GNU_SOURCE
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t dur = 0;
static void durdur(int s) { (void)s; dur = 1; }

static double simdi(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

int main(int argc, char **argv)
{
    long hedef = 0, adim = 64, aralik = 500, tut = 5;
    int c;
    while ((c = getopt(argc, argv, "m:a:i:t:")) != -1) {
        switch (c) {
        case 'm': hedef = atol(optarg); break;
        case 'a': adim = atol(optarg); break;
        case 'i': aralik = atol(optarg); break;
        case 't': tut = atol(optarg); break;
        default:
            fprintf(stderr, "Kullanım: %s -m HEDEF_MB [-a ADIM_MB] [-i MS] [-t SN]\n", argv[0]);
            return 1;
        }
    }
    if (hedef <= 0 || adim <= 0) {
        fprintf(stderr, "HATA: -m ve -a pozitif olmalı\n");
        return 1;
    }
    signal(SIGTERM, durdur);
    signal(SIGINT, durdur);

    size_t parca = (size_t)adim << 20;
    long n = (hedef + adim - 1) / adim;
    void **bloklar = calloc((size_t)n, sizeof(void *));
    if (!bloklar) return 2;

    double t0 = simdi();
    long ayrilan = 0, i;
    setvbuf(stdout, NULL, _IOLBF, 0);
    for (i = 0; i < n && !dur; i++) {
        void *p = mmap(NULL, parca, PROT_READ | PROT_WRITE,
                       MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (p == MAP_FAILED) {
            perror("mmap");
            break;
        }
        memset(p, 0xA5, parca); /* her sayfaya yaz: gerçek fiziksel sayfa */
        bloklar[i] = p;
        ayrilan += adim;
        printf("%.3f,%ld\n", simdi() - t0, ayrilan);
        usleep((useconds_t)aralik * 1000);
    }
    for (long s = 0; s < tut * 10 && !dur; s++) usleep(100000);
    for (long k = 0; k < i; k++)
        if (bloklar[k]) munmap(bloklar[k], parca);
    printf("%.3f,0\n", simdi() - t0);
    free(bloklar);
    return 0;
}
