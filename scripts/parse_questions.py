#!/usr/bin/env python3
"""Parse the active attempt's questions from a course_runs/1 payload.

Usage: parse_questions.py <course_runs.raw> <questions.json>
"""
import json
import sys

from common import norm  # noqa: F401  (kept for parity with other scripts)


def load_payload(raw_path):
    raw = open(raw_path).read()
    if "||" in raw:
        raw = raw.split("||", 1)[1]
    return json.loads(raw)


def content_text(by, cid):
    x = by.get("content", {}).get(cid)
    if not x:
        return None
    ms = x["attributes"]["document"].get("markers", [])
    return "".join(m[2] for m in ms if len(m) > 2 and isinstance(m[2], str)).strip()


def build_questions(d):
    by = {}
    for x in d["included"]:
        by.setdefault(x["type"], {})[x["id"]] = x
    attempts = list(by.get("assessment-attempt", {}).values())
    active = [a for a in attempts if a["attributes"].get("state") == "active"]
    if not active:
        raise SystemExit(
            "No active assessment-attempt in payload. States: "
            + ", ".join(sorted({a["attributes"].get("state", "?") for a in attempts}))
        )
    att = active[0]
    testlets = [t["id"] for t in att["relationships"]["testlets"]["data"]]
    qs = []
    for tid in testlets:
        tq = by["testlet"][tid]["relationships"]["testlet-questions"]["data"][0]["id"]
        q = by["multiple-choice"][tq]
        stem = content_text(by, q["relationships"]["stem"]["data"]["id"])
        opts = []
        for o in q["relationships"]["options"]["data"]:
            opt = by["multiple-choice-option"][o["id"]]
            cid = opt["relationships"]["distractor"]["data"]["id"]
            opts.append(content_text(by, cid))
        qs.append({
            "n": len(qs) + 1,
            "qid": tq,
            "count": q["attributes"]["correct-options-count"],
            "stem": stem,
            "opts": opts,
        })
    return att["id"], qs


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    d = load_payload(sys.argv[1])
    att_id, qs = build_questions(d)
    json.dump(qs, open(sys.argv[2], "w"), indent=1)
    print("attempt", att_id, "questions", len(qs))
    for q in qs:
        print(q["n"], "count", q["count"], "|", (q["stem"] or "")[:100])


if __name__ == "__main__":
    main()
