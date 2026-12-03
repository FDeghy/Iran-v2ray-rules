#!/bin/bash

set -euo pipefail

rules="$(dirname -- "${BASH_SOURCE[0]}")/rules.py"
work_dir=$(mktemp -d domains/.ads.XXXXXXXX)
trap 'rm -rf -- "$work_dir"' EXIT

download_list() {
    gh api "$1" -H "Accept: application/vnd.github.raw" || return
    printf '\n'
}

normalize_domains() {
    local prefix="$1"
    shift
    sed -e 's/\r$//' -e 's/^[[:space:]]*//' \
        -e 's/^\(0\.0\.0\.0\|127\.0\.0\.1\)[[:space:]]\+//' \
        -e "s/^[$prefix]*//" -e 's/\^.*$//' -e 's/[[:space:]]*$//' \
        -e '/!\|?\|@\|#\|\*\|_\|\\\|\/\|\[\|\]\|\([0-9]\{1,3\}\.\)\{3\}[0-9]\{1,3\}/d' \
        -e '/\.$/d' -e '/^$/d' "$@" |
        idn2 --no-alabelroundtrip --no-tr46 |
        sed 's/\r$//' |
        LC_ALL=C sort -u
}

{
    download_list repos/PersianBlocker/PersianBlocker/contents/PersianBlockerAds-Domains.txt
    download_list repos/PersianBlocker/PersianBlocker/contents/PersianBlockerTrackers-Domains.txt
} > "$work_dir/persian-blocker.txt"

{
    download_list repos/hagezi/dns-blocklists/contents/wildcard/light-onlydomains.txt
    download_list repos/jerryn70/GoodbyeAds/contents/Extension/GoodbyeAds-Samsung-AdBlock.txt
    download_list repos/jerryn70/GoodbyeAds/contents/Extension/GoodbyeAds-Xiaomi-Extension.txt
} > "$work_dir/additional.txt"

{
    download_list repos/AdguardTeam/AdGuardSDNSFilter/contents/Filters/exclusions.txt
    download_list repos/AdguardTeam/AdGuardSDNSFilter/contents/Filters/exceptions.txt
} > "$work_dir/exceptions.txt"

normalize_domains '|*.-' "$work_dir/persian-blocker.txt" > "$work_dir/persian-normalized.txt"
normalize_domains '|*.-' "$work_dir/persian-blocker.txt" "$work_dir/additional.txt" > "$work_dir/combined.txt"
normalize_domains '|@*.-' "$work_dir/exceptions.txt" > "$work_dir/allowlist.txt"

python "$rules" domains "$work_dir/persian-normalized.txt" --allowlist "$work_dir/allowlist.txt" > "$work_dir/ads.txt"
python "$rules" domains "$work_dir/combined.txt" --allowlist "$work_dir/allowlist.txt" > "$work_dir/category-ads-all.txt"

mv -- "$work_dir/ads.txt" "$work_dir/category-ads-all.txt" domains/
