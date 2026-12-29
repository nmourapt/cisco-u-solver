# Cisco U Solver

An [OpenCode](https://opencode.ai) skill for completing Cisco U learning-path Post-Assessments in the signed-in Ardia browser on macOS.

It drives the assessment in the browser, reads the correct-answer feedback that the platform returns in its own API responses (which the UI does not display), builds an answer key, then retakes the assessment and answers correctly. Only the assessments are touched; courses and labs are left alone.

No exam questions, options or answer keys are stored in this repository — only the method and tooling.

## Requirements

- macOS with [Ardia](https://ardia.app) installed and signed in to Cisco U (`u.cisco.com`).
- Ardia setting **View > Developer > Allow JavaScript from Apple Events** enabled while the skill runs. Turn it off again afterwards.
- The Cisco U learning-path tab open in the Ardia profile named `Work` (pass a different profile name to the scripts if needed).
- Python 3 (standard library only) and `osascript`.

## Install

Clone the repo straight into the OpenCode skills folder:

```sh
git clone https://github.com/<your-user>/cisco-u-solver.git ~/.config/opencode/skills/cisco-u-solver
```

Or copy this folder there:

```sh
cp -R cisco-u-solver ~/.config/opencode/skills/cisco-u-solver
```

OpenCode picks up skills from `~/.config/opencode/skills/<name>/SKILL.md` at session start, so restart OpenCode (or start a new session) after installing.

To update later:

```sh
git -C ~/.config/opencode/skills/cisco-u-solver pull
```

## Usage

1. In Ardia's `Work` profile, open the Cisco U path page, e.g. `https://u.cisco.com/paths/<slug>`, and make sure you are signed in.
2. Enable **View > Developer > Allow JavaScript from Apple Events**.
3. Ask OpenCode:

   > Do the Cisco U path https://u.cisco.com/paths/<slug> with the Cisco U Solver skill

   or run the steps in `SKILL.md` yourself.
4. When finished, disable **View > Developer > Allow JavaScript from Apple Events** again.

For each track with an incomplete assessment the skill:

1. Opens the Post-Assessment and starts attempt 1.
2. Answers attempt 1 (deliberately not correct) to make the platform return its feedback payloads.
3. Reads `course_runs/1` to extract the hidden correct answers and builds `key.json`.
4. Retakes the assessment (questions are reshuffled and new ones may appear), adds any new answers to the key, and answers attempt 2 correctly.
5. Confirms the Score Report shows a passing score and the path page shows 100%.

## Files

| Path | Purpose |
| --- | --- |
| `SKILL.md` | The skill instructions OpenCode follows. |
| `scripts/runjs.applescript` | Run a JS file in a Cisco tab of the Ardia profile. |
| `scripts/get.applescript` | Same-origin GET from the exam tab (e.g. `api/v4/course_runs/1`). |
| `scripts/goto.applescript` | Navigate an existing Cisco U tab to a URL. |
| `scripts/menu.js` | List path tracks, items and progress. |
| `scripts/open_assessment.js` | Click the first incomplete assessment. |
| `scripts/hook.js` | Record `fetch`/XHR responses into `localStorage.__cap`. |
| `scripts/q.js`, `page.js`, `url.js` | Read the current question / page / URL. |
| `scripts/begin.js`, `retake.js`, `back.js` | Click the exam navigation buttons. |
| `scripts/parse_questions.py` | Parse the active attempt's questions from `course_runs/1`. |
| `scripts/drive_first.py` | Attempt 1 driver (records responses). |
| `scripts/extract_key.py` | Build `key.json` from the completed attempt's feedback content. |
| `scripts/find_new.py` | Show which attempt-2 questions are new. |
| `scripts/add_to_key.py` | Add answers for new questions by exact option text. |
| `scripts/drive_second.py` | Attempt 2 driver (answers from the key, verifies `is_correct`). |
| `references/api-notes.md` | Endpoint and payload notes, plus platform quirks. |

## Notes and caveats

- This relies on the Cisco U / ondemandelearning.com API returning correct-answer feedback in its assessment responses. Cisco may change that at any time.
- A few questions return redacted or mismatched feedback; the skill resolves those from the options (and Cisco docs when needed).
- Retakes are free and immediate, and the pass mark is 80% of the questions (e.g. 20 of 25 or 20 of 24).
- Intended for your own Cisco U training subscription. Check this fits Cisco U's terms before using it, and keep exam content and answer keys out of shared notes.
- The AppleScripts match tabs by URL substring (`u.cisco.com` for the path, `ondemandelearning.cisco.com` for the exam). If Ardia is showing a different profile, pass the profile name as the second argument.
