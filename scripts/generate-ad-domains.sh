#!/bin/bash

set -euo pipefail

script_dir="$(dirname -- "${BASH_SOURCE[0]}")"
rules="$script_dir/rules.py"
work_dir=$(mktemp -d domains/.ads.XXXXXXXX)
trap 'rm -rf -- "$work_dir"' EXIT

download_list() {
    gh api "$1" -H "Accept: application/vnd.github.raw" || return
    printf '\n'
}

download_url() {
    local status=0
    curl --proto '=https' --proto-redir '=https' \
        --connect-timeout 15 --max-time 120 --retry 3 -fsSL "$1" || status=$?
    # Terminate a partial download so the next list cannot merge into its last line.
    printf '\n'
    return "$status"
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
    # The mirror is a supplementary source; do not fail the build if it is unavailable.
    download_url https://hagezi-mirror.dnsbunker.org/wildcard/light-onlydomains.txt ||
        echo "warning: HaGeZi download failed; continuing with the remaining ad sources" >&2
    download_list 'repos/Loyalsoldier/v2ray-rules-dat/contents/reject-list.txt?ref=release'
} > "$work_dir/additional.txt"

{
    download_list repos/AdguardTeam/AdGuardSDNSFilter/contents/Filters/exclusions.txt
    download_list repos/AdguardTeam/AdGuardSDNSFilter/contents/Filters/exceptions.txt
    cat -- "$script_dir/ads-exclusions.txt"
} > "$work_dir/exceptions.txt"

normalize_domains '|*.-' "$work_dir/persian-blocker.txt" > "$work_dir/persian-normalized.txt"
normalize_domains '|*.-' "$work_dir/persian-blocker.txt" "$work_dir/additional.txt" > "$work_dir/combined.txt"
normalize_domains '|@*.-' "$work_dir/exceptions.txt" > "$work_dir/allowlist.txt"

python "$rules" domains "$work_dir/persian-normalized.txt" --allowlist "$work_dir/allowlist.txt" > "$work_dir/ads.txt"
python "$rules" domains "$work_dir/combined.txt" --allowlist "$work_dir/allowlist.txt" > "$work_dir/category-ads-all.txt"

mv -- "$work_dir/ads.txt" "$work_dir/category-ads-all.txt" domains/
