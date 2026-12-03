#!/bin/bash

set -euo pipefail

rules="$(dirname -- "${BASH_SOURCE[0]}")/rules.py"
fallback_repo="repos/Chocolate4U/Iran-v2ray-rules/contents/text"

mkdir -p ir-cdn
work_dir=$(mktemp -d ir-cdn/.downloads.XXXXXXXX)
trap 'rm -rf -- "$work_dir"' EXIT

fetch() {
    curl --connect-timeout 15 --max-time 60 -fsSL "$1" | python "$rules" ips
}

fallback() {
    gh api "$fallback_repo/$1.txt?ref=release" -H "Accept: application/vnd.github.raw" |
        python "$rules" ips > "$work_dir/$1.txt"
}

fetch https://www.arvancloud.ir/en/ips.txt > "$work_dir/arvancloud.txt" || fallback arvancloud
if fetch https://api.derak.cloud/public/ipv4 > "$work_dir/derakcloud.txt" &&
   fetch https://api.derak.cloud/public/ipv6 >> "$work_dir/derakcloud.txt"; then
    :
else
    fallback derakcloud
fi
fallback iranserver
fetch https://parspack.com/cdnips.txt > "$work_dir/parspack.txt" || fallback parspack

mv -- "$work_dir/"*.txt ir-cdn/
