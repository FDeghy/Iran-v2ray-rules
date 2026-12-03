import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def read_domains(path):
    exact = set()
    suffixes = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        kind, separator, domain = line.partition(":")
        if separator and domain and kind == "full":
            exact.add(domain)
        elif separator and domain and kind == "domain":
            suffixes.add(domain)
        else:
            raise ValueError(f"{path}: unsupported domain rule {line!r}")
    if not exact and not suffixes:
        raise ValueError(f"{path}: empty domain list")
    return sorted(exact), sorted(suffixes)


def export(release, category, sing_box, mihomo):
    exact, suffixes = read_domains(release / f"{category}.txt")
    name = f"geosite-{category}"
    with TemporaryDirectory() as work_dir:
        source = Path(work_dir) / "rules.json"
        rules = []
        if exact:
            rules.append({"domain": exact})
        if suffixes:
            rules.append({"domain_suffix": suffixes})
        source.write_text(json.dumps({"version": 2, "rules": rules}), encoding="utf-8")
        subprocess.run(
            [sing_box, "rule-set", "compile", "--output", release / "srs" / f"{name}.srs", source],
            check=True,
        )

        source = Path(work_dir) / "rules.txt"
        entries = exact + [f"+.{domain}" for domain in suffixes]
        source.write_text("\n".join(entries) + "\n", encoding="utf-8")
        subprocess.run(
            [mihomo, "convert-ruleset", "domain", "text", source, release / "mrs" / f"{name}.mrs"],
            check=True,
        )
    for folder in ("srs", "mrs"):
        if (release / folder / f"{name}.{folder}").stat().st_size == 0:
            raise ValueError(f"{name}: empty {folder} output")
    print(f"| `{name}` | {len(exact) + len(suffixes)} |")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", type=Path)
    parser.add_argument("sing_box", type=Path)
    parser.add_argument("mihomo", type=Path)
    parser.add_argument("categories", nargs="+")
    args = parser.parse_args()
    print("| GeoSite category | Rule count |")
    print("| --- | ---: |")
    for category in args.categories:
        export(args.release, category, args.sing_box.resolve(), args.mihomo.resolve())


if __name__ == "__main__":
    main()
