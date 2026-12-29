#!/usr/bin/env python3
"""Attempt 1 driver: answer every question with the first N options, recording responses.

Usage: drive_first.py <questions.json> <answers.json> [profile] [url-match]
"""
import json
import os
import re
import sys
import time

from common import (DEFAULT_PROFILE, DEFAULT_URL_MATCH, get_q, last_resp, norm,
                    submit, wait_new_resp)

WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def required_count(q, qs):
    ns = norm(q["stem"])
    for x in qs:
        if norm(x["stem"]) == ns:
            return x["count"]
    m = re.search(r"choose\s+(one|two|three|four|five|six)", ns)
    if m:
        return WORDS[m.group(1)]
    if "checkbox" in q["types"]:
        return sum(1 for t in q["types"] if t == "checkbox")
    return 1


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    qs_path, out_path = sys.argv[1], sys.argv[2]
    profile = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_PROFILE
    url_match = sys.argv[4] if len(sys.argv) > 4 else DEFAULT_URL_MATCH
    qs = json.load(open(qs_path))
    state = json.load(open(out_path)) if os.path.exists(out_path) else {}

    while True:
        q = get_q(profile, url_match)
        h = q["h"] or ""
        m = re.match(r"Question (\d+)", h)
        if not m:
            print("NO QUESTION:", h, q["url"], flush=True)
            break
        n = int(m.group(1))
        cnt = required_count(q, qs)
        pick = list(range(cnt))
        prev = last_resp(profile, url_match)
        previd = prev["id"] if prev else None
        r1, r2 = submit(pick, profile, url_match)
        resp = wait_new_resp(previd, profile, url_match)
        print("Q", n, "cnt", cnt, "pick", pick, r1, r2,
              "->", resp["correct"] if resp else None, flush=True)
        if not resp:
            print("NO RESPONSE; aborting", flush=True)
            break
        state[str(n)] = {
            "stem": q["stem"],
            "opts": q["opts"],
            "types": q["types"],
            "count": cnt,
            "chosen": pick,
            "correct": resp["correct"],
            "qid": resp["qid"],
            "is_correct": resp["is_correct"],
        }
        json.dump(state, open(out_path, "w"), indent=1)
        if n >= len(qs):
            break
    print("DONE count", len(state), flush=True)


if __name__ == "__main__":
    main()
