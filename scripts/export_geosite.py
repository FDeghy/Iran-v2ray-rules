import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def read_domains(path):
    entries = {"full": set(), "domain": set(), "keyword": set()}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        kind, separator, domain = line.partition(":")
        if not separator or not domain or kind not in entries:
            raise ValueError(f"{path}: unsupported domain rule {line!r}")
        entries[kind].add(domain)
    if not any(entries.values()):
        raise ValueError(f"{path}: empty domain list")
    return {kind: sorted(values) for kind, values in entries.items()}


def export(release, category, sing_box, mihomo):
    entries = read_domains(release / f"{category}.txt")
    name = f"geosite-{category}"
    srs_path = release / "srs" / f"{name}.srs"
    mrs_path = release / "mrs" / f"{name}.mrs"
    srs_fields = {"full": "domain", "domain": "domain_suffix", "keyword": "domain_keyword"}
    rules = [{srs_fields[kind]: values} for kind, values in entries.items() if values]
    mrs_entries = entries["full"] + [f"+.{domain}" for domain in entries["domain"]]
    with TemporaryDirectory() as work_dir:
        source = Path(work_dir) / "rules.json"
        source.write_text(json.dumps({"version": 2, "rules": rules}), encoding="utf-8")
        subprocess.run(
            [sing_box, "rule-set", "compile", "--output", srs_path, source],
            check=True,
        )

        # Mihomo domain MRS supports exact names and suffixes.
        if mrs_entries:
            source = Path(work_dir) / "rules.txt"
            source.write_text("\n".join(mrs_entries) + "\n", encoding="utf-8")
            subprocess.run(
                [mihomo, "convert-ruleset", "domain", "text", source, mrs_path],
                check=True,
            )
        else:
            mrs_path.unlink(missing_ok=True)

    for output in (srs_path, mrs_path) if mrs_entries else (srs_path,):
        if output.stat().st_size == 0:
            raise ValueError(f"{output}: empty output")
    keyword_count = len(entries["keyword"])
    print(f"| `{name}` | {len(mrs_entries) + keyword_count} | {keyword_count} |")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    parser.add_argument("sing_box", type=Path)
    parser.add_argument("mihomo", type=Path)
    parser.add_argument("categories", nargs="+")
    args = parser.parse_args()
    print("| GeoSite category | SRS rules | Keyword rules excluded from MRS |")
    print("| --- | ---: | ---: |")
    for category in args.categories:
        export(args.release, category, args.sing_box.resolve(), args.mihomo.resolve())


if __name__ == "__main__":
    main()
