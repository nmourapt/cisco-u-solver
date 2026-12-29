---
name: Cisco U Solver
description: Complete Cisco U learning-path assessments (Post-Assessments served from ondemandelearning.cisco.com) in a real browser on any OS. Opens each track's assessment, captures the platform's hidden correct-answer feedback from its API responses, builds an answer key, and retakes the assessment to pass. Use when Nuno asks to do, solve or finish a Cisco U path or its Post-Assessment (u.cisco.com/paths/...).
---

# Cisco U Solver

Automates Cisco U learning-path Post-Assessments end to end with a small Python CLI (`scripts/cisco_u.py`) driving a real browser through Playwright. Works with Chromium (default), Firefox or WebKit, on macOS, Linux or Windows, and keeps its own persistent browser profile. Only assessments are done; courses and labs are left alone unless asked.

No browser or profile is assumed: the first run opens a browser window where you sign in to Cisco U once, and the session is reused from then on.

## Setup (once)

```sh
S="$HOME/.config/opencode/skills/cisco-u-solver/scripts"
"$S/setup.sh"
```

`setup.sh` creates `~/.cisco-u-solver/venv`, installs Playwright and downloads Chromium (about 150 MB). If you prefer your own environment: `python3 -m pip install playwright && python3 -m playwright install chromium`.

Use `$S/cisco-u` for everything below (it uses the venv if present, otherwise `python3`).

## Workflow

### 1. Inspect the path

```sh
"$S/cisco-u" menu "https://u.cisco.com/paths/<slug>"
```

Prints JSON per track (`cu-track-li`) with its items, their `type` (`courses labs` or `assessments`) and `progress`. On the first run a browser window opens; sign in to Cisco U there (the command waits up to `--login-timeout` seconds, default 600). Each track's Post-Assessment is the item with `type: "assessments"`.

### 2. Solve

```sh
"$S/cisco-u" solve "https://u.cisco.com/paths/<slug>"
```

Optionally limit to one track with `--track <index>` (0-based, from `menu`). The CLI loops through every incomplete track and, for each:

1. Opens the Post-Assessment and clicks **Begin Assessment** (attempt 1).
2. Answers attempt 1 with the first N options (N = the question's correct-options count, so "Choose three" validation passes) and lets the platform score it as a fail.
3. Fetches `api/v4/course_runs/1`, reads the hidden correct answers from each question-response's `negative-feedback-content`, and saves the key to `~/.cisco-u-solver/keys/<course-slug>.json`.
4. Clicks **Retake Assessment** and answers from the key. Attempt 2 reshuffles questions and often adds new ones; the CLI matches by stem and option text, and verifies each submission's `is-correct` via the API.
5. On a passing Score Report, clicks **Return to Learning Path Overview** and moves to the next track.

### 3. Handling questions that need answers

If the CLI exits with code **3**, it printed the questions it cannot answer (new questions on the retake, or feedback that was redacted/mismatched). Add them to `~/.cisco-u-solver/answers.json` and re-run the same `solve` command — it resumes the active attempt where it left off.

`answers.json` is a JSON list; `stem_prefix` is a prefix of the question text and `answers` are the exact option texts (one per correct option, any order):

```json
[
  {"stem_prefix": "Which node type can be used to generate traffic", "answers": ["TRex"]},
  {"stem_prefix": "Which two of the following types of interfaces", "answers": ["Console", "VNC"]}
]
```

Work out the answers from the course material, or from product docs via web search/fetch. Entries in `answers.json` override the key for a matching stem.

If the CLI exits with code **4**, it submitted a wrong answer and stopped; it printed the question. Fix or add its entry in `answers.json` and re-run — the attempt resumes at the next question. (The passing mark is 80%, but aim for all correct.)

### 4. Confirm

When `solve` prints `All assessments complete.`, optionally re-run `menu` and check the track and its Post-Assessment show `"prog": "100"`.

## Options

- `--browser chromium|firefox|webkit` (default `chromium`).
- `--channel chrome|msedge|brave|...` use an installed Chromium browser instead of the bundled one.
- `--headless` hide the window (after you have signed in once).
- `--state-dir DIR` where profile, keys and `answers.json` live (default `~/.cisco-u-solver`).
- `--profile-dir DIR`, `--answers FILE`, `--login-timeout SECONDS`.

## Gotchas

- The first run needs a visible browser window to sign in; don't start with `--headless` until the profile is signed in.
- The platform's feedback is usually complete, but some answers are redacted (`The correct answer [...]`), empty, split across several markers, or mismatched to another question. The CLI joins all markers; anything still unresolved is reported and handled through `answers.json`.
- Checkbox questions only submit when exactly the required number of options is selected.
- Attempt 1 scores 0% by design; that is fine. Retakes are free and immediate, with no time limit.
- Keep exam questions and answer keys out of this repo and out of shared notes (`~/.cisco-u-solver/` is local state only).
