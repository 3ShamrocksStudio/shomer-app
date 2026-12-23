#!/usr/bin/env bash
# THE TEST WALL. No test may touch the live service: not at app start, not at sign-up, not with an SOS.
# Runs on the test machine itself BEFORE the simulated phone or the browser starts, so it holds for the whole run,
# also while the phone restarts. Every name lookup and connection to a live SH✡MER service is refused and counted,
# and a second counter behind it proves that none got past.
#   netwall.sh on      put it up (once, before the first install or page)
#   netwall.sh check   stop the run if it is not up
#   netwall.sh report  BLOCKED n, THROUGH 0, or fail
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
set -euo pipefail
LIVE="firebaseio firebasedatabase identitytoolkit securetoken firebaseinstallations google-analytics googletagmanager app-measurement shomer-verify shomer-otp shomer-app"
sum(){ sudo iptables -t "$1" -nvxL "$2" | awk -v k="$3" '$0 ~ "wall:"k" " || $0 ~ "wall:"k"$" {n+=$1} END{print n+0}'; }
case "${1:-}" in
on)
  sudo iptables -N LIVEWALL; sudo iptables -t mangle -N LIVESEEN
  for h in $LIVE; do
    sudo iptables -A LIVEWALL -p tcp -m string --algo bm --string "$h" -m comment --comment "wall:$h" -j REJECT --reject-with tcp-reset
    sudo iptables -A LIVEWALL -p udp -m string --algo bm --string "$h" -m comment --comment "wall:$h" -j REJECT
    sudo iptables -t mangle -A LIVESEEN -m string --algo bm --string "$h" -m comment --comment "wall:$h"
  done
  sudo iptables -t mangle -A LIVESEEN -m string --algo bm --string example -m comment --comment "wall:control"
  sudo iptables -I OUTPUT -p udp --dport 443 -j REJECT          # no QUIC: its names can't be read
  for p in "udp --dport 53" "tcp --dport 53" "tcp --dport 443" "tcp --dport 80" "tcp --dport 853"; do
    sudo iptables -A OUTPUT -p $p -j LIVEWALL; sudo iptables -t mangle -A POSTROUTING -p $p -j LIVESEEN; done
  sudo ip6tables -I OUTPUT ! -o lo -j REJECT 2>/dev/null || true
  if curl -s -m 8 -o /dev/null "https://shomergency-default-rtdb.firebaseio.com/.json?shallow=true"; then echo "WALL FAILED: the live database answers"; exit 1; fi
  curl -s -m 15 -o /dev/null https://example.com && echo "WALL up: the live service is refused, the rest of the internet works"
  touch /tmp/livewall.up ;;
check) [ -f /tmp/livewall.up ] && sudo iptables -nL LIVEWALL >/dev/null || { echo "STOP: the test wall is not up. Run netwall.sh on first."; exit 1; } ;;
report)
  b=0; t=0
  for h in $LIVE; do x=$(sum filter LIVEWALL $h); y=$(sum mangle LIVESEEN $h); b=$((b+x)); t=$((t+y)); [ $((x+y)) = 0 ] || echo "WALL $h: blocked $x, through $y"; done
  echo "WALL TOTAL blocked $b, THROUGH $t, control connections seen $(sum mangle LIVESEEN control)"
  [ $t = 0 ] || exit 1 ;;
*) echo "on | check | report"; exit 2 ;;
esac
