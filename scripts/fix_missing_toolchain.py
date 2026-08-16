"""Install what setup.sh actually invokes.

Thirteen of the 43 R4 tasks fail to build, all the same way: the setup script calls
a program the image never installed -- `curl: command not found`,
`mix: command not found`, `composer: command not found`. The build agent wrote a
setup that works on a machine where those exist and a Dockerfile that does not
provide them.

This reads each setup.sh, finds the commands it invokes before installing anything,
and adds the apt packages that supply them. It only touches images that are missing
something, and only adds; nothing already in the Dockerfile is rewritten.

    python3 scripts/fix_missing_toolchain.py <bank> [--dry-run]
"""
from __future__ import annotations

import glob
import os
import re
import sys

# command -> what has to be installed for it. Only commands a Debian-family image
# can supply directly; a language toolchain that needs its own installer is listed
# with the shell that fetches it.
# curl and wget are useless without the CA bundle: a bare `apt-get install curl`
# leaves "error setting certificate file", so they pull ca-certificates too.
APT = {
    "curl": "curl ca-certificates",
    "wget": "wget ca-certificates",
    "git": "git",
    "unzip": "unzip",
    "make": "build-essential",
    "gcc": "build-essential",
    "g++": "build-essential",
    "cmake": "cmake",
    "pkg-config": "pkg-config",
    "jq": "jq",
    "php": "php-cli",
    "composer": "composer",
    "mix": "elixir",
    "elixir": "elixir",
    "erl": "erlang",
    "rebar3": "erlang",
    "go": "golang-go",
    "ruby": "ruby-full",
    "bundle": "ruby-full",
    "gem": "ruby-full",
    "mvn": "maven",
    "gradle": "gradle",
    "javac": "default-jdk",
    "java": "default-jre",
    "node": "nodejs",
    "npm": "npm",
    "dotnet": "dotnet-sdk-8.0",
    "swift": None,          # needs its own image; cannot be apt-installed
    "cargo": None,          # rustup, and the scripts that need it install it
    "rustc": None,
}

# A command can be preceded by env assignments -- `COMPOSER_ROOT_VERSION=x composer
# install` -- so skip any leading NAME=value pairs before taking the program name.
INVOKE = re.compile(
    r"(?:^|\||&&|;|\$\()\s*(?:[A-Za-z_]\w*=\S*\s+)*([a-zA-Z][\w.+-]*)\b", re.M)
GUARDED = re.compile(r"command -v\s+(\S+)|which\s+(\S+)|\|\|\s*true")


def commands_used(setup: str) -> set[str]:
    """Programs the script invokes, minus the ones it installs or guards first."""
    used = set()
    installed = set()
    for line in setup.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # anything installed on this line is available from here on
        if re.search(r"apt-get\s+install|apt\s+install|rustup|nvm install|asdf install", stripped):
            installed |= set(re.findall(r"[a-z][\w.+-]*", stripped))
            continue
        # a guarded call is the script handling the absence itself
        if GUARDED.search(stripped):
            continue
        for m in INVOKE.finditer(stripped):
            used.add(m.group(1))
    return {c for c in used if c in APT and APT[c] and c not in installed}


def main():
    bank = sys.argv[1] if len(sys.argv) > 1 else "tasks_r4_final"
    dry = "--dry-run" in sys.argv
    # Only repair images that actually failed. Adding packages to one that already
    # builds risks changing what its oracle measures for no reason.
    only = None
    for a in sys.argv[2:]:
        if a.startswith("--only="):
            only = set(open(a.split("=", 1)[1]).read().split())
    fixed, skipped = [], []
    for d in sorted(glob.glob(f"{bank}/perfprep-*")):
        sp = os.path.join(d, "environment", "setup.sh")
        dfp = os.path.join(d, "environment", "Dockerfile")
        if not (os.path.exists(sp) and os.path.exists(dfp)):
            continue
        if only is not None and os.path.basename(d) not in only:
            continue
        setup, dockerfile = open(sp).read(), open(dfp).read()
        needed = commands_used(setup)
        # what the image already provides
        have = set(re.findall(r"[a-z][\w.+-]*", dockerfile.lower()))
        wanted = set()
        for c in needed:
            for pkg in APT[c].split():
                if pkg not in have and c not in have:
                    wanted.add(pkg)
        missing = sorted(wanted)
        if not missing:
            continue
        name = os.path.basename(d)
        line = ("RUN apt-get update && apt-get install -y --no-install-recommends "
                + " ".join(missing) + " && rm -rf /var/lib/apt/lists/*\n")
        lines = dockerfile.splitlines(keepends=True)
        at = next((i for i, l in enumerate(lines) if l.startswith("FROM")), 0) + 1
        if not dry:
            open(dfp, "w").write("".join(lines[:at] + [line] + lines[at:]))
        fixed.append((name, missing))

    for name, missing in fixed:
        print(f"  {name:<52} + {' '.join(missing)}")
    print(f"\n  {len(fixed)} images given a toolchain" + (" (dry run)" if dry else ""))


if __name__ == "__main__":
    main()
