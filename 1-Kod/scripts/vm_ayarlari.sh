#!/usr/bin/env bash
# vm_ayarlari.sh - A GRUBU: sanal makine ve ağ ayarlarını, yapılandırma
# dosyalarını 1-Kod/vm/ altına kaydeder (misafir/guest tarafı).
# Ana makine (host) tarafındaki VirtualBox ayarları için BENIOKU'daki
# VBoxManage komutuna bakın; çıktısı vm/vbox_showvminfo.txt olarak eklenir.
source "$(dirname "$0")/ortak.sh"
V="$KOK/vm"; mkdir -p "$V"
kaydet() { local ad=$1; shift; { echo "\$ $*"; "$@" 2>&1 || true; } > "$V/$ad"; }
kaydet sanallastirma.txt systemd-detect-virt
kaydet dmi.txt bash -c 'for f in sys_vendor product_name product_version; do echo "$f: $(cat /sys/class/dmi/id/$f 2>/dev/null)"; done'
kaydet cpu.txt lscpu
kaydet bellek.txt bash -c 'free -m; echo; swapon --show; echo; grep -E "MemTotal|SwapTotal|Hugepagesize" /proc/meminfo'
kaydet disk.txt bash -c 'lsblk -o NAME,SIZE,TYPE,ROTA,SCHED,MODEL,MOUNTPOINT; echo; df -hT; echo; for q in /sys/block/*/queue; do d=$(basename $(dirname $q)); echo "$d: scheduler=$(cat $q/scheduler) read_ahead_kb=$(cat $q/read_ahead_kb) logical_block=$(cat $q/logical_block_size) max_sectors_kb=$(cat $q/max_sectors_kb)"; done'
kaydet mount.txt findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS
kaydet ag.txt bash -c 'ip -br addr; echo; ip route; echo; grep -v "^#" /etc/resolv.conf 2>/dev/null; echo; cat /etc/netplan/*.yaml 2>/dev/null'
kaydet cekirdek.txt bash -c 'uname -a; echo; cat /proc/cmdline; echo; echo "lru_gen=$(cat /sys/kernel/mm/lru_gen/enabled 2>/dev/null)"; echo "thp=$(cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null)"'
kaydet sysctl_vm.txt bash -c 'sysctl vm 2>/dev/null | grep -E "swappiness|vfs_cache_pressure|dirty|min_free_kbytes|watermark|overcommit|page-cluster"'
kaydet cgroup.txt bash -c 'stat -fc %T /sys/fs/cgroup; cat /sys/fs/cgroup/cgroup.controllers 2>/dev/null; cat /sys/fs/cgroup/cgroup.subtree_control 2>/dev/null'
kaydet paketler.txt bash -c 'for p in gcc vmtouch strace python3 python3-matplotlib; do dpkg-query -W -f="\${Package} \${Version}\n" $p 2>/dev/null; done'
cp /etc/fstab "$V/fstab" 2>/dev/null || true
cp /etc/os-release "$V/os-release" 2>/dev/null || true
echo "VM ayarları kaydedildi: $V"; ls "$V"
