#!/bin/bash

set -euo pipefail

rules="$(dirname -- "${BASH_SOURCE[0]}")/rules.py"

gh api 'https://api.github.com/repos/curbengh/phishing-filter/contents/phishing-filter-dnscrypt-blocked-names.txt?ref=gh-pages' -H "Accept: application/vnd.github.raw" | \
sed -e 's/^\(|\|@\|\*\|\.\|\-\|0\.0\.0\.0\|127\.0\.0\.1\)*//g' \
    -e 's/\^.*$//g' \
    -e '/\([0-9]\{1,3\}\.\)\{3\}[0-9]\{1,3\}/d' \
    -e '/^\s*$/d' \
    -e '/blob:https:/d' | \
awk '{$1=$1};1' | dos2unix | idn2 --no-alabelroundtrip --no-tr46 | \
grep -E "^([a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?$" | \
LC_ALL=C sort -u > phishing-temp.txt
if ! gh api 'https://api.github.com/repos/curbengh/phishing-filter/contents/phishing-filter-dnscrypt-blocked-ips.txt?ref=gh-pages' -H "Accept: application/vnd.github.raw" | python "$rules" ips > phishing-ip.txt; then
    gh api 'repos/Chocolate4U/Iran-v2ray-rules/contents/text/phishing.txt?ref=release' -H "Accept: application/vnd.github.raw" | python "$rules" ips > phishing-ip.txt
fi
python "$rules" domains phishing-temp.txt > phishing.txt
mv phishing.txt domains
