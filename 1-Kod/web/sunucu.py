#!/usr/bin/env python3
"""sunucu.py - Page cache ölçümleri için web arayüzü (yalnız Python standart kütüphanesi).

Kullanım:  sudo python3 web/sunucu.py [--port 8080] [--adres 127.0.0.1]
Tarayıcı:  http://127.0.0.1:8080

Ne yapar?
  * sonuclar/*.csv dosyalarındaki kayıtlı ölçümleri JSON olarak verir (grafikler tarayıcıda çizilir).
  * Canlı ölçüm: seçilen boyut/yöntem/önbellek durumu için pcbench'i çalıştırır.
  * Cache işlemleri: drop_caches, vmtouch -e (dosyayı boşalt), vmtouch -t (dosyayı yükle).
  * /proc/meminfo'yu okuyup page cache miktarını canlı gösterir.
  * Bellek baskısı (baski.sh, 1 tekrar) ve hata testlerini (hata_testleri.sh) çalıştırır.
    Bu betikler geçici dizinlere yazar: teslim edilen sonuclar/ ve cikti/ değişmez.

Güvenlik: varsayılan olarak yalnız 127.0.0.1'i dinler. Tarayıcıdan gelen hiçbir değer kabuğa
verilmez; boyut ve yöntem sabit listelerden seçilir, komutlar argüman listesiyle çalıştırılır.
drop_caches ve cgroup işlemleri root ister; root değilse arayüz bunu gösterir.
"""
import argparse, csv, json, os, re, shutil, subprocess, tempfile, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(KOK, "web")
BIN = os.path.join(KOK, "bin")
SONUC = os.path.join(KOK, "sonuclar")
VERI = os.environ.get("VERI", "/var/tmp/pcbench")
BOYUTLAR = [16, 64, 256, 1024]
YONTEMLER = ["read", "mmap", "direct"]
KILIT = threading.Lock()          # aynı anda tek ölçüm: ölçümler birbirini bozmasın
ICERIK_TURU = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
               ".css": "text/css; charset=utf-8", ".png": "image/png"}


def root_mu():
    return os.geteuid() == 0


def dosya(boyut):
    return os.path.join(VERI, f"test_{boyut}M.bin")


def calistir(arg, zaman=600, ortam=None):
    p = subprocess.run(arg, capture_output=True, text=True, timeout=zaman, env=ortam)
    return p.returncode, p.stdout, p.stderr


def yerlesik(yol):
    """vmtouch ile dosyanın page cache'teki oranı (%) ve sayfa sayıları."""
    if not os.path.exists(yol) or not shutil.which("vmtouch"):
        return None
    _, out, _ = calistir(["vmtouch", yol], 30)
    m = re.search(r"Resident Pages:\s+(\d+)/(\d+)\s+\S+\s+([\d.]+)%", out)
    if not m:
        return None
    return {"sayfa": int(m.group(1)), "toplam": int(m.group(2)), "yuzde": float(m.group(3))}


def meminfo():
    d = {}
    for s in open("/proc/meminfo"):
        k, v = s.split(":", 1)
        d[k] = int(v.split()[0]) // 1024          # MiB
    return {k: d.get(k, 0) for k in ("MemTotal", "MemFree", "MemAvailable", "Cached", "Buffers",
                                     "Active(file)", "Inactive(file)", "Dirty", "AnonPages")}


def drop_caches():
    if not root_mu():
        raise PermissionError("drop_caches root ister: sunucuyu sudo ile başlatın")
    os.sync()
    with open("/proc/sys/vm/drop_caches", "w") as f:
        f.write("3\n")


def csv_oku(ad):
    yol = os.path.join(SONUC, ad)
    if not os.path.exists(yol):
        return []
    return list(csv.DictReader(open(yol)))


def ikili_hazir():
    if not (os.access(os.path.join(BIN, "pcbench"), os.X_OK) and os.access(os.path.join(BIN, "memhog"), os.X_OK)):
        calistir(["make", "-C", KOK], 120)
    return os.access(os.path.join(BIN, "pcbench"), os.X_OK)


# ---------------- API işlevleri ----------------
def api_durum(_):
    u = os.uname()
    return {
        "root": root_mu(), "cekirdek": u.release, "makine": u.nodename,
        "vmtouch": bool(shutil.which("vmtouch")), "pcbench": ikili_hazir(),
        "veri_dizini": VERI, "bellek": meminfo(),
        "dosyalar": [{"boyut": b, "var": os.path.exists(dosya(b)), "yerlesik": yerlesik(dosya(b))} for b in BOYUTLAR],
    }


def api_meminfo(_):
    return {"t": time.time(), **meminfo()}


def api_sonuclar(_):
    baski = csv_oku("baski.csv")
    return {
        "olcum": csv_oku("olcum.csv"), "vmtouch": csv_oku("vmtouch_kanit.csv"),
        "baski": [r for r in baski if r.get("tekrar") == "1"], "baski_ozet": csv_oku("baski_ozet.csv"),
        "cgroup": csv_oku("cgroup_ozet.csv"),
    }


def sayi(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        raise ValueError("geçersiz boyut") from None


def api_olc(g):
    boyut, yontem, durum = sayi(g.get("boyut", 0)), g.get("yontem"), g.get("durum")
    if boyut not in BOYUTLAR or yontem not in YONTEMLER or durum not in ("soguk", "sicak"):
        raise ValueError("geçersiz seçim")
    yol = dosya(boyut)
    if not os.path.exists(yol):
        raise FileNotFoundError(f"{yol} yok: önce 'sudo ./scripts/dosya_olustur.sh' çalıştırın")
    if not ikili_hazir():
        raise RuntimeError("pcbench derlenemedi (make)")
    with KILIT:
        if durum == "soguk":
            drop_caches()
        else:                                     # sıcak: dosya önce bir kez page cache'e okunur
            calistir([os.path.join(BIN, "pcbench"), "-m", "read", "-f", yol], 120)
        once = yerlesik(yol)
        kod, out, err = calistir([os.path.join(BIN, "pcbench"), "-m", yontem, "-f", yol], 300)
        sonra = yerlesik(yol)
    if kod != 0:
        raise RuntimeError(f"pcbench çıkış kodu {kod}: {err.strip()}")
    alan = ["yontem", "boyut_bayt", "blok_bayt", "sure_s", "mbps", "minflt", "majflt", "inblock_kb", "checksum"]
    r = dict(zip(alan, out.strip().splitlines()[-1].split(",")))
    return {"boyut": boyut, "durum": durum, "once": once, "sonra": sonra, "olcum": r,
            "komut": f"bin/pcbench -m {yontem} -f {yol}"}


def api_cache(g):
    islem = g.get("islem")
    with KILIT:
        if islem == "drop":
            drop_caches()
            return {"mesaj": "sync; echo 3 > /proc/sys/vm/drop_caches yapıldı"}
        boyut = sayi(g.get("boyut", 0))
        if boyut not in BOYUTLAR or islem not in ("bosalt", "yukle"):
            raise ValueError("geçersiz seçim")
        if not shutil.which("vmtouch"):
            raise RuntimeError("vmtouch kurulu değil: sudo apt install vmtouch")
        bayrak = "-e" if islem == "bosalt" else "-t"
        kod, out, err = calistir(["vmtouch", bayrak, dosya(boyut)], 120)
        if kod != 0:
            raise RuntimeError(err.strip() or out.strip())
        return {"mesaj": f"vmtouch {bayrak} {dosya(boyut)}", "yerlesik": yerlesik(dosya(boyut))}


def betik_calistir(ad, ek):
    """Betiği geçici SONUC/CIKTI dizinleriyle çalıştırır (gerçek veriler değişmez)."""
    if not root_mu():
        raise PermissionError(f"{ad} root ister: sunucuyu sudo ile başlatın")
    gecici = tempfile.mkdtemp(prefix="pcbench_web_")
    ortam = dict(os.environ, SONUC=os.path.join(gecici, "sonuclar"), CIKTI=os.path.join(gecici, "cikti"), **ek)
    with KILIT:
        t0 = time.time()
        kod, out, err = calistir(["bash", os.path.join(KOK, "scripts", ad)], 900, ortam)
    return gecici, kod, out, err, round(time.time() - t0, 1)


def api_baski(_):
    gecici, kod, out, err, sure = betik_calistir("baski.sh", {"TEKRAR": "1"})
    try:
        seri = list(csv.DictReader(open(os.path.join(gecici, "sonuclar", "baski.csv"))))
        ozet = list(csv.DictReader(open(os.path.join(gecici, "sonuclar", "baski_ozet.csv"))))
    except OSError:
        seri, ozet = [], []
    shutil.rmtree(gecici, ignore_errors=True)
    return {"kod": kod, "cikti": out + err, "sure": sure, "seri": seri, "ozet": ozet}


def api_hata(_):
    gecici, kod, out, err, sure = betik_calistir("hata_testleri.sh", {})
    yol = os.path.join(gecici, "cikti", "hata_testleri.txt")
    metin = open(yol).read() if os.path.exists(yol) else out + err
    shutil.rmtree(gecici, ignore_errors=True)
    return {"kod": kod, "cikti": metin, "sure": sure}


GET = {"/api/durum": api_durum, "/api/meminfo": api_meminfo, "/api/sonuclar": api_sonuclar}
POST = {"/api/olc": api_olc, "/api/cache": api_cache, "/api/baski": api_baski, "/api/hata": api_hata}


class Isleyici(BaseHTTPRequestHandler):
    server_version = "pcbench-web/1.0"

    def log_message(self, bicim, *a):
        if not self.path.startswith("/api/meminfo"):
            super().log_message(bicim, *a)

    def gonder(self, kod, govde, tur="application/json; charset=utf-8"):
        if isinstance(govde, (dict, list)):
            govde = json.dumps(govde, ensure_ascii=False).encode()
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(govde)

    def api(self, islev, girdi):
        try:
            self.gonder(200, islev(girdi))
        except PermissionError as e:
            self.gonder(403, {"hata": str(e)})
        except (ValueError, FileNotFoundError) as e:
            self.gonder(400, {"hata": str(e)})
        except Exception as e:                      # beklenmeyen hata: sunucu çökmesin
            self.gonder(500, {"hata": f"{type(e).__name__}: {e}"})

    def do_GET(self):
        yol = urlparse(self.path).path
        if yol in GET:
            return self.api(GET[yol], {})
        ad = "index.html" if yol == "/" else yol.lstrip("/")
        if "/" in ad or ad.startswith("."):          # yalnız web/ içindeki düz dosyalar
            return self.gonder(404, {"hata": "yok"})
        tam = os.path.join(WEB, ad)
        uz = os.path.splitext(ad)[1]
        if uz not in ICERIK_TURU or not os.path.isfile(tam):
            return self.gonder(404, {"hata": "yok"})
        self.gonder(200, open(tam, "rb").read(), ICERIK_TURU[uz])

    def do_POST(self):
        yol = urlparse(self.path).path
        if yol not in POST:
            return self.gonder(404, {"hata": "yok"})
        n = int(self.headers.get("Content-Length") or 0)
        try:
            girdi = json.loads(self.rfile.read(n) or b"{}") if n <= 4096 else {}
        except json.JSONDecodeError:
            return self.gonder(400, {"hata": "JSON bozuk"})
        self.api(POST[yol], girdi if isinstance(girdi, dict) else {})


def main():
    ap = argparse.ArgumentParser(description="Page cache ölçüm arayüzü")
    ap.add_argument("--adres", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    a = ap.parse_args()
    if not root_mu():
        print("UYARI: root değil; drop_caches, bellek baskısı ve hata testleri çalışmaz (sudo ile başlatın).")
    print(f"Arayüz: http://{a.adres}:{a.port}   (durdurmak için Ctrl+C)")
    ThreadingHTTPServer((a.adres, a.port), Isleyici).serve_forever()


if __name__ == "__main__":
    main()
