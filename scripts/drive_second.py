#!/usr/bin/env python3
"""Second-attempt driver: answer from the key by question and option text.

Usage: drive_second.py <key.json> <results.json> [profile] [url-match]

Resumable: if it stops on a problem, fix the key and run again; it continues
from the question currently on screen.
"""
import difflib
import json
import re
import sys

from common import (DEFAULT_PROFILE, DEFAULT_URL_MATCH, get_q, last_resp, norm,
                    submit, wait_new_resp)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    key_path, out_path = sys.argv[1], sys.argv[2]
    profile = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_PROFILE
    url_match = sys.argv[4] if len(sys.argv) > 4 else DEFAULT_URL_MATCH
    key = json.load(open(key_path))
    keys = {norm(v["stem"]): (k, v) for k, v in key.items()}
    res = {}

    while True:
        q = get_q(profile, url_match)
        h = q["h"] or ""
        if not re.match(r"Question \d+", h):
            print("NO QUESTION:", h, q["url"], flush=True)
            break
        ns = norm(q["stem"])
        hit = keys.get(ns)
        if not hit:
            cand = difflib.get_close_matches(ns, list(keys), n=1, cutoff=0.85)
            if cand:
                hit = keys[cand[0]]
        if not hit:
            print("NO KEY MATCH for:", q["stem"][:140], flush=True)
            break
        k, v = hit
        idx = []
        bad = False
        for a in v["answers"]:
            na = norm(a)
            found = [i for i, o in enumerate(q["opts"])
                     if norm(o) == na or (na and (na in norm(o) or norm(o) in na))]
            if len(found) != 1:
                print("OPTION MATCH PROBLEM key", k, "ans", a,
                      "found", found, "opts", q["opts"], flush=True)
                bad = True
                break
            idx.append(found[0])
        if bad:
            break
        prev = last_resp(profile, url_match)
        previd = prev["id"] if prev else None
        r1, r2 = submit(idx, profile, url_match)
        resp = wait_new_resp(previd, profile, url_match)
        ok = resp and resp["is_correct"]
        print(h, "key", k, "picked", idx, "->", r1, r2,
              "is_correct", resp["is_correct"] if resp else None, flush=True)
        res[h] = resp
        if not ok:
            print("NOT CORRECT; stopping", flush=True)
            break
    json.dump(res, open(out_path, "w"), indent=1)
    print("DONE", len(res), flush=True)


if __name__ == "__main__":
    main()
