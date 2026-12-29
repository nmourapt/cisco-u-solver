#!/usr/bin/env python3
"""Compare an attempt's questions against the key.

Usage: find_new.py <key.json> <questions.json>
"""
import json
import sys

from common import norm


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    key = json.load(open(sys.argv[1]))
    qs = json.load(open(sys.argv[2]))
    kmap = {norm(v["stem"]): k for k, v in key.items()}
    new = 0
    for q in qs:
        hit = kmap.get(norm(q["stem"]))
        if hit:
            print("Q", q["n"], "KNOWN", hit, "|", (q["stem"] or "")[:70])
        else:
            new += 1
            print("Q", q["n"], "NEW count", q["count"], "|", q["stem"])
            for i, o in enumerate(q["opts"]):
                print("      ", i + 1, o)
    print("new count", new)


if __name__ == "__main__":
    main()
