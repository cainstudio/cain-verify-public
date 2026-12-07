#!/usr/bin/env python3
"""Exit 1 unless every package pinned in requirements.lock is installed at exactly that version."""
import importlib.metadata as md
import sys

bad = []
for line in open(sys.argv[1]):
    line = line.split("#")[0].strip()
    if not line:
        continue
    name, version = line.split()[0].split("==")
    try:
        have = md.version(name)
    except md.PackageNotFoundError:
        have = None
    print(f"{name}: pinned {version}, installed {have}")
    if have != version:
        bad.append(name)
if bad:
    print("NOT AS PINNED: " + ", ".join(bad) + "  (pip install --require-hashes --no-deps -r requirements.lock)")
    sys.exit(1)
print("installed packages match the lock (versions only; pip checks hashes at install time)")
