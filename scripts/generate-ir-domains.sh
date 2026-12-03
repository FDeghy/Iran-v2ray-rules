#!/bin/bash

set -euo pipefail

gh release download -p domains.txt --repo FDeghy/iran-hosted-domains
sed -e 's/\r$//' -e '/^[[:space:]]*$/d' domains.txt > ir-source.txt
[[ -s ir-source.txt ]] || { echo "Iran domain source is empty" >&2; exit 1; }
{ printf '%s\n' ir xn--mgba3a4f16a; sed '/.\+\.ir$/Id' ir-source.txt; } | LC_ALL=C sort -u > ir-lite.txt
{ printf '%s\n' ir xn--mgba3a4f16a; cat ir-source.txt; } | LC_ALL=C sort -u > ir.txt
mv ir.txt ir-lite.txt domains
