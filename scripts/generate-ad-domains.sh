#!/bin/bash

set -euo pipefail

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

normalize_domains '|*.-' "$work_dir/persian-blocker.txt" > "$work_dir/ads.txt"
normalize_domains '|*.-' "$work_dir/persian-blocker.txt" "$work_dir/additional.txt" > "$work_dir/combined.txt"
normalize_domains '|@*.-' "$work_dir/exceptions.txt" > "$work_dir/allowlist.txt"

LC_ALL=C comm -23 "$work_dir/combined.txt" "$work_dir/allowlist.txt" |
    LC_ALL=C awk '
        { domains[$0] = 1 }
        END {
            for (domain in domains) {
                parent = domain
                while (sub(/^[^.]+\./, "", parent)) {
                    if (parent in domains)
                        break
                }
                if (!(parent in domains))
                    print domain
            }
        }
    ' |
    LC_ALL=C sort > "$work_dir/category-ads-all.txt"

mv -- "$work_dir/ads.txt" "$work_dir/category-ads-all.txt" domains/
