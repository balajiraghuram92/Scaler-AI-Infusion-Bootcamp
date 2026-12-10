# Interview story: localization platform + LLM quality pipeline (v1, 10 Dec 2026)

> **Superseded by `LOCALIZER_FINAL.md` (10 Dec).** Use that file for the interview.

**Sources:** `_private_reference/` (git-ignored): the Stage 1–4 docs, build specs and the localization handoff. Stage 4 facts are confirmed there [C]; prompts, schemas and score bands were reconstructions [D].
**Names:** the client is named on your resume; it isn't written here because the repo is public.
**Rule:** session answers beat the archive. The archive's 0–100 "QPS 85/60" TDD is a **later design exercise, not the real system**: never present it as what shipped. The real system used a **1–5** score.

---

## 0. Open checks (answer before Saturday)
1. **Overlap with the backport story:** the resume has the localizer until **Jan 2025**, and the internal AI platform / backport story starts **Oct 2023** (backport **Nov 2024**). Expect "were you on both?". Suggested: *"From late 2023 I split time: the localizer was in its LLM stage while I started the data-usability R&D for the AI platform; I moved fully to the backport project in early 2025."* **[CONFIRM it's true]**
2. **"Alone" vs a team:** the resume says you built the localizer backend and pipeline **alone**; the backport story says a team of 3–4 with you owning the AI. Both can be true; say each one consistently.
3. **Judge vs human agreement:** did you ever **measure** how often GPT-4o's score matched the linguists' score (on the golden set or spot checks)? If yes, roughly how close? If no, say "we checked it on the golden set and with linguist spot checks" only if that's true.
4. **Rubric:** did the prompt use a written 1–5 rubric like §4 below, with hard rules (placeholder, tag, number or length error → low score)? The archive marks the rubric as reconstructed.
5. **Structured output:** was the score returned as JSON (JSON mode or a schema), or parsed from text?

---

## 1. 30-second version
> "For the client's industrial customers (automotive HUDs, arcade, embedded) runtime cloud sync wasn't allowed, so translations had to be built in. I built the engine editor integration in C# that pushes source strings to a backend and pulls approved translations back into a reproducible build, and the Python/FastAPI backend for the push → translate → review → pull workflow, replacing error-prone CSV exchange. In 2023 I added Azure Translator drafts for vendor post-editing, and in 2024 a three-pass LLM quality pipeline: Translator drafts, GPT-4o mini scores and corrects each string, and GPT-4o re-scores everything in bulk through Azure OpenAI Batch. Linguists stayed the final authority; the goal was more client projects per vendor team, and velocity went up."

## 2. Two-minute version (stages)
1. **2020–21: editor export + dashboard.** CSV round trips broke (Japanese/Chinese encoding, corrupted `{0}` placeholders and rich-text tags, source changing mid-translation). The dashboard made it **push → review → accept → pull**, traceable.
2. **Deterministic validation** (rules V001–V012: placeholder sets match, no new placeholders, tags balanced, source unchanged since translation, …). These stay the **hard gate** in every later stage.
3. **2023: Azure Translator** drafts for vendors only (post-editing), never shown to clients directly. Placeholders masked before translation and checked after.
4. **2024: the LLM pipeline** (June pilot on GPT-4o, second pilot after GPT-4o mini, rollout late 2024 with Batch).
5. **Outcome:** velocity up; each vendor team could take more clients; clients were happy with faster turnaround with a human in the loop.

## 3. The 2024 pipeline (the part interviewers will dig into)
```
source string ─► pass 1: Azure Translator draft
             ─► pass 2: GPT-4o mini SCAN   → score 1–5 + issues + correction (only pass that edits text)
             ─► pass 3: GPT-4o BATCH SCORE → updated score only (sees source, draft, pass-2 score + correction)
             ─► dashboard groups work by score → linguists: near-final = comment + send; rest = human work
             ─► guard: nothing can be marked done before the GPT-4o pass
optional:    POC picks a string → GPT-4o retranslation bucket (different prompt + linguist comments) → new text + score
```
- **Batching:** word-count "phases", 10k–50k words (vendor-tunable; up to 75k for big loads); batch runs every 30–60 min (POC-tunable); work in flight is never stopped mid-way.
- **Scores are vendor-only.** Clients never see them.
- **Data:** Azure only; GDPR-compliant regions for Europe and sensitive areas; no training on client data.

## 4. LLM-as-judge: interview notes (the core of this project)

**What the judge was:** GPT-4o in batch, scoring each translation **1–5** against a rubric, using the source, the Translator draft, and the 4o-mini score and correction. It **only scored**; it never changed text.

**Model answers to the usual questions:**

1. **"Why 1–5 and not 0–100?"**
   > "Linguists couldn't explain the difference between 83 and 91, but they can explain a 3 versus a 4. We used the same 1–5 scale for humans and the model, so the golden set and the model's scores were directly comparable."

2. **"How did you know the judge was right?"** (calibration)
   > "A golden set: linguists rated translations 1–5 and picked the examples that helped. New mistakes found later were added. Those rated examples went into the scoring prompt, and we compared the model's scores with the linguists' on them." *(Only add a number if check 3 says you measured one.)*
   - **Concept:** a judge is only useful once it's **calibrated against humans**. Measure agreement (exact match, within ±1, or Cohen's kappa) on a held-out human-rated set, per language pair.

3. **"Isn't that training on client data?"**
   > "No. The golden set was generic text only (no product names or client phrases), uniform across clients, covered by the service agreements, and used only as in-context examples for scoring, never for fine-tuning or to steer the translations."

4. **"Why a second model to re-score? Isn't that expensive?"**
   > "GPT-4o mini scanned every string cheaply and corrected what it could; GPT-4o re-scored in bulk through Batch at about half the price, with up to a day's turnaround, which was fine because linguists work in phases. The expensive model never generated text, so its output was short."

5. **"Judge bias?"** Know these four and how you handled them:
   - **Self-preference:** a model rates its own family's output higher. Here GPT-4o judged GPT-4o mini's corrections (same family). Mitigation: the golden set anchors the scale, deterministic checks can't be overridden, and humans make the final call. *(A different-family judge is the textbook fix; say "I'd add one today".)*
   - **Leniency / score drift:** scores creep up over time or across model versions. Mitigation: re-check against the golden set when the model or prompt changes.
   - **Position and length bias:** matter mostly for pairwise judging; for a single-item 1–5 score, the bigger risk is rewarding fluent but wrong translations. The rubric scores **accuracy and terminology** first.
   - **Non-determinism:** temperature 0, a fixed rubric, JSON output.

6. **"What can't the judge decide?"**
   > "Anything deterministic. Placeholder, tag, number or length errors are caught by validation rules and force a low score; the LLM can never override a validation error. And no string is done without a human."

7. **"How did the score change the workflow?"** The dashboard grouped work by score: high scores → linguist checks, comments and sends; low scores → full human work. Bulk "mark done" by translation, task, phase or project, but **only after** the GPT-4o pass (the guard).

8. **"What would you change today?"**
   > "Three things: a judge from a different model family or an ensemble; agreement with linguists tracked per language pair as a dashboard metric; and strict structured outputs for the score JSON."

**Rubric to describe (confirm in check 4):** 5 = ready to ship · 4 = minor style or punctuation · 3 = noticeable issues, post-edit · 2 = major meaning or terminology errors · 1 = unusable. Hard rule: any placeholder, tag, number or length error → ≤ 2. Output: `{score, issues[{category, severity, note}], corrected_text}` (corrected text only in the GPT-4o mini scan).

## 5. Numbers (only these)
- 10k–50k words per phase (up to 75k); batch every 30–60 min; 1–5 scale; Batch ≈ 50% cheaper than standard.
- Timeline: GPT-4o pilot ~Jun 2024 → GPT-4o mini pilot after Jul 2024 → rollout late 2024 → you left the project Jan 2025.

## 6. Don't say
- The 0–100 QPS / 85 / 60 thresholds (later design exercise, not real).
- "Phrase QPS was used": it was only a **reference idea** (score → route); the product wasn't used.
- Anything after Jan 2025 as first-hand (e.g. "LLMs replaced the translator").
- That the judge replaced linguists.
