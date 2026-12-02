#!/bin/bash

gh release download -p domains.txt --repo FDeghy/iran-hosted-domains
grep -Ev ".+\.ir$" domains.txt | sed '1 a\ir\nxn--mgba3a4f16a' | LC_ALL=C sort -u > ir-lite.txt
{ printf '%s\n' ir xn--mgba3a4f16a; cat domains.txt; } | LC_ALL=C sort -u > ir.txt
mv ir.txt ir-lite.txt domains
