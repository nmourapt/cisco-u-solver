import json
import os
import re
import subprocess
import tempfile
import time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
RUNJS = os.path.join(HERE, "runjs.applescript")
DEFAULT_PROFILE = "Work"
DEFAULT_URL_MATCH = "ondemandelearning.cisco.com"


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = s.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+([).,])", r"\1", s)
    return s


def runjs(js, profile=DEFAULT_PROFILE, url_match=DEFAULT_URL_MATCH, timeout=60):
    fd, p = tempfile.mkstemp(suffix=".js")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(js)
        out = subprocess.run(
            ["osascript", RUNJS, p, profile, url_match],
            capture_output=True, text=True, timeout=timeout,
        )
    finally:
        try:
            os.unlink(p)
        except OSError:
            pass
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip())
    return out.stdout.strip()


def get_q(profile=DEFAULT_PROFILE, url_match=DEFAULT_URL_MATCH):
    with open(os.path.join(HERE, "q.js")) as f:
        return json.loads(runjs(f.read(), profile, url_match))


def _cap(profile=DEFAULT_PROFILE, url_match=DEFAULT_URL_MATCH):
    raw = runjs("localStorage.getItem('__cap')", profile, url_match)
    d = json.loads(raw) if raw and raw != "null" else []
    if isinstance(d, str):
        d = json.loads(d)
    return d


def last_resp(profile=DEFAULT_PROFILE, url_match=DEFAULT_URL_MATCH):
    qs = [e for e in _cap(profile, url_match)
          if "question_responses" in e.get("u", "") and e.get("status") in (200, 201)]
    if not qs:
        return None
    r = json.loads(qs[-1]["t"])
    found = []

    def scan(o):
        if isinstance(o, dict):
            for v in o.values():
                scan(v)
        elif isinstance(o, list):
            for v in o:
                scan(v)
        elif isinstance(o, str) and "correct answer" in o.lower():
            if o not in found:
                found.append(o)

    scan(r)
    return {
        "id": r["data"]["id"],
        "qid": r["data"]["relationships"]["question"]["data"]["id"],
        "value": r["data"]["attributes"]["value"],
        "is_correct": r["data"]["attributes"]["is-correct"],
        "correct": found,
    }


def submit(indices, profile=DEFAULT_PROFILE, url_match=DEFAULT_URL_MATCH):
    js = (
        "(()=>{const inputs=[...document.querySelectorAll('form input')];"
        "const want=%s;"
        "inputs.forEach((el,i)=>{if(want.includes(i)&&!el.checked)el.click();"
        "if(!want.includes(i)&&el.checked)el.click();});"
        "return inputs.map(i=>i.checked?1:0).join('')})()" % json.dumps(indices)
    )
    r = runjs(js, profile, url_match)
    time.sleep(0.4)
    r2 = runjs(
        "(()=>{const b=[...document.querySelectorAll('button')]"
        ".find(x=>x.innerText.trim()==='Submit');"
        "if(!b)return 'no submit';b.click();return 'submitted'})()",
        profile, url_match,
    )
    return r, r2


def wait_new_resp(prev_id, profile=DEFAULT_PROFILE, url_match=DEFAULT_URL_MATCH, tries=25):
    for _ in range(tries):
        time.sleep(0.7)
        cur = last_resp(profile, url_match)
        if cur and cur["id"] != prev_id:
            return cur
    return None
