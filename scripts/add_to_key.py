#!/usr/bin/env python3
"""Add answers for new questions to a key.

Usage: add_to_key.py <key.json> <questions.json> <new_answers.json>

new_answers.json is a list of {"stem_prefix": "...", "answers": ["exact option text", ...]}.
"""
import json
import sys

from common import norm


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    key_path, qs_path, ans_path = sys.argv[1], sys.argv[2], sys.argv[3]
    key = json.load(open(key_path))
    qs = json.load(open(qs_path))
    entries = json.load(open(ans_path))
    known = {norm(v["stem"]) for v in key.values()}
    added = 0
    missing = []
    for q in qs:
        if norm(q["stem"]) in known:
            continue
        ans = None
        for e in entries:
            pref = norm(e.get("stem_prefix") or e.get("stem") or "")
            if pref and norm(q["stem"]).startswith(pref):
                ans = e["answers"]
                break
        if not ans:
            missing.append(q)
            continue
        idx = []
        for a in ans:
            f = [i for i, o in enumerate(q["opts"]) if norm(o) == norm(a)]
            if len(f) != 1:
                raise SystemExit(
                    "Option match problem for Q %s: %r in %r" % (q["n"], a, q["opts"])
                )
            idx.append(f[0])
        if len(idx) != q["count"]:
            raise SystemExit(
                "Q %s expects %s answers, got %s" % (q["n"], q["count"], len(idx))
            )
        k = "M%s" % q["n"]
        while k in key:
            k += "x"
        key[k] = {
            "stem": q["stem"],
            "count": q["count"],
            "indices": idx,
            "answers": [q["opts"][i] for i in idx],
        }
        added += 1
        print("added", k, "Q", q["n"], "->", [q["opts"][i][:60] for i in idx])
    json.dump(key, open(key_path, "w"), indent=1)
    print("added", added, "total", len(key))
    if missing:
        print("\nSTILL MISSING ANSWERS:")
        for q in missing:
            print("Q", q["n"], "count", q["count"], "|", q["stem"])
            for i, o in enumerate(q["opts"]):
                print("   ", i + 1, o)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
