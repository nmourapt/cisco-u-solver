#!/usr/bin/env python3
"""Build the answer key from a completed attempt's course_runs/1 payload.

Usage: extract_key.py <course_runs_after.raw> <questions.json> <key.json> [overrides.json]

overrides.json maps question number (as a string) to 1-based option indices,
e.g. {"8": [2, 3, 5]}.
"""
import json
import re
import sys

from common import norm


def load_payload(raw_path):
    raw = open(raw_path).read()
    if "||" in raw:
        raw = raw.split("||", 1)[1]
    return json.loads(raw)


def full_text(c):
    ms = c["attributes"]["document"].get("markers", [])
    return "".join(m[2] for m in ms if len(m) > 2 and isinstance(m[2], str)).strip()


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    raw_path, qs_path, key_path = sys.argv[1], sys.argv[2], sys.argv[3]
    overrides = {}
    if len(sys.argv) > 4:
        overrides = json.load(open(sys.argv[4]))
    qs = json.load(open(qs_path))
    d = load_payload(raw_path)
    by = {}
    for x in d["included"]:
        by.setdefault(x["type"], {})[x["id"]] = x

    qrs = list(by.get("question-response", {}).values())
    attempts = list(by.get("assessment-attempt", {}).values())

    def qrs_for(att_id):
        return [q for q in qrs
                if q.get("relationships", {}).get("assessment-attempt", {})
                .get("data", {}).get("id") == att_id]

    # Pick the most recently completed attempt that has question responses.
    cands = [a for a in attempts if qrs_for(a["id"])]
    if not cands:
        raise SystemExit("No assessment-attempt with question-responses in payload.")
    cands.sort(key=lambda a: a["attributes"].get("completed-at")
               or a["attributes"].get("created-at") or "")
    att = cands[-1]
    att_qrs = qrs_for(att["id"])
    print("using attempt", att["id"], "state", att["attributes"].get("state"),
          "responses", len(att_qrs))

    key = {}
    unresolved = []
    for q in qs:
        n = q["n"]
        qid = q["qid"]
        qr = [x for x in att_qrs
              if x["relationships"]["question"]["data"]["id"] == qid]
        if not qr:
            unresolved.append((n, "no question-response", "", q))
            continue
        qr = qr[-1]
        try:
            wp = by["work-product"][qr["relationships"]["work-products"]["data"][0]["id"]]
            nfc = by["content"][wp["relationships"]["negative-feedback-content"]["data"]["id"]]
            txt = full_text(nfc)
        except (KeyError, IndexError):
            txt = ""
        body = re.sub(r"^the correct answers? (is|are)?:?\s*", "", txt, flags=re.I).strip()
        nb = norm(body)
        matches = [i + 1 for i, o in enumerate(q["opts"])
                   if o and norm(o).rstrip(".") in nb]
        if str(n) in overrides:
            matches = list(overrides[str(n)])
        if len(matches) == q["count"]:
            key[str(n)] = {
                "stem": q["stem"],
                "count": q["count"],
                "indices": [i - 1 for i in matches],
                "answers": [q["opts"][i - 1] for i in matches],
            }
        else:
            unresolved.append((n, txt, "", q))

    json.dump(key, open(key_path, "w"), indent=1)
    print("resolved", len(key), "of", len(qs))
    if unresolved:
        print("\nUNRESOLVED:")
        for n, txt, _, q in unresolved:
            print("=" * 4, "Q", n, "count", q["count"])
            print("  STEM:", q["stem"])
            for i, o in enumerate(q["opts"]):
                print("   ", i + 1, repr(o))
            print("  TEXT:", repr(txt))
        raise SystemExit(2)


if __name__ == "__main__":
    main()
