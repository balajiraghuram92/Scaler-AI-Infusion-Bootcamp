# Demo checklist: 12 minutes, one FICTIONAL vendor (Lumen Desk)

All vendors, domains and documents are invented. Nothing here has been run yet. Run each command once
before the demo, and keep the fixed path below so the output matches the script.

## Before you start (not timed)

- [ ] Terminal open in `code/`, the Python environment active, and no real keys in the shell.
- [ ] Run `python -m app.starter.run_offline --vendor "Lumen Desk"` once. Note whether it prints a review or a pause.
- [ ] Open these files in an editor tab: `code/tests/fixtures/vendors/lumen_desk.hits.json`,
      `code/app/research/checks.json`, `code/app/research/trusted_domains.json`.
- [ ] Have `docs/EVAL_REPORT_TEMPLATE.md` ready to show.
- [ ] Know Lumen Desk's labels: expected risk `high`. Checks: security report verified, data breach contradicted,
      data regions unknown (its only hit is undated), subprocessors verified.

## Run of show

| Step | Time | What to show | What to say |
|---|---|---|---|
| 1. Frame the ask | 0:00 to 1:00 | The problem in one slide or the top of `docs/DESIGN.md` (if present): who asks, what a good result looks like | "An analyst needs a vendor verdict that they can defend. Every verdict names its sources and their dates." |
| 2. Show the data is fictional | 1:00 to 2:00 | `lumen_desk.json` (`"fictional": true`) and the hits file (`*.example.test` URLs) | "Every vendor and domain is invented. The trusted list is a labelled test list, and it must be replaced before any live run." |
| 3. Show the checks are data | 2:00 to 3:00 | `checks.json`: four questions with their supporting and contradicting phrases | "The questions and phrases are plain data. The model does not choose a check, a verdict or a source." |
| 4. Run one review offline | 3:00 to 5:00 | `python -m app.starter.run_offline --vendor "Lumen Desk"`. Scroll to `risk_level`, `checks` and `findings` in the JSON | "No network and no keys. This is the same graph the API uses. The policy verdicts and grader replies come from a scripted model, so they show the wiring, not a judgement." |
| 5. Walk the four checks | 5:00 to 7:30 | `security_report`: verified, with its source URL and date. `no_recent_breach`: contradicted, with the quote. `data_region`: unknown. `subprocessors`: verified | "Each verdict cites a dated, trusted source with a verbatim quote. The region check is unknown, not verified, because its only hit has no date." |
| 6. Show what was dropped | 7:30 to 8:30 | `cobalt_pay.hits.json`: the 3-year-old hit, the undated hit and the forum post. Then `tests/test_research.py` (the test names only) | "A 3-year-old hit, an undated hit and a post from a domain that is not trusted never count. A unit test proves each one." |
| 7. Approval gate | 8:30 to 10:00 | If the run paused, show the paused payload. Otherwise show the review's `needs_human_approval` field. Mention the gate tests (`tests/test_gate.py`) | See "If the approval gate pauses" below. |
| 8. Measure | 10:00 to 11:00 | The eval summary table the starter prints, then `docs/EVAL_REPORT_TEMPLATE.md` | "Accuracy and false-approve rate come from labelled fictional cases. A false approve is a case expected at medium or high that came out low. A metric is only as good as its labels, and six cases are too few to quote." |
| 9. Limits and next steps | 11:00 to 12:00 | The limits list below | "It checks search snippets, not full pages. It matches phrases literally. It stops at the budget and says so. Live use needs real trusted domains, a measured run and a review of the phrases." |

Limits to say out loud, if time allows:
- Phrase matching is literal. A negated sentence such as "has not suffered a data breach in" can match a contradicting
  phrase. The quote on the citation lets the analyst catch it.
- Search gives snippets, not full pages. A verdict is only as strong as the snippet.
- The budget stop is reported, but a search call that is already running is not cut short.
- The offline starter's policy verdicts and grader replies come from a scripted model. They show the wiring,
  not the judgement.

## If the approval gate pauses

Say this when the run stops at approval, and when someone asks about it:

- **What the pause means:** the graph stopped at `interrupt()` before any approval was written. Nothing has been saved
  or sent. The review waits for a person.
- **Why it paused:** the rule in code set `needs_human_approval`. The model did not decide it, and the model cannot approve.
- **Who can approve:** a reviewer who is not the requester. The gate refuses a self-approval (`app/gate.py`).
- **What the approval is bound to:** the approval carries the payload hash of the review. If the content changes
  after review, the gate refuses the decision.
- **How long the pause lasts:** the checkpointer decides. The offline starter keeps it in memory, so a restart loses it.
  The API path is meant to use a durable checkpointer. Confirm that in `code/README.md` before you claim it.
- **How to continue, if the API is running:** `POST /reviews/{review_id}/resume` with the reviewer's identity, then
  `GET /reviews/{review_id}` to show the outcome. The starter does not resume a paused run.

## After the demo

- [ ] Tell the audience which checks were verified, which were contradicted and which were unknown, and why.
- [ ] Do not quote an accuracy or a false-approve rate unless the eval report for that run exists.
