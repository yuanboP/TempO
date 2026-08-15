"""Command line interface."""

import argparse
import sys

from fixity.manifest import diff_manifests, load_manifest, write_manifest
from fixity.scan import scan_tree
from fixity.service import ChecksumMismatch, ChecksumService


def main(argv=None):
    """Run the fixity command line tool."""
    parser = argparse.ArgumentParser(prog="fixity")
    sub = parser.add_subparsers(dest="command", required=True)

    scan_p = sub.add_parser("scan")
    scan_p.add_argument("root")
    scan_p.add_argument("--manifest", default=None)

    verify_p = sub.add_parser("verify")
    verify_p.add_argument("path")
    verify_p.add_argument("expected", nargs="?")

    check_p = sub.add_parser("check")
    check_p.add_argument("root")
    check_p.add_argument("manifest")

    args = parser.parse_args(argv)
    service = ChecksumService()

    if args.command == "scan":
        entries = scan_tree(service, args.root)
        if args.manifest:
            write_manifest(entries, args.manifest)
        else:
            for rel in sorted(entries):
                print("%s  %s" % (entries[rel], rel))
        return 0

    if args.command == "verify":
        try:
            digest = service.verify(args.path, args.expected)
        except ChecksumMismatch as exc:
            print(exc, file=sys.stderr)
            return 1
        print(digest)
        return 0

    entries = scan_tree(service, args.root)
    added, removed, changed = diff_manifests(load_manifest(args.manifest), entries)
    for rel in added:
        print("added %s" % rel)
    for rel in removed:
        print("removed %s" % rel)
    for rel in changed:
        print("changed %s" % rel)
    return 0 if not (added or removed or changed) else 1


if __name__ == "__main__":
    sys.exit(main())
