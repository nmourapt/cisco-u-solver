# API and platform notes

## URL structure

- Path page: `https://u.cisco.com/paths/<slug>` (web components: `cu-track-menu`, `cu-track-li`, `cu-track-sub-li[data-type=assessments]`).
- Assessment start: `https://ondemandelearning.cisco.com/apollo-alpha/<course-slug>/final-exam/start` or `/assessments/1/start`.
- Questions: `.../final-exam/questions/<n>` or `.../assessments/1/questions/<n>`.
- Score report: `.../final-exam/report` or `.../assessments/1/report`.
- API base: `/apollo-alpha/<course-slug>/api/v4`.

## Endpoints

- `GET course_runs/1` — everything about the course run: assessment attempt(s), testlets, questions, options, form `cut-score`, exam settings. While an attempt is active it contains that attempt's questions. After completion it also contains `question-response` and `work-product` resources plus `negative-feedback-content` content resources.
- `POST question_responses` — body:

  ```json
  {"data":{"type":"question-response","attributes":{"value":["1"]},
    "relationships":{"assessment-attempt":{"data":{"type":"assessment-attempt","id":"<attempt-id>"}},
      "course-run":{"data":{"type":"course-run","id":"1"}},
      "question":{"data":{"type":"multiple-choice","id":"<question-id>"}}}}}
  ```

  The response includes the `work-product` and `negative-feedback-content` content resource. The UI does not display the marker text, but the payload contains the correct answer.
- `POST audit_log_entries` — `question_displayed` audit entries; one per question.

## Question structure in `course_runs/1`

- `assessment-attempt` → `testlets` (ordered) → `testlet` → `testlet-questions` → `multiple-choice`.
- `multiple-choice.attributes.correct-options-count` is the number of correct options (1, 2, 3, 4, 5 seen).
- `multiple-choice.relationships.stem` → `content`; `options` → `multiple-choice-option` → `distractor` → `content`.
- Content text is in `content.attributes.document.markers`: list of `[index, marks, text]`. Join **all** markers in order — feedback answers can be split across several markers (italic emphasis), so only reading the marker containing "correct answer" truncates the answer.

## Hidden answer feedback

- `negative-feedback-content` markers look like:
  - `The correct answer is: <option text>. <explanation>`
  - `The correct answer: <option text>`
  - `The correct answers are: <option text>, <option text>, and <option text>.`
- Some are `The correct answer [...]` (redacted) or empty, and some are mismatched to a different question; resolve those from the options and docs.
- The `question-response`'s `is-correct` is `false` in attempt 1 because the chosen values are deliberately wrong.

## Attempt flow and settings

- Start page has prefilled name/email and a **Begin Assessment** button.
- Questions are one per page; `enable-item-navigation: false` and `enable-skipping: false`. Checkbox questions only accept submission with exactly the required number of selections.
- `time-limit-in-seconds: 0` (no limit), `maximum-attempts: 0` (unlimited), `delay-between-attempts-in-seconds: 0`.
- Pass mark: `cut-score` is 20, and the report states 80% of total questions (e.g. 20/25, 20/24).
- After finishing, the report has a **Retake Assessment** button and a **Return to Learning Path Overview** link.
- Attempt 2 reshuffles questions and can draw different questions from the same bank; match by stem text and option text, not index.

## Ardia / AppleScript notes

- Ardia dictionary: `/Applications/Ardia.app/Contents/Resources/Ardia.sdef`.
- `focus profile "Work"` first, then find the tab by URL substring and `focus t` before `execute t javascript ...`; otherwise you get "The tab hasn't loaded yet; focus it first."
- `execute` returns the JS value; synchronous `XMLHttpRequest` works for same-origin GETs.
- To catch responses, wrap `window.fetch` and `XMLHttpRequest.prototype.send` before starting the attempt. Keep the buffer bounded (last 40 calls) and detect a new response by response `id`, not by count.
