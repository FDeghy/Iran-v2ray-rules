import argparse
import ipaddress
from pathlib import Path
import sys


def suffixes(domain):
    labels = domain.split(".")
    return (".".join(labels[index:]) for index in range(1, len(labels)))


def read_domains(path):
    return {line.strip().lower() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def prune_domains(path, allowlist):
    domains = set()
    exact = set()
    keywords = set()
    for rule in read_domains(path):
        if rule.startswith("full:"):
            exact.add(rule.removeprefix("full:"))
        elif rule.startswith("keyword:"):
            keywords.add(rule.removeprefix("keyword:"))
        else:
            domains.add(rule.removeprefix("domain:"))

    if allowlist:
        allowed = read_domains(allowlist)
        allowed_parents = {parent for domain in allowed for parent in suffixes(domain)}
        domains = {domain for domain in domains - allowed if allowed.isdisjoint(suffixes(domain))}
        exact = {domain for domain in exact - allowed if allowed.isdisjoint(suffixes(domain))}
        keywords = {
            keyword for keyword in keywords
            if not any(keyword in domain or domain in keyword for domain in allowed)
        }
        # A suffix rule would cover the exception. Keep the parent itself as an exact match.
        exact.update(domains & allowed_parents)
        domains -= allowed_parents

    return sorted(
        {domain for domain in domains if domains.isdisjoint(suffixes(domain))}
        | {f"full:{domain}" for domain in exact}
        | {f"keyword:{keyword}" for keyword in keywords}
    )


def valid_ips(lines):
    for line in lines:
        value = line.strip()
        if "%" in value:
            continue
        try:
            address = ipaddress.ip_network(value) if "/" in value else ipaddress.ip_address(value)
        except ValueError:
            continue
        yield str(address)


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ips", help="Read IP addresses and CIDRs from stdin")
    domains = commands.add_parser("domains", help="Remove domains covered by suffix rules")
    domains.add_argument("input", type=Path)
    domains.add_argument("--allowlist", type=Path)
    args = parser.parse_args()

    if args.command == "ips":
        entries = list(dict.fromkeys(valid_ips(sys.stdin)))
    else:
        entries = prune_domains(args.input, args.allowlist)

    if not entries:
        parser.exit(1, f"No valid entries for {args.command}\n")
    sys.stdout.write("\n".join(entries) + "\n")


if __name__ == "__main__":
    main()
