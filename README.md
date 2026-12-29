# Cisco U Solver

An [OpenCode](https://opencode.ai) skill (and standalone CLI) for completing Cisco U learning-path Post-Assessments in a real browser on macOS, Linux or Windows.

It opens each track's assessment, answers attempt 1 to make the platform return its hidden correct-answer feedback, builds an answer key, then retakes the assessment and answers correctly. Works with Chromium (default), Firefox or WebKit through Playwright, with its own persistent browser profile — no browser, profile or AppleScript setup required. Only assessments are touched; courses and labs are left alone.

No exam questions, options or answer keys are stored in this repository — only the method and tooling.

## Requirements

- Python 3.9+ with `venv` and `pip`.
- Internet access (for Playwright, the browser download and Cisco U).
- A Cisco U account with access to the learning path.

## Install

1. Clone into your OpenCode skills folder (or anywhere else):

   ```sh
   git clone https://github.com/<your-user>/cisco-u-solver.git ~/.config/opencode/skills/cisco-u-solver
   ```

2. Install the Python dependency and browser (one-off, about 150 MB):

   ```sh
   ~/.config/opencode/skills/cisco-u-solver/scripts/setup.sh
   ```

   This creates `~/.cisco-u-solver/venv` and installs Playwright + Chromium. Alternatively use your own environment: `python3 -m pip install playwright && python3 -m playwright install chromium`.

3. Restart OpenCode (or start a new session) so the skill is picked up.

To update later:

```sh
git -C ~/.config/opencode/skills/cisco-u-solver pull
```

## Usage

```sh
S=~/.config/opencode/skills/cisco-u-solver/scripts

# list tracks, assessments and progress
"$S/cisco-u" menu "https://u.cisco.com/paths/<slug>"

# solve every incomplete assessment on the path
"$S/cisco-u" solve "https://u.cisco.com/paths/<slug>"
```

On the first run a browser window opens; sign in to Cisco U there once and the session is remembered in `~/.cisco-u-solver/profile`. The CLI then drives each incomplete assessment to a pass and finishes back on the path page.

Or ask OpenCode:

> Do the Cisco U path https://u.cisco.com/paths/<slug> with the Cisco U Solver skill

### When questions need answers

If `solve` exits with code 3 it prints new or unresolved questions (for example new questions drawn on the retake). Add entries to `~/.cisco-u-solver/answers.json` and re-run `solve`; it resumes the attempt:

```json
[
  {"stem_prefix": "Which node type can be used to generate traffic", "answers": ["TRex"]}
]
```

`stem_prefix` is a prefix of the question text; `answers` are the exact option texts. If an answer is wrong (exit code 4), fix the entry and re-run.

### Options

| Option | Default | Purpose |
| --- | --- | --- |
| `--browser chromium\|firefox\|webkit` | `chromium` | Browser engine. |
| `--channel chrome\|msedge\|brave\|...` | none | Use an installed Chromium browser. |
| `--headless` | off | Hide the window (after signing in once). |
| `--track N` | all | Only solve the track at 0-based index N. |
| `--state-dir DIR` | `~/.cisco-u-solver` | Profile, keys and `answers.json`. |
| `--profile-dir DIR` | `<state-dir>/profile` | Browser profile directory. |
| `--answers FILE` | `<state-dir>/answers.json` | Answers for new/unresolved questions. |
| `--login-timeout SECS` | `600` | How long to wait for first-run sign-in. |

## Files

| Path | Purpose |
| --- | --- |
| `SKILL.md` | The skill instructions OpenCode follows. |
| `scripts/cisco_u.py` | The CLI (`menu` and `solve`). |
| `scripts/cisco-u` | Wrapper that uses the setup venv when present. |
| `scripts/setup.sh` | Creates the venv and installs Playwright + Chromium. |
| `requirements.txt` | Python dependency (`playwright`). |
| `references/api-notes.md` | Endpoint, payload and platform notes. |

## Notes and caveats

- This relies on the Cisco U / ondemandelearning.com API returning correct-answer feedback in its assessment responses. Cisco may change that at any time.
- A few questions return redacted, empty or mismatched feedback; the CLI reports them and they are handled through `answers.json`.
- Retakes are free and immediate, and the pass mark is 80% of the questions (e.g. 20 of 25 or 20 of 24).
- Intended for your own Cisco U training subscription. Check this fits Cisco U's terms before using it, and keep exam content and answer keys out of shared notes.
- Local state (browser profile, keys, `answers.json`) lives in `~/.cisco-u-solver/` and is never committed.
