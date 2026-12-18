import argparse
import ipaddress
import json
from pathlib import Path


def export(source, output):
    ipv4 = []
    for line in source.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        network = ipaddress.ip_network(line.strip())
        if network.version == 4:
            ipv4.append(network)

    entries = [
        {"hostname": str(network), "ip": ""}
        for network in ipaddress.collapse_addresses(ipv4)
    ]
    if not entries:
        raise ValueError(f"{source}: no IPv4 networks")

    with output.open("w", encoding="utf-8", newline="\n") as destination:
        json.dump(entries, destination, indent=2)
        destination.write("\n")


def main():
    parser = argparse.ArgumentParser(description="Export GeoIP IPv4 networks for AmneziaVPN.")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        export(args.source, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
