#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later

# ps5-cores.sh - tests every CPU core of the PS5 on its own, under a verified load.
#
# The PS5 runs all its cores from the start, so the script unlocks nothing. It reads the cores
# and runs a load on them. It writes only its own results.
#
#   control       a verified CPU load on all cores together. If the control fails, the board,
#                 power, heat or the load tool is at fault, and the script stops there.
#   coreN         each core on its own. The load is pinned to only its threads.
#
# Every item runs several rounds. The control's rounds run first. Then the rounds of the cores
# are interleaved. All attempts run in one boot, with a cool-down between them. The script finds
# failures in three ways. It reads machine-check events from the kernel log. stress-ng --verify
# reports computation errors, so wrong results count and not only crashes. After a freeze, the
# next run records the crash, like a fsck journal.
#
# For a longer, harsher burn-in there are two optional extras, both off by default:
#   --load mprime|both  also run mprime's self-checking torture test, or run it instead. Small
#                       in-place FFTs are the heaviest AVX/FMA load this SoC will ever see. mprime
#                       checks every result, so it catches silent miscalculation that stress-ng misses.
#   --rasdaemon         count hardware errors through rasdaemon's ras-mc-ctl as well as the kernel
#                       log. rasdaemon keeps a persistent database. So errors still count when
#                       the journal is volatile or the attempt ends in a crash.
#
# Verdict per core: "fails every time" = likely a genuinely bad core. "Random" = more likely
# power or heat.
#
# Run it as your desktop user. It asks for no password where your user can read the kernel log.
# It uses sudo for the kernel log where your user cannot read it, and for ras-mc-ctl.
#
# Usage: ./ps5-cores.sh [options]
#   -t, --time SECS       CPU load per attempt (default 600, minimum 60)
#   -r, --rounds N        attempts per item (default 3, 1-9)
#       --load TOOL       load tool: stress-ng (default), mprime, or both
#       --mprime-bin PATH mprime binary (default: $PATH, then ~/mprime/mprime)
#       --rasdaemon       also count hardware errors with ras-mc-ctl (needs rasdaemon)
#       --only ITEM       run only the attempts of one item, for example core3. The report stays
#                         as it is.
#       --scan            read the cores and what a run needs, then exit
#       --status          show the results so far and write the report, then exit
#       --reset           delete the results and start over
#   -V, --version         show the version
#   -h, --help            show this help
#
# https://github.com/RobertoTorino/ps5-bazzite/tree/main/apps/cores

set -u
if (( BASH_VERSINFO[0] < 4 )); then echo "bash 4 or newer is needed." >&2; exit 1; fi

VERSION="4.0.0"
STRESS_SECS="" ROUNDS_OPT="" MODE=run ONLY=""
LOAD_TOOL_OPT="" MPRIME_BIN_OPT="" RAS_OPT=""
LOAD_TOOL=stress-ng MPRIME_BIN="" STRESS_BIN="" RAS=0 MPRIME_DIR=""

say()  { printf '%s\n' "$*"; }
hdr()  { printf '\n=== %s ===\n' "$*"; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
ev()   { [[ -z ${PS5_GUI:-} ]] || printf '@@ %s\n' "$*"; }   # a line for the window (PS5_GUI=1), not for people
ask()  { # prompt [default, unused] [name for the window]; only the answer goes to stdout (callers capture it)
  local prompt=$1
  if [[ -n ${PS5_GUI:-} ]]; then say "$prompt" >&2; ev ask "${3:-question}" >&2; local a; read -r a; printf '%s' "$a"; return 0; fi
  local a; read -rp "$prompt " a; printf '%s' "$a"
}
usage() { sed -n '4,/^$/{s/^# \{0,1\}//;p;}' "$0"; }   # the header comment, after the SPDX line and the blank

set_colors() {
  if [[ -t 1 ]] && [[ -z ${NO_COLOR:-} ]] && command -v tput >/dev/null 2>&1; then
    C_RESET=$(tput sgr0); C_DIM=$(tput dim); C_BOLD=$(tput bold); C_REV=$(tput rev)
    C_RED=$(tput setaf 1); C_YELLOW=$(tput setaf 3)
    C_CYAN=$(tput setaf 6); C_MAGENTA=$(tput setaf 5)
  else
    C_RESET="" C_DIM="" C_BOLD="" C_REV="" C_RED="" C_YELLOW="" C_CYAN="" C_MAGENTA=""
  fi
}

while (( $# )); do
  case $1 in
    -t|--time)    STRESS_SECS=${2:-}; shift ;;
    -r|--rounds)  ROUNDS_OPT=${2:-}; shift ;;
    --load)       LOAD_TOOL_OPT=${2:-}; shift ;;
    --mprime-bin) MPRIME_BIN_OPT=${2:-}; shift ;;
    --rasdaemon)  RAS_OPT=1 ;;
    --only)       ONLY=${2:-}; shift ;;
    --scan)       MODE=scan ;;
    --status)     MODE=status ;;
    --reset)      MODE=reset ;;
    -V|--version) echo "ps5-cores $VERSION"; exit 0 ;;
    -h|--help)    usage; exit 0 ;;
    *)            usage; die "unknown option: $1" ;;
  esac
  shift
done
[[ -z $STRESS_SECS ]] || { [[ $STRESS_SECS =~ ^[0-9]+$ ]] && (( STRESS_SECS >= 60 )); } || die "--time needs a number of seconds (60 or more)."
[[ -z $ROUNDS_OPT || $ROUNDS_OPT =~ ^[1-9]$ ]] || die "--rounds needs a number from 1 to 9."
[[ -z $LOAD_TOOL_OPT || $LOAD_TOOL_OPT =~ ^(stress-ng|mprime|both)$ ]] || die "--load needs stress-ng, mprime or both."
[[ -z $MPRIME_BIN_OPT || -x $MPRIME_BIN_OPT ]] || die "--mprime-bin: $MPRIME_BIN_OPT is not an executable file."

STATE_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/ps5-cores"
CONFIG="$STATE_DIR/config"
RUNS="$STATE_DIR/runs.tsv"
PENDING="$STATE_DIR/pending"
LASTBOOT="$STATE_DIR/lastboot"
LOGS="$STATE_DIR/logs"
mkdir -p "$LOGS" && chmod 700 "$STATE_DIR" "$LOGS" 2>/dev/null
touch "$RUNS"
BOOT_ID=$(cat /proc/sys/kernel/random/boot_id 2>/dev/null || echo unknown)

MCE_RE='mce: |mce_|Machine [Cc]heck|Hardware Error|MC[0-9]+ Error'
# mprime reports a miscalculation without necessarily exiting non-zero, so its log is scanned too
MPRIME_FAIL_RE='FATAL ERROR|TORTURE TEST FAILED|Hardware failure detected|ILLEGAL SUMOUT|Rounding was [0-9.]+, expected|Torture Test completed.*[1-9][0-9]* error'
FAIL_RE='^(CRASH-LOAD|MCE|VERIFY-FAIL|LOAD-FAIL|OFFLINE|MPRIME-FAIL|RAS-ERROR)$'

# ------------------------------------------------------------------ helpers --
cfg_get() { sed -n "s/^$1=//p" "$CONFIG" 2>/dev/null | head -1; }
cfg_set() {
  local tmp="$CONFIG.tmp"
  { grep -v "^$1=" "$CONFIG" 2>/dev/null; printf '%s=%s\n' "$1" "$2"; } >"$tmp" && mv "$tmp" "$CONFIG"
}

# ------------------------------------------------------------- CPU topology --
# core_cpus CORE_ID -> comma list of the online logical CPUs of that physical core
core_cpus() {
  local c list=()
  for c in /sys/devices/system/cpu/cpu[0-9]*; do
    [[ $(cat "$c/topology/core_id" 2>/dev/null) == "$1" ]] && list+=("${c##*cpu}")
  done
  (IFS=,; echo "${list[*]}")
}
online_core_ids() { # sorted unique core_ids of the online CPUs
  cat /sys/devices/system/cpu/cpu[0-9]*/topology/core_id 2>/dev/null | sort -n | uniq | tr '\n' ' ' | sed 's/ $//'
}
nthreads() { getconf _NPROCESSORS_ONLN 2>/dev/null || nproc; }

cpu_temp() { # Tctl from k10temp, degrees C
  local h
  for h in /sys/class/hwmon/hwmon*; do
    [[ $(cat "$h/name" 2>/dev/null) == k10temp ]] && { echo $(( $(cat "$h/temp1_input" 2>/dev/null || echo 0) / 1000 )); return; }
  done
  echo 0
}
cpu_freq() { # current frequency of the first tested CPU, MHz ("3,11" and "0-15" both -> cpu3/cpu0)
  local c=${1%%[,-]*} v f="/sys/devices/system/cpu/cpu${1%%[,-]*}/cpufreq/scaling_cur_freq"
  if [[ -r $f ]]; then echo $(( $(cat "$f") / 1000 )); return; fi
  # the PS5 exposes no cpufreq scaling driver; fall back to /proc/cpuinfo
  v=$(awk -v c="$c" '$1=="processor" && $3==c {hit=1} hit && $1=="cpu" && $2=="MHz" {printf "%d", $4; exit}' /proc/cpuinfo)
  echo "${v:-0}"
}
mces_since() { "${JOURNAL[@]}" -k --since "$1" --no-pager 2>/dev/null | grep -E "$MCE_RE"; }

# ------------------------------------------------------- rasdaemon (--rasdaemon) --
# rasdaemon logs every hardware error the kernel reports (MCE, extlog, ...) into its own sqlite
# database. Counting rows before and after an attempt survives a volatile journal and a crash,
# which the journalctl scrape above does not.
ras_error_lines() { # every recorded error, one per line (empty when rasdaemon has nothing)
  (( RAS )) || return 0
  sudo -n ras-mc-ctl --errors 2>/dev/null \
    | grep -vaE '^[[:space:]]*$|^No .* errors.$|^(Memory|MCE|Extlog|ARM|DEP|aer|devlink|Vendor|Non-standard|PCIe AER) errors:?$'
}
ras_error_count() { ras_error_lines | grep -c . ; }

# ----------------------------------------------------------- mprime (--load) --
# mprime's torture test is driven entirely by prime.txt/local.txt, so each item gets a private
# working directory and runs fully unattended. Small in-place FFTs give the hottest AVX/FMA load
# and mprime verifies every result, which is what makes it useful here on top of stress-ng.
mprime_workdir() { # item nthreads -> a prepared, private working directory
  local d="$STATE_DIR/mprime/$1"
  mkdir -p "$d" || return 1
  printf '%s\n' "StressTester=1" "UsePrimenet=0" "V24OptionsConverted=1" "WGUID_version=2" >"$d/prime.txt"
  printf '%s\n' "TortureThreads=$2" "TortureMem=0" "TortureTime=3" \
                "MinTortureFFT=4" "MaxTortureFFT=32" "TortureWeak=0" >"$d/local.txt"
  : >"$d/results.txt"
  echo "$d"
}
mprime_start() { # item cpus nthreads secs log -> starts mprime in the background, sets LOAD_PID
  local item=$1 cpus=$2 n=$3 secs=$4 log=$5
  MPRIME_DIR=$(mprime_workdir "$item" "$n") || return 1
  # -t torture test, -d debug output to stdout. mprime's torture test never ends on its own, so
  # timeout stops it; SIGINT (not TERM) lets it flush results.txt on the way out.
  ( cd "$MPRIME_DIR" && exec taskset -c "$cpus" timeout -s INT "${secs}s" "$MPRIME_BIN" -t -d ) \
    </dev/null >"$log" 2>&1 &
  LOAD_PID=$!
}
mprime_failed() { # log exit-code -> 0 when mprime reported an error (or died early)
  local log=$1 rc=$2
  cat "$MPRIME_DIR/results.txt" >>"$log" 2>/dev/null
  # 124 = timeout fired, i.e. mprime ran the full time without dying: the normal exit here
  (( rc == 0 || rc == 124 )) || return 0
  grep -qaE "$MPRIME_FAIL_RE" "$log"
}

# ------------------------------------------------------------------- plan ---
# "control" runs on all threads. Then one "coreN" per core, pinned to its threads.
build_plan() {
  local c
  ITEMS=(control); declare -gA ITEM_CPUS=()
  ITEM_CPUS[control]=$(cat /sys/devices/system/cpu/online 2>/dev/null)
  read -ra CORE_IDS <<<"${CORES:-}"
  for c in "${CORE_IDS[@]}"; do
    ITEMS+=("core$c"); ITEM_CPUS["core$c"]=$(core_cpus "$c")
  done
}

# --------------------------------------------------------------- core map ---
item_verdict() { # item -> none|good|bad|random
  local outs fails=0 tries=0 o
  outs=$(awk -F'\t' -v i="$1" '$4==i && $6!="ABORTED"{print $6}' "$RUNS")
  for o in $outs; do (( tries++ )); [[ $o =~ $FAIL_RE ]] && (( fails++ )); done
  if (( tries == 0 )); then echo none
  elif (( fails == 0 )); then echo good
  elif (( fails == tries )); then echo bad
  else echo random; fi
}
draw_core_map() { # [current item]
  local cur=${1:-} c cell verdict
  set_colors
  hdr "Core map of the physical cores"
  read -ra CORE_IDS <<<"${CORES:-}"
  printf '%-8s' ""
  for c in "${CORE_IDS[@]}"; do printf ' %-6s' "core$c"; done; echo
  printf '%-8s' ""
  for c in "${CORE_IDS[@]}"; do
    if [[ $cur == "core$c" || $cur == control ]]; then cell="${C_YELLOW}${C_BOLD}${C_REV}  >>  ${C_RESET}"
    else
      verdict=$(item_verdict "core$c")
      case $verdict in
        good)   cell="${C_CYAN}  ok  ${C_RESET}" ;;
        bad)    cell="${C_RED}  xx  ${C_RESET}" ;;
        random) cell="${C_MAGENTA}  ??  ${C_RESET}" ;;
        *)      cell="${C_DIM}  ..  ${C_RESET}" ;;
      esac
    fi
    printf ' %s' "$cell"
  done
  echo; say ""
  say "Legend: ${C_YELLOW}${C_REV}>>${C_RESET} testing now  ${C_CYAN}ok${C_RESET} passed every round  ${C_RED}xx${C_RESET} fails every time  ${C_MAGENTA}??${C_RESET} fails at random  ${C_DIM}..${C_RESET} not tested yet"
}

record() { # round item cpus outcome mces verify_errs maxtemp maxfreq note load_secs [tool] [ras_errs]
  # load_secs and everything after it are appended at the end, so result files written by older
  # versions (11 or 12 columns) stay readable; missing trailing columns are filled with "-"
  local fields=("$(date '+%F %T')" "${BOOT_ID:0:8}" "$@")
  while (( ${#fields[@]} < 14 )); do fields+=("-"); done
  local IFS=$'\t'
  printf '%s\n' "${fields[*]}" >>"$RUNS"
  sync "$RUNS" 2>/dev/null
  ev result "$1" "$2" "$4"
}
attempt_done() { awk -F'\t' -v r="$1" -v i="$2" '$3==r && $4==i && $6!="ABORTED"{f=1} END{exit !f}' "$RUNS"; }
control_failed() { awk -F'\t' -v re="$FAIL_RE" '$4=="control" && $6 ~ re {f=1} END{exit !f}' "$RUNS"; }
next_attempt() { # prints "round item" of the first attempt without a result: the control's rounds first
  local r it
  if [[ -z $ONLY || $ONLY == control ]]; then
    for (( r = 1; r <= ROUNDS; r++ )); do
      attempt_done "$r" control || { echo "$r control"; return 0; }
    done
  fi
  for (( r = 1; r <= ROUNDS; r++ )); do
    for it in "${ITEMS[@]:1}"; do
      [[ -z $ONLY || $it == "$ONLY" ]] || continue
      attempt_done "$r" "$it" || { echo "$r $it"; return 0; }
    done
  done
  return 1
}
# ---------------------------------------------------------------- summary ---
item_loads() { # item -> "120s stress-ng x2, 1800s both x3" (unknown = written by an older version)
  awk -F'\t' -v i="$1" '$4==i && $6!="ABORTED" {
      l = ($12 == "" || $12 == "-") ? "unknown" : $12 "s"
      if ($13 != "" && $13 != "-" && $13 != "stress-ng") l = l " " $13
      if (!(l in c)) o[++n] = l; c[l]++ }
    END { for (k = 1; k <= n; k++) printf "%s%s x%d", (k > 1 ? ", " : ""), o[k], c[o[k]] }' "$RUNS"
}
item_ras_errors() { # item -> total hardware errors rasdaemon attributed to its attempts
  awk -F'\t' -v i="$1" '$4==i && $6!="ABORTED" && $14 ~ /^[0-9]+$/ {s += $14} END {print s + 0}' "$RUNS"
}

summary() {
  local it total=0 done_n=0 verdict ctrl_fail=0 consistent=() random=() mixed=() loads
  hdr "Results"
  say "Rounds: $ROUNDS   Load: $(load_desc) per attempt"
  [[ -n ${CORES:-} ]] && draw_core_map
  printf '%-14s %-6s %s\n' "Item" "Tries" "Verdict and outcomes"
  for it in "${ITEMS[@]}"; do
    local outs fails=0 tries=0 mces=0 o mprime_fails=0 ras_errs=0
    outs=$(awk -F'\t' -v i="$it" '$4==i && $6!="ABORTED"{print $6}' "$RUNS")
    for o in $outs; do
      (( tries++ ))
      [[ $o =~ $FAIL_RE ]] && (( fails++ ))
      [[ $o == MCE ]] && (( mces++ ))
      [[ $o == MPRIME-FAIL ]] && (( mprime_fails++ ))
    done
    (( total += ROUNDS, done_n += tries ))
    if (( tries == 0 )); then verdict="not tested yet"
    elif (( fails == 0 )); then verdict="GOOD"
    elif (( fails == tries && tries >= 2 )); then
      verdict="FAILS EVERY TIME"; (( mces )) && verdict+=" (machine-check events)"
      (( ! mces && mprime_fails )) && verdict+=" (mprime miscalculations)"
      [[ $it == core* ]] && consistent+=("$it")
    elif (( fails == tries )); then verdict="failed, only 1 try so far"
    else verdict="RANDOM ($fails of $tries failed)"; [[ $it == core* ]] && random+=("$it")
    fi
    [[ $it == control ]] && (( fails )) && ctrl_fail=1
    printf '%-14s %d/%-4d %s   %s\n' "$it" "$tries" "$ROUNDS" "$verdict" "$(echo $outs)"
    loads=$(item_loads "$it")
    if [[ -n $loads && $loads != "${STRESS_SECS}s x$tries" && $loads != "unknown x$tries" ]]; then
      printf '%-14s %-6s load per attempt: %s\n' "" "" "$loads"
    fi
    ras_errs=$(item_ras_errors "$it")
    (( ras_errs )) && printf '%-14s %-6s rasdaemon hardware errors: %s\n' "" "" "$ras_errs"
    # only a recorded, different load proves a settings change ("unknown" = older version)
    awk -F'\t' -v i="$it" -v s="$STRESS_SECS" -v t="$LOAD_TOOL" \
      '$4==i && $6!="ABORTED" && (($12 ~ /^[0-9]+$/ && $12 != s) || ($13 != "" && $13 != "-" && $13 != t)) {f=1}
       END{exit !f}' "$RUNS" && mixed+=("$it")
  done
  say ""
  say "What this means:"
  if (( ${#mixed[@]} )); then
    say "- Not every attempt ran the current load, $(load_desc). See 'load per attempt' for"
    say "  ${mixed[*]}. The settings changed during the run. Shorter or lighter attempts still"
    say "  count, but they are weaker evidence. Use --reset for a uniform result."
  fi
  if (( ctrl_fail )); then
    say "- The CONTROL failed, with all cores under load together. The board, power, heat or the"
    say "  load tool is at fault. Fix that first. The cores are not tested one by one until then."
  fi
  if (( ${#consistent[@]} )) && (( ! ctrl_fail )); then
    say "- Fail every time: ${consistent[*]}. This looks like genuinely bad silicon."
  fi
  if (( ${#random[@]} )); then
    say "- Fail at random: ${random[*]}. A bad core normally fails every time, so this points to"
    say "  power or heat. Improve cooling, close background load, and retest."
  fi
  if awk -F'\t' '$6=="MPRIME-FAIL"{f=1} END{exit !f}' "$RUNS"; then
    say "- MPRIME-FAIL means mprime computed a wrong result without the kernel noticing anything."
    say "  That is silent data corruption. Treat it exactly like a machine-check event."
  fi
  if awk -F'\t' '$6=="RAS-ERROR"{f=1} END{exit !f}' "$RUNS"; then
    say "- RAS-ERROR means rasdaemon recorded a hardware error the load itself survived. Check the"
    say "  details with 'ras-mc-ctl --errors'. Corrected errors still point to marginal silicon."
  fi
  if (( ctrl_fail )); then :
  elif (( done_n < total )); then
    say "- $done_n of $total attempts done. Run the script again to continue."
  elif (( ! ${#consistent[@]} && ! ${#random[@]} )); then
    say "- Every core passed every round, together and alone."
  fi
}

write_report() { # report + every raw file of the run in ~/Desktop/ps5-cores/ for easy sharing
  local d; d=$(xdg-user-dir DESKTOP 2>/dev/null)
  [[ -z $d || ! -d $d ]] && d="$HOME/Desktop"
  [[ -d $d ]] || return 0
  d="$d/ps5-cores"
  mkdir -p "$d/logs" || return 0
  local f; f="$d/ps5-cores-results-$(date '+%Y%m%d-%H%M%S').txt"
  {
    echo "PS5 cores test $VERSION results ($(date '+%F %T'))"
    summary
    echo ""
    echo "All attempts (time, boot, round, item, cpus, outcome, MCE lines, verify errors,"
    echo "max temp C, max freq MHz, note, load secs, load tool, rasdaemon errors):"
    cat "$RUNS"
  } >"$f" || return 0
  # the raw data behind the report: load output per attempt, results table, settings
  cp -p "$LOGS"/*.log "$d/logs/" 2>/dev/null
  cp -p "$RUNS" "$CONFIG" "$d/" 2>/dev/null
  # the file is written as the user (sudo only reads the rasdaemon database), so no tee is needed
  # shellcheck disable=SC2024
  (( RAS )) && sudo -n ras-mc-ctl --errors >"$d/ras-mc-ctl-errors.txt" 2>/dev/null
  say ""; say "Report and all logs copied to $d/"; say "  $(basename "$f")"
  return 0
}

# ------------------------------------------------------------------ state ---
if [[ $MODE == reset ]]; then
  [[ $(ask "Delete all results in $STATE_DIR and start over? [y/N]" n reset) =~ ^[Yy]$ ]] || exit 0
  rm -f "$CONFIG" "$RUNS" "$PENDING" "$LASTBOOT"; rm -rf "$LOGS" "$STATE_DIR/mprime"
  say "Results deleted."; exit 0
fi

CORES=$(cfg_get CORES)
OLD_ROUNDS=$(cfg_get ROUNDS) OLD_TIME=$(cfg_get TIME)
OLD_LOAD_TOOL=$(cfg_get LOAD_TOOL)
ROUNDS=${ROUNDS_OPT:-$OLD_ROUNDS}; ROUNDS=${ROUNDS:-3}
STRESS_SECS=${STRESS_SECS:-$OLD_TIME}; STRESS_SECS=${STRESS_SECS:-600}
LOAD_TOOL=${LOAD_TOOL_OPT:-$OLD_LOAD_TOOL}; LOAD_TOOL=${LOAD_TOOL:-stress-ng}
# --rasdaemon is remembered like the other settings, so a run that goes on keeps counting
RAS=${RAS_OPT:-$(cfg_get RAS)}; RAS=${RAS:-0}
MPRIME_BIN=$MPRIME_BIN_OPT
[[ -n $MPRIME_BIN ]] || MPRIME_BIN=$(cfg_get MPRIME_BIN)
load_desc() { # one line describing the load, used in the banner, the summary and the report
  case $LOAD_TOOL in
    mprime)    echo "mprime torture, ${STRESS_SECS}s" ;;
    both)      echo "stress-ng --verify + mprime torture, ${STRESS_SECS}s each" ;;
    *)         echo "stress-ng --verify, ${STRESS_SECS}s" ;;
  esac
}

if [[ $MODE == status ]]; then
  [[ -s $CONFIG ]] || die "no results yet."
  build_plan; summary; write_report; exit 0
fi

# -------------------------------------------------------------- preflight ---
(( EUID != 0 )) || die "run this as your normal desktop user, not as root. It uses sudo itself where root is needed."
if [[ $LOAD_TOOL == stress-ng || $LOAD_TOOL == both ]]; then
  STRESS_BIN=$(command -v stress-ng 2>/dev/null) || [[ $MODE == scan ]] || die "stress-ng not found. Install it, or use --load mprime."
fi
if [[ $LOAD_TOOL == mprime || $LOAD_TOOL == both ]]; then
  if [[ -z $MPRIME_BIN || ! -x $MPRIME_BIN ]]; then
    MPRIME_BIN=$(command -v mprime 2>/dev/null) \
      || { for p in "$HOME/mprime/mprime" "$HOME/.local/bin/mprime" /opt/mprime/mprime /usr/local/bin/mprime; do
             [[ -x $p ]] && { MPRIME_BIN=$p; break; }
           done; }
  fi
  [[ -n $MPRIME_BIN && -x $MPRIME_BIN ]] || [[ $MODE == scan ]] || die "mprime not found. Install it, or pass --mprime-bin PATH. The wiki says how. Prime95/mprime is a separate download from mersenne.org."
  command -v timeout >/dev/null 2>&1 || die "timeout (coreutils) not found. It stops mprime after --time seconds."
  [[ $MODE == scan ]] || cfg_set MPRIME_BIN "$MPRIME_BIN"
fi
if (( RAS )); then
  command -v ras-mc-ctl >/dev/null 2>&1 || [[ $MODE == scan ]] || die "--rasdaemon: ras-mc-ctl not found. Install rasdaemon (Fedora/Bazzite: rpm-ostree install rasdaemon)."
  if ! systemctl is-active --quiet rasdaemon 2>/dev/null; then
    say "WARNING: --rasdaemon: the rasdaemon service is not active, so it records nothing."
    say "         Start it first: sudo systemctl enable --now rasdaemon"
  fi
  sudo -n ras-mc-ctl --errors >/dev/null 2>&1 || RAS_NEEDS_PROBE=1
fi
command -v taskset >/dev/null 2>&1 || die "taskset not found. Install util-linux."

NT=$(nthreads)
OFFLINE=$(cat /sys/devices/system/cpu/offline 2>/dev/null)
# The kernel log holds the machine-check events. Where the desktop user cannot read it, sudo reads it.
JOURNAL=(journalctl) NEED_SUDO=$RAS
[[ -n $(journalctl -k -n 1 --no-pager -q 2>/dev/null) ]] || { JOURNAL=(sudo -n journalctl); NEED_SUDO=1; }

# ------------------------------------------------------------------- scan ---
if [[ $MODE == scan ]]; then
  hdr "Scan (reads only)"
  say "Threads online: $NT   Cores online: $(online_core_ids)   CPUs offline: ${OFFLINE:-none}"
  say "Kernel log: $( (( ${#JOURNAL[@]} == 1 )) && echo 'readable without a password' || echo 'needs sudo')"
  say "stress-ng: ${STRESS_BIN:-not found}"
  ev scan threads "$NT"
  ev scan cores "$(online_core_ids)"
  ev scan offline "${OFFLINE:--}"
  ev scan journal "$( (( ${#JOURNAL[@]} == 1 )) && echo user || echo sudo)"
  ev scan stress-ng "$(command -v stress-ng 2>/dev/null || echo -)"
  ev scan load "$LOAD_TOOL"
  exit 0
fi

KEEPALIVE=""
if (( NEED_SUDO )); then
  say "Reading the kernel log or ras-mc-ctl needs root. sudo may ask for your password once."
  # not `sudo -v`: with the default verifypw=all a mixed sudoers (e.g. wheel + NOPASSWD drop-in)
  # makes -v prompt even though commands run passwordless
  sudo -n true 2>/dev/null || sudo -v || die "sudo failed."
  ( while kill -0 $$ 2>/dev/null; do sudo -n true 2>/dev/null; sleep 50; done ) &
  KEEPALIVE=$!
  # re-probe now that sudo credentials are cached: ras-mc-ctl always needs root
  if (( RAS )) && [[ -n ${RAS_NEEDS_PROBE:-} ]] && ! sudo -n ras-mc-ctl --errors >/dev/null 2>&1; then
    say "WARNING: --rasdaemon: 'sudo -n ras-mc-ctl --errors' failed. The script will not count hardware errors."
  fi
fi

# -------------------------------------------------- crash from last boot ----
if [[ -s $PENDING ]]; then
  read -r P_ROUND P_ITEM P_BOOT P_CPUS P_SECS P_TOOL <"$PENDING"
  P_TOOL=${P_TOOL:-stress-ng}
  if [[ $P_BOOT != "$BOOT_ID" ]]; then
    hdr "The last attempt did not finish"
    say "Round $P_ROUND, $P_ITEM (CPUs $P_CPUS). The system went down while the load was running."
    PREV=$("${JOURNAL[@]}" -k -b -1 --no-pager 2>/dev/null | grep -E "$MCE_RE" | tail -5)
    [[ -n $PREV ]] && { say "Machine-check lines in the previous boot:"; say "$PREV"; }
    # rasdaemon survives the crash the journal may not have recorded, so show what it kept
    if (( RAS )); then
      PREV_RAS=$(ras_error_lines | tail -5)
      [[ -n $PREV_RAS ]] && { say "Most recent hardware errors recorded by rasdaemon:"; say "$PREV_RAS"; }
    fi
    if [[ $(ask "Did the system freeze, crash or restart by itself? [Y/n]" y crash) =~ ^[Nn]$ ]]; then
      record "$P_ROUND" "$P_ITEM" "$P_CPUS" ABORTED - - - - "restarted by hand during the attempt" - "$P_TOOL" -
      say "Recorded as interrupted. This attempt will run again."
    else
      record "$P_ROUND" "$P_ITEM" "$P_CPUS" CRASH-LOAD "$(grep -c . <<<"$PREV")" - - - "system went down" "${P_SECS:--}" "$P_TOOL" -
      say "Recorded as CRASH-LOAD."
    fi
  else
    record "$P_ROUND" "$P_ITEM" "$P_CPUS" ABORTED - - - - "script stopped" - "$P_TOOL" -
  fi
  rm -f "$PENDING"
fi

# -------------------------------------------------------- the run's cores ----
NOW_CORES=$(online_core_ids)
if [[ -z $CORES ]]; then
  CORES=$NOW_CORES
  cfg_set CORES "$CORES"; cfg_set CREATED "$(date '+%F %T')"
elif [[ $CORES != "$NOW_CORES" ]]; then
  say "WARNING: this run started with cores $CORES. Online now: ${NOW_CORES:-none}. A core that is"
  say "         gone is recorded as OFFLINE. Use --reset to start over with the cores of now."
fi

build_plan
[[ -z $ONLY || " ${ITEMS[*]} " == *" $ONLY "* ]] || die "--only needs an item of this run: ${ITEMS[*]}"

hdr "PS5 cores test $VERSION"
say "Threads online: $NT   Cores: $CORES${OFFLINE:+   CPUs offline: $OFFLINE}"
say "Items: ${ITEMS[*]}"
say "Rounds: $ROUNDS   Load: $(load_desc)"
(( RAS )) && say "Hardware errors: kernel log + rasdaemon (ras-mc-ctl)"
draw_core_map
# changing -t/-r mid-run silently mixes evidence; say so before the new values are saved
if awk -F'\t' '$6!="ABORTED"{f=1} END{exit !f}' "$RUNS"; then
  CHANGES=()
  [[ -n $OLD_TIME && $OLD_TIME != "$STRESS_SECS" ]] && CHANGES+=("load ${OLD_TIME}s -> ${STRESS_SECS}s. Earlier attempts keep their ${OLD_TIME}s and still count")
  [[ -n $OLD_ROUNDS && $OLD_ROUNDS != "$ROUNDS" ]] && CHANGES+=("rounds $OLD_ROUNDS -> $ROUNDS")
  [[ -n $OLD_LOAD_TOOL && $OLD_LOAD_TOOL != "$LOAD_TOOL" ]] && CHANGES+=("load tool $OLD_LOAD_TOOL -> $LOAD_TOOL. Earlier attempts ran with $OLD_LOAD_TOOL and still count")
  if (( ${#CHANGES[@]} )); then
    hdr "Settings changed during a run"
    for w in "${CHANGES[@]}"; do say "- $w"; done
    say "The report will list the load per attempt. For a uniform result, use --reset and start over."
    [[ $(ask "Continue with the new settings? [y/N]" y settings) =~ ^[Yy]$ ]] || exit 0
  fi
fi
cfg_set ROUNDS "$ROUNDS"; cfg_set TIME "$STRESS_SECS"; cfg_set LOAD_TOOL "$LOAD_TOOL"; cfg_set RAS "$RAS"

if ! NEXT=$(next_attempt); then
  summary; ev finished
  [[ -n $ONLY ]] || write_report
  exit 0
fi

# ---------------------------------------------------------- safety checks ---
WARNINGS=()
LOADAVG=$(awk '{print int($1)}' /proc/loadavg)
(( LOADAVG > 1 )) && WARNINGS+=("The system is busy (load $LOADAVG). Background work on the tested cores muddies the result.")
if (( ${#WARNINGS[@]} )); then
  hdr "Before you start"
  for w in "${WARNINGS[@]}"; do say "- $w"; done
  [[ $(ask "Continue anyway? [y/N]" y warnings) =~ ^[Yy]$ ]] || exit 0
fi
say ""
say "WARNING: a genuinely bad core can freeze the system or corrupt data under load."
say "Save your work. After a freeze, restart and run the script again. It then records the crash."

# ----------------------------------------------------------------- attempt --
LOAD_PID=""
on_exit() {
  [[ -n $LOAD_PID ]] && kill "$LOAD_PID" 2>/dev/null
  if [[ -s $PENDING ]]; then
    read -r P_ROUND P_ITEM _ P_CPUS _ P_TOOL <"$PENDING"
    record "$P_ROUND" "$P_ITEM" "$P_CPUS" ABORTED - - - - "stopped (Ctrl+C)" - "${P_TOOL:-$LOAD_TOOL}" -
    rm -f "$PENDING"
  fi
  [[ -n $KEEPALIVE ]] && kill "$KEEPALIVE" 2>/dev/null
}
trap on_exit EXIT
trap 'exit 130' INT TERM

set_pending() { printf '%s %s %s %s %s %s\n' "$1" "$2" "$BOOT_ID" "$3" "$STRESS_SECS" "$LOAD_TOOL" >"$PENDING"; sync "$PENDING" 2>/dev/null; }

MON_MAXT=0 MON_MAXF=0
monitor_load() { # cpus - watch $LOAD_PID, track the peaks, return the load's exit code
  local cpus=$1 start=$SECONDS v rc
  while kill -0 "$LOAD_PID" 2>/dev/null; do
    sleep 5
    v=$(cpu_temp); (( v > MON_MAXT )) && MON_MAXT=$v
    v=$(cpu_freq "$cpus"); (( v > MON_MAXF )) && MON_MAXF=$v
    if [[ -n ${PS5_GUI:-} ]]; then ev load "$(( SECONDS - start ))" "$STRESS_SECS" "$MON_MAXT" "$MON_MAXF"
    else printf '\r  %3ds  %s C  %s MHz   ' "$(( SECONDS - start ))" "$MON_MAXT" "$MON_MAXF"; fi
  done
  wait "$LOAD_PID"; rc=$?; LOAD_PID=""; [[ -n ${PS5_GUI:-} ]] || echo
  return $rc
}

run_attempt() { # round item
  local r=$1 it=$2 cpus=${ITEM_CPUS[$2]} t0 mces verrs=0 rc=0 note="" o n
  local log mlog ras0=0 ras_new=0 mp_failed=0
  log="$LOGS/$(date '+%Y%m%d-%H%M%S')-r$1-$2.log"; mlog="${log%.log}-mprime.log"
  hdr "Round $r/$ROUNDS: $it  (CPUs $cpus)"
  ev attempt "$r" "$it" "${cpus:--}"
  draw_core_map "$it"
  if [[ -z $cpus ]]; then
    record "$r" "$it" "-" OFFLINE - - - - "no online CPUs found for this item" - "$LOAD_TOOL" -; return 0
  fi
  n=$(( $(tr -cd , <<<"$cpus" | wc -c) + 1 )); [[ $it == control ]] && n=$(nthreads)
  t0=$(date '+%F %T')
  set_pending "$r" "$it" "$cpus"
  ras0=$(ras_error_count)
  MON_MAXT=0 MON_MAXF=0

  if [[ $LOAD_TOOL == stress-ng || $LOAD_TOOL == both ]]; then
    ev phase stress-ng
    say "Running stress-ng --verify on CPUs $cpus for ${STRESS_SECS}s..."
    # --temp-path: stress-ng 0.22 refuses to start in a folder it can't write, such as the root-owned app folder the
    # window starts in, even for --cpu.
    taskset -c "$cpus" "$STRESS_BIN" --cpu "$n" --cpu-method all --verify --temp-path "$LOGS" \
      --timeout "${STRESS_SECS}s" --metrics-brief </dev/null >"$log" 2>&1 &
    LOAD_PID=$!
    monitor_load "$cpus"; rc=$?
  else
    : >"$log"   # no stress-ng this run; keep the per-attempt log file for the report
  fi
  # mprime runs after stress-ng (not next to it) so the two never fight over the same threads
  if [[ $LOAD_TOOL == mprime || $LOAD_TOOL == both ]] && (( rc == 0 )); then
    ev phase mprime
    say "Running mprime torture test on CPUs $cpus for ${STRESS_SECS}s..."
    if mprime_start "$it" "$cpus" "$n" "$STRESS_SECS" "$mlog"; then
      local mp_rc; monitor_load "$cpus"; mp_rc=$?
      mprime_failed "$mlog" "$mp_rc" && mp_failed=1
    else
      mp_failed=2
    fi
  fi

  mces=$(mces_since "$t0")
  verrs=$(grep -c 'fail:' "$log" 2>/dev/null); verrs=${verrs:-0}
  ras_new=$(( $(ras_error_count) - ras0 )); (( ras_new > 0 )) || ras_new=0
  [[ -n $mces ]] && say "$mces"
  (( ras_new )) && { say "rasdaemon recorded $ras_new new hardware error(s):"; ras_error_lines | tail -n "$ras_new"; }

  if [[ -n $mces ]]; then o=MCE; note="machine-check events in the kernel log"
  elif (( rc == 2 )); then o=VERIFY-FAIL; note="stress-ng verification failures: $verrs"
  elif (( rc != 0 )); then o=LOAD-FAIL; note="stress-ng exit $rc: $(tail -1 "$log" | tr '\t' ' ' | cut -c1-80)"
  elif (( mp_failed == 2 )); then o=LOAD-FAIL; note="could not start mprime"
  elif (( mp_failed )); then o=MPRIME-FAIL
    note="mprime: $(grep -aEm1 "$MPRIME_FAIL_RE" "$mlog" | tr '\t' ' ' | cut -c1-80)"
    note=${note:-mprime stopped early}
  elif (( ras_new )); then o="RAS-ERROR"; note="rasdaemon recorded $ras_new new hardware error(s)"
  else o=PASS; verrs=0; fi
  record "$r" "$it" "$cpus" "$o" "$(grep -c . <<<"$mces")" "$verrs" "$MON_MAXT" "$MON_MAXF" \
    "${note:--}" "$STRESS_SECS" "$LOAD_TOOL" "$( (( RAS )) && echo "$ras_new" || echo - )"
  rm -f "$PENDING"
  say "Result: $o${note:+ ($note)}"
}

CONTROL_STOP=0
while NEXT=$(next_attempt); do
  # the cores are not tested one by one on a board that fails with all of them together
  if [[ -z $ONLY && ${NEXT#* } != control ]] && control_failed; then CONTROL_STOP=1; break; fi
  run_attempt ${NEXT% *} "${NEXT#* }" || break
  next_attempt >/dev/null && { say "Cooling down 30 s..."; sleep 30; }
done
summary
if (( CONTROL_STOP )); then
  say ""; say "The control failed. Fix the board, power or heat first. The script does not test the cores one by one."
  ev control-failed
  write_report
  exit 1
fi
if ! next_attempt >/dev/null; then
  ev finished
  [[ -n $ONLY ]] || write_report
fi
