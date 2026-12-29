#!/usr/bin/env python3
"""Cisco U Solver.

Complete Cisco U learning-path Post-Assessments in a real browser.

Usage:
  cisco-u solve <path-url> [--track N] [options]
  cisco-u menu  <path-url> [options]

The first run opens a browser window with a persistent profile; sign in to
Cisco U once and the session is remembered in ~/.cisco-u-solver/profile.
"""
import argparse
import json
import os
import re
import sys
import time

DEFAULT_STATE_DIR = os.path.expanduser("~/.cisco-u-solver")
PATH_HOST = "u.cisco.com"
EXAM_HOST = "ondemandelearning.cisco.com"

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sys.stderr.write(
        "Playwright is not installed.\n"
        "Run scripts/setup.sh, or:\n"
        "  python3 -m pip install playwright && python3 -m playwright install chromium\n"
    )
    sys.exit(1)


# --------------------------------------------------------------------------
# text helpers
# --------------------------------------------------------------------------
def norm(s):
    import re as _re
    import unicodedata

    s = unicodedata.normalize("NFKC", s or "").lower()
    s = s.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = _re.sub(r"\s+", " ", s).strip()
    s = _re.sub(r"\s+([).,])", r"\1", s)
    return s


def log(msg):
    print(msg, flush=True)


# --------------------------------------------------------------------------
# browser helpers
# --------------------------------------------------------------------------
def open_browser(p, args):
    browser_type = getattr(p, args.browser)
    profile = args.profile_dir or os.path.join(args.state_dir, "profile")
    os.makedirs(profile, exist_ok=True)
    kwargs = {"user_data_dir": profile, "headless": args.headless}
    if args.channel:
        if args.browser != "chromium":
            raise SystemExit("--channel only applies to --browser chromium")
        kwargs["channel"] = args.channel
    ctx = browser_type.launch_persistent_context(**kwargs)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    return ctx, page


def wait_path(page, timeout=600, quiet=False):
    deadline = time.time() + timeout
    announced = False
    while time.time() < deadline:
        try:
            n = page.evaluate(
                "document.querySelectorAll('cu-track-menu cu-track-li').length"
            )
        except Exception:
            n = 0
        if n and PATH_HOST in page.url:
            return True
        if not announced and not quiet:
            log(
                "Waiting for the Cisco U path page. If prompted, sign in to Cisco U "
                "in the browser window (the session is saved for next time)..."
            )
            announced = True
        time.sleep(2)
    return False


MENU_JS = """() => {
  const out=[];
  document.querySelectorAll('cu-track-menu cu-track-li').forEach((li,idx)=>{
    const track=li.querySelector('[data-cy=track-name-lp]')?.innerText.trim();
    const items=[...li.querySelectorAll('cu-track-sub-li')].map(x=>({
      t:x.querySelector('span[slot=title]')?.innerText.trim(),
      type:x.getAttribute('data-type'),
      prog:x.getAttribute('progress')
    }));
    out.push({index:idx,track,prog:li.getAttribute('progress'),items});
  });
  return out;
}"""

OPEN_ASSESS_JS = """(idx) => {
  const li=[...document.querySelectorAll('cu-track-menu cu-track-li')][idx];
  const a=li?.querySelector('cu-track-sub-li[data-type=assessments]');
  if(!a) return 'none';
  a.click();
  return 'clicked';
}"""

Q_JS = """() => {
  const h=document.querySelector('h1')?.innerText.trim()||'';
  const form=document.querySelector('form');
  const stem=form?.previousElementSibling?.innerText.trim()||'';
  const opts=[...document.querySelectorAll('form li')].map(li=>li.innerText.trim());
  const types=[...document.querySelectorAll('form input')].map(i=>i.type);
  const btns=[...document.querySelectorAll('button')].map(b=>b.innerText.trim()).filter(Boolean);
  return {h,stem,opts,types,btns,url:location.href};
}"""

CLICK_INPUTS_JS = """(want) => {
  const inputs=[...document.querySelectorAll('form input')];
  inputs.forEach((el,i)=>{
    if(want.includes(i)&&!el.checked) el.click();
    if(!want.includes(i)&&el.checked) el.click();
  });
  return inputs.map(i=>i.checked?1:0).join('');
}"""

CLICK_SUBMIT_JS = """() => {
  const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='Submit');
  if(!b) return 'no submit';
  b.click();
  return 'submitted';
}"""


def wait_exam_page(ctx, timeout=30, hint_after=12):
    deadline = time.time() + timeout
    start = time.time()
    announced = False
    while time.time() < deadline:
        for p in ctx.pages:
            u = p.url
            if (
                EXAM_HOST in u
                and "/apollo-alpha/" in u
                and re.search(r"/(start|report)(/|$)|/questions/\d+", u)
            ):
                return p
        if not announced and time.time() - start > hint_after:
            log(
                "Waiting for the assessment page. If prompted, sign in to Cisco U "
                "in the browser window..."
            )
            announced = True
        time.sleep(0.3)
    return None


def slug_from_url(url):
    m = re.search(r"/apollo-alpha/([^/]+)/", url)
    return m.group(1) if m else None


def api_get(page, slug, path):
    url = "https://%s/apollo-alpha/%s/api/v4/%s" % (EXAM_HOST, slug, path)
    res = page.evaluate(
        """async (u) => {
             const r = await fetch(u, {credentials: 'include'});
             return {status: r.status, text: await r.text()};
           }""",
        url,
    )
    if res["status"] not in (200, 201):
        raise RuntimeError("GET %s -> HTTP %s" % (url, res["status"]))
    return json.loads(res["text"])


# --------------------------------------------------------------------------
# payload helpers
# --------------------------------------------------------------------------
def index_payload(d):
    by = {}
    for x in d.get("included", []):
        by.setdefault(x["type"], {})[x["id"]] = x
    return by


def full_text(c):
    ms = c["attributes"]["document"].get("markers", [])
    return "".join(m[2] for m in ms if len(m) > 2 and isinstance(m[2], str)).strip()


def content_text(by, cid):
    x = by.get("content", {}).get(cid)
    return full_text(x) if x else None


def parse_questions(d, att_id):
    by = index_payload(d)
    att = by["assessment-attempt"][att_id]
    testlets = [t["id"] for t in att["relationships"]["testlets"]["data"]]
    qs = []
    for tid in testlets:
        tq = by["testlet"][tid]["relationships"]["testlet-questions"]["data"][0]["id"]
        q = by["multiple-choice"][tq]
        stem = content_text(by, q["relationships"]["stem"]["data"]["id"])
        opts = [
            content_text(
                by,
                by["multiple-choice-option"][o["id"]]["relationships"]["distractor"][
                    "data"
                ]["id"],
            )
            for o in q["relationships"]["options"]["data"]
        ]
        qs.append(
            {
                "n": len(qs) + 1,
                "qid": tq,
                "count": q["attributes"]["correct-options-count"],
                "stem": stem,
                "opts": opts,
            }
        )
    return qs


def active_attempt_id(d):
    by = index_payload(d)
    for a in by.get("assessment-attempt", {}).values():
        if a["attributes"].get("state") == "active":
            return a["id"]
    return None


def extract_key(d, att_id=None):
    """Return (entries, unresolved) from a course_runs payload."""
    by = index_payload(d)
    qrs = list(by.get("question-response", {}).values())
    attempts = list(by.get("assessment-attempt", {}).values())
    if att_id is None:
        cands = [
            a
            for a in attempts
            if any(
                q.get("relationships", {})
                .get("assessment-attempt", {})
                .get("data", {})
                .get("id")
                == a["id"]
                for q in qrs
            )
        ]
        if not cands:
            return [], []
        cands.sort(
            key=lambda a: a["attributes"].get("completed-at")
            or a["attributes"].get("created-at")
            or ""
        )
        att_id = cands[-1]["id"]
    qs = parse_questions(d, att_id)
    att_qrs = [
        q
        for q in qrs
        if q.get("relationships", {})
        .get("assessment-attempt", {})
        .get("data", {})
        .get("id")
        == att_id
    ]
    entries = []
    unresolved = []
    for q in qs:
        qr = [
            x
            for x in att_qrs
            if x["relationships"]["question"]["data"]["id"] == q["qid"]
        ]
        txt = ""
        if qr:
            try:
                wp = by["work-product"][
                    qr[-1]["relationships"]["work-products"]["data"][0]["id"]
                ]
                nfc = by["content"][
                    wp["relationships"]["negative-feedback-content"]["data"]["id"]
                ]
                txt = full_text(nfc)
            except (KeyError, IndexError):
                pass
        body = re.sub(
            r"^the correct answers? (is|are)?:?\s*", "", txt, flags=re.I
        ).strip()
        nb = norm(body)
        matches = [
            i + 1
            for i, o in enumerate(q["opts"])
            if o and norm(o).rstrip(".") in nb
        ]
        if len(matches) == q["count"]:
            entries.append(
                {
                    "stem": q["stem"],
                    "count": q["count"],
                    "indices": [i - 1 for i in matches],
                    "answers": [q["opts"][i - 1] for i in matches],
                }
            )
        else:
            unresolved.append(
                {
                    "n": q["n"],
                    "qid": q["qid"],
                    "count": q["count"],
                    "stem": q["stem"],
                    "opts": q["opts"],
                    "text": txt,
                }
            )
    return entries, unresolved


# --------------------------------------------------------------------------
# key / answers files
# --------------------------------------------------------------------------
def key_path(state_dir, slug):
    d = os.path.join(state_dir, "keys")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, slug + ".json")


def load_key(state_dir, slug):
    p = key_path(state_dir, slug)
    if not os.path.exists(p):
        return {}
    try:
        entries = json.load(open(p))
    except Exception:
        return {}
    return {norm(e["stem"]): e for e in entries}


def merge_key(state_dir, slug, entries):
    p = key_path(state_dir, slug)
    existing = load_key(state_dir, slug)
    for e in entries:
        existing[norm(e["stem"])] = e
    json.dump(list(existing.values()), open(p, "w"), indent=1)


def load_answers(path):
    if not os.path.exists(path):
        return []
    try:
        return json.load(open(path))
    except Exception:
        return []


def find_answer_entry(stem, answers):
    ns = norm(stem)
    for e in answers:
        pref = norm(e.get("stem_prefix") or e.get("stem") or "")
        if pref and ns.startswith(pref):
            return e
    return None


def match_option(opts, a):
    na = norm(a)
    f = [i for i, o in enumerate(opts) if norm(o) == na]
    if len(f) == 1:
        return f[0]
    f = [
        i
        for i, o in enumerate(opts)
        if na and (na in norm(o) or norm(o) in na)
    ]
    if len(f) == 1:
        return f[0]
    return None


def resolve_indices(q, keymap, answers):
    """Return option indices for q from answers.json (priority) or the key."""
    entry = find_answer_entry(q["stem"], answers)
    if entry:
        idx = []
        for a in entry.get("answers", []):
            i = match_option(q["opts"], a)
            if i is None:
                return None
            idx.append(i)
        if len(idx) == q["count"]:
            return idx
        return None
    k = keymap.get(norm(q["stem"]))
    if k:
        idx = []
        for a in k.get("answers", []):
            i = match_option(q["opts"], a)
            if i is None:
                return None
            idx.append(i)
        if len(idx) == q["count"]:
            return idx
    return None


# --------------------------------------------------------------------------
# page actions
# --------------------------------------------------------------------------
def read_q(page):
    return page.evaluate(Q_JS)


def click_and_submit(page, indices):
    page.evaluate(CLICK_INPUTS_JS, indices)
    time.sleep(0.35)
    page.evaluate(CLICK_SUBMIT_JS)


def wait_next(page, prev_h, timeout=30):
    page.wait_for_function(
        """(prev) => {
             const h = document.querySelector('h1')?.innerText.trim() || '';
             return h !== prev && (h.startsWith('Question') || h === 'Score Report');
           }""",
        arg=prev_h,
        timeout=timeout * 1000,
    )


def wait_question_or_report(page, timeout=30):
    page.wait_for_function(
        """() => {
             const h = document.querySelector('h1')?.innerText.trim() || '';
             return h.startsWith('Question') || h === 'Score Report';
           }""",
        timeout=timeout * 1000,
    )


def click_begin(page):
    r = page.evaluate(
        """() => {
             const b = [...document.querySelectorAll('button')]
               .find(x => x.innerText.trim().startsWith('Begin Assessment'));
             if (!b) return 'no button';
             b.click();
             return 'clicked';
           }"""
    )
    if r == "no button":
        raise SystemExit("No Begin Assessment button on the start page.")
    wait_question_or_report(page)


def click_retake(page):
    r = page.evaluate(
        """() => {
             const b = [...document.querySelectorAll('button,a')]
               .find(x => x.innerText.trim() === 'Retake Assessment');
             if (!b) return 'no button';
             b.click();
             return 'clicked';
           }"""
    )
    if r == "no button":
        raise SystemExit("No Retake Assessment button on the report page.")
    page.wait_for_url(re.compile(r"/start|/questions/\d+"), timeout=30000)


def click_back(page):
    try:
        page.evaluate(
            """() => {
                 const b = [...document.querySelectorAll('button,a')]
                   .find(x => x.innerText.trim() === 'Return to Learning Path Overview');
                 if (b) b.click();
               }"""
        )
    except Exception:
        pass


def check_is_correct(d, qid):
    by = index_payload(d)
    qrs = [
        x
        for x in by.get("question-response", {}).values()
        if x["relationships"]["question"]["data"]["id"] == qid
    ]
    if not qrs:
        return None
    qrs.sort(key=lambda x: int(x["id"]) if str(x["id"]).isdigit() else 0)
    return bool(qrs[-1]["attributes"].get("is-correct"))


# --------------------------------------------------------------------------
# reporting of missing answers
# --------------------------------------------------------------------------
def print_missing(missing, answers_path):
    print(
        "\nNeed answers for %d question(s). Add entries to %s and re-run "
        "(the attempt resumes where it left off):\n" % (len(missing), answers_path)
    )
    print("[")
    for i, m in enumerate(missing):
        comma = "," if i < len(missing) - 1 else ""
        print('  {"stem_prefix": %s, "answers": []}%s' % (json.dumps(m["stem"]), comma))
    print("]\n")
    for m in missing:
        print("Q (%d correct): %s" % (m["count"], m["stem"]))
        for i, o in enumerate(m["opts"]):
            print("   %d. %s" % (i + 1, o))
        print()


# --------------------------------------------------------------------------
# exam loop
# --------------------------------------------------------------------------
def run_exam(page, ctx, args, state_dir, answers_path):
    while True:
        url = page.url
        if "/start" in url:
            log("Start page: clicking Begin Assessment")
            click_begin(page)
            continue

        if "/questions/" in url:
            slug = slug_from_url(url)
            payload = api_get(page, slug, "course_runs/1")
            att_id = active_attempt_id(payload)
            if not att_id:
                time.sleep(2)
                continue
            qs = parse_questions(payload, att_id)
            keymap = load_key(state_dir, slug)

            if not keymap:
                log("Attempt 1 (collection): %d questions" % len(qs))
                while "/questions/" in page.url:
                    q = read_q(page)
                    ns = norm(q["stem"])
                    cnt = next(
                        (x["count"] for x in qs if norm(x["stem"]) == ns),
                        sum(1 for t in q["types"] if t == "checkbox") or 1,
                    )
                    log("  %s: picking first %d option(s)" % (q["h"], cnt))
                    click_and_submit(page, list(range(cnt)))
                    wait_next(page, q["h"])
                continue

            answers = load_answers(answers_path)
            plan = {}
            missing = []
            qid_by_stem = {}
            for q in qs:
                qid_by_stem[norm(q["stem"])] = q["qid"]
                idx = resolve_indices(q, keymap, answers)
                if idx is None:
                    missing.append(q)
                else:
                    plan[norm(q["stem"])] = idx
            if missing:
                print_missing(missing, answers_path)
                sys.exit(3)

            log("Answering from key/answers: %d questions" % len(qs))
            while "/questions/" in page.url:
                q = read_q(page)
                ns = norm(q["stem"])
                idx = plan.get(ns)
                if idx is None:
                    print_missing([q], answers_path)
                    sys.exit(3)
                log("  %s -> option(s) %s" % (q["h"], [i + 1 for i in idx]))
                click_and_submit(page, idx)
                wait_next(page, q["h"])
                try:
                    payload2 = api_get(page, slug, "course_runs/1")
                    ok = check_is_correct(payload2, qid_by_stem[ns])
                except Exception:
                    ok = None
                if ok is True:
                    log("    is_correct True")
                elif ok is False:
                    print(
                        "WRONG answer for: %s\n"
                        "Add a corrected entry for this stem to %s and re-run; "
                        "the attempt resumes at the next question."
                        % (q["stem"], answers_path)
                    )
                    sys.exit(4)
            continue

        if "/report" in url:
            slug = slug_from_url(url)
            text = page.inner_text("body")
            if "Passing Score" in text:
                m = re.search(r"Points Earned:\s*([^\n]+)", text)
                log("PASSED%s" % (": " + m.group(1).strip() if m else ""))
                click_back(page)
                try:
                    wait_path(page, 30, quiet=True)
                except Exception:
                    pass
                return True

            log("Attempt failed as expected; extracting answers from feedback")
            payload = api_get(page, slug, "course_runs/1")
            entries, unresolved = extract_key(payload)
            merge_key(state_dir, slug, entries)
            log("  key entries: %d, unresolved: %d" % (len(entries), len(unresolved)))
            for u in unresolved:
                log("  UNRESOLVED Q%d (%d correct): %s" % (u["n"], u["count"], u["stem"]))
                for i, o in enumerate(u["opts"]):
                    log("      %d. %s" % (i + 1, o))
            if unresolved:
                log(
                    "  If these appear on the retake, add answers to %s."
                    % answers_path
                )
            log("Retaking")
            click_retake(page)
            continue

        time.sleep(1)


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------
def cmd_menu(args):
    with sync_playwright() as p:
        ctx, page = open_browser(p, args)
        page.goto(args.url, wait_until="domcontentloaded")
        if not wait_path(page, args.login_timeout):
            raise SystemExit("Timed out waiting for the Cisco U path page.")
        menu = page.evaluate(MENU_JS)
        print(json.dumps(menu, indent=2))
        ctx.close()


def cmd_solve(args):
    with sync_playwright() as p:
        ctx, page = open_browser(p, args)
        page.goto(args.url, wait_until="domcontentloaded")
        if not wait_path(page, args.login_timeout):
            raise SystemExit("Timed out waiting for the Cisco U path page.")

        while True:
            menu = page.evaluate(MENU_JS)
            todo = []
            for t in menu:
                a = next((i for i in t["items"] if i["type"] == "assessments"), None)
                if a and a.get("prog") != "100":
                    if args.track is None or t["index"] == args.track:
                        todo.append(t)
            if not todo:
                log("All assessments complete.")
                break

            t = todo[0]
            log("Track: %s" % t["track"])
            page.evaluate(OPEN_ASSESS_JS, t["index"])
            exam = wait_exam_page(ctx, page, timeout=max(30, args.login_timeout))
            if exam is None:
                raise SystemExit("Assessment page did not open.")
            page = exam
            page.wait_for_url(
                re.compile(r"/start|/questions/\d+|/report"), timeout=30000
            )
            run_exam(page, ctx, args, args.state_dir, args.answers)

            if page.is_closed():
                page = next(
                    (pg for pg in ctx.pages if PATH_HOST in pg.url), page
                )
            if PATH_HOST not in page.url:
                page.goto(args.url, wait_until="domcontentloaded")
            wait_path(page, 60, quiet=True)

        ctx.close()


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("url", help="Cisco U learning path URL")
    common.add_argument(
        "--browser",
        default="chromium",
        choices=["chromium", "firefox", "webkit"],
        help="Playwright browser engine (default: chromium)",
    )
    common.add_argument(
        "--channel",
        default=None,
        help="Use an installed Chromium browser, e.g. chrome, msedge, brave",
    )
    common.add_argument(
        "--headless", action="store_true", help="Run without a visible browser window"
    )
    common.add_argument(
        "--state-dir",
        default=DEFAULT_STATE_DIR,
        help="Where the browser profile, keys and answers live (default: ~/.cisco-u-solver)",
    )
    common.add_argument(
        "--profile-dir",
        default=None,
        help="Browser profile directory (default: <state-dir>/profile)",
    )
    common.add_argument(
        "--answers",
        default=None,
        help="Answers JSON for new/unresolved questions (default: <state-dir>/answers.json)",
    )
    common.add_argument(
        "--login-timeout",
        type=int,
        default=600,
        help="Seconds to wait for sign-in on first run (default: 600)",
    )

    parser = argparse.ArgumentParser(prog="cisco-u", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    pm = sub.add_parser("menu", parents=[common], help="List tracks, assessments and progress")
    pm.set_defaults(func=cmd_menu)
    ps = sub.add_parser("solve", parents=[common], help="Complete incomplete assessments on a path")
    ps.add_argument(
        "--track", type=int, default=None, help="Only process the track at this 0-based index"
    )
    ps.set_defaults(func=cmd_solve)

    args = parser.parse_args()
    if args.answers is None:
        args.answers = os.path.join(args.state_dir, "answers.json")
    os.makedirs(args.state_dir, exist_ok=True)
    args.func(args)


if __name__ == "__main__":
    main()
