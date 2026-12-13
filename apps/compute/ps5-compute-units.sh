#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later

# ps5-compute-units.sh - reads which compute units (CUs) of the PS5's GPU run and which are locked.
#
# It reads two GPU registers per shader array with umr, CC_GC_SHADER_ARRAY_CONFIG and
# SPI_PG_ENABLE_STATIC_WGP_MASK, and RLC_PG_ALWAYS_ON_WGP_MASK once. It writes no register and keeps
# no file in your home folder. A WGP is a pair of 2 CUs.
#
# The script only reads. To turn the locked CUs on, use GPU CU Unlock in PS5 Quickfix. It sets the
# kernel's own switch for the next boot. Writing these registers on a running GPU hung it on a PS5
# (13-12-2026), so the test steps of earlier versions are gone.
#
# Run it as your desktop user. sudo is used only for umr.
#
# Usage: ./ps5-compute-units.sh [options]
#       --scan            read the masks, then exit. This is what the script does without options too.
#   -V, --version         show the version
#   -h, --help            show this help
#
# https://github.com/RobertoTorino/ps5-bazzite/tree/main/apps/compute

set -u
if (( BASH_VERSINFO[0] < 4 )); then echo "bash 4 or newer is needed." >&2; exit 1; fi

VERSION="4.0.0"

say()  { printf '%s\n' "$*"; }
hdr()  { printf '\n=== %s ===\n' "$*"; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
ev()   { [[ -z ${PS5_GUI:-} ]] || printf '@@ %s\n' "$*"; }   # a line for the window (PS5_GUI=1), not for people
usage() { sed -n '4,/^$/{s/^# \{0,1\}//;p;}' "$0"; }   # the header comment, after the SPDX line and the blank

while (( $# )); do
  case $1 in
    --scan)        ;;
    -V|--version)  echo "ps5-compute-units $VERSION"; exit 0 ;;
    -h|--help)     usage; exit 0 ;;
    *)             usage; die "unknown option: $1" ;;
  esac
  shift
done

# The PS5's GPU. umr's database (1.0.11) lists only the BC-250's IDs for cyan_skillfish, has no file for 1002:13fb
# and names a display register file it does not ship, so umr_setup below gives umr a corrected copy. With that copy
# the GPU block is gfx1010; a umr that knows the PS5 by itself may call it gfx1013 (read on a PS5, 13-12-2026).
GPU_ID="1002:13fb"
ASIC="${UMR_ASIC:-}"
UMR_DB_SRC="/usr/share/umr/database"
UMR_DB_COPY="/run/ps5-cu-umr-db"
GPUFREQ="/sys/class/devfreq/ps5-gpufreq"
REG_CC="mmCC_GC_SHADER_ARRAY_CONFIG"
REG_SPI="mmSPI_PG_ENABLE_STATIC_WGP_MASK"
REG_RLC="mmRLC_PG_ALWAYS_ON_WGP_MASK"
# The line the GPU driver prints at its start: "SE 2, SH per SE 2, CU per SH 10, active_cu_number 36".
LAYOUT_RE='SE [0-9]+, SH per SE [0-9]+, CU per SH [0-9]+, active_cu_number [0-9]+'

# ------------------------------------------------------------------ helpers --
popcount() { local n=$(( $1 )) c=0; while (( n )); do (( c += n & 1, n >>= 1 )); done; echo "$c"; }
cu_count() { local t=0 m; IFS=, read -ra M <<<"$1"; for m in "${M[@]}"; do (( t += $(popcount "$m") * 2 )); done; echo "$t"; }

root_safe() { # the file and every folder above it are owned by root and only root can write them
  local p; p=$(readlink -f -- "$1" 2>/dev/null) || return 1
  while :; do
    [[ $(stat -c %u -- "$p" 2>/dev/null) == 0 ]] || return 1
    [[ -z $(find "$p" -maxdepth 0 -perm /022 2>/dev/null) ]] || return 1
    [[ $p == / ]] && return 0
    p=$(dirname -- "$p")
  done
}

# ------------------------------------------------------------ preflight ----
(( EUID != 0 )) || die "run this as your normal desktop user, not as root. It uses sudo only for umr."
lspci -nn 2>/dev/null | grep -qi "$GPU_ID" || die "no PS5 GPU ($GPU_ID) found. Nothing was read."

UMR=""
for p in /usr/bin/umr /usr/sbin/umr /usr/local/bin/umr; do [[ -x $p ]] && { UMR=$p; break; }; done
if [[ -z $UMR ]]; then
  if [[ -e /run/ostree-booted ]]; then die "umr not found. Install it: sudo rpm-ostree install umr, then restart."
  else die "umr not found. Install it: sudo dnf install umr"; fi
fi
root_safe "$UMR" || die "$UMR is not owned by root, or others can write to it. It would run as root."

# The layout as the driver found it, from this boot's kernel log. Without the line, the PS5's own layout is taken,
# as read on a PS5 on 13-12-2026, and the scan says so.
LAYOUT=$(journalctl -k -b --no-pager -q 2>/dev/null | grep -oE "$LAYOUT_RE" | tail -1)
LAYOUT_FROM=log
[[ -n $LAYOUT ]] || { LAYOUT="SE 2, SH per SE 2, CU per SH 10, active_cu_number -"; LAYOUT_FROM=default; }
read -r _ SES _ _ _ SHS _ _ _ CU_PER_SH _ DRIVER_CUS <<<"${LAYOUT//,/}"
WGPS=$(( CU_PER_SH / 2 ))
(( SES >= 1 && SHS >= 1 && WGPS >= 1 && WGPS <= 16 )) || die "the driver's layout line is not understood: $LAYOUT"
hexm() { printf '0x%02x' $(( $1 & ((1 << WGPS) - 1) )); }

say "Register access needs root (umr). sudo may ask for your password once."
# not `sudo -v`: with the default verifypw=all a mixed sudoers (e.g. wheel + NOPASSWD drop-in)
# makes -v prompt even though commands run passwordless
sudo -n true 2>/dev/null || sudo -v || die "sudo failed."

UMR_I=()
if [[ -n ${UMR_INSTANCE:-} ]]; then UMR_I=(-i "$UMR_INSTANCE")
else
  BDF=$(lspci -Dn -d "$GPU_ID" 2>/dev/null | awk 'NR==1{print $1}')
  INST=$(sudo -n sh -c 'grep -l -s -F "$1" /sys/kernel/debug/dri/[0-9]*/name' _ "$BDF" 2>/dev/null | head -1 | awk -F/ '{print $(NF-1)}')
  [[ $INST =~ ^[0-9]+$ ]] && UMR_I=(-i "$INST")
fi

parse_hex() { awk '{for (i = NF; i >= 1; i--) if ($i ~ /^0x[0-9a-fA-F]+$/) {print $i; exit}}'; }
reg_read() { # reg [se sh]
  local v
  if (( $# == 3 )); then
    v=$(sudo -n "$UMR" "${UMR_I[@]}" -r "$ASIC.$1" -b "$2" "$3" 0xffffffff 2>&1 | parse_hex)
    [[ -n $v ]] || v=$(sudo -n "$UMR" "${UMR_I[@]}" -r "$ASIC.$1" -b "$2" "$3" 2>&1 | parse_hex)
  else
    v=$(sudo -n "$UMR" "${UMR_I[@]}" -r "$ASIC.$1" 2>&1 | parse_hex)
  fi
  [[ -n $v ]] && echo "$v"
}
# The live masks: per shader array, the WGPs that run. A WGP runs when its SPI bit is set and CC does not mark it
# inactive (from bit 16 up). On a PS5 SPI is 0xffff on every array, also where a WGP is locked, and only CC marks the
# locked ones (read on a PS5, 13-12-2026: CC 0xffe00000 on SH0, 0xfff00000 on SH1). SPI alone would say 40 CUs.
read_spi_all() {
  local se sh v c out=()
  for (( se = 0; se < SES; se++ )); do for (( sh = 0; sh < SHS; sh++ )); do
    v=$(reg_read "$REG_SPI" "$se" "$sh") || return 1
    c=$(reg_read "$REG_CC" "$se" "$sh") || return 1
    out+=("$(hexm $(( v & ~(c >> 16) )))")
  done; done
  (IFS=,; echo "${out[*]}")
}
read_raw() { # reg -> its value on every shader array, space-separated
  local se sh v out=()
  for (( se = 0; se < SES; se++ )); do for (( sh = 0; sh < SHS; sh++ )); do
    v=$(reg_read "$1" "$se" "$sh") || return 1; out+=("$v")
  done; done
  echo "${out[*]}"
}
gov_max() { local v; v=$(cat "$GPUFREQ/max_freq" 2>/dev/null) && [[ $v =~ ^[0-9]+$ ]] && echo $(( v / 1000000 )); }   # ps5-gpufreq's ceiling, MHz

# Finds the way umr reads this GPU: as it is, or with a corrected copy of its database, and the GPU block's name.
# Reads only. The copy is made by root in /run, so nobody else can change what umr, which runs as root, reads.
umr_db_copy() {
  [[ -d $UMR_DB_SRC ]] || return 1
  sudo -n sh -c '
    src=$1; dst=$2; id=$3
    rm -rf "$dst" && mkdir -m 755 "$dst" || exit 1
    for e in "$src"/*; do
      case $(basename "$e") in pci.did|cyan_skillfish.asic) ;; *) ln -s "$e" "$dst/" ;; esac
    done
    { cat "$src/pci.did"; echo "0x$id cyan_skillfish.asic"; } > "$dst/pci.did"
    while read -r line; do
      f=$(echo "$line" | awk "{print \$4}")
      case $f in ip/*.reg)
        if [ ! -f "$src/$f" ]; then
          near=$(ls "$src"/"${f%_*}"_*.reg 2>/dev/null | head -1)
          [ -n "$near" ] && line=$(echo "$line" | sed "s|$f|ip/$(basename "$near")|")
        fi ;;
      esac
      echo "$line"
    done < "$src/cyan_skillfish.asic" > "$dst/cyan_skillfish.asic"
  ' _ "$UMR_DB_SRC" "$UMR_DB_COPY" "$(tr a-f A-F <<<"${GPU_ID#*:}")"
}
umr_setup() {
  local base=("${UMR_I[@]}") way asic names=(cyan_skillfish.gfx1010 cyan_skillfish.gfx1013)
  [[ -n $ASIC ]] && names=("$ASIC")
  for way in plain copy; do
    UMR_I=("${base[@]}")
    if [[ $way == copy ]]; then umr_db_copy || continue; UMR_I+=(-dbp "$UMR_DB_COPY"); fi
    for asic in "${names[@]}"; do
      ASIC=$asic
      [[ -n $(reg_read "$REG_SPI" 0 0) ]] && { UMR_WAY=$way; return 0; }
    done
  done
  return 1
}
UMR_WAY=""
umr_setup || die "umr could not read the GPU's registers, also not with a corrected copy of its database. Nothing was written. Set UMR_ASIC or UMR_INSTANCE if your setup differs."

SPI_NOW=$(read_spi_all) || die "umr could not read $ASIC.$REG_SPI. Set UMR_ASIC or UMR_INSTANCE if your setup differs."
SPI_RAW=$(read_raw "$REG_SPI") || SPI_RAW=""
CC_NOW=$(read_raw "$REG_CC") || CC_NOW=""
RLC_NOW=$(reg_read "$REG_RLC") || RLC_NOW=""

# ------------------------------------------------------------------- scan ----
GOV_MAX=$(gov_max)
hdr "Scan (reads only, writes no register)"
say "Layout: $SES SE, $SHS SH per SE, $WGPS WGPs per SH$([[ $LAYOUT_FROM == default ]] && echo ' (the driver'"'"'s line is not in the kernel log, so the PS5'"'"'s own layout is taken)')"
say "Live masks: $SPI_NOW ($(cu_count "$SPI_NOW") of $(( SES * SHS * WGPS * 2 )) CUs)   The driver counts: $DRIVER_CUS"
say "SPI: ${SPI_RAW:-?}   CC: ${CC_NOW:-?}   RLC: ${RLC_NOW:-?}"
say "umr reads the GPU $([[ $UMR_WAY == copy ]] && echo "with a corrected copy of its database ($UMR_DB_COPY)" || echo "as it is"), block $ASIC"
say "GPU clock ceiling (ps5-gpufreq): ${GOV_MAX:-not read} MHz"
ev scan layout "$SES $SHS $WGPS"
ev scan live "$SPI_NOW"
ev scan cc "${CC_NOW:--}"
ev scan spi "${SPI_RAW:--}"
ev scan rlc "${RLC_NOW:--}"
ev scan clock-max "${GOV_MAX:--}"
exit 0
