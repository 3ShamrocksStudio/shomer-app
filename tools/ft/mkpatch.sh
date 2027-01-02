#!/bin/bash
# the next version against main, in two parts: the app itself, and the tests (the tests go on the live version too, so both answer the same questions)
set -e; L=${1:-../link}; H=$(cd "$(dirname "$0")" && pwd)
git -C $L diff origin/main -- shomer.html sw.js version.json > $H/next-app.patch
git -C $L diff origin/main -- tests tools/e2e_practice_harness.py tools/e2e_shake_cancel.py tools/e2e_signin_mode.py tools/e2e_simple_mode.py tools/e2e_returning.py tools/e2e_simple_daily.py ':!tests/release-gate.test.js' > $H/next-tests.patch
cp $L/tools/ft/link.py $L/tools/ft/ft_lib.py $H/; sha256sum $L/shomer.html | cut -c1-16
