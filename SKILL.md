---
name: Cisco U Solver
description: Complete Cisco U learning-path assessments (Post-Assessments served from ondemandelearning.cisco.com) in Nuno's signed-in Ardia browser. Opens each track's assessment, captures the platform's hidden correct-answer feedback from its API responses, builds an answer key, and retakes the assessment to pass. Use when Nuno asks to do, solve or finish a Cisco U path or its Post-Assessment (u.cisco.com/paths/...).
---

# Cisco U Solver

Automates Cisco U learning-path Post-Assessments end to end with Ardia (macOS), AppleScript and Python. Only assessments are done; courses and labs are left alone unless asked.

All helper scripts live in `scripts/` next to this file. Set `S` to that folder for the commands below, e.g.:

```sh
S="$HOME/.config/opencode/skills/cisco-u-solver/scripts"
T="$(mktemp -d)"
```

## Preconditions

- Ardia is running and signed in to Cisco U in the profile named `Work` (pass a different profile as the 2nd argument to the AppleScripts if needed).
- Ardia menu **View > Developer > Allow JavaScript from Apple Events** is enabled. If it is not, ask Nuno to turn it on, and remind him to turn it off when the work is done.
- The path tab is open in that profile. If not, navigate an existing Cisco U tab to it:

```sh
osascript "$S/goto.applescript" "https://u.cisco.com/paths/<slug>"
```

- Python 3 and `osascript` are available.

## 1. Find the assessments on the path

```sh
osascript "$S/runjs.applescript" "$S/menu.js" Work u.cisco.com
```

Returns JSON per track (`cu-track-li`) with its items, their `type` (`courses labs` or `assessments`) and `progress`. Each track's Post-Assessment is the item with `type: "assessments"`.

Open the first incomplete assessment:

```sh
osascript "$S/runjs.applescript" "$S/open_assessment.js" Work u.cisco.com
```

That navigates the tab to `ondemandelearning.cisco.com/apollo-alpha/<course-slug>/final-exam/start` or `/assessments/1/start`. Grab the slug from the URL:

```sh
osascript "$S/runjs.applescript" "$S/url.js" Work ondemandelearning.cisco.com
```

The API base for the exam is `/apollo-alpha/<course-slug>/api/v4`.

## 2. Start attempt 1 and fetch its questions

```sh
osascript "$S/runjs.applescript" "$S/hook.js" Work ondemandelearning.cisco.com
osascript "$S/runjs.applescript" "$S/begin.js" Work ondemandelearning.cisco.com
sleep 2
osascript "$S/runjs.applescript" "$S/hook.js" Work ondemandelearning.cisco.com   # idempotent; reinstalls if the page reloaded
osascript "$S/get.applescript" "api/v4/course_runs/1" Work ondemandelearning.cisco.com > "$T/cr1.raw"
python3 "$S/parse_questions.py" "$T/cr1.raw" "$T/questions1.json"
```

`parse_questions.py` reads the active `assessment-attempt` from the `course_runs/1` payload and lists every question (`n`, `qid`, `count` = number of correct options, `stem`, `opts`). Note the question count and the `cut-score` (80% pass; e.g. 20 of 25 or 20 of 24).

## 3. Attempt 1: collect the hidden answers

```sh
python3 "$S/drive_first.py" "$T/questions1.json" "$T/answers1.json"
```

For each question it ticks the first `count` options (satisfies "Choose three" validation), submits, and records the response. The page ends on the Score Report (a Fail is expected and fine — attempts are unlimited and there is no time limit).

Now pull the completed attempt's responses from the API, which include the `negative-feedback-content` with the real answers:

```sh
osascript "$S/get.applescript" "api/v4/course_runs/1" Work ondemandelearning.cisco.com > "$T/cr1_after.raw"
python3 "$S/extract_key.py" "$T/cr1_after.raw" "$T/questions1.json" "$T/key.json"
```

`extract_key.py` joins **all** markers in each feedback document (answers can be split across markers) and matches option texts. It prints `UNRESOLVED` for any question where the number of matched options differs from `count`.

Resolve unresolved questions by reading the printed answer text and options (the text sometimes names the right options in prose). Write an overrides file mapping question number to 1-based option indices, then re-run:

```sh
cat > "$T/overrides.json" <<'JSON'
{"8": [2, 3, 5]}
JSON
python3 "$S/extract_key.py" "$T/cr1_after.raw" "$T/questions1.json" "$T/key.json" "$T/overrides.json"
```

Known data quirks:
- Some answers are redacted (`The correct answer [...]`) or empty; reason them out from the options.
- A few feedback texts are mismatched (describe a different question); ignore the text and reason from the options.
- Multi-select answers can join oddly (`A, B and C`); match by option text, not by splitting on commas.

## 4. Attempt 2: retake and pass

```sh
osascript "$S/runjs.applescript" "$S/retake.js" Work ondemandelearning.cisco.com
sleep 2
osascript "$S/runjs.applescript" "$S/begin.js" Work ondemandelearning.cisco.com
sleep 2
osascript "$S/runjs.applescript" "$S/hook.js" Work ondemandelearning.cisco.com
osascript "$S/get.applescript" "api/v4/course_runs/1" Work ondemandelearning.cisco.com > "$T/cr2.raw"
python3 "$S/parse_questions.py" "$T/cr2.raw" "$T/questions2.json"
python3 "$S/find_new.py" "$T/key.json" "$T/questions2.json"
```

Attempt 2 reshuffles the questions and often draws **new** questions from the bank. `find_new.py` lists what is already known and prints each `NEW` question with its options.

For new questions, work out the answer (use the course material, or Cisco docs via web search/fetch), then add them to the key by exact option text:

```sh
cat > "$T/new_answers.json" <<'JSON'
[
  {"stem_prefix": "Which node type can be used to generate traffic", "answers": ["TRex"]},
  {"stem_prefix": "Which two of the following types of interfaces", "answers": ["Console", "VNC"]}
]
JSON
python3 "$S/add_to_key.py" "$T/key.json" "$T/questions2.json" "$T/new_answers.json"
```

Run the second-attempt driver. It matches each page question by stem text and picks options by text, so shuffling is handled:

```sh
python3 "$S/drive_second.py" "$T/key.json" "$T/results2.json"
```

It prints `is_correct True` per question. If it stops with `NO KEY MATCH`, `OPTION MATCH PROBLEM` or `NOT CORRECT`, fix the key/answers and run it again — it resumes from the current question. When it finishes, confirm the Score Report shows **You Received a Passing Score** and the expected `Points Earned: N of N (Pass)`:

```sh
osascript "$S/runjs.applescript" "$S/page.js" Work ondemandelearning.cisco.com
```

## 5. Finish

```sh
osascript "$S/runjs.applescript" "$S/back.js" Work ondemandelearning.cisco.com
sleep 3
osascript "$S/runjs.applescript" "$S/menu.js" Work u.cisco.com
```

Check the track and its Post-Assessment show `progress: "100"`. Repeat from step 1 for each remaining track, then remind Nuno to turn off **View > Developer > Allow JavaScript from Apple Events** in Ardia.

## Gotchas

- Ardia only lists the active profile's tabs. The AppleScripts `focus profile` first; `execute` on a tab that is not focused fails with "The tab hasn't loaded yet; focus it first."
- Select tabs by URL substring (`u.cisco.com` for the path page, `ondemandelearning.cisco.com` for the exam). Don't match on `cisco.com` alone — other Cisco tabs (e.g. CCIE) match too.
- The page hook keeps only the last 40 API calls in `localStorage.__cap`; 25 answers plus 25 audit entries evict the earliest. Don't rely on the live buffer after finishing an attempt — re-fetch `course_runs/1`, which includes every question-response and its feedback content.
- Detect a new response by response `id`, not by counting buffer entries.
- Checkbox questions only submit when exactly the required number of options is selected.
- Attempt 1's responses are 0% by design; that is not a problem. The passing score is 80% and retakes are free and immediate.
- Do not copy exam questions or answer keys into this repo or any shareable notes.
