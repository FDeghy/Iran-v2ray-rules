import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
BASH = os.environ.get("TEST_BASH", "bash")


class RuleTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        (self.work / "domains").mkdir()
        self.bin = self.work / "bin"
        self.bin.mkdir()
        self.env = {**os.environ, "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}"}

    def stub(self, name, script):
        path = self.bin / name
        path.write_bytes(("#!/bin/bash\n" + script + "\n").encode())
        path.chmod(0o755)

    def run_script(self, name, *args, data=None):
        return subprocess.run(
            [BASH, "-c", 'export PATH="$PWD/bin:$PATH"; source "$0" "$@"',
             (ROOT / "scripts" / name).as_posix(), *args],
            cwd=self.work, env=self.env, input=data, capture_output=True, text=True,
        )

    def test_ir_download_failure_leaves_no_output(self):
        self.stub("gh", "exit 1")
        result = self.run_script("generate-ir-domains.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list((self.work / "domains").iterdir()), [])

    def test_ir_lite_keeps_suffix_rules_with_only_ir_input(self):
        self.stub("gh", "printf 'example.ir\\n' > domains.txt")
        result = self.run_script("generate-ir-domains.sh")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (self.work / "domains/ir-lite.txt").read_text().splitlines(),
            ["ir", "xn--mgba3a4f16a"],
        )
        self.assertIn("example.ir", (self.work / "domains/ir.txt").read_text())

    def test_ir_domains_keeps_each_host_and_excludes_tld_rules(self):
        self.stub("gh", "printf '%s\\r\\n' example.ir sub.example.ir example.com "
                  "example.xn--mgba3a4f16a ir xn--mgba3a4f16a ایران > domains.txt")
        result = self.run_script("generate-ir-domains.sh")
        self.assertEqual(result.returncode, 0, result.stderr)
        path = self.work / "domains/ir-domains.txt"
        self.assertTrue(path.is_file())
        self.assertEqual(path.read_text().splitlines(), [
            "full:example.com",
            "full:example.ir",
            "full:example.xn--mgba3a4f16a",
            "full:sub.example.ir",
        ])

    def test_malware_download_failure_leaves_no_output(self):
        self.stub("gh", "exit 1")
        for command in ["dos2unix", "idn2"]:
            self.stub(command, "cat")
        result = self.run_script("generate-malware-domains-ips.sh")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.work / "domains/malware.txt").exists())

    def test_cdn_uses_fallback_when_primary_addresses_are_invalid(self):
        self.stub("curl", "printf '192.0.2.0/99\\n2001:::1\\n'")
        self.stub("gh", "printf '203.0.113.0/24\\r\\n2001:db8::/32\\r\\n'")
        result = self.run_script("generate-domestic-cdn-ips.sh")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (self.work / "ir-cdn/derakcloud.txt").read_text().splitlines(),
            ["203.0.113.0/24", "2001:db8::/32"],
        )

    def test_ads_exception_survives_parent_rule_pruning(self):
        self.stub("idn2", "cat")
        self.stub("curl", "exit 1")
        self.stub("gh", """
case "$2" in
    'repos/Loyalsoldier/v2ray-rules-dat/contents/reject-list.txt?ref=release')
        printf 'loyal-ads.example\\nfull:adtng.com\\nfull:sub.adtng.com\\nfull:exact.example\\nkeyword:-ad.sm.cn\\nkeyword:adtng.com\\n' ;;
    *PersianBlockerAds*) printf 'example.com\\nsafe.example.com\\nads.example.com\\nadtng.com\\n' ;;
    *exclusions*) printf '@@||SAFE.EXAMPLE.COM^\\n' ;;
    *GoodbyeAds*) exit 1 ;;
esac
""")
        result = self.run_script("generate-ad-domains.sh")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (self.work / "domains/ads.txt").read_text().splitlines(),
            ["ads.example.com", "full:example.com"],
        )
        self.assertEqual(
            (self.work / "domains/category-ads-all.txt").read_text().splitlines(),
            ["ads.example.com", "full:exact.example", "full:example.com", "keyword:-ad.sm.cn", "loyal-ads.example"],
        )

    def test_geosite_export_preserves_keyword_matching_in_srs(self):
        from scripts.export_geosite import export

        dataset = self.work / "sample.txt"
        dataset.write_text("domain:example.ir\nfull:example.com\nkeyword:-ad.sm.cn\n", encoding="utf-8")
        for folder in ("srs", "mrs"):
            (self.work / folder).mkdir()

        def capture(command, *, check):
            self.assertTrue(check)
            if command[0] == "sing-box":
                self.assertEqual(json.loads(command[-1].read_text(encoding="utf-8")), {
                    "version": 2,
                    "rules": [
                        {"domain": ["example.com"]},
                        {"domain_suffix": ["example.ir"]},
                        {"domain_keyword": ["-ad.sm.cn"]},
                    ],
                })
                command[-2].write_bytes(b"srs")
            else:
                self.assertEqual(command[-2].read_text(encoding="utf-8").splitlines(),
                                 ["example.com", "+.example.ir"])
                command[-1].write_bytes(b"mrs")

        with patch("scripts.export_geosite.subprocess.run", side_effect=capture) as compile_rules:
            export(self.work, "sample", "sing-box", "mihomo")
        self.assertEqual(compile_rules.call_count, 2)

    def test_amnezia_export_uses_ipv4_cidrs_as_hostnames(self):
        from scripts.export_amnezia import export

        source = self.work / "ir.txt"
        output = self.work / "amnezia-ir-ipv4.json"
        source.write_text(
            "192.0.2.128/25\n2001:db8::/32\n192.0.2.0/25\n192.0.2.1/32\n203.0.113.1\n",
            encoding="utf-8",
        )
        export(source, output)

        self.assertEqual(json.loads(output.read_text(encoding="utf-8")), [
            {"hostname": "192.0.2.0/24", "ip": ""},
            {"hostname": "203.0.113.1/32", "ip": ""},
        ])

    def test_amnezia_export_rejects_input_without_ipv4(self):
        from scripts.export_amnezia import export

        source = self.work / "ir.txt"
        output = self.work / "amnezia-ir-ipv4.json"
        source.write_text("2001:db8::/32\n", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "no IPv4 networks"):
            export(source, output)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
