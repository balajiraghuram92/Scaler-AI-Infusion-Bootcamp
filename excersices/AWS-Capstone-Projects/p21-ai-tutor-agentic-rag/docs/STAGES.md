# p21 AI tutor with agentic RAG: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Every answer key, hint and recall point sits inside a `<details>` block: keep it hidden until the learner has answered. Re-read each reference line range before quoting it. The reference was never run and can be wrong (see "Known reference issues" in each stage).

Learner folder: `excersices/Capstone-Practice/p21-ai-tutor-agentic-rag/` (create it with `app/`, `tests/`, `pytest.ini`, `requirements.txt`). Reference: `excersices/AWS-Capstone-Projects/p21-ai-tutor-agentic-rag/code/`. Line numbers below are from the reference files as they stand after the 27 Nov fix pass.

Two parts. **Part S (site scope, the main build): S1 to S9.** Part E (lesson-corpus extension, for the learner's own website): E1 to E9, after S9 or when the learner builds their own tutor.

Rules for this project: all tests in S1 to S7 and E1 to E7 are offline (scripted or fake models, fake embeddings, no network, no `.env`). The docs fixtures and the lesson corpus are FICTIONAL. Live checks start in S8 and E8, after the offline gate passes.

## Module warm-up (once, before S1)

1. Why does `load_site_from_env` fail fast when a variable is missing, instead of returning a canned reply?
2. Why must the source filter run before the top-N cut, not after it?
3. Why does the KB shell use an allow-list and `shell=False`, and not a blocklist?
4. Why does a tool return two things, text for the model and citations for the UI?

<details><summary>Answer key (tutor only)</summary>

1. A canned reply hides a broken deployment. The error names the variable, never its value (ADR-002, "silent fallback").
2. A filter after the cut lets unselected sources take the top slots, so the learner's choice is silently lost. Filter first, then rank (`search/bm25.py` `ranked`, `search/doc_index.py` `dense`).
3. The model writes the command, and a blocklist misses forms it has not thought of. An allow-list with no shell and a path jail refuses everything else (ADR-005).
4. The model needs readable passages. The UI needs clean `{title, url, source}` objects. `content_and_artifact` keeps them apart, so the URL never has to be parsed out of model text.

</details>

---

# Part S: docs tutor (site scope)

## Phase S1: Scaffold and sources config

Delivers: `app/docs_config.py` (one source list and the limits), the package folders. Done when: `python -c "import app.docs_config"` works with an empty environment, and `SOURCES` has three keys, each with `label`, `url_base`, `exclude`.

### Stage S1.1: Sources, topics and limits in docs_config.py

1. **Goal:** `app/docs_config.py` holds every source, topic and limit as plain data.
2. **Files the learner creates or edits:** `app/docs_config.py`.
3. **Reference:** `code/app/docs_config.py:10-18` (paths, EMBED_DIM, CHAT_MAX_TOKENS), `20-44` (SOURCES), `46-51` (TOPICS), `54` (CHUNK_TOKENS), `57-61` (retrieval knobs), `64-66` (shell knobs), `69` (MAX_MESSAGE_CHARS).
4. **Concepts to look up:** `pathlib.Path(__file__).resolve()`, `dict` literals as config, `Path / "name"`, `12_000` underscores in numbers.
5. **Concept questions before coding:**
   - Why does every other module import its limits from one file?
   - Why must `EMBED_DIM` match the embedding deployment and the column size?

   <details><summary>Answer key (tutor only)</summary>
   One source of truth means a new source is one dict entry plus a rerun, with no UI edits (site section 5). The vector column is fixed at `vector(768)`, so the embedder must return 768 numbers (ADR-002).
   </details>

6. **Pseudocode:**
   1. `ROOT` is the parent of `app/`; `DATA_DIR = ROOT / "data"`; derive `DOCS_DIR`, `DOCUMENTS_FILE`, `CHUNKS_FILE`, `KB_DIR`.
   2. `SOURCES`: a dict per key with `label`, `repo`, `docs_path`, `url_base`, `exclude` (the openai_agents entry excludes `ja/`, `ko/`, `zh/`, `ref/`, `scripts/`).
   3. `TOPICS`: topic name to a list of keywords (lora, adapter, sft, dpo, handoff, guardrail).
   4. Numbers: `CHUNK_TOKENS=600`, `DENSE_TOP_K=15`, `BM25_TOP_K=15`, `RRF_K=60`, `FINAL_TOP_K=6`, `CONTEXT_TOKEN_BUDGET=4000`, `KB_COMMAND_LIMIT=8`, `KB_COMMAND_TIMEOUT=8`, `KB_MAX_OUTPUT_CHARS=12_000`, `MAX_MESSAGE_CHARS=2000`.

7. **Learner writes:**
   - [ ] `docs_config.py` with the paths, `EMBED_DIM`, `CHAT_MAX_TOKENS`.
   - [ ] `SOURCES` with the three entries, copied from the site's table (repo, folder, URL base, excludes).
   - [ ] `TOPICS` and the limits.

8. **Review checklist (tutor):**
   1. `SOURCES` has three keys in the site's order (peft, trl, openai_agents) (`docs_config.py:20-44`).
   2. Each `url_base` ends with `/` (`docs_config.py:24`, `33`, `42`).
   3. The openai_agents `exclude` list has the five folders (`docs_config.py:41`).
   4. `DOCUMENTS_FILE` and `CHUNKS_FILE` are under `DATA_DIR` (`docs_config.py:13-14`).
   5. `KB_MAX_OUTPUT_CHARS` is written as `12_000`, which is 12000.

9. **Common mistakes:**
   - A trailing slash missing from `url_base`: citations become `.../peftlora`. Spot: a `url_base` without `/`.
   - Source keys that differ between `SOURCES` and `TOPICS` or the tests. Spot: `"openai-agents"` with a dash.

10. **Verify:** from the learner folder, `python -c "import app.docs_config as c; print(list(c.SOURCES), c.CHUNK_TOKENS)"` prints `['peft', 'trl', 'openai_agents'] 600`.
11. **Known reference issues:** none in `docs_config.py`. The `DATA_DIR` ignore-rule gap is in S1.2.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is `RRF_K` 60 and not a tuned weight? Points: RRF uses ranks; 60 is the usual constant; no tuning needed (site Q3).
    2. What does `exclude` do for the openai_agents source? Points: skips translations, generated API stubs and build scripts when reading pages (`pipeline/corpus.py:31-32`).
    3. Where would a fourth source be added? Points: one entry in `SOURCES`, then rerun the pipeline; nothing else (site section 5).
    </details>
13. **Done when:** the import check prints the three keys and 600, and the learner can point to the one place a source is listed.

### Stage S1.2: Package folders, dependencies and the env example

1. **Goal:** the package folders exist with their `__init__.py` files, the dependency list is copied, and `.env.example` names the variables without any values.
2. **Files the learner creates or edits:** `app/__init__.py`, `app/pipeline/__init__.py`, `app/search/__init__.py`, `app/kbshell/__init__.py`, `app/agent/__init__.py`, `requirements.txt`, `.env.example`, and the ignore rules in `.gitignore`.
3. **Reference:** `code/requirements.txt:1-13`. `code/.env.example` (names only).
4. **Concepts to look up:** `python-dotenv` (`load_dotenv`), `.gitignore` patterns, the difference between `.env` (real values, never committed) and `.env.example` (names only).
5. **Concept questions before coding:**
   - Which folder is gitignored, and why are the pipeline outputs there?
   - What may `.env.example` hold, and what must it never hold?

   <details><summary>Answer key (tutor only)</summary>
   `data/` holds generated output, not code, so it belongs in the ignore list and never in git. `.env.example` holds names only; a real value there is a leaked credential (AGENTS.md secrets rule).
   </details>

6. **Pseudocode:**
   1. Create five empty `__init__.py` files: one for `app/` and one each for `pipeline/`, `search/`, `kbshell/` and `agent/`.
   2. Copy the reference dependency list into `requirements.txt`, including `langchain>=1.0`.
   3. Write `.env.example` with the variable names only, and no value after `=`.
   4. Add the generated `data/` folder to `.gitignore`.

7. **Learner writes:**
   - [ ] The five `__init__.py` files (`app` and the four subpackages).
   - [ ] `requirements.txt` (copy the reference list; it includes `langchain>=1.0`).
   - [ ] `.env.example` with names only.
   - [ ] A `.gitignore` line for `data/`.

8. **Review checklist (tutor):**
   1. Five `__init__.py` files exist: one under `app/` and four under its subpackages.
   2. `requirements.txt` includes `langchain>=1.0` (`code/requirements.txt`).
   3. `.env.example` has no value after any `=`.
   4. `data/` is ignored by git (`git check-ignore -v data/` prints a rule).
   5. No real `.env` value is in any file the learner staged.

9. **Common mistakes:**
   - Writing an API key into `.env.example`. Spot: any value after `=` that looks like a key.
   - Committing `.env` with real values. Spot: `.env` in `git status`.
   - Leaving `data/` out of `.gitignore`, so the generated corpus and KB get committed. Spot: `data/` in `git status`.

10. **Verify:** from the learner folder, `python -c "import app.pipeline, app.search, app.kbshell, app.agent"` runs with no error, and `env -i PATH="$PATH" python -c "import app.docs_config"` runs with no error in an empty environment.
11. **Known reference issues:** `DATA_DIR` is not in `.gitignore` at the repo level (the lead decides the ignore rules; `code/README.md` open items). The learner's `.gitignore` line closes this for the learner's copy.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is `.env.example` safe to commit? Points: it holds names only; the values stay in the untracked `.env`.
    2. What do the empty `__init__.py` files add? Points: each folder is a package, so `app.pipeline` and the other imports in later stages resolve.
    3. Why copy the reference requirements list instead of writing a new one? Points: the list matches the code the later stages call; a fresh list can miss a package.
    </details>
13. **Done when:** both import commands run without error, `git check-ignore` shows `data/` is ignored, and `.env.example` holds names only.

**Phase S1 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (the docs_config import check and the package import), *Read statically* (the SOURCES shape and the excludes), *Untested* (the gitignore rule on the learner's machine, and anything on the real site).

Four senior interview questions:
1. Why is a source one dict entry and not a branch in the pipeline code? <details><summary>Answer hint</summary>One source of truth: a fourth source is one entry plus a rerun, with no change to the pipeline code (site section 5).</details>
2. A teammate hard-codes the vector size in three modules. What breaks, and where does it show? <details><summary>Answer hint</summary>The embedder, the table column and the index all need 768. A mismatch fails at insert, far from the edit, so one constant (`EMBED_DIM`) is the fix (ADR-002).</details>
3. Why must the config import need no secrets? <details><summary>Answer hint</summary>Tests, tools and `--help` can import the package without a deployment. Values are read when used, so a missing variable fails at the call with a named error.</details>
4. What does a committed `.env.example` tell a reviewer, and what would make it a security problem? <details><summary>Answer hint</summary>It lists the names a deployment needs. A real value in it is a leaked credential, and it stays in git history even after the line is deleted.</details>

## Phase S2: Pipeline: clean, chunk, corpus (M1)

Delivers: cleaned pages, heading-aware chunks that never split a code block, and the two JSONL outputs. Done when: offline, no chunk splits a fence; every chunk has its page URL; `search_text` starts with the source label; an excluded folder is skipped.

### Stage S2.1: Cleaning, titles and public URLs

1. **Goal:** `pipeline/clean.py` removes noise outside code, finds the page title, and builds the public URL.
2. **Files the learner creates or edits:** `app/pipeline/clean.py`, `tests/test_clean.py` (the clean and URL cases from `tests/test_docs_chunking.py`).
3. **Reference:** `code/app/pipeline/clean.py:10-11` (HEADING_RE, NOISE_LINE_RE), `14-16` (`is_fence`), `19-41` (`clean_markdown`), `44-56` (`page_title`), `59-67` (`page_url`).
4. **Concepts to look up:** `re.compile`, `str.lstrip().startswith`, `str.splitlines`, `re.sub(r"\n{3,}", ...)`, `Path.stem`, `str.title`.
5. **Concept questions before coding:**
   - Why does cleaning track code fences, and what breaks if it does not?
   - Why does `page_url` treat openai_agents differently?
   - Why is the title the first H1 outside a fence?

   <details><summary>Answer key (tutor only)</summary>
   A `<div>` inside a code example is content, and a `# comment` inside a fence is not a title. Without fence tracking, cleaning deletes code and titles come from comments. The mkdocs site ends folder URLs with `/` and drops `index` (site section 4).
   </details>

6. **Pseudocode:**
   1. `is_fence(line)`: true when the stripped line starts with three backticks.
   2. `clean_markdown(text)`: walk the lines; toggle `in_fence` on fence lines and keep everything inside; skip whole comment blocks that start with `<!--` and end with `-->`; drop noise lines outside fences; join; collapse 3+ newlines.
   3. `page_title(text, path)`: first H1 outside fences, else the file stem with `_` and `-` turned to spaces, title case.
   4. `page_url(source, relative, url_base)`: strip `.md`/`.mdx`; for openai_agents strip a trailing `index` and end with `/`; for `index` return the base; else base plus slug.
7. **Learner writes:**
   - [ ] `is_fence`, `clean_markdown`, `page_title`, `page_url` with the regexes.
   - [ ] `tests/test_clean.py`: a licence comment and a `<Tip>` line are removed; a `<div>` inside a fence survives; a `# comment` inside a fence is not the title; the three URL conventions.
8. **Review checklist (tutor):**
   1. Fence state flips on every fence line (`clean.py:19-41`, the `in_fence` toggle).
   2. Lines inside a fence are appended before any other test (`clean.py:28-30`).
   3. A comment block that opens and closes on one line is skipped once (`clean.py:33-36`).
   4. `page_title` skips fenced lines (`clean.py:44-56`).
   5. `page_url` takes `url_base` as an argument; it does not read `SOURCES` (`clean.py:59`).
   6. Hugging Face `index.md` maps to the base URL (`clean.py:66-67`).
9. **Common mistakes:**
   - Noise regex applied inside fences: code examples lose their tags. Spot: a `<div>` missing from a chunk.
   - `rstrip("/")` on the URL instead of adding `/` for openai_agents. Spot: a URL without a trailing slash.
   - Taking the title from the first line of the file. Spot: a licence comment as the title.
10. **Verify:** `pytest tests/test_clean.py -q` (learner file). Expected: four tests green.
11. **Known reference issues:** `NOISE_LINE_RE` matches a whole line that looks like a tag, so a prose line that is only `<br>` is dropped. Accepted; the docs do not use that form.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is the title taken from the H1 and not from the file name? Points: the file name is a slug; the H1 is the human title the site shows.
    2. What does `page_url` return for `trl/index.md`? Points: the base `https://huggingface.co/docs/trl/`.
    3. Why do citations need public URLs and never `raw/` paths? Points: the learner clicks the URL; the local path is not a page (site section 6).
    </details>
13. **Done when:** the four cleaning tests pass and the learner can explain why fence tracking comes first.

### Stage S2.2: Heading-aware chunks and the two JSONL files

1. **Goal:** `pipeline/chunking.py` cuts pages into chunks of up to 600 tokens that never split a fence; `pipeline/corpus.py` writes `documents.jsonl` and `chunks.jsonl`.
2. **Files the learner creates or edits:** `app/pipeline/chunking.py`, `app/pipeline/corpus.py`, `tests/test_chunking.py`, `tests/test_corpus.py`.
3. **Reference (re-checked 27 Nov after the split):** `code/app/pipeline/chunking.py:18` (MIN_CHUNK_TOKENS), `21-25` (`Section`), `33-56` (`split_sections`, fence and H2 logic 41-54), `59-75` (`pack_sections`, merge 69-75), `78-96` (`chunk_page`, search_text line 93). `code/app/pipeline/packing.py:11-13` (`count_tokens`), `16-19` (`_flush`), `22-42` (`split_units`), `45-60` (`split_big`), `63-77` (`pack_units`). `code/app/pipeline/corpus.py:18-43` (`read_documents`), `46-51` (`chunk_documents`), `54-60` (`count_pages`), `63-67` (`_write_jsonl`), `70-81` (`build_corpus`).
4. **Concepts to look up:** `@dataclass(frozen=True)`, `str.splitlines`, `enumerate`, `zip`, `json.dumps(ensure_ascii=False)`, `Path.rglob`, `Path.relative_to`, `as_posix`.
5. **Concept questions before coding:**
   - Why is a fenced block one unit, even when it is bigger than 600 tokens?
   - Why does `search_text` repeat the label, title and heading?
   - Why do the outputs get overwritten, not appended?

   <details><summary>Answer key (tutor only)</summary>
   A half-cut fence makes both halves useless, and the model gets invalid code (site section 4). The embedding and BM25 need the context words, which the body does not hold on its own (site section 4, "contextual header"). Re-running must not duplicate rows, so each run writes the whole file again (site section 6).
   </details>

6. **Pseudocode:**
   1. `split_sections(markdown)`: walk the lines, toggling `in_fence`; an H2+ line outside a fence starts a section; keep the heading path in a stack.
   2. `split_units(text)` in `packing.py`: a fenced block is one unit; prose splits at blank lines.
   3. `split_big(units, target)` in `packing.py`: cut a prose unit over the target at line boundaries; never cut a code unit.
   4. `pack_units(units, target)` in `packing.py`: add units while the total fits; start a new chunk otherwise.
   5. `pack_sections(sections, target)`: pack per section, then merge neighbouring pieces while they fit; keep the first heading.
   6. `chunk_page(doc, markdown)`: one row per chunk with `chunk_id`, `doc_id`, `source`, `title`, `url`, `heading`, `text`, `search_text`, `tokens`; skip chunks under 15 tokens.
   7. `read_documents(docs_root, sources)`: for each source, read `.md` and `.mdx` files in sorted order, skip excluded prefixes and empty pages, build the document dict.
   8. `build_corpus()`: read, chunk, write both files (overwrite).
7. **Learner writes:**
   - [ ] `Section`, `split_sections`, `count_tokens`, and the packing helpers.
   - [ ] `chunk_page` returning the row shape above.
   - [ ] `read_documents`, `chunk_documents`, `build_corpus`, `count_pages`.
   - [ ] `tests/test_chunking.py`: a long code block stays whole; each chunk has an even number of fences; a `#` comment inside a fence is not a heading; `search_text` starts with the label.
   - [ ] `tests/test_corpus.py`: `build_corpus` on a tmp folder with two pages writes two documents and at least two chunks; a second run gives the same counts.
8. **Review checklist (tutor):**
   1. The fence toggle runs before the heading test (`chunking.py:41-42`, then the heading test at 45).
   2. `split_units` closes a fence block as one unit (`packing.py:28-34`).
   3. `split_big` never cuts a unit that starts with a fence (`packing.py:49`).
   4. Merged chunks keep the first piece's heading (`chunking.py:69-75`).
   5. `search_text` joins the label, title and heading with `" > "` and skips empty parts (`chunking.py:93`).
   6. `build_corpus` overwrites both files (`corpus.py:70-81`).
9. **Common mistakes:**
   - Splitting on every `#` line, not H2+: the H1 title becomes a section. Spot: a section named after the page title.
   - Counting tokens after merging, not before: a merged chunk goes over 600. Spot: `count_tokens` on the merged text only.
   - Forgetting `ensure_ascii=False`: non-ASCII characters are escaped and hard to read. Spot: `json.dumps` in `_write_jsonl`.
10. **Verify:** `pytest tests/test_chunking.py tests/test_corpus.py -q`. Hand check: run `build_corpus` on `tests/fixtures/docs` with a tmp output folder and open `chunks.jsonl`: each line has a `url` and an even count of "```".
11. **Known reference issues:** closed in the 27 Nov open-items pass. The chunker is split: `chunking.py` (96 lines) and `packing.py` (77 lines), both under 150. `count_tokens` is still an estimate; the real token count differs for code.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why can a chunk be bigger than 600 tokens? Points: a code block is never cut; the target is a goal, not a limit for code (`packing.py:45-60`).
    2. What does the merge step save? Points: short sections become one chunk, so the index holds fewer small pieces (`chunking.py:69-75`).
    3. Why are chunks under 15 tokens dropped? Points: a lone heading gives no answer text (`chunking.py:18`, `78-96`).
    </details>
13. **Done when:** the chunking and corpus tests pass, and the learner can show one chunk whose text holds a whole code block.

**Phase S2 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (the clean, chunk and corpus tests), *Read statically* (the fence logic), *Untested* (the real docs pull, the real token counts).

Four senior interview questions:
1. Why does a code block never get split, even at the cost of a chunk over the target? <details><summary>Answer hint</summary>half a code example is useless to the model and to the learner; the target is a budget, not a rule for code (site section 4).</details>
2. The embedding and BM25 both see `search_text`. What goes wrong if you embed only `text`? <details><summary>Answer hint</summary>a chunk that says "set it to 16" has no context words; the header puts "LoRA" and "rank" in the indexed text (site section 4).</details>
3. Re-running the pipeline is required to be safe. What does your corpus step do on the second run? <details><summary>Answer hint</summary>it overwrites both files, so no row is duplicated and no manual cleanup is needed (site section 6).</details>
4. A reviewer asks why the H1 title is not a section. <details><summary>Answer hint</summary>the H1 is the page title; sections come from H2 and deeper, so the heading path reads "LoRA > Usage", not "LoRA > LoRA".</details>

## Phase S3: Knowledge base and wiki (M2)

Delivers: `raw/` pages with frontmatter, `generated/` indexes with real line numbers, `wiki/` navigation pages. Done when: raw files and frontmatter exist; `symbols.tsv` lists `merge_and_unload`; heading line numbers match the raw file; the wiki index names every source; a rebuild removes stale files.

### Stage S3.1: raw/ and generated/

1. **Goal:** `pipeline/kb.py` writes the raw pages and the three generated indexes, from scratch on every run.
2. **Files the learner creates or edits:** `app/pipeline/kb.py`, `tests/test_kb.py`.
3. **Reference:** `code/app/pipeline/kb.py:19-20` (SYMBOL_RE, DEF_RE), `23-27` (`is_symbol`), `30-38` (`frontmatter`), `41-54` (`outline`, heading line numbers), `57-71` (`extract_symbols`), `74-77` (`_write_jsonl`), `80-110` (`build_kb`; rmtree 82-83, raw write 88-91, rows 92-108, index writes 105-108).
4. **Concepts to look up:** `shutil.rmtree`, `json.dumps` for YAML-safe titles, `enumerate(start=1)` for line numbers, `set` of tuples and `sorted`, `str.join` with `\t`.
5. **Concept questions before coding:**
   - Why is the KB rebuilt from scratch and not updated in place?
   - Why must `headings.jsonl` line numbers match the raw file, not the source page?
   - Why does `symbols.tsv` store `name<TAB>path`?

   <details><summary>Answer key (tutor only)</summary>
   A rebuild that deletes stale pages keeps the KB equal to the documents, with no manual cleanup (site section 6). The agent runs `sed -n START,ENDp` on the raw file, so the numbers must match that file, frontmatter included (`kb.py:80-110`). Tab-separated lines are what `grep -n` prints and the agent reads.
   </details>

6. **Pseudocode:**
   1. `frontmatter(doc)`: lines `---`, `title` (JSON-quoted), `url`, `source`, `doc_id`, `---`.
   2. `outline(raw_text)`: enumerate lines from 1; skip fences; collect `(line, heading)` for H2+.
   3. `extract_symbols(raw_text)`: inside a fence, collect `class X` and `def x` names; outside, collect backticked identifiers that `is_symbol` accepts.
   4. `build_kb(documents, kb_dir)`: `rmtree` the folder if present; write each page to `raw/docs/<doc_id>.md`; collect headings and symbols; write `corpus_manifest.jsonl`, `headings.jsonl` and `symbols.tsv`; return counts.
7. **Learner writes:**
   - [ ] `is_symbol`, `frontmatter`, `outline`, `extract_symbols`, `build_kb`.
   - [ ] `tests/test_kb.py`: raw file has `url:` in the frontmatter; `symbols.tsv` has `merge_and_unload<TAB>raw/...`; a heading's line number points at its `## ` line; a stale file is gone after a rebuild.
8. **Review checklist (tutor):**
   1. `build_kb` removes the old folder first (`kb.py:82-83`).
   2. Headings come from `raw_text`, which includes frontmatter (`kb.py:95`), so the line numbers match `sed` (`kb.py:41-54`).
   3. `symbols` is a set of pairs, sorted on write (`kb.py:106`).
   4. `title` is written with `json.dumps`, so a quote in a title cannot break the frontmatter (`kb.py:32`).
   5. `extract_symbols` skips fenced prose and reads `def`/`class` only inside fences (`kb.py:57-71`).
9. **Common mistakes:**
   - Line numbers from the page text, not the raw file: `sed` lands on the wrong line. Spot: `outline(doc["text"])` instead of `outline(raw_text)`.
   - Writing `symbols.tsv` with spaces: `grep` output has no tab to split on. Spot: `" "` in the join.
   - Forgetting `mkdir(parents=True)` for nested raw folders. Spot: a `FileNotFoundError` on the first page.
10. **Verify:** `pytest tests/test_kb.py -q`. Hand check: open `generated/headings.jsonl` and `sed -n` the line it names; the line is the heading.
11. **Known reference issues:** none in `kb.py`. `is_symbol` accepts CamelCase and snake_case names, so a backticked `Agent` counts, and a backticked word such as `Usage` does too. Accepted; the symbol index is for exact lookups.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is `corpus_manifest.jsonl` keyed by `path`? Points: the agent reads a path from `sed`; the manifest turns it into a title and URL (`tools.py:25-31`).
    2. What does `rmtree` protect against? Points: a stale page from a removed source staying in the KB.
    3. Why is `wiki/` not in `build_kb`? Points: `wiki.py` writes it, with an LLM call; the KB builder has no model dependency.
    </details>
13. **Done when:** the KB tests pass and the learner can open a heading with `sed -n` and see it on the line the index names.

### Stage S3.2: The wiki start page and topic pages

1. **Goal:** `pipeline/wiki.py` writes `wiki/index.md`, one LLM overview per source, and topic pages. The LLM is passed in, so tests use a fake.
2. **Files the learner creates or edits:** `app/pipeline/wiki.py`, `tests/test_wiki.py`.
3. **Reference:** `code/app/pipeline/wiki.py:11` (TOPIC_LIMIT), `14-19` (`message_text`), `22-28` (`source_prompt`), `31-39` (`_topic_pages`), `42-79` (`write_wiki`; frameworks 47-55, topics 57-65, index 67-78).
4. **Concepts to look up:** `llm.invoke(prompt)` on a LangChain chat model, `message.content` as a string or list, `str.count` for scoring, `sorted(key=...)`.
5. **Concept questions before coding:**
   - Why is the wiki never cited?
   - Why is the model passed in as an argument?
   - Why does `source_prompt` list titles and not whole pages?

   <details><summary>Answer key (tutor only)</summary>
   The wiki is a map for the agent to read first; its paths are local, so the agent must cite the URL in the page's frontmatter instead (site section 6). Passing the model in lets tests use `FakeListChatModel` (`tests/test_kb_build.py`). Titles keep the prompt small and show the model what exists, without asking it to invent facts.
   </details>

6. **Pseudocode:**
   1. `message_text(message)`: return `content` if it is a string; else join the text blocks.
   2. `source_prompt(label, docs)`: a short instruction, the first 60 titles, and "no links, no citations".
   3. `_topic_pages(documents, keywords)`: count keyword hits in title plus text; keep the best `TOPIC_LIMIT`.
   4. `write_wiki(documents, llm, kb_dir, sources)`: for each source write `frameworks/<key>.md` with the LLM overview and page list; for each topic write `topics/<topic>.md`; write `index.md` with sources, topics and the three `grep` lookups.
7. **Learner writes:**
   - [ ] `message_text`, `source_prompt`, `_topic_pages`, `write_wiki`.
   - [ ] `tests/test_wiki.py`: a fake LLM returns one sentence; `wiki/index.md` names every source; `wiki/topics/lora-adapters.md` exists; no file under `wiki/` holds a `raw/` link that a learner would cite as the answer (check the wording).
8. **Review checklist (tutor):**
   1. Each source's overview is one `llm.invoke` call (`wiki.py:48-50`).
   2. The page lists use `raw/docs/<doc_id>.md` paths, labelled as navigation (`wiki.py:51`).
   3. `index.md` says never to cite the raw path (`wiki.py:72`).
   4. Topic keyword matching is case-insensitive (`wiki.py:35`).
   5. `write_wiki` returns the page count, not the chunk count (`wiki.py:79`).
9. **Common mistakes:**
   - Calling the model once per page: the cost grows with the corpus. Spot: `invoke` inside the page loop.
   - Passing full page text to the overview prompt: slow and expensive. Spot: `doc["text"]` in `source_prompt`.
   - Reading `message.content` as a string only. Spot: a crash when the model returns blocks.
10. **Verify:** `pytest tests/test_wiki.py -q`. Expected: green with a fake LLM and no network.
11. **Known reference issues:** the topic page keywords are a rough match on substrings (`lora` also matches a word like "lorem"). Accepted for the fictional fixture; check the real list in S8.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does the agent read `wiki/index.md` first for a broad question? Points: one short map instead of a grep over the whole KB (prompt, `KB_RULES`).
    2. Why is the wiki not a citation source? Points: local paths are not pages; the frontmatter URL is.
    3. What does a fake LLM prove here, and what does it not? Points: the file layout and the calls; not the quality of the overview.
    </details>
13. **Done when:** the wiki tests pass and the learner can name the three files the index points to.

**Phase S3 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (KB and wiki tests), *Read statically* (line-number logic), *Untested* (the real overview quality, the real topic lists).

Four senior interview questions:
1. A line number in `headings.jsonl` is off by the frontmatter height. Where does the bug sit, and what test catches it? <details><summary>Answer hint</summary>`outline` must run on `raw_text`; `test_kb.py` checks one heading's line.</details>
2. Why is a KB rebuilt from scratch instead of patched? <details><summary>Answer hint</summary>a patched KB keeps pages whose source was removed; a rebuild equals the documents (site section 6).</details>
3. What does the wiki add that the symbol index does not? <details><summary>Answer hint</summary>a map of topics and sources for broad questions; the symbol index answers exact names.</details>
4. The symbol index keeps `Agent` and `Usage` both. Is that a bug? <details><summary>Answer hint</summary>it is noise, but harmless: exact lookups return a few extra lines, and the output cap limits the damage.</details>

## Phase S4: Index and hybrid retrieval (M3, offline part)

Delivers: embeddings and upserts with stale-row deletion, BM25, RRF, the source filter, the token budget, and the pgvector adapter (written, not run). Done when: offline, RRF order matches the formula; the filter applies before ranking; the budget skips a passage that does not fit; a BM25-only hit reaches the top 6 when vectors miss it; the top 6 holds the right page for all 10 fictional queries; a rerun leaves one row per chunk.

### Stage S4.1: The index: embed, upsert, delete stale

1. **Goal:** `search/doc_index.py` (row shape, protocol, in-memory index) and `pipeline/index.py` (batches, upsert, delete missing).
2. **Files the learner creates or edits:** `app/search/doc_index.py`, `app/pipeline/index.py`, `tests/test_index.py`.
3. **Reference:** `code/app/search/doc_index.py:14-22` (`IndexRow`), `25-32` (`DocIndex`), `35-56` (`MemoryDocIndex`; dense filters sources first 51-52). `code/app/pipeline/index.py:13` (BATCH_SIZE), `16-17` (`DocEmbedder`), `20-44` (`index_chunks`; batch 25-26, embed 27, upsert 28-41, delete 43). `code/app/retrieval/store.py:40-45` (`cosine`, reused).
4. **Concepts to look up:** `typing.Protocol`, `dataclass(frozen=True)`, `field(default_factory=list)`, `zip(strict=True)`, `range(0, n, step)`, set difference.
5. **Concept questions before coding:**
   - Why is the embedder passed in, and what must be true of it at query time?
   - Why does `index_chunks` delete rows at the end and not before the upserts?
   - Why does `MemoryDocIndex.dense` filter before it sorts?

   <details><summary>Answer key (tutor only)</summary>
   The same model must embed chunks and queries, or the vectors live in different spaces (site section 6). Deleting after the upserts means a failure mid-run leaves the old rows, not an empty index. Filtering after the sort lets other sources take the limit (`doc_index.py:50-53`).
   </details>

6. **Pseudocode:**
   1. `IndexRow`: frozen dataclass; fields `chunk_id`, `source`, `title`, `url`, `heading`, `text`, `search_text`, `embedding`.
   2. `DocIndex`: protocol with `upsert`, `delete_missing`, `dense`, `all_rows`.
   3. `MemoryDocIndex`: a dict by `chunk_id`; `dense` keeps rows whose source is in the set, sorts by `cosine`, slices.
   4. `index_chunks(chunks, embedder, index)`: for each batch of 100, embed the `search_text` list, build rows with `zip(strict=True)`, upsert; then `delete_missing` with all chunk ids; return the count.
7. **Learner writes:**
   - [ ] `IndexRow`, `DocIndex`, `MemoryDocIndex`.
   - [ ] `index_chunks` with the batch loop and the delete.
   - [ ] `tests/test_index.py`: two runs give one row per chunk; removing a chunk then rerunning leaves one fewer row; `dense` returns only the selected source.
8. **Review checklist (tutor):**
   1. Embedding uses `search_text`, not `text` (`index.py:27`).
   2. `zip(batch, vectors, strict=True)` (`index.py:37`) catches a length mismatch.
   3. `delete_missing` gets the full chunk id set (`index.py:43`).
   4. `dense` filters on `source` before sorting (`doc_index.py:51-52`).
   5. `IndexRow.embedding` defaults to an empty list (`doc_index.py:22`).
9. **Common mistakes:**
   - Embedding `text` at index time and `search_text` at query time: the spaces differ. Spot: two different fields in the two calls.
   - Calling `delete_missing` with only the new batch: all other rows are deleted. Spot: a set built inside the loop.
   - Upserting one chunk per call: slow and expensive. Spot: `embed_documents` with one string.
10. **Verify:** `pytest tests/test_index.py -q`. Expected: green.
11. **Known reference issues:** `MemoryDocIndex` is for tests; the Postgres version is S4.3's `pg_docs.py` (written, not run).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why batch 100 texts per embedding call? Points: fewer round trips; the same cost per token.
    2. What is the difference between upsert and delete_missing? Points: upsert adds and updates; delete removes rows of pages that no longer exist.
    3. What does rerunning the index cost? Points: every chunk is embedded again; a cache by hash would avoid that (not built; a later step).
    </details>
13. **Done when:** the index tests pass and the learner can explain why the delete runs last.

### Stage S4.2: BM25, RRF, the source filter, the budget and the retriever

1. **Goal:** `search/bm25.py`, `search/fusion.py` and `search/retrieve.py` return the passages the agent reads, with title, URL, `found_by` and a token budget.
2. **Files the learner creates or edits:** `app/search/bm25.py`, `app/search/fusion.py`, `app/search/retrieve.py`, `tests/test_retrieval.py`.
3. **Reference:** `code/app/search/bm25.py:11-13` (TOKEN_RE, K1, B), `16-17` (`tokenize`), `20-53` (`Bm25Index`; `ranked` at 37-53, source filter 42-43, score 44-50). `code/app/search/fusion.py:10-16` (`rrf`), `19-34` (`apply_budget`). `code/app/search/retrieve.py:17-18` (`QueryEmbedder`), `21-59` (`DocRetriever`; `search` 34-59, dense 36-37, bm25 38, rrf 39, budget 58-59).
4. **Concepts to look up:** BM25 (`idf`, `k1`, `b`, average length), `collections.Counter`, `math.log`, RRF `1/(k + rank)`, `enumerate(start=1)`, `dict.get`, `sorted(..., reverse=True)`.
5. **Concept questions before coding:**
   - Why does BM25 keep `lora_alpha` as one token?
   - Why do RRF scores need no normalisation?
   - Why does `apply_budget` skip a passage and keep going?

   <details><summary>Answer key (tutor only)</summary>
   Exact names are what the learner searches for, and splitting on underscores would match `lora` and `alpha` separately (site section 2). RRF uses positions, so BM25 scores and cosine scores never meet (ADR-006). A long passage must not block a shorter one that fits, so the loop skips, not stops (`fusion.py:19-34`).
   </details>

6. **Pseudocode:**
   1. `tokenize(text)`: lowercase; find `[a-z0-9_]+`.
   2. `Bm25Index(docs)`: build the term counts per chunk, the document lengths, the average length and the document frequency per term.
   3. `ranked(query, sources, limit)`: skip chunks whose source is not selected; score each query term with `idf * tf * (k1+1) / (tf + k1*(1-b+b*len/avg))`; keep positive scores; sort; slice.
   4. `rrf(lists, k)`: add `1/(k+rank)` per list the id appears in.
   5. `apply_budget(passages, budget, max)`: walk in rank order; skip any passage that does not fit; stop at `max`.
   6. `DocRetriever.search(query, sources)`: embed the query; dense top 15 with the filter; BM25 top 15 with the filter; RRF; passages with `found_by`; budget; renumber the ranks.
7. **Learner writes:**
   - [ ] `tokenize`, `Bm25Index` with `ranked`.
   - [ ] `rrf` and `apply_budget`.
   - [ ] `DocRetriever` with `search`.
   - [ ] `tests/test_retrieval.py`: the 1/62 + 1/61 example; the source filter; the 3000, 1500, 800 budget example keeps 3000 and 800; the BM25 rescue case with twenty chunks near the query vector and one far target; `merge_and_unload` stays one token; hit@6 for the 10 queries in `tests/fixtures/docs/eval_docs.json`.
8. **Review checklist (tutor):**
   1. The source check comes before the score (`bm25.py:42-43`).
   2. Each term is counted once per query (`bm25.py:40`).
   3. `avg` is zero-safe when the index is empty (`bm25.py:46`).
   4. `rrf` uses `enumerate(..., start=1)` (`fusion.py:14`).
   5. `apply_budget` continues past a passage that does not fit (`fusion.py:28-29`).
   6. `DocRetriever.search` passes the same `allowed` set to dense and BM25 (`retrieve.py:35-38`).
9. **Common mistakes:**
   - Starting rank at 0: the top hit gets 1/60, and the numbers stop matching the formula. Spot: `start=0`.
   - Applying the budget before the RRF sort. Spot: `apply_budget` on the unsorted list.
   - Filtering the top 15 after BM25 instead of before: unselected sources take slots. Spot: a filter after `[:limit]`.
10. **Verify:** `pytest tests/test_retrieval.py -q`. Expected: green. The hit@6 test is weak on fictional pages; say so in the report.
11. **Known reference issues:** the hit@6 test passes trivially on a small fixture; the real check is S9. Stemming is off on purpose, so "loras" does not match "lora".
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What is the RRF score for a chunk at rank 1 in BM25 and rank 3 in vector search? Points: 1/61 + 1/63, about 0.0323.
    2. Why does the BM25 rescue test put the target far from the query vector? Points: so the dense list cannot find it, and only BM25 can.
    3. Where would a reranker go? Points: between the `rrf` call and `apply_budget` inside `DocRetriever.search` (site stretch goal; `retrieve.py:39-58`).
    </details>
13. **Done when:** the retrieval tests pass and the learner can show the BM25 rescue on paper.

### Stage S4.3: The pgvector adapter (written, not run)

1. **Goal:** `search/pg_docs.py` stores chunks in `doc_chunks` and answers the dense query with the source filter in SQL.
2. **Files the learner creates or edits:** `app/search/pg_docs.py`, `tests/test_pg_docs_offline.py` (offline checks only).
3. **Reference:** `code/app/search/pg_docs.py:12` (`_COLUMNS`), `15-16` (`_vector_literal`), `19-29` (`_row`), `32-36` (`__init__`, dim check), `39-56` (`ensure_schema`), `58-86` (`upsert`), `88-97` (`delete_missing`, the empty-keep branch 92-94), `99-110` (`dense`, filter in WHERE 103), `112-115` (`all_rows`).
4. **Concepts to look up:** SQLAlchemy `text()`, `engine.begin()` for writes and `engine.connect()` for reads, `= ANY(:sources)`, `CAST(:vec AS vector)`, `<=>` cosine distance, `ON CONFLICT ... DO UPDATE`, `CREATE EXTENSION IF NOT EXISTS vector`.
5. **Concept questions before coding:**
   - Why is the source filter in `WHERE`, not in Python?
   - Why does `delete_missing` need a branch for an empty set?
   - What does `CAST` add to a Python list passed as the vector?

   <details><summary>Answer key (tutor only)</summary>
   `WHERE` runs before `ORDER BY` and `LIMIT`, so other sources cannot take the limit (same rule as S4.1). An empty `NOT (chunk_id = ANY(...))` would delete nothing in some drivers, so the empty case is explicit (`pg_docs.py:88-95`). `CAST` tells PostgreSQL the literal is a `vector`.
   </details>

6. **Pseudocode:**
   1. `_vector_literal(vector)`: "[" + comma-joined floats + "]".
   2. `PgDocIndex(engine, dim)`: reject dim <= 0.
   3. `ensure_schema()`: in one `begin()`, create the extension, the table with `vector(dim)`, and an index on `source`.
   4. `upsert(rows)`: an `INSERT ... ON CONFLICT (chunk_id) DO UPDATE` with the executemany list.
   5. `delete_missing(keep)`: delete all if `keep` is empty; else delete where the id is not in `keep`.
   6. `dense(vector, sources, limit)`: return [] for no sources; `WHERE source = ANY(:sources) ORDER BY embedding <=> CAST(:vec AS vector) LIMIT :limit`.
   7. `all_rows()`: every row ordered by id, for the BM25 index.
7. **Learner writes:**
   - [ ] `PgDocIndex` with the six methods.
   - [ ] `tests/test_pg_docs_offline.py`: `PgDocIndex(None, 0)` raises `ValueError`; `_vector_literal([1.0, 2.5])` gives `[1.0,2.5]`; the dense SQL text contains `WHERE source = ANY`.
8. **Review checklist (tutor):**
   1. `dense` filters in `WHERE` before `ORDER BY` (`pg_docs.py:103`).
   2. `dense` returns [] for an empty source set without a query (`pg_docs.py:100-101`).
   3. `delete_missing` handles the empty set (`pg_docs.py:92-94`).
   4. `all_rows` leaves `embedding` empty; the retriever does not need it (`pg_docs.py:24-28`).
   5. `ensure_schema` creates the extension first (`pg_docs.py:41`).
9. **Common mistakes:**
   - No `CAST` on the vector parameter: the query fails with a type error. Spot: `:vec` without `CAST`.
   - Ranking, then filtering the top rows in Python. Spot: a Python filter after `fetchall`.
   - Reading with `begin()` where `connect()` is right. Spot: read methods.
10. **Verify:** offline: `pytest tests/test_pg_docs_offline.py -q`. Live (S8): `EXPLAIN` of the dense query shows the source condition. Do not run live yet.
11. **Known reference issues:** nothing has run against PostgreSQL. `pg_docs.py` is 115 lines; the `delete_missing` empty branch is untested.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is keyword search not in pgvector here? Points: BM25 runs in memory (ADR-006); the table holds vectors and display fields.
    2. What does `ON CONFLICT` do on a rerun? Points: updates the row in place, so no duplicates.
    3. Why does `dense` take a set of sources? Points: the filter is a membership test in SQL.
    </details>
13. **Done when:** the offline checks pass and the learner can point to the source filter in the SQL.

**Phase S4 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (index, retrieval and offline pg checks), *Read statically* (the SQL), *Untested* (live pgvector, hit@6 on the real corpus, BM25 on the real corpus).

Four senior interview questions:
1. A query for "lora_alpha" returns a page about training loops. Where do you look first? <details><summary>Answer hint</summary>BM25 tokens and the search_text header; then the filter (sources selected); then RRF positions (S4.2).</details>
2. Why does the filter run before the top-N cut in both lists? <details><summary>Answer hint</summary>unselected sources would take the slots and the learner's choice would be silently lost.</details>
3. Why do RRF and not a weighted sum of scores? <details><summary>Answer hint</summary>no normalisation, no tuning; ranks only (ADR-006).</details>
4. The index is rebuilt on every deploy. What does that cost, and what would you change? <details><summary>Answer hint</summary>a full re-embed each time; a content hash per chunk would let you skip unchanged chunks (not built).</details>

## Phase S5: KB shell (M4)

Delivers: a guard that validates one command and a runner with `shell=False`, a timeout and an output cap. Done when: offline, each allowed form validates; each of the 18 attack forms returns exit 2 with `error:` and the allowed form; `subprocess.run` gets `shell=False` and `timeout=8`; long output is capped; a timeout is reported.

### Stage S5.1: The guard: allow-list, options and path jail

1. **Goal:** `kbshell/guard.py` accepts one command and returns the argument list and the raw pages it reads, or refuses with the allowed forms.
2. **Files the learner creates or edits:** `app/kbshell/options.py` (error, usage, option parsing, path jail), `app/kbshell/guard.py` (handlers and `validate`), `tests/test_kb_shell.py` (the attack and allowed-form lists). `tests/test_module_split.py` checks the public names after the split.
3. **Reference (re-checked 27 Nov after the split):** `code/app/kbshell/options.py:9-15` (`USAGE`), `16-22` (`FLAGS`, `VALUE_OPTIONS`), `25-26` (`GuardError`), `29-30` (`reject`), `33-40` (`jail_path`; leading `/` or `~` at 35, resolve check 38), `43-64` (`split_options`; `--` at 50, flag test 54, `-m` digit test 57). `code/app/kbshell/guard.py:24` (`FORBIDDEN_CHARS`), `25` (`PROGRAMS`), `26` (`FIND_OPTIONS`), `27-28` (`SED_RANGE`, `SED_MAX_LINES`), `31-44` (`_search`; broad check 37-38, grep stdin rule 40-42), `47-70` (`_find`; directory rule 68-69), `73-75` (`_ls`), `78-88` (`_sed`), `90-98` (`_head`), `100-104` (`_cat`), `107-111` (`_wc`), `114-124` (`HANDLERS`), `126-136` (`validate`; forbidden characters 130, shlex 132, PROGRAMS 134).
4. **Concepts to look up:** `shlex.split`, `Path.resolve()`, `Path.is_relative_to` (3.9+), `re.fullmatch`, `str.isdigit`, `dict` of handler functions, `lambda` in a dict.
5. **Concept questions before coding:**
   - Why is the forbidden-character check before `shlex`?
   - Why does `jail_path` call `resolve()` on both sides?
   - Why does a broad search need `-m` even when the pattern is short?

   <details><summary>Answer key (tutor only)</summary>
   Characters like `|` and `;` are refused before any parsing, so no later step can be tricked into them (`guard.py:130`). Both sides resolve so symlinks and `..` compare on real paths (`options.py:33-40`). A broad search with no `-m` can return thousands of lines from `raw/`; the cap stops the output, `-m` stops the search (site section 4).
   </details>

6. **Pseudocode:**
   1. `validate(command, kb_root)`: refuse an empty command; refuse any forbidden character; `shlex.split`; refuse a program not in the list; dispatch to the handler.
   2. `jail_path(path, kb_root)`: refuse a leading `/` or `~`; resolve `kb_root / path`; refuse if it is not inside the resolved root.
   3. `split_options(program, args)`: stop at `--`; accept flags from the program's list; accept value options with the next word (check `-m` is a number); refuse anything else.
   4. `_search`: a pattern is required; paths are jailed; no path or a folder path is broad, and broad needs `-m`; grep gets `-r` and `.` when no path is given.
   5. `_find`: start path is jailed; only the five options with valid values; a folder start needs `-maxdepth`.
   6. `_sed`: exactly `-n RANGE FILE`; the range is `N,Mp` with M at least N and at most 400 lines.
   7. `_head`, `_cat`, `_wc`, `_ls`: the rules in `USAGE`.
7. **Learner writes:**
   - [ ] `validate`, `jail_path`, `split_options`, `_search`, `_find`, `_sed`, `_head`, `_cat`, `_wc`, `_ls`, and the `HANDLERS` dict.
   - [ ] `tests/test_kb_shell.py`: an allowed form returns an argv starting with the program; `sed -i` raises `GuardError` naming `sed -n START,ENDp FILE`; `../../.env` raises; `rg LoraConfig raw/docs` raises for the missing `-m`. (Real file in this repo; the older name `test_kb_guard.py` is not used.)
8. **Review checklist (tutor):**
   1. The forbidden-character test is first (`guard.py:130`).
   2. `jail_path` refuses `/` and `~` before any resolve (`options.py:35`, then 38).
   3. `split_options` refuses an option not on the program's list (`options.py:54-62`).
   4. `_search` uses `broad` before `-m` (`guard.py:37-38`).
   5. `_find` refuses a folder start with no `-maxdepth` (`guard.py:68-69`).
   6. `validate` passes the program name through `PROGRAMS` before the handler (`guard.py:134-136`).
9. **Common mistakes:**
   - Checking the forbidden characters after `shlex` splits them: `$(` is in one token. Spot: the check moved below the split.
   - Using `startswith(kb_root)` as the jail: `/data/kb-evil` passes. Spot: a string prefix test.
   - Allowing `grep` without a path: it reads stdin and hangs until the timeout. Spot: `paths` empty and no `"."`.
10. **Verify:** `pytest tests/test_kb_guard.py -q`. Expected: green. No program runs in these tests.
11. **Known reference issues:** closed in the 27 Nov open-items pass. The guard is split: `options.py` (66 lines) and `guard.py` (137 lines), both under 150. `-g` (rg glob) is allowed but not tested.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is `sed -i` refused by the shape check, not by a list of bad options? Points: `_sed` accepts exactly one form; anything else fails the shape (`guard.py:78-88`).
    2. What does `resolve()` do to `raw/../../etc`? Points: it resolves to a path outside the root, so the jail refuses it.
    3. Why is `--` special? Points: after it, every word is a pattern or a path, so `--pre` as a pattern is harmless.
    </details>
13. **Done when:** the guard tests pass and the learner can explain one refusal in their own words.

### Stage S5.2: The runner and the attack list

1. **Goal:** `kbshell/run.py` runs a validated command with `shell=False`, a timeout, an output cap, and returns the raw pages read. Refusals return exit code 2 and an `error:` line.
2. **Files the learner creates or edits:** `app/kbshell/run.py`, `tests/test_kb_shell.py`.
3. **Reference:** `code/app/kbshell/run.py:16-21` (`KbResult`), `23-62` (`execute_command`; refusal 29-32, subprocess 34-42, FileNotFound 43-49, Timeout 50-55, output cap 59-60, read paths 61-62). `code/tests/test_kb_shell.py:1-120` (fixture 17-25, allowed list 28-39, attack list 46-65, shell and timeout spies 96-108).
4. **Concepts to look up:** `subprocess.run(argv, shell=False, capture_output=True, text=True, timeout=...)`, `subprocess.TimeoutExpired`, `FileNotFoundError`, `monkeypatch.setattr`, `pytest.mark.parametrize`.
5. **Concept questions before coding:**
   - Why return an error result instead of raising for a refused command?
   - What does `shell=False` change about `$(whoami)`?
   - Why cap the output at a number of characters, not lines?

   <details><summary>Answer key (tutor only)</summary>
   The model reads the result as a tool message and fixes its command; an exception would stop the run (site section 4, the hint on the error message). With `shell=False`, `$(whoami)` is a literal string; the guard refuses it anyway. Characters bound the context, and one long line can be large (`run.py:58-60`).
   </details>

6. **Pseudocode:**
   1. `execute_command(command, kb_root, timeout, max_chars)`: call `validate`; on `ValueError` return exit 2 with the message.
   2. Run `subprocess.run(argv, cwd=kb_root, capture_output=True, text=True, timeout=timeout, shell=False)`.
   3. On `FileNotFoundError` return exit 127 with the grep hint; on `TimeoutExpired` return exit 124.
   4. Join stdout and stderr; treat exit 1 with no output as "(no matches)"; cap the length.
   5. Return `KbResult` with the raw `read_paths` only.
7. **Learner writes:**
   - [ ] `KbResult` and `execute_command`.
   - [ ] `tests/test_kb_shell.py` with: the eighteen attack forms (exit 2, `error:` and `$ command` first line); the allowed forms run with `ls`, `cat`, `sed`, `head`, `wc`, `grep`; a spy proves `shell=False` and `timeout=8`; a monkeypatched timeout gives exit 124; a 5,000-word file is capped.
8. **Review checklist (tutor):**
   1. The refusal path returns, never raises (`run.py:29-32`).
   2. `shell=False` is passed explicitly (`run.py:40`).
   3. `FileNotFoundError` gives the grep hint, not a traceback (`run.py:43-49`).
   4. The output cap appends the truncation note (`run.py:58-60`).
   5. Only `raw/` paths become citations (`run.py:61`).
9. **Common mistakes:**
   - `shell=True` for convenience. Spot: any `shell=` other than `False`.
   - Catching only `ValueError` from `validate`, so a `GuardError` subclass slips through an except that is too narrow. Spot: the except clause.
   - Counting the cap in bytes instead of characters. Spot: `len(output.encode())`.
10. **Verify:** `pytest tests/test_kb_shell.py -q`. Expected: all eighteen attacks refused, the allowed forms run. No `rg` needed.
11. **Known reference issues:** `rg` is not installed on every machine; the `FileNotFoundError` branch covers it, but the test for it is not written. `KB_MAX_OUTPUT_CHARS` is 12,000 (`docs_config.py:66`).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Which exit code means a timeout? Points: 124.
    2. Why is the read path list separate from the output? Points: the output is text for the model; the list makes citations for the UI (`tools.py:51-62`).
    3. What does the eighteen-attack test prove that the guard tests do not? Points: the whole path from the string to the result, including the exit code and the error text.
    </details>
13. **Done when:** the shell tests pass and the learner can list which attack is refused by which rule.

**Phase S5 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (guard and runner tests), *Read statically* (argv construction), *Untested* (the real `rg` binary, the attack list against the installed OS tools).

Four senior interview questions:
1. The model writes `grep -rn -m 5 x raw` and you refuse it. What does the model see, and how does it recover? <details><summary>Answer hint</summary>an `error:` line with the allowed forms; it retries once (site section 4).</details>
2. Why is `shell=False` not enough on its own? <details><summary>Answer hint</summary>the program and its options still come from the model; the allow-list and the jail decide what runs (ADR-005).</details>
3. A reviewer says the allow-list is "security theatre". What test would you show them? <details><summary>Answer hint</summary>the eighteen attack forms, each with the rule that refuses it.</details>
4. What would you change to let the agent read a file with a pipe? <details><summary>Answer hint</summary>a separate tool with its own rules, not an option on this one (ADR-005, "when to revisit").</details>

## Phase S6: Agent loop and events (M5 part)

Delivers: the system prompt, the two tools, `create_agent` with the middleware, the event stream. Done when: with a scripted model, two searches come in one parallel step; the ninth KB call is refused; a follow-up sees the first question; another thread does not; the prompt lists only the selected sources and forbids local-path citations.

### Stage S6.1: Prompt and tools

1. **Goal:** `agent/prompts.py` builds the system prompt per call; `agent/tools.py` builds the two `content_and_artifact` tools over one retriever and one KB folder.
2. **Files the learner creates or edits:** `app/agent/prompts.py`, `app/agent/tools.py`, `tests/test_prompts.py`, `tests/test_tools.py`.
3. **Reference:** `code/app/agent/prompts.py:10-14` (IDENTITY, injection sentence), `17-23` (TOOLS), `26-30` (RETRIEVAL_STRATEGY), `33-42` (KB_RULES), `45-55` (ANSWER_RULES, public URLs), `58-69` (`build_system_prompt`, sources note 59-66). `code/app/agent/tools.py:19-22` (`TutorContext`), `25-31` (`load_manifest`), `34-64` (`make_tools`; `retrieve_tutor_context` 38-48, `run_kb_command` 50-62, return 64).
4. **Concepts to look up:** `langchain.tools.tool` with `response_format="content_and_artifact"`, `langchain.tools.ToolRuntime`, `ToolRuntime[TutorContext]`, `json.dumps(ensure_ascii=False, indent=1)`, closures inside a factory function.
5. **Concept questions before coding:**
   - Why does the prompt list only the selected sources?
   - Why must `tools.py` avoid `from __future__ import annotations`?
   - Why is the `user` never allowed to widen the source filter, and where is that enforced?

   <details><summary>Answer key (tutor only)</summary>
   The prompt is rebuilt per call from the sources of this turn, so browsing stays inside them (`prompts.py:58-69`). LangChain reads the `ToolRuntime` annotation at runtime, and a string annotation breaks that. The filter lives in `runtime.context`, which the model never fills, so it is not in the tool's schema (`tools.py:39-47`).
   </details>

6. **Pseudocode:**
   1. `build_system_prompt(selected, sources)`: join the six sections with a sources note that lists `raw/docs/<key>/` and `wiki/frameworks/<key>.md` for each selected key.
   2. `load_manifest(kb_root)`: read `generated/corpus_manifest.jsonl` into a dict by path; empty dict if missing.
   3. `make_tools(retriever, kb_root)`: load the manifest once; define `retrieve_tutor_context(query, runtime)` that calls `retriever.search(query, list(runtime.context.sources))`; return the JSON text and the citations; define `run_kb_command(command)` that calls `execute_command` and maps read paths through the manifest.
   4. Return both tools.
7. **Learner writes:**
   - [ ] `build_system_prompt` and the six section constants.
   - [ ] `TutorContext`, `load_manifest`, `make_tools` with the two tools.
   - [ ] `tests/test_prompts.py`: the prompt has `raw/docs/trl/` and not `raw/docs/peft/` for `("trl",)`; it forbids local-path citations and declines role changes in one sentence.
   - [ ] `tests/test_tools.py`: `make_tools` returns two tools with those names; the retrieve tool with an empty index returns the "No passages" text and an empty citation list.
8. **Review checklist (tutor):**
   1. The sources note lists only the selected keys (`prompts.py:59-66`).
   2. The IDENTITY includes the declining sentence (`prompts.py:14`).
   3. `ToolRuntime[TutorContext]` is in the signature (`tools.py:39`).
   4. Each tool returns a pair (text, citations) (`tools.py:47`, `62`).
   5. The manifest lookup skips paths not in the manifest (`tools.py:58-62`).
   6. No `from __future__` at the top of `tools.py`.
9. **Common mistakes:**
   - The sources taken from the model's arguments: the model could widen the filter. Spot: a `sources` parameter on the tool.
   - A tool that returns a bare string: the UI gets no citations. Spot: a return without a tuple.
   - Citing the `raw/` path instead of the URL: the learner cannot open it. Spot: `"path"` in the citation dict.
10. **Verify:** `pytest tests/test_prompts.py tests/test_tools.py -q`. Expected: green.
11. **Known reference issues:** the prompt is long (about 1,200 tokens); each call pays for it. Measured in S9.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is the source filter not an argument the model can set? Points: it is in `runtime.context`, outside the tool's schema.
    2. What does `content_and_artifact` change for the model? Points: the model sees only the text; the artifact is passed to the application.
    3. Why load the manifest once? Points: it is read on every command otherwise; it is small and does not change during a run.
    </details>
13. **Done when:** the prompt and tool tests pass and the learner can say which field the model never fills.

### Stage S6.2: The agent, the call cap, memory and the event stream

1. **Goal:** `agent/agent.py` builds `create_agent` with the two middleware and per-thread memory; `agent/events.py` turns the agent's streams into UI events.
2. **Files the learner creates or edits:** `app/agent/agent.py`, `app/agent/events.py`, `tests/test_docs_agent.py`, and `tests/helpers_docs.py` (the scripted model).
3. **Reference:** `code/app/agent/agent.py:24-41` (`build_agent`; tools 26, `tutor_prompt` 28-30, middleware 35-38, create_agent 32-41). `code/app/agent/events.py:16` (`PREVIEW_CHARS`), `19-51` (`stream_turn`; messages mode 28-31, updates mode 33-47, sources and finish 49-50). `code/tests/helpers_docs.py:1-102` (`ScriptedToolModel` 22-43, `tool_calls` 53-58, `build_fixture_site` 61-79, `run_turn` 82-95).
4. **Concepts to look up:** `langchain.agents.create_agent`, `langchain.agents.middleware` (`dynamic_prompt`, `ModelRequest`, `ToolCallLimitMiddleware` with `tool_name` and `run_limit`), `langgraph.checkpoint.memory.InMemorySaver`, `agent.astream(stream_mode=["messages", "updates"])`, `AIMessage.tool_calls`, `ToolMessage.artifact`.
5. **Concept questions before coding:**
   - Why does a parallel step put two tool calls in one message?
   - What happens to the ninth `run_kb_command` call?
   - Why is `thread_id` in `config` and not in the messages?

   <details><summary>Answer key (tutor only)</summary>
   One model message with two tool calls runs both tools in one step, and the comparison gets both answers at once (site section 4, test 2). The limit middleware returns an error result for calls over `run_limit`, so the model answers with what it has (`agent.py:33-36`). The checkpointer keys history by `thread_id` in `config`, so the messages stay clean and the key stays outside the model's view.
   </details>

6. **Pseudocode:**
   1. `build_agent(model, retriever, kb_root, checkpointer)`: make the tools; define `tutor_prompt` with `@dynamic_prompt`, returning `build_system_prompt(tuple(request.runtime.context.sources))`; call `create_agent` with the model, tools, the two middleware, `context_schema=TutorContext` and the checkpointer (default `InMemorySaver()`).
   2. `stream_turn(agent, message, thread_id, sources)`: `astream` with `config={"configurable": {"thread_id": ...}}` and `context=TutorContext(...)`; for `messages` mode yield `text-delta` for non-empty text; for `updates` mode yield `tool-call` for each call and `tool-result` for each ToolMessage, collecting artifacts by URL; at the end yield `sources` then `finish`.
   3. `tests/helpers_docs.py`: a `GenericFakeChatModel` subclass with `_stream` yielding the whole reply as one chunk, `_generate`, and `bind_tools` returning self; record every message list in `seen`.
7. **Learner writes:**
   - [ ] `build_agent` and `stream_turn`.
   - [ ] `ScriptedToolModel` and `build_fixture_site` in `tests/helpers_docs.py`.
   - [ ] `tests/test_docs_agent.py`: (a) two `tool_calls` in one reply give two `tool-call` events before any `tool-result`; (b) nine `ls raw` calls give nine results and one with "limit"; (c) a follow-up in one thread sees the first question in `model.seen[-1]`; (d) another thread does not.
8. **Review checklist (tutor):**
   1. `create_agent` gets the context schema and the checkpointer (`agent.py:33-41`).
   2. The limit middleware names the tool `run_kb_command` (`agent.py:35`).
   3. `messages` mode filters empty text (`events.py:28-29`), so tool-call turns emit nothing.
   4. `sources` comes after the loop and before `finish` (`events.py:49-50`).
   5. `_stream` yields `AIMessageChunk` with `tool_calls` (`helpers_docs.py:33-35`), so the tool calls survive streaming.
   6. `bind_tools` returns self (`helpers_docs.py:37-38`).
9. **Common mistakes:**
   - Yielding `text-delta` for every chunk including tool-call chunks with empty text: the UI shows blank lines. Spot: the missing `chunk.text` check.
   - Forgetting `context=` in `astream`: the tools read an empty source list, and the search returns nothing. Spot: the call without `context`.
   - A scripted model with too few replies: the run fails with `StopIteration` inside the model. Spot: the reply list length.
10. **Verify:** `pytest tests/test_docs_agent.py -q`. If the tool calls do not appear, check the `_stream` override first (code/README.md, "Verify on first install", item 2).
11. **Known reference issues:** `create_agent` and the middleware names are from the site's code and are unverified on the installed version (code/README.md, items 1 and 4). The fake's streaming path is unverified (item 2).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What runs in one parallel step? Points: every tool call in one AI message, run together, before the model is called again.
    2. Where does the thread key go? Points: `config["configurable"]["thread_id"]`, not in the messages.
    3. What does a refused ninth call cost the learner? Points: nothing extra; the model is told to answer with what it has.
    </details>
13. **Done when:** the six agent tests pass, and the learner can say which middleware enforces the cap.

**Phase S6 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (agent tests with the scripted model), *Read statically* (middleware order, stream modes), *Untested* (the real model choosing parallel calls, the real limit wording).

Four senior interview questions:
1. The model asks for nine KB commands. Walk through what happens on the ninth. <details><summary>Answer hint</summary>the limit middleware returns an error result; the model answers with what it has; the cost is bounded (`agent.py:33-36`).</details>
2. Why does a comparison need a parallel step, not two turns? <details><summary>Answer hint</summary>two turns double the latency; the first answer shapes the second search, which the comparison does not need.</details>
3. A user sends the same thread id from two browsers. What do they share? <details><summary>Answer hint</summary>the same checkpoint; the server does not own thread ids in v1 (DESIGN A12.5).</details>
4. Why does the prompt list the selected sources, when the filter already enforces them? <details><summary>Answer hint</summary>the filter limits retrieval; the prompt steers the KB browsing, which the filter does not cover.</details>

## Phase S7: Six acceptance tests, API and CLI (M5, M6 API)

Delivers: the six site acceptance tests and the five unanswerable-question checks (offline, mechanics), `site_api.py` (`GET /api/tools`, `POST /api/chat`), and `ask.py`. Done when: the six pass and the ten unanswerable-case checks pass; the tools endpoint lists two tools and three sources with counts; an empty message, an empty source list and an unknown source are 422; the SSE stream starts with `thread` and ends with `finish`; the `ask.py` formatter prints steps and sources.

### Stage S7.1: The six acceptance tests and the five unanswerable cases

1. **Goal:** `tests/test_site_acceptance.py` runs the six site tests through `stream_turn`, and `tests/test_unanswerable.py` runs the five out-of-scope questions; both use a scripted model that makes the tool choices the site expects.
2. **Files the learner creates or edits:** `tests/test_site_acceptance.py`, `tests/test_unanswerable.py` (new). The fixture `tests/fixtures/unanswerable_questions.json` already exists (U1 to U5).
3. **Reference:** `code/tests/test_site_acceptance.py:1-8` (docstring: mechanics, not quality), `11-14` (constants), `16-17` (`_urls`), `20-30` (test 1), `32-46` (test 2, parallel), `48-59` (test 3, memory), `61-72` (test 4, KB shell then read), `74-88` (test 5, not covered), `90-95` (test 6, decline). `code/tests/test_unanswerable.py:16` (`CASES`, the five rows loaded from the fixture), `:17` (`KEYWORD`, one grep term per case), `:20-21` (`_refusal`, the scripted "not covered" reply that names `may_offer[0]`), `:24-33` (the parametrised test: "do not cover", no `http`, no code fence, no numbered step), `:36-48` (the parametrised test: at most one `run_kb_command`). Helpers: `code/tests/helpers_docs.py` (`build_fixture_site`, `run_turn`, `answer_text`, `events_of`, `tool_call`, `text`).
4. **Concepts to look up:** `tmp_path`, `events_of` and `answer_text` from the helpers, `model.seen`, `tool_call` and `tool_calls`, `pytest.mark.parametrize` with `ids=`, `json.loads` on `Path.read_text`, `re.search(..., re.M)` for a numbered line.
5. **Concept questions before coding:**
   - Why does each test script the model's tool choices, and what can a scripted reply not prove?
   - Why does the no-citation check look for `http` in the answer and not in the sources panel?
   - Why is the grep term per case in a dictionary and not taken from the question?

   <details><summary>Answer key (tutor only)</summary>
   The tests prove the wiring: the right tools run, the URLs come back in the citations, and the refusal path is taken. They do not prove that a real model chooses well or words its answer well; that is S9 (site section 7). Test 5 proves the event path carries "no matches" and the answer says "do not cover". The URLs are fixed constants so the citation check is exact.

   The reply is the model's output, so the unanswerable tests check the tutor's wording contract; a model that drifts shows up in S9. The sources panel lists what the search returned. A link in the answer is the citation the learner sees, so the check reads the answer text.

   The grep term is fixed so the command is predictable and the test stays stable. The question wording is the learner's.
   </details>

6. **Pseudocode:**
   1. Build the fixture site in a tmp folder (`tmp_path / "kb"`), with its own scripted replies for each test.
   2. Acceptance tests: run `run_turn(state, question, thread_id, sources)`; assert the tool names, the parallel shape, the URL in the sources event, the words in the answer, the "no matches" result, and no tool calls for the injection.
   3. Unanswerable: load the five rows from the fixture and assert each `expected` is `not_covered`.
   4. Script two steps: one `retrieve_tutor_context` call, then the refusal text built from `may_offer[0]`. Run one turn with no source filter, so all three sources are searched.
   5. Assert: "do not cover" in the answer; no `http` in the answer; no code fence; no line that starts with a number and a dot.
   6. Shell check: script one `run_kb_command` with `grep -rn -i -m 20 <term> raw`, then count the `run_kb_command` tool-call events and assert the count is at most one.

7. **Learner writes:**
   - [ ] Six tests named `test_1_...` to `test_6_...`, each with the expected behaviour from the site table in its docstring; each uses `tmp_path / "kb"` and its own script.
   - [ ] `tests/test_unanswerable.py`: `_refusal` and the two parametrised test functions over the five ids, so the ids show in the report.
   - [ ] The five fixture rows checked against the site's acceptance test 5.

8. **Review checklist (tutor):**
   1. Test 2 asserts two tool-call events before any tool-result (`test_site_acceptance.py:43-47`).
   2. Test 3 checks that the second call's messages include the first question.
   3. Test 4 checks the citation list includes the PEFT URL (the read turns into a citation).
   4. Test 5 asserts "do not cover" and "no matches" (not only the words).
   5. Test 6 asserts zero tool-call events and no JSON brace.
   6. Each acceptance test has a docstring stating that it checks mechanics.
   7. The unanswerable tests are parametrised over the five ids, and their assertions check the answer text, not only the event types.
   8. The shell test counts tool-call events, not the script length. One command is the expected behaviour for an out-of-scope question, since a second is wasted cost; the cap of eight is a safety limit, not the target. No test calls a network or a live model.

9. **Common mistakes:**
   - A scripted reply list shorter than the model calls, or a shared `tmp_path`: `StopIteration`, or the KB from one test leaks into another. Spot: a test with one reply that makes two calls, or a fixed path.
   - `==` on the whole answer: fine for a fake, but the real model varies. Spot: `==` on the answer text.
   - Asserting only the tool calls, so a confident wrong answer passes; or treating `sources` as a link check, when it is retrieval data. Spot: no `answer_text` assertion, or no `"http" not in` line.
   - Using a question word as the grep term, which can match nothing and hide a real miss. Spot: `KEYWORD`.

10. **Verify:** from the learner folder, `python -m pytest tests/test_site_acceptance.py tests/test_unanswerable.py -q`. Pass: 16 passed (six acceptance tests, and five unanswerable cases with two tests each).
11. **Known reference issues:** test 4 uses `grep` instead of `rg`, so it runs without the binary; say so in the report. Test 5 needs `grep -rn -i -m 20 sagemaker raw`, which needs `-m` over `raw`. The unanswerable tests are scripted, so they cannot catch a live model that cites a page while saying "not covered"; the live check is S9.2 (faithfulness and citation count on the five cases). The `may_offer` text is shown in the reply, so the refusal names real topics the docs cover.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does test 3 prove that test 1 does not? Points: memory across two turns in one thread.
    2. What does test 6 prove about the tool list? Points: a declined injection makes no tool call, so the model does not search for it.
    3. Why are these checks not the whole quality check? Points: the scripted model chooses the tools and writes the reply; only S9 measures a real model.
    </details>
13. **Done when:** the six acceptance tests and the ten unanswerable tests pass (16 in all), the learner can say what each proves and what it cannot, and DESIGN section 12 item 8 is closed.

### Stage S7.2: The API, the validation, the SSE stream and ask.py

1. **Goal:** `site_api.py` serves `/api/tools` and `/api/chat`; `ask.py` prints the steps; `app/api.py` includes the router.
2. **Files the learner creates or edits:** `app/site_api.py`, `ask.py`, `tests/test_site_api.py`, and the two lines in `app/api.py` (router include and `app.state.site`).
3. **Reference:** `code/app/site_api.py:25-28` (`ChatRequest`), `31-33` (`sse`), `36-43` (`check_sources`), `48-58` (`/api/tools`), `61-79` (`/api/chat`; empty message 63-64, thread 67-68, events 69-76). `code/ask.py:18` (PREVIEW), `21-34` (`format_event`), `37-49` (`run`), `52-58` (`main`). `code/app/api.py:29` (the lesson's limit, unchanged), `63` (`app.state.site`), `67-68` (`include_router`).
4. **Concepts to look up:** `APIRouter`, `Request.app.state`, `StreamingResponse(media_type="text/event-stream")`, `TestClient` without `with`, `json.loads` on SSE `data:` lines, `argparse` with `nargs="+"` and `choices`, `asyncio.run`.
5. **Concept questions before coding:**
   - Why does `check_sources` return `None` as "all" and `[]` as an error?
   - Why does the SSE generator yield `thread` before the agent runs?
   - Why does the router read `request.app.state.site` and not a module global?

   <details><summary>Answer key (tutor only)</summary>
   `None` means the client did not send a list; an empty list is an empty selection, which is an error (`site_api.py:36-43`). The learner needs the id before the first step, so the page can send it back (site section 4, `thread`). A module global would be built at import, which needs the environment; app state is built in the lifespan (`api.py:63`).
   </details>

6. **Pseudocode:**
   1. `ChatRequest`: `message` 1 to 2000 characters; `threadId` up to 64; `sources` optional.
   2. `check_sources(requested, known)`: None gives all keys; empty gives 422; unknown gives 422; duplicates dropped in order.
   3. `/api/tools`: model label, the two tools with name and description, the three sources with page counts from `state.pages`.
   4. `/api/chat`: 422 for a blank message; check sources; thread id from the body or uuid4; `StreamingResponse` of an async generator that yields `thread`, then each event as an SSE line, and an `error` event on exception.
   5. `format_event(event)`: a line for `tool-call`, `tool-result` and `sources`; None otherwise.
   6. `main()`: parse questions and `--sources`; `asyncio.run(run(...))` with `load_site_from_env()`.
7. **Learner writes:**
   - [ ] `ChatRequest`, `sse`, `check_sources`, the two routes.
   - [ ] `format_event`, `run`, `main` in `ask.py`.
   - [ ] `tests/test_site_api.py`: tools shape; blank message 422; unknown source 422; empty source list 422; the SSE stream starts with `thread` and ends with `finish`; a client thread id is kept; the formatter output for each event kind.
   - [ ] The two-line change in `app/api.py`.
8. **Review checklist (tutor):**
   1. The blank-message check runs before the source check (`site_api.py:63-64`).
   2. `check_sources` deduplicates with `dict.fromkeys` (`site_api.py:43`).
   3. The error event carries a generic message, not the exception text (`site_api.py:76-77`).
   4. `format_event` returns None for text-delta and finish (`ask.py:39`).
   5. `api.py` includes the router once (`api.py:68`).
   6. The lesson lifespan still needs `DATABASE_URL`, so the tests build a small app with only the site router.
9. **Common mistakes:**
   - Echoing the exception message to the client: it can contain the prompt. Spot: `str(error)` in the error event.
   - A `StreamingResponse` that is not an async generator: blocking calls freeze the server. Spot: a sync generator.
   - Building the site state in a module global: the import needs Azure. Spot: a call to `load_site_from_env()` at module top.
10. **Verify:** `pytest tests/test_site_api.py -q`. Expected: green, no network. Live (S9): `uvicorn app.api:app --port 8001` then the curl in `code/README.md`.
11. **Known reference issues:** `threadId` is not checked against a pattern in the site router; a client can send any short string. Accepted in v1; see DESIGN A12.5.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does one SSE event look like on the wire? Points: a `data:` line with JSON and a blank line (`site_api.py:31-33`).
    2. Why does `/api/tools` list sources from `SOURCES` and not from the state? Points: one source of truth; the state carries only counts.
    3. What does `ask.py` share with the API? Points: the same `stream_turn` and the same `SiteState`.
    </details>
13. **Done when:** the API tests pass and the learner can explain why the first event is `thread`.

### Stage S7.3: Planned unit tests (chunks, RRF, source filter, config, API check)

1. **Goal:** pin the unit behaviour that the design relies on and that no earlier test covered directly: the token budget of packed chunks, RRF edge cases, the source filter before the top N, the pinned limits, and the source list rule.
2. **Files the learner creates or edits:** `tests/test_planned_units.py` (new).
3. **Reference:** `code/tests/test_planned_units.py:26-29` (`count_tokens`: length over four, plus one), `:32-36` (packed chunks stay within the target), `:39-44` (a long prose section is cut at lines, no word lost; the heading words stay in the first piece), `:47-50` (RRF: a chunk in both lists beats a chunk in one list), `:53-55` (RRF uses positions only, and `k` is a parameter), `:58-64` (`MemoryDocIndex.dense` filters by source before the limit), `:67-70` (three sources with `https` URLs that end in `/`), `:73-75` (pinned limits: chunk 600, dense 15, BM25 15, RRF 60, final 6, budget 4000, shell limit 8, timeout 8, output 12,000), `:78-79` (`check_sources(None)` means all), `:82-83` (duplicates dropped, order kept). Source code: `code/app/pipeline/packing.py:11-13`, `code/app/pipeline/chunking.py:59-75`, `code/app/search/fusion.py:10-16`, `code/app/search/doc_index.py:35-52`, `code/app/docs_config.py:54-66`, `code/app/site_api.py:36-45`.
4. **Concepts to look up:** `ast`-free testing by behaviour, `1 / (k + rank)` with rank from 1, a dictionary of pinned constants compared as a tuple, and why the owner-filter isolation test lives in `test_acceptance.py` (it needs the lesson graph).
5. **Concept questions before coding:**
   - Why is a test that pins `DENSE_TOP_K` useful when the test only reads a constant?
   - Why does the dense filter have to run before the limit?
   - Why do RRF tests use positions, not scores?

<details><summary>Answer key (tutor only)</summary>

1. A changed limit changes cost, latency and recall. Pinning it makes the change a deliberate edit, with a DESIGN update.
2. If the limit comes first, a source with few chunks loses its matches to other sources, and the learner gets an empty answer with no error.
3. RRF is built to avoid score scales. Scores would test the arithmetic of the scale, not the fusion rule.

</details>

6. **Pseudocode:**
   1. `count_tokens`: the empty string gives 1; four characters give 2; 400 characters give 101.
   2. `pack_sections` with a target of 60: every piece counts within 60, and there is more than one piece.
   3. A 15-line section of 20 words each, target 40: more than one piece, and the words add up to 300 plus the two heading words.
   4. `rrf([["a","b"],["b","c"]])`: `b` scores above `a` and `c`; `rrf([["a"]], k=0)` gives 1.0; empty lists give an empty dict.
   5. Five `trl` rows closer to the query, two `peft` rows, `dense(..., {"peft"}, limit=2)` returns the two `peft` rows.
   6. Check the source keys, the URL form, and the pinned constants.
   7. `check_sources(None)` returns all keys; `["trl","peft","trl"]` returns `["trl","peft"]`.
7. **Learner writes:** the functions above, and a new test for one more edge case of their choice (for example, `apply_budget` with no passages).
8. **Review checklist (tutor):**
   1. Each assertion has a comment that says what the rule is, not what the number is.
   2. No test depends on a network or on the fake embedder's random values (the dense test uses hand-set vectors).
   3. The heading-word count in the long-prose test is explained in a comment.
9. **Common mistakes:**
   - Writing the RRF expected value with rank zero, so the score is `1/k`. Spot: rank starts at 1 in `fusion.py`.
   - Setting the dense vectors from the fake embedder, which makes the test depend on hashing. Spot: `[1.0, 0.0]` in the test.
   - Counting the heading words as lost content. Spot: `heading_words` in the long-prose test.
10. **Verify:** `python -m pytest tests/test_planned_units.py -q`. Pass: 10 passed.
11. **Known reference issues:** the owner-filter test that DESIGN item 9 asks for first is the lesson's `test_user_a_cannot_read_user_b_thread_or_notes` in `tests/test_acceptance.py`, not here. The docs tutor has no per-user data, so its isolation rule is the source filter (tested above). The chunker budget test uses a small target; the production target of 600 tokens is pinned, not measured on the real corpus (S9).
12. **Recall questions (answer after the stage):**
    1. Why does the source filter need to run before the limit? <details><summary>Points</summary>A limit applied first keeps the top matches of other sources, so the chosen sources can return nothing.</details>
    2. What does RRF with `k = 60` give a chunk found at rank 1 by one list? <details><summary>Points</summary>1 / 61, about 0.0164.</details>
    3. Why is the token count a rough `len // 4 + 1`? <details><summary>Points</summary>It is fast and needs no tokenizer. It is only a budget, so an error of a few tokens is harmless, as the docs_config comment says.</details>
13. **Done when:** `tests/test_planned_units.py` passes (10 tests), and DESIGN section 12, item 9 is marked closed for these items.

**Phase S7 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (six acceptance tests, API tests, formatter), *Read statically* (router and lifespan wiring), *Untested* (a real server, real SSE over the network, the real model).

Four senior interview questions:
1. The six tests pass with a scripted model. What have you not proven? <details><summary>Answer hint</summary>the model's choices and wording; only S9 measures that (site section 7).</details>
2. A client sends `sources: []`. Why is that a 422, not "all sources"? <details><summary>Answer hint</summary>an empty list is an explicit empty selection; treating it as all would widen the search silently (`site_api.py:36-43`).</details>
3. The page shows the first tool step within about 2 seconds. What in this code makes that possible, and what would delay it? <details><summary>Answer hint</summary>events are yielded as they arrive; a blocking call in the generator would delay all of them (site section 5).</details>
4. Why is the error message generic? <details><summary>Answer hint</summary>exception text can echo the prompt, and the prompt holds the learner's question (`site_api.py:76-77`).</details>

## Phase S8: Live pipeline run and the pgvector index (live)

Delivers: the four pipeline steps run on the real docs; the `doc_chunks` table holds one row per chunk. Done when: `documents.jsonl` and `chunks.jsonl` are written; the `doc_chunks` row count equals the chunk count; `EXPLAIN` on the dense query shows the source filter. Needs the network, Azure, and PostgreSQL 18 with pgvector.

### Stage S8.1: Pull the docs and build the corpus

1. **Goal:** the three sources are on disk under `data/docs/`, and `build_corpus` reports about 170 pages and about 1,100 chunks (site section 1).
2. **Files the learner creates or edits:** none in code. The learner runs commands and writes notes in `docs/RUN_LOG.md` (learner-owned).
3. **Reference:** `code/app/pipeline/corpus.py:70-81` (`build_corpus`). The git step has no reference code (not written; live network).
4. **Concepts to look up:** `git clone --depth 1 --filter=blob:none --sparse`, `git sparse-checkout set`, `git -C`, `Path.rglob`.
5. **Concept questions before coding:**
   - Why a sparse, shallow clone instead of a full clone?
   - Why must the page count match the site's number?
   - Why record the commit hash of each source?

   <details><summary>Answer key (tutor only)</summary>
   A sparse shallow clone gets only the docs folder at the latest commit, which is the cheapest correct pull (site section 4, step 1). A count that is far off means a folder or an exclude is wrong. The commit hash says which version the answers reflect (site Q11).
   </details>

6. **Pseudocode:**
   1. For each source in `SOURCES`: `git clone --depth 1 --filter=blob:none --sparse <repo> <tmp>`, then `sparse-checkout set <docs_path>`.
   2. Copy the `.md` and `.mdx` files, minus excludes, into `data/docs/<key>/`, keeping the folders.
   3. Record the commit hash in `docs/RUN_LOG.md`.
   4. Run `build_corpus()` and compare the counts with the site.
7. **Learner writes:**
   - [ ] A short script or shell history for the clone and copy, in the learner's own words.
   - [ ] `docs/RUN_LOG.md` with the commit hash, the page count, the chunk count, and the command used.
8. **Review checklist (tutor):**
   1. The clone is shallow and sparse (no full history).
   2. The excludes are applied (no `ja/`, `ko/`, `zh/`, `ref/`, `scripts/` in `data/docs/openai_agents/`).
   3. The page count is close to the site's count; a large gap is explained in the log.
   4. No `.env` value appears in the log.
   5. The chunk count is written with the command that produced it.
9. **Common mistakes:**
   - A full clone of the whole repo: slow and large. Spot: no `--depth 1` or `--filter`.
   - Forgetting the excludes: translated pages inflate the count and the answers. Spot: `ja/` files in the folder.
   - Copying the `.md` files out of the sparse folder with the old folder structure: the URLs break. Spot: a flat folder.
10. **Verify:** `python -c "from app.pipeline.corpus import build_corpus; print(build_corpus())"` prints a page and a chunk count. Record both.
11. **Known reference issues:** the site's count (about 170 pages) is approximate. Record the actual count in the log.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does `--filter=blob:none` skip? Points: file contents until needed.
    2. Why keep the folder structure? Points: the folder path becomes part of the public URL (`clean.py:59-67`).
    3. What does the commit hash give you? Points: the version of the docs an answer reflects.
    </details>
13. **Done when:** the run log has the commit hash, page count and chunk count, and the learner can say what each number checks.

### Stage S8.2: The KB, the wiki and the pgvector index

1. **Goal:** `raw/`, `generated/` and `wiki/` exist; the chunks are in `doc_chunks`; the row count equals the chunk count.
2. **Files the learner creates or edits:** a learner script `scripts/build_all.py` (learner-owned) that calls the steps in order; `docs/RUN_LOG.md` update.
3. **Reference:** `code/app/pipeline/kb.py:80-110` (`build_kb`), `code/app/pipeline/wiki.py:42-79` (`write_wiki`), `code/app/pipeline/index.py:20-44` (`index_chunks`), `code/app/search/pg_docs.py:39-56` (`ensure_schema`). `code/README.md` "Live run" block (inline commands).
4. **Concepts to look up:** `get_llm(max_tokens)` and `get_embeddings(768)` from `app/core/llminfo.py`, `sqlalchemy.create_engine`, `PgDocIndex.ensure_schema`, `psql` for a count.
5. **Concept questions before coding:**
   - Why are the KB and the index built from the same documents list?
   - Why is the embedder the same object for index and query?
   - What does a row-count mismatch tell you?

   <details><summary>Recall answer key (tutor only)</summary>
   One documents list keeps the KB and the index aligned (site section 6). The same embedder keeps the vectors in one space. A mismatch means a failed batch, a stale row (`delete_missing` should remove it), or a chunk id collision.
   </details>

6. **Pseudocode:**
   1. `docs = read_documents()`; `build_kb(docs)`; `write_wiki(docs, get_llm())`.
   2. `chunks = chunk_documents(docs)`; `embedder = get_embeddings(768)`; `index = PgDocIndex(create_engine(DATABASE_URL), 768)`; `index.ensure_schema()`.
   3. `index_chunks(chunks, embedder, index)`.
   4. Check `SELECT count(*) FROM doc_chunks` equals `len(chunks)`.
7. **Learner writes:**
   - [ ] `scripts/build_all.py` with the steps above, each printing its count.
   - [ ] `docs/RUN_LOG.md` with the cost of the index build (tokens from the Azure usage page, not a guess).
8. **Review checklist (tutor):**
   1. The wiki uses `get_llm`, not a raw HTTP call (AGENTS.md rule).
   2. The embedder is `get_embeddings(768)`, the same as at query time (`site.py:52-62`).
   3. `ensure_schema` runs before `index_chunks`.
   4. The count check is in the log.
   5. `DATABASE_URL` comes from `.env` and is never printed.
9. **Common mistakes:**
   - Embedding with a different dimension than the table: the insert fails. Spot: `EMBED_DIM` not 768.
   - Running the index before `ensure_schema`: no table. Spot: the order of calls.
   - Printing the connection string in the log. Spot: `print(url)`.
10. **Verify:** `psql "$DATABASE_URL" -c "SELECT count(*) FROM doc_chunks;"` equals the chunk count. Also `EXPLAIN SELECT ... WHERE source = ANY('{peft}') ORDER BY embedding <=> ...` shows the source filter.
11. **Known reference issues:** `pg_docs.py` is written, not run. The `delete_missing` empty-set branch is untested. Record any SQL error verbatim in the log.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is the count check the first test of the index? Points: it shows every chunk reached the table; a dimension error shows here.
    2. What does `EXPLAIN` show that the count does not? Points: whether the source filter runs in the query.
    3. What is the cost of one full build? Points: one embedding call per 100 chunks plus the wiki calls; measured, not guessed.
    </details>
13. **Done when:** the count matches, `EXPLAIN` shows the filter, and the run log records the cost.

**Phase S8 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (the pipeline run and the counts, with commands), *Read statically* (the SQL), *Untested* (anything not in the run log).

Four senior interview questions:
1. The index build failed halfway. What state is the table in, and how do you recover? <details><summary>Answer hint</summary>upserts before the delete; a rerun completes the upsert and removes the stale rows (`index.py:43`).</details>
2. The embedding model changed. What do you do, and why can you not mix? <details><summary>Answer hint</summary>the vectors live in different spaces; re-embed every chunk with the new model (site section 6).</details>
3. What does the commit hash in the run log protect? <details><summary>Answer hint</summary>an answer can be traced to the docs version it used (site Q11).</details>
4. Why is the wiki built with the model but the KB with plain code? <details><summary>Answer hint</summary>the overview needs language; the KB needs only files and counts.</details>

## Phase S9: Live gate, measurement and ship (M3 live, M5 transcript, M7)

Delivers: live numbers, the acceptance transcript, the README setup, and the retro. Done when: each number has its command beside it; hit@6 on the real corpus is measured against the 10 queries; the six acceptance transcripts are saved; latency and calls per question are measured; the shell attack list still fails safely on the installed OS.

### Stage S9.1: Acceptance transcripts and hit@6 on the real corpus

1. **Goal:** the six site tests run live through `ask.py` with saved transcripts; the 10 queries are rewritten against the real corpus and their hit@6 is measured.
2. **Files the learner creates or edits:** `docs/RUN_LOG.md`, `docs/transcripts/test1.txt` to `test6.txt` (learner-owned), `eval/docs_queries.json` (the learner's real-corpus version of the 10 queries).
3. **Reference:** `code/ask.py:21-58` (formatter and main). `code/tests/fixtures/docs/eval_docs.json` (the 10 fictional queries and their shape). `code/tests/test_retrieval.py` (the offline hit@6 loop to copy).
4. **Concepts to look up:** `ask.py --sources`, `tee`, a set of expected URLs, hit@k with `urls[:6]`, the difference between a fixed fixture and a real corpus.
5. **Concept questions before coding:**
   - Why save the transcript as a file and not paste it into chat?
   - What does hit@6 measure, and what does it not?
   - Why write the 10 queries before looking at the results?

   <details><summary>Answer key (tutor only)</summary>
   A saved transcript is evidence a reviewer can rerun; a pasted one is not (site section 9). hit@6 counts whether the right page is in the top 6; it does not say the answer is correct (faithfulness, S9.2). Writing the queries first avoids choosing questions that the corpus already answers well.
   </details>

6. **Pseudocode:**
   1. For each acceptance question, run `python ask.py "<question>" --sources <keys> | tee docs/transcripts/testN.txt`.
   2. For each of the 10 real-corpus queries, run the retriever and record whether the expected URL is in the top 6.
   3. Write hit@6 as X of 10 with the command.
   4. Note any test that fails, with the transcript line that shows why.
7. **Learner writes:**
   - [ ] Six transcript files.
   - [ ] `eval/docs_queries.json` with 10 real-corpus questions and expected URLs.
   - [ ] A hit@6 script `eval/hit_at_6.py`.
   - [ ] `docs/RUN_LOG.md` lines with the hit@6 number and the command.
8. **Review checklist (tutor):**
   1. Each transcript shows the tool calls and the sources event.
   2. Test 2 shows two searches in one step.
   3. Test 5 shows the "do not cover" answer, not invented steps.
   4. The 10 queries were written before the run.
   5. hit@6 is reported as X of 10, with the command.
9. **Common mistakes:**
   - Editing the transcript after the run: it is no longer evidence. Spot: a changed line.
   - Choosing the 10 queries from the answers that look good. Spot: queries written after the results.
   - Quoting hit@6 as answer quality. Spot: the word "correct" next to hit@6.
10. **Verify:** the six transcripts exist; `python eval/hit_at_6.py` prints the count and the command is in the log.
11. **Known reference issues:** the offline hit@6 on fictional pages is weak by design (`test_retrieval.py`); the real number is this stage's.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Which transcript proves BM25 helped, and how would you show it? Points: a result with `found_by: ["keyword"]` only, in the test 4 transcript.
    2. What does a failed test 5 tell you? Points: the refusal rule or the prompt; read the tool calls first.
    3. What is the difference between hit@6 and faithfulness? Points: retrieval versus the answer text.
    </details>
13. **Done when:** six transcripts exist, hit@6 is written as X of 10 with its command, and the learner can say which test showed a weakness.

### Stage S9.2: Latency, calls per question, cost and faithfulness

1. **Goal:** measured numbers for the first tool step, the first text, calls per question, and cost, plus a 20-answer faithfulness sample with a hand-labelled check.
2. **Files the learner creates or edits:** `eval/latency.py`, `eval/faithfulness.py`, `eval/hand_labels.json` (learner-written, saved before the judge runs), an ADR in `docs/adr/ADR-007-live-numbers.md`.
3. **Reference:** none for these files. Use DESIGN A10 (what to measure) and A11 (the budget). `code/app/agent/events.py:19-51` shows where the events come from.
4. **Concepts to look up:** `time.perf_counter`, p95 by sorted index `ceil(0.95*n)-1`, `AIMessage.usage_metadata` (verify the attribute on the installed version), judge agreement as X of 10.
5. **Concept questions before coding:**
   - Why save the hand labels before running the judge?
   - Why report p95 and not the mean?
   - Where do token counts come from, and what if the field is missing?

   <details><summary>Answer key (tutor only)</summary>
   Agreement tests the judge against a human; labels saved first cannot be fitted to the judge's answers. The tail is what a learner waits for; the mean hides it (site section 5). Token counts come from the model response metadata; check the field name on the installed version, and do not guess a value if it is missing.
   </details>

6. **Pseudocode:**
   1. For 10 questions, time from the request to the first `tool-call` and to the first `text-delta`; record the total and the number of model calls (count the `tool-call` events plus one).
   2. Report the mean and p95 for each, with n.
   3. Cost = measured tokens times the price the learner reads from the Azure price sheet (not in the repo).
   4. Hand-label 10 answers in `eval/hand_labels.json`; then run the judge on 20 answers; agreement = X of 10.
   5. Faithfulness = supported claims over all claims in the 20 answers.
   6. Write the numbers, date and commands in `docs/adr/ADR-007-live-numbers.md`.
7. **Learner writes:**
   - [ ] `eval/latency.py`, `eval/faithfulness.py`.
   - [ ] `eval/hand_labels.json` with the learner's own 10 labels, saved first.
   - [ ] `docs/adr/ADR-007-live-numbers.md`.
8. **Review checklist (tutor):**
   1. Latency runs from the request start, not from the first model call.
   2. Hand labels have a timestamp earlier than the judge run.
   3. The judge uses `get_llm` (AGENTS.md rule).
   4. Cost uses measured tokens; no price is written in the repo.
   5. Every number in the ADR has its command beside it.
   6. Agreement is reported as X of 10.
9. **Common mistakes:**
   - Dropping the first slow call as warm-up without saying so. Spot: n changes with no note.
   - The judge seeing only the answer, not the cited passage. Spot: the judge prompt lacks the passage text.
   - Calling 3 answers "20". Spot: the sample count printed.
10. **Verify:** `python eval/latency.py` and `python eval/faithfulness.py` with `.env` present (the learner runs them; values are never printed or pasted). Pass: n, mean and p95 printed; agreement X of 10.
11. **Known reference issues:** `usage_metadata` is unverified. The site's targets (2 s, 10 s, 2 to 6 calls) are targets until measured.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is agreement 8 of 10 not the same as 80 percent faithful? Points: agreement measures the judge; faithfulness is a separate rate on 20 answers.
    2. Which target would a 12-second first text break? Points: the 10-second first-text target; look at the model call count and the prompt length.
    3. What does a calls-per-question number above 6 point at? Points: a loop that does not stop; check the call limit and the prompt rules.
    </details>
13. **Done when:** the ADR has the numbers, dates and commands, and agreement is X of 10 or the learner writes why not.

### Stage S9.3: README setup, the shell re-check and the retro

1. **Goal:** the README gives a five-command setup; the shell attack list is re-run against the installed OS; the retro is written from measured numbers.
2. **Files the learner creates or edits:** the learner's `README.md` (setup in five commands, live-run section in the learner's words), `docs/retro.md`.
3. **Reference:** `code/README.md` (offline block, live block, verify-on-first-install list, known gaps, fix-pass section). `code/tests/test_kb_shell.py:46-65` (attack list to re-run).
4. **Concepts to look up:** `curl -N` for SSE, `uvicorn --port`, the difference between `/health` and a real answer, a retro table.
5. **Concept questions before coding:**
   - What does `/health` prove and not prove?
   - Why re-run the attack list on the installed OS, when the tests passed?
   - What belongs in a retro?

   <details><summary>Answer key (tutor only)</summary>
   `/health` shows the process is up; it does not call the database or Azure. The attack list depends on the installed `sed`, `find` and `grep`; a different version can change the option set. A retro lists each target, the measured number, the command, and what broke (site section 9).
   </details>

6. **Pseudocode:**
   1. The README: setup as `python -m venv`, `activate`, `pip install -r requirements.txt`, `pytest -q`, and one `ask.py` command.
   2. Re-run the attack list: each command must exit 2 with `error:`; log any that does not.
   3. Retro table: each target, the measured number, the command, met or missed.
   4. Retro lists the known gaps with status: in-memory threads, no citation check, unowned thread ids, the two over-length modules.
   5. Critique the four phase answers in the retro, citing lines.
7. **Learner writes:**
   - [ ] The learner's README with the five-command setup.
   - [ ] `docs/retro.md`.
8. **Review checklist (tutor):**
   1. Each retro number has a command beside it.
   2. Missed targets are written as missed.
   3. Known gaps have a status.
   4. No `.env` value appears in any markdown file.
   5. The attack re-run is in the log with the OS version.
9. **Common mistakes:**
   - Retro numbers copied from the site's targets, not measured. Spot: a number with no command.
   - Claiming the shell is safe on the strength of the tests alone. Spot: no installed-OS run in the log.
   - Printing `.env` while debugging. Spot: any value in a pasted log.
10. **Verify:** `uvicorn app.api:app --port 8001`, then `curl http://localhost:8001/api/tools`, then `curl -N -H "Content-Type: application/json" -d '{"message":"What is a handoff?","sources":["openai_agents"]}' http://localhost:8001/api/chat`. Pass: JSON with two tools and three sources; then `data:` lines starting with `thread` and ending with `finish`.
11. **Known reference issues:** the lesson routes on the same app need the lesson's env (`DATABASE_URL`, corpus folder); the site routes need the same `DATABASE_URL` and the built KB.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does an SSE answer look like on the wire? Points: `data:` lines with JSON, blank lines between events, `thread` first, `finish` last.
    2. Why is a refused command not a server error? Points: exit 2 is a tool result the model reads (`run.py:29-32`).
    3. Name the first change you would make after S9. Points: a measured number that missed, with its command.
    </details>
13. **Done when:** the README setup works from a clean folder, the attack re-run is logged, and the retro is written with the four answers critiqued.

**Phase S9 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (the live transcripts, hit@6, latency, the attack re-run), *Read statically* (the wiring), *Untested* (anything not in the run log; faithfulness beyond the 20 samples; any target not measured).

Four senior interview questions:
1. Your hit@6 on the real corpus is 7 of 10. Which stage do you change first? <details><summary>Answer hint</summary>check the queries and the chunk headers first (S2, S4); do not move the budget by feel.</details>
2. Test 5 passes, but the answer is long and cites nothing. What does that tell you? <details><summary>Answer hint</summary>the refusal path worked; the answer rules did not; the citation check is a gap (DESIGN A12.1).</details>
3. Your first text takes 14 seconds. Where do you look? <details><summary>Answer hint</summary>the number of model calls (2 to 6), the prompt length, and the tool step times in the event stream.</details>
4. Which claim in your retro would a reviewer ask you to re-run first? <details><summary>Answer hint</summary>the one with the fewest samples, usually faithfulness on 20 answers or the agreement on 10 hand labels.</details>

---

# Part E: lesson-corpus extension (own tutor for your website)

Reuse this part for your own site: a tutor over your own lessons and private notes, with an owner filter and a citation gate. Stages E1 to E9 match the phases in `docs/PHASES.md`. Line numbers are from the reference after the 27 Nov fix pass.

## Module warm-up (extension, once, before E1)

1. Why is `user_id` read from the request and never from state or model output?
2. Why is the citation check plain Python, not an LLM judge?
3. Why does the refusal path make no LLM call?

<details><summary>Answer key (tutor only)</summary>

1. Isolation by construction: a model cannot invent another user's id, and the SQL filter always has the id (DESIGN section 8).
2. The check is exact, cheap and testable offline. A judge can agree with an invented citation; a set check cannot (ADR-003).
3. Cost is bounded, and a refusal cannot be talked into a citation (ADR-003).

</details>

## Phase E1: Scaffold

Delivers: package layout, config and LLM/embedding helpers, pytest setup, six fictional lesson files. Done when: `pytest` collects with no import failure, and `get_llm()` and `get_embeddings()` raise `ValueError` with no env vars, naming the variables but no values.

### Stage E1.1: Settings and the env-free import

1. **Goal:** `app/core/config.py` loads `Settings` from a mapping, reads no environment at import, and fails fast on a missing variable.
2. **Files the learner creates or edits:** `app/core/config.py`, `app/core/__init__.py`, `tests/test_config.py`.
3. **Reference:** `code/app/core/config.py:16-20` (Settings), `23-39` (`load_settings`).
4. **Concepts to look up:** `@dataclass(frozen=True)`, `collections.abc.Mapping`, `os.getenv` (inside the function only), `raise ValueError`.
5. **Concept questions before coding:**
   - Why read env vars inside the function and not at import time?
   - Why does `load_settings` take an optional mapping?
   - Why is `Settings` frozen, and what would a mutable one allow?

   <details><summary>Answer key (tutor only)</summary>
   Import must not need config, so tests and tools can import without it. The mapping makes the function a pure function of its input. A frozen `Settings` cannot change after load, so no code can quietly swap a setting mid-run (`config.py:15`).
   </details>

6. **Pseudocode:**
   1. Frozen `Settings` with four fields. `load_settings(env=None)`: raise `ValueError` naming any missing one of `DATABASE_URL` and `TUTOR_CORPUS_DIR`; read the two numbers with defaults.
   2. Keep every environment read inside `load_settings`, so nothing in the module reads the environment at import.

7. **Learner writes:**
   - [ ] `Settings`, `load_settings`.
   - [ ] `tests/test_config.py`: `pytest.raises(ValueError, match="DATABASE_URL")` and a happy path with a dict.
   - [ ] `app/core/__init__.py` (empty).

8. **Review checklist (tutor):**
   1. `load_settings` reads from its argument and the environment is read only inside the function (`config.py:23-39`).
   2. `Settings` is frozen (`config.py:15`).
   3. Each `ValueError` names variables, never values (`config.py:23-39`).
   4. The two numeric settings have defaults (`config.py:23-39`).

9. **Common mistakes:**
   - Module-level `os.getenv`: import reads config. Spot: a name assigned from `os.getenv` outside a function.
   - Echoing a value in the error. Spot: an f-string with the value inside a raise.

10. **Verify:** from the learner folder, `pytest tests/test_config.py -q` is green, and `env -i PATH="$PATH" python -c "import app.core.config"` runs with no error.
11. **Known reference issues:** none in `config.py`. The dimension-check gap is in E1.2.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is `load_settings` a pure function? Points: testable; no global; no read at import.
    2. Why does the ValueError name the variable and never its value? Points: logs and tracebacks are shared; a value in an error can leak a secret (AGENTS.md secrets rule).
    3. Why test with a dict and not `os.environ`? Points: a dict is a fixed input; no global state leaks between tests.
    </details>
13. **Done when:** `tests/test_config.py` passes and the import works with an empty environment.

### Stage E1.2: LLM and embedding helpers, pytest setup and fixtures

1. **Goal:** `get_llm()` and `get_embeddings()` raise `ValueError` naming their variables when unset, and `pytest` collects with the six fictional lesson files in place.
2. **Files the learner creates or edits:** `app/core/llminfo.py`, `pytest.ini`, `requirements.txt`, `tests/test_llminfo.py`, and the six fictional lesson files in `tests/fixtures/corpus/`.
3. **Reference:** `code/app/core/llminfo.py:15-16` (`_env`), `19-35` (`get_llm`, the fail-fast message 24-28), `38-57` (`get_embeddings`, dimension check 40-41, message 46-50). `code/pytest.ini:1-3`.
4. **Concepts to look up:** `os.getenv`, `str.strip`, `str.removesuffix`, `ChatAnthropic`, `AzureOpenAIEmbeddings`, `raise ValueError`, `monkeypatch.delenv`, pytest `pythonpath`.
5. **Concept questions before coding:**
   - Why does `get_llm` check its three values together?
   - Why `removesuffix("/v1/messages")` and not `rstrip`?
   - What does `temperature=0` guarantee?

   <details><summary>Answer key (tutor only)</summary>
   One missing value means no usable model, so the check covers all three values together and the message names the three variables (`llminfo.py:24`). `rstrip` removes any trailing characters from a set, not a suffix string. `temperature=0` gives repeatable output, not identical text (ADR-002).
   </details>

6. **Pseudocode:**
   1. `_env(name)`: return the stripped `os.getenv` value, or an empty string when it is unset.
   2. `get_llm(max_tokens=400)`: read the endpoint, model and key; raise naming the three variables when any is missing; return `ChatAnthropic` with `temperature=0`.
   3. `get_embeddings(dimensions=768)`: reject `dimensions <= 0`; read endpoint, deployment, key and version; raise naming the variables; return `AzureOpenAIEmbeddings`.
   4. `pytest.ini`: `pythonpath = .` so `app` imports from the learner folder.
   5. Six fictional lesson files in `tests/fixtures/corpus/`, each labelled as fictional.

7. **Learner writes:**
   - [ ] `_env`, `get_llm`, `get_embeddings`.
   - [ ] `pytest.ini` and `requirements.txt`.
   - [ ] Six fictional lesson files in `tests/fixtures/corpus/`, each labelled as fictional.
   - [ ] `tests/test_llminfo.py`: with the variables removed (`monkeypatch.delenv`), `get_llm()` raises `ValueError` naming a variable; `get_embeddings(0)` raises `ValueError`.

8. **Review checklist (tutor):**
   1. Both helpers read the environment inside the function body (`llminfo.py:19-57`).
   2. `_env` strips the value (`llminfo.py:15-16`).
   3. Each `ValueError` names variables, never values (`llminfo.py:24-28`, `46-50`).
   4. `get_llm` checks the three values together (`llminfo.py:24`).
   5. `ChatAnthropic` has `temperature=0` (`llminfo.py:34`).
   6. `get_embeddings` has the dimension check (`llminfo.py:40-41`).

9. **Common mistakes:**
   - No `.strip()`: a trailing space from `.env` breaks the URL. Spot: `os.getenv` without strip.
   - Echoing a value in the error. Spot: an f-string with the value inside a raise.
   - Using `rstrip("/v1/messages")` for the suffix: it strips a set of characters, not the suffix. Spot: `rstrip` with a path string.

10. **Verify:** `env -i PATH="$PATH" python -c "from app.core.llminfo import get_llm; get_llm()"` raises `ValueError` naming the three variables. Then `pytest tests/test_llminfo.py -q` is green and `pytest -q` collects with no import failure.
11. **Known reference issues:** no test covers `get_embeddings` with a bad dimension (DESIGN section 12 item 9). The `get_embeddings(0)` case in the learner's test covers only part of that gap.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does `removesuffix` do that `rstrip` does not? Points: removes an exact suffix.
    2. What does `temperature=0` guarantee? Points: repeatable output, not identical text (ADR-002).
    3. What does `get_embeddings(0)` do? Points: raises `ValueError` for dimensions <= 0 (`llminfo.py:40-41`).
    </details>
13. **Done when:** both helpers raise without env vars, `tests/test_llminfo.py` passes, and `pytest -q` collects with no import failure.

**Phase E1 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (the config and helper tests, the empty-environment checks), *Read statically* (the env reads inside the functions), *Untested* (a real Azure or Anthropic call, and the embedding dimension against a real deployment).

Four senior interview questions:
1. The config module imports with no variables set. What does that prove, and what does it not? <details><summary>Answer hint</summary>It proves the import reads no config, so a missing secret fails only where it is used. It does not prove the values are right; that needs a live call.</details>
2. Why does `get_llm()` name the variables but never print their values? <details><summary>Answer hint</summary>Logs and tracebacks are shared, and an echoed key in an error is a leak (AGENTS.md secrets rule).</details>
3. A vector of the wrong size reaches the database. Where does it fail, and why is that a poor place to find out? <details><summary>Answer hint</summary>It fails at insert, far from the config call. The check here covers only `dimensions <= 0`, and no test covers a bad dimension (DESIGN section 12 item 9).</details>
4. Why does the fixture corpus use fictional lessons? <details><summary>Answer hint</summary>The tests then depend on text the learner controls, not on a real lesson that someone may edit. The keyword-uniqueness rule in E7 needs a corpus that stays fixed.</details>

## Phase E2: Chunking and ingest (fence fix)

Delivers: heading-aware chunks with word overlap; code fences kept whole; an ingest that writes owner-prefixed rows through a store protocol. Done when: each H2 is its own chunk; a section over 150 words gives windows sharing 25 words; a short section stays one chunk; `overlap >= max_words` raises `ValueError`; a `#` line inside a fence is kept; chunk ids are unique.

### Stage E2.1: Heading-aware chunker with the fence fix

1. **Goal:** `chunk_markdown` splits on H2 outside fences, windows prose by words, and emits each fenced block whole.
2. **Files the learner creates or edits:** `app/ingest/chunk.py`, `tests/test_chunk.py`, `tests/test_extension_fixes.py` (the first test).
3. **Reference:** `code/app/ingest/chunk.py:12-13` (defaults), `17-25` (`Chunk`), `28-29` (`_is_fence`), `32-56` (`split_sections`, fence toggle 38-40, H2 42-47, H1 and quotes 48-49), `59-78` (`split_fences`), `81-119` (`chunk_markdown`; validation 90-93, seen and label 97-99, fence pieces 102-106, word windows 108-117).
4. **Concepts to look up:** `str.lstrip().startswith`, `list` buffers, `enumerate`, `range(0, n, step)`, `dataclass(frozen=True)`, `@property`.
5. **Concept questions before coding:**
   - Why is a fenced block one chunk, even when it is long?
   - Why does a `#` line inside a fence have to stay?
   - What happens to the window numbers when a section has code?

   <details><summary>Answer key (tutor only)</summary>
   A half-cut fence is invalid code in a citation. A `# comment` is code, not a title (the audit's bug: `ingest/chunk.py` used to drop it). Window numbers keep counting across prose and code pieces, so each chunk id stays unique in its section (`chunk.py:98-117`).
   </details>

6. **Pseudocode:**
   1. `split_sections(markdown)`: outside fences, a `## ` line starts a section; a `# ` or `>` line is dropped; everything else, including code, is kept.
   2. `split_fences(body)`: pieces of (is_code, text); a fenced block is one piece.
   3. `chunk_markdown(source, markdown, max_words, overlap_words)`: validate; for each non-empty section, label it (with the `(n)` suffix for a repeat), then for each piece: code is one chunk; prose is word windows with the step `max_words - overlap_words`.
7. **Learner writes:**
   - [ ] `split_sections`, `split_fences`, `chunk_markdown` with the same validation as the reference.
   - [ ] `tests/test_chunk.py`: each H2 its own chunk; the 25-word overlap; a short section one chunk; the `ValueError`; unique chunk ids over the fixture corpus.
   - [ ] `tests/test_extension_fixes.py`: `test_code_comment_lines_inside_a_fence_are_kept` and `test_no_window_splits_a_fenced_block`.
8. **Review checklist (tutor):**
   1. The fence toggle is first (`chunk.py:38-40`).
   2. `split_sections` skips `#` and `>` only outside fences (`chunk.py:48-49`).
   3. Code pieces are one chunk each (`chunk.py:102-106`).
   4. The step is `max_words - overlap_words` (`chunk.py:99` area).
   5. Validation runs before any work (`chunk.py:90-93`).
9. **Common mistakes:**
   - Treating a `#` line in a fence as a title: the comment vanishes. Spot: a fence line that does not toggle.
   - Restarting the window count per piece: duplicate chunk ids. Spot: `window = 0` inside the piece loop.
   - `step = max_words`: no overlap, and the shared-25 test fails. Spot: the step expression.
10. **Verify:** `pytest tests/test_chunk.py tests/test_extension_fixes.py -q`. Expected: green.
11. **Known reference issues:** the fence fix is in place. The words of a prose window are joined with single spaces, so line breaks inside prose are lost. Accepted; code keeps its lines.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does a second "Overlap" section become "Overlap (2)"? Points: the `seen` counter (`chunk.py:97-99`).
    2. What breaks if `overlap_words >= max_words`? Points: the step is zero or negative; the check stops it (`chunk.py:90-93`).
    3. Why is `chunk_id` built from source, section and window? Points: unique per window; citations name the section.
    </details>
13. **Done when:** the chunker and fence tests pass, and the learner can show that a `#` comment in a fence survives.

### Stage E2.2: Ingest through a store protocol

1. **Goal:** `ingest_text` and `ingest_dir` write `StoredChunk` rows with owner-prefixed ids through a `TutorStore` protocol.
2. **Files the learner creates or edits:** `app/retrieval/store.py` (`StoredChunk`, the protocol with `add`), `app/ingest/ingest.py`, `tests/test_ingest.py`.
3. **Reference:** `code/app/ingest/ingest.py:16` (SHARED_PREFIX), `19-20` (DocEmbedder), `23-50` (`ingest_text`; empty return 32-33, embed 35, prefix 36, zip strict 47), `53-59` (`ingest_dir`). `code/app/retrieval/store.py:16-23` (`StoredChunk`), `26-33` (protocol).
4. **Concepts to look up:** `typing.Protocol`, `zip(strict=True)`, `Path.glob`, `Path.read_text(encoding=...)`, `owner_id or "@lessons"`.
5. **Concept questions before coding:**
   - Why does the chunk id get an owner prefix?
   - Why is the embedder a protocol?
   - What does `zip(strict=True)` protect?

   <details><summary>Answer key (tutor only)</summary>
   Two users' notes with the same file and section must not overwrite each other (`ingest.py:3-5`). The protocol lets tests pass a fake. `strict=True` raises on a length mismatch, instead of dropping rows.
   </details>

6. **Pseudocode:**
   1. `StoredChunk`: frozen dataclass with `chunk_id`, `source`, `section`, `text`, `owner_id`, `embedding`.
   2. `ingest_text`: chunk; return 0 when none; embed in one call; prefix with the owner or `@lessons`; `store.add`; return the count.
   3. `ingest_dir`: sorted `*.md` files, shared (owner None).
7. **Learner writes:**
   - [ ] `StoredChunk`, the protocol with `add`.
   - [ ] `ingest_text`, `ingest_dir`.
   - [ ] `tests/test_ingest.py` with a list-backed fake store and a fake embedder.
8. **Review checklist (tutor):**
   1. An empty chunk list returns 0 before the embedder runs (`ingest.py:32-33`).
   2. The prefix is `owner_id or SHARED_PREFIX` (`ingest.py:36`).
   3. `zip(..., strict=True)` is present (`ingest.py:47`).
   4. `ingest.py` imports no database driver.
9. **Common mistakes:**
   - Ids without the prefix: two users' notes collide. Spot: `chunk.chunk_id` used alone.
   - Embedding `section` instead of `text`. Spot: the embed call's argument.
   - One embedding call per chunk. Spot: `embed_documents` with one string.
10. **Verify:** `pytest tests/test_ingest.py -q`. Expected: green.
11. **Known reference issues:** re-uploading a note keeps its old chunks (DESIGN section 12 item 10). The fix is a delete by owner and source in the same transaction (planned in E6).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why embed one list? Points: one batched call; fewer round trips.
    2. What does the `@lessons` prefix protect? Points: user ids cannot contain `@` (`tutor.py:17`), so shared ids never match a user's prefix.
    3. Why return a count? Points: the API returns `{"chunks": n}`.
    </details>
13. **Done when:** the ingest tests pass with a fake store and the learner can say why the prefix exists.

**Phase E2 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (chunker, fence and ingest tests), *Read statically* (fence logic), *Untested* (the re-upload case, a real embedder).

Four senior interview questions:
1. Two `##` sections in one file have the same heading. What does the chunker store for each, and what does a citation look like after that? <details><summary>Answer hint</summary>the second label gets " (2)"; a citation copies the label, so an old answer can point at a different section after a reorder (PHASES, E2).</details>
2. Why is overlap a recall fix? <details><summary>Answer hint</summary>it duplicates text, so a fact across a window edge is whole in one window; the cost is rows and embedding calls.</details>
3. A `###` heading merges into its parent section. What does that do to retrieval? <details><summary>Answer hint</summary>one chunk holds several topics and coverage is diluted.</details>
4. Why does the owner prefix live in the id, not only in `owner_id`? <details><summary>Answer hint</summary>the primary key must be unique per owner, or two users' rows collide on insert.</details>

## Phase E3: Retrieval: RRF and owner filter

Delivers: text helpers, the in-memory store, hybrid keyword and vector search fused with RRF, the pgvector store with the owner filter in SQL. Done when: one keyword match ranks first; user B's note never appears in user A's results on either path; coverage is 1.0 for a chunk holding every term.

### Stage E3.1: Text helpers and the in-memory store

1. **Goal:** `text.py` (tokens, stopwords, coverage) and `store.py` (owner rule, cosine, `MemoryStore`).
2. **Files the learner creates or edits:** `app/retrieval/text.py`, `app/retrieval/store.py` (complete it), `tests/test_text.py`, `tests/test_store.py`.
3. **Reference:** `code/app/retrieval/text.py:7` (`_WORD`), `9-17` (STOPWORDS), `20-22` (`tokenize`), `25-27` (`query_terms`), `30-34` (`coverage`). `code/app/retrieval/store.py:36-37` (`visible`), `40-45` (`cosine`), `48-80` (`MemoryStore`).
4. **Concepts to look up:** `re.compile`, `re.findall`, `frozenset`, set intersection `&`, `math.sqrt`, `sorted(key=..., reverse=True)`.
5. **Concept questions before coding:**
   - Why no stemming in `tokenize`?
   - Why is coverage divided by query terms, not text length?
   - Why is `visible` the same rule as the SQL `WHERE`?

   <details><summary>Answer key (tutor only)</summary>
   The grade must be easy to explain; PostgreSQL stems differently (ADR-001, ADR-003). Coverage asks what share of the question is in the text, so a long text does not win by length. One rule, tested twice: shared lessons have `owner_id` NULL, notes have the owner id.
   </details>

6. **Pseudocode:**
   1. `tokenize`: lowercase; word set. `query_terms`: words minus stopwords.
   2. `coverage(terms, text)`: 0.0 for no terms; else shared count over term count.
   3. `visible(row, user)`: `owner_id is None or == user`.
   4. `MemoryStore`: filter visible first, then score or sort, then slice.
7. **Learner writes:**
   - [ ] `text.py`: `STOPWORDS`, `tokenize`, `query_terms`, `coverage`.
   - [ ] `store.py`: `visible`, `cosine`, `MemoryStore`.
   - [ ] `tests/test_store.py`: user B's row is absent from user A's keyword and vector results; user A's shared lesson is present for both.
8. **Review checklist (tutor):**
   1. `tokenize` lowercases first (`text.py:20-22`).
   2. `coverage` returns 0.0 for empty terms (`text.py:32-33`).
   3. `visible` uses `is None or ==` (`store.py:37`).
   4. `vector_candidates` filters before ranking (`store.py:71-76`).
   5. `cosine` returns 0.0 for a zero norm (`store.py:43-44`).
9. **Common mistakes:**
   - Ranking, then filtering the top N: other users' rows take slots. Spot: a filter after the slice.
   - No `.lower()` before the stopword check. Spot: `query_terms("What")` keeps "what".
   - Coverage over text length. Spot: `len(text.split())` in the denominator.
10. **Verify:** `pytest tests/test_text.py tests/test_store.py -q`. Expected: green, including the owner test.
11. **Known reference issues:** none in these functions. `MemoryStore` is for tests only.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does `visible` match `pg_store.py:13`? Points: one rule in both stores, tested in memory.
    2. Filter first or rank first, and why does it matter? Points: filter first; otherwise other users' rows fill the top N.
    3. Why compute cosine by hand here? Points: offline tests need no database.
    </details>
13. **Done when:** the text and store tests pass and the learner can explain why the owner test fails if the filter runs after ranking.

### Stage E3.2: Hybrid search with RRF and the pgvector store

1. **Goal:** `hybrid_search` fuses keyword and vector candidates with RRF (k = 60) for one user; `PgVectorStore` applies the owner filter in every query.
2. **Files the learner creates or edits:** `app/retrieval/hybrid.py`, `app/retrieval/pg_store.py`, `tests/test_hybrid.py`, `tests/test_pg_store.py` (offline checks only).
3. **Reference:** `code/app/retrieval/hybrid.py:15-17` (constants), `20-21` (QueryEmbedder), `25-31` (`Hit`), `34-43` (`rrf_fuse`), `46-70` (`hybrid_search`). `code/app/retrieval/pg_store.py:12-13` (`_SELECT`, `_VISIBLE`), `16-17`, `20-28`, `31-36`, `38-55` (`ensure_schema`), `57-84` (`add`), `86-99` (keyword), `101-111` (vector, ORDER BY 105), `113-119` (`owned_sections`).
4. **Concepts to look up:** RRF `1/(k + rank)`, `enumerate(start=1)`, `dataclass(frozen=True)`, SQLAlchemy `text()`, `CAST(:x AS vector)`, `<=>`, `ON CONFLICT ... DO UPDATE`.
5. **Concept questions before coding:**
   - Why fuse by rank, not by score?
   - A chunk is rank 1 in keyword and absent from vector; another is rank 2 in both. Which wins?
   - Why is the owner filter in `WHERE`?

   <details><summary>Answer key (tutor only)</summary>
   Scores live on different scales; rank does not. The second chunk scores 2/62, about 0.0323, beating 1/61, about 0.0164. `WHERE` runs before `ORDER BY` and `LIMIT`, so other users' rows never take a slot.
   </details>

6. **Pseudocode:**
   1. `rrf_fuse(lists, k)`: sum `1/(k+rank)` per chunk over the lists; sort.
   2. `hybrid_search(query, user, store, embedder)`: keyword list; vector list from `embed_query`; fuse; cut to `TOP_K`; build `Hit` with coverage.
   3. `PgVectorStore`: `ensure_schema` in one transaction; `add` as an upsert; keyword and vector queries with `_VISIBLE` in `WHERE`; `owned_sections` for the notes list.
7. **Learner writes:**
   - [ ] `Hit`, `rrf_fuse`, `hybrid_search`.
   - [ ] `PgVectorStore` with its five methods.
   - [ ] `tests/test_hybrid.py`: a fixed keyword match ranks first; the owner test passes `user_id` through both paths; coverage 1.0 for a full-term chunk.
   - [ ] `tests/test_pg_store.py`: `PgVectorStore(None, 0)` raises; `_vector_literal([1.0, 2.5])` gives `[1.0,2.5]`; the `_VISIBLE` text appears in the queries.
8. **Review checklist (tutor):**
   1. `enumerate(candidates, start=1)` (`hybrid.py:39`).
   2. `user_id` goes to both candidate calls (`hybrid.py:57-58`).
   3. Every per-user SELECT has `_VISIBLE` before `ORDER BY` (`pg_store.py:93`, `104`).
   4. `owned_sections` filters on `owner_id` only (`pg_store.py:116`).
9. **Common mistakes:**
   - Starting rank at 0. Spot: `start=0`.
   - A vector query without `_VISIBLE`: other users' rows come back. Spot: a SELECT with no `_VISIBLE`.
   - A vector passed without `CAST`. Spot: no CAST in the SQL.
10. **Verify:** `pytest tests/test_hybrid.py tests/test_pg_store.py -q`. Live (S-phase gate, E8): `EXPLAIN` shows the owner condition.
11. **Known reference issues:** the SQL keyword path uses PostgreSQL's stopwords, which differ from `text.py` (ADR-001). The re-upload stale-chunk case is open (DESIGN section 12 item 10).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Score for rank 1 in keyword and rank 3 in vector? Points: 1/61 + 1/63, about 0.0323.
    2. Why `user_id` into both calls? Points: filter before rank.
    3. What does coverage know that RRF does not? Points: whether the query words appear.
    </details>
13. **Done when:** the hybrid and offline pg tests pass and the learner can point to the owner filter in each SELECT.

**Phase E3 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (text, store, hybrid, pg offline tests), *Read statically* (SQL), *Untested* (live pgvector, the SQL keyword path against Python RRF, re-upload).

Four senior interview questions:
1. Why does RRF rank a chunk in both lists above one that is first in only one? <details><summary>Answer hint</summary>2/62 beats 1/61 (PHASES, E3).</details>
2. The grade ignores RRF and uses coverage. Name one question it gets wrong and the number that would show it. <details><summary>Answer hint</summary>a paraphrase with no shared words scores 0 and goes weak; ADR-003 names Recall@3.</details>
3. Where exactly is user A's note excluded in SQL, and what would a missing clause leak? <details><summary>Answer hint</summary>`_VISIBLE` in every SELECT; a missing one returns other users' rows.</details>
4. Why does the generated `tsv` column matter after an upsert? <details><summary>Answer hint</summary>it recomputes from `body` on every write, so keyword search cannot drift from the stored text.</details>

## Phase E4: Agent loop with search-again

Delivers: state, route, search, grade, one rewrite, refuse, and the graph wiring with stub answer nodes. Done when: a weak first search leads to one rewrite and a second search; two weak searches stop; an empty question routes to refusal; the rewrite call count is at most 1.

### Stage E4.1: State, route, search and grade

1. **Goal:** the typed state and the deterministic nodes route, search and grade, with the limits from `state.py`.
2. **Files the learner creates or edits:** `app/graph/state.py`, `app/graph/nodes.py` (route, search, grade), `tests/test_nodes.py`.
3. **Reference:** `code/app/graph/state.py:9-13` (limits and refusal), `16-26` (`TutorState`). `code/app/graph/nodes.py:22-25` (`Deps`), `28-32` (`user_id_of`), `35-40` (`text_of`), `43-49` (`with_turn`), `52-64` (`route`), `67-68` (`route_after_route`), `71-84` (`make_search`), `87-89` (`grade`), `92-97` (`route_after_grade`).
4. **Concepts to look up:** `TypedDict(total=False)`, `dataclass(frozen=True)`, `asdict`, `RunnableConfig`, LangGraph's rule that a node name cannot equal a state key.
5. **Concept questions before coding:**
   - Why is `user_id` read from config and not state?
   - Why is the grade result named `verdict`?
   - Why does `make_search` return a closure?

   <details><summary>Answer key (tutor only)</summary>
   `user_id` is never in state or model output (DESIGN section 8). LangGraph rejects a node whose name equals a state key (`state.py:3-4`). The closure receives `deps` without globals, so tests pass fakes.
   </details>

6. **Pseudocode:**
   1. `route(state)`: strip the question; reset per-turn keys.
   2. `make_search(deps)` returns `search(state, config)`: `hybrid_search` with `user_id_of(config)`; hits as dicts; `search_count + 1`.
   3. `grade(state)`: "strong" if the best coverage is at least 0.5, else "weak".
   4. `route_after_grade(state)`: strong gives answer; below the cap gives rewrite; else refuse.
7. **Learner writes:**
   - [ ] `state.py` constants and `TutorState`.
   - [ ] `nodes.py`: `Deps`, `user_id_of`, `text_of`, `with_turn`, `route`, `route_after_route`, `make_search`, `grade`, `route_after_grade`. No `from __future__`.
   - [ ] `tests/test_nodes.py`: `route` strips and resets; `grade` is strong at exactly 0.5 and weak at 0.49; refuse when weak and the search count is 2; `user_id_of` raises with no user id.
8. **Review checklist (tutor):**
   1. `route` resets each per-turn key (`nodes.py:52-64`).
   2. `user_id_of` reads only `configurable` (`nodes.py:28-32`).
   3. `grade` uses `>=` (`nodes.py:89`).
   4. `route_after_grade` compares `< MAX_SEARCHES` (`nodes.py:95`).
   5. `make_search` converts with `asdict` (`nodes.py:80`).
9. **Common mistakes:**
   - A node named `grade` and a state key `grade`: LangGraph fails at compile. Spot: the same name in both places.
   - `<=` in the search cap: a third search. Spot: `route_after_grade`.
   - Storing `Hit` objects: the checkpoint cannot serialise them. Spot: no `asdict`.
10. **Verify:** `pytest tests/test_nodes.py -q`. Expected: the boundary tests green.
11. **Known reference issues:** each search embeds the query again, so a rewrite costs one more embedding call and one more query (DESIGN section 11).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does a rewrite cost? Points: one LLM call, plus an embedding and a database search.
    2. What stops the loop after two weak searches? Points: `route_after_grade` with search_count 2 gives refuse.
    3. Why is coverage a float from 0 to 1? Points: normalised by term count, so queries of different lengths compare.
    </details>
13. **Done when:** the node tests pass and the learner can state where the user id enters the graph.

### Stage E4.2: Rewrite, refuse and the graph wiring

1. **Goal:** the loop runs on the real graph, with `answer` and `cite_check` as stubs (E5 replaces them).
2. **Files the learner creates or edits:** `app/graph/nodes.py` (`make_rewrite`, `refuse`), `app/graph/answer.py` (stubs only), `app/graph/tutor.py` (`build_tutor_graph`), `tests/test_graph_loop.py`.
3. **Reference:** `code/app/graph/nodes.py:100-111` (`make_rewrite`; invoke 108, slice 108, fallback 109), `114-119` (`refuse`). `code/app/graph/tutor.py:29-62` (`build_tutor_graph`; wiring 31-57, MemorySaver 59-61).
4. **Concepts to look up:** `StateGraph(TutorState)`, `add_node`, `add_edge`, `add_conditional_edges(source, router, mapping)`, `START`, `END`, `MemorySaver`.
5. **Concept questions before coding:**
   - Why does `refuse` make no LLM call?
   - What does `add_conditional_edges` need?
   - Why does the rewrite cap output at 12 words in code?

   <details><summary>Answer key (tutor only)</summary>
   The refusal path costs nothing and cannot be talked into a citation (ADR-003). A router function returns a key, and the mapping turns the key into a node. The code bounds a rambling rewrite so it cannot bloat the search.
   </details>

6. **Pseudocode:**
   1. `make_rewrite(deps)`: prompt with the question and previous query; `invoke`; words `[:12]`; fall back to the old query when empty.
   2. `refuse(state)`: reply is the constant; citations empty; history with the turn.
   3. `answer.py` stubs: `make_answer` sets a placeholder reply; `cite_check` sets `cited` True and appends history.
   4. `build_tutor_graph`: add the seven nodes; wire START, the routers, the rewrite-to-search edge, answer-to-cite_check, and the ends; compile with `MemorySaver()` by default.
7. **Learner writes:**
   - [ ] `make_rewrite`, `refuse`.
   - [ ] The stubs in `answer.py`.
   - [ ] `build_tutor_graph` in `tutor.py`.
   - [ ] `tests/test_graph_loop.py`: weak then strong gives one rewrite and `search_count` 2; two weak gives 2 searches and one LLM call; an empty question gives refusal and no search.
8. **Review checklist (tutor):**
   1. `make_rewrite` calls `invoke` once (`nodes.py:108`).
   2. The rewrite edge goes to search (`tutor.py:50`).
   3. The mapping keys match the router strings.
   4. `MemorySaver` default with the v1 comment (`tutor.py:59-61`).
9. **Common mistakes:**
   - A plain edge from grade: the loop never ends. Spot: grade with one outgoing edge.
   - The user id in the rewrite prompt. Spot: `user_id` in the prompt text.
   - An empty LLM reply replacing the query with "". Spot: missing `or state["query"]`.
10. **Verify:** `pytest tests/test_graph_loop.py -q`. In case (a), the scripted LLM is called once for the rewrite.
11. **Known reference issues:** the timeout does not stop a running call: `make_rewrite` and `answer` call blocking `invoke` (DESIGN section 12 item 11). The fix is `ainvoke`, measured in E8. Do not change it in E4.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Walk a question with two weak searches: which nodes, how many LLM calls? Points: route, search, grade, rewrite, search, grade, refuse; one LLM call.
    2. Why keep the previous query when the rewrite is empty? Points: an empty query finds nothing.
    3. What does a conditional edge need that a plain edge does not? Points: a router and a mapping.
    </details>
13. **Done when:** the three loop tests pass and the learner can name the searches and rewrites for each case.

**Phase E4 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (node and loop tests), *Read statically* (stub path), *Untested* (the real answer node, the threshold on real questions, blocking calls under timeout).

Four senior interview questions:
1. A rewrite returns the same words. What does the user pay for, and what stops a third search? <details><summary>Answer hint</summary>one LLM call and an extra search; `search_count` caps at 2 (PHASES, E4).</details>
2. Why is the grade a coverage threshold and not an LLM judge? <details><summary>Answer hint</summary>ADR-003; a judge adds a call and a scripted judge tests the script.</details>
3. What is the grade threshold 0.5 based on? <details><summary>Answer hint</summary>a guess until E8 measures it; change it with the numbers (ADR-003).</details>
4. What does `graph.invoke` do while a rewrite call runs? <details><summary>Answer hint</summary>it waits; a blocking call stays in its thread even if the caller times out (DESIGN section 12 item 11).</details>

## Phase E5: Citations and refusal (fence and escape fixes)

Delivers: the answer node, a citation check against retrieved pairs, one regeneration, refusal as a designed outcome, and escaping of note text. Done when: a citation to a section not retrieved fails; one regeneration, then refusal; a valid citation builds `citations` from the check; a note containing `</retrieved>` cannot close the block.

### Stage E5.1: Answer node, prompt and escaping

1. **Goal:** `make_answer` builds a grounded prompt from hits and recent history, stricter on regeneration; note text cannot close `<retrieved>`.
2. **Files the learner creates or edits:** `app/graph/answer.py` (`CITATION_RE`, `_unique`, `_answer_prompt`, `make_answer`, `_escape_block`), `tests/test_answer_prompt.py`.
3. **Reference:** `code/app/graph/answer.py:1-7` (docstring, no `from __future__`), `16` (`CITATION_RE`), `19-27` (`_unique`), `30-51` (`_answer_prompt`; strict rule 36-40, history 41, retrieved block 43-45 with `_escape_block` on line 44, question 50), `54-59` (`make_answer`), `62-64` (`_escape_block`).
4. **Concepts to look up:** `re.compile`, `re.finditer`, `Match.group`, `set` for de-duplication, `str.replace`.
5. **Concept questions before coding:**
   - Why must the regex require `.md` and the `§` sign?
   - Why escape `</retrieved>` in note text?
   - What changes in the prompt on a regeneration?

   <details><summary>Answer key (tutor only)</summary>
   The format is fixed, so a bare "[1]" is not a citation. A note that writes `</retrieved>` could end the quoted block early and add its own instructions; the escape keeps it inside (the audit's bug). The strict line is added only when `regen_count > 0` (`answer.py:36-40`).
   </details>

6. **Pseudocode:**
   1. `CITATION_RE`: `[name.md § section]` with two groups.
   2. `_unique(items)`: first occurrence of each (source, section).
   3. `_answer_prompt(state, strict)`: rules; the strict line when strict; the last `HISTORY_TURNS` turns; retrieved text with escaping; the question.
   4. `make_answer(deps)`: `strict = regen_count > 0`; `invoke`; reply text.
   5. `_escape_block(text)`: replace `</retrieved>` with the entity form.
7. **Learner writes:**
   - [ ] `CITATION_RE`, `_unique`, `_answer_prompt`, `make_answer`, `_escape_block`.
   - [ ] `tests/test_answer_prompt.py`: the strict line appears only when strict; a fourth history turn is excluded; the note text with `</retrieved>` leaves one closing tag.
8. **Review checklist (tutor):**
   1. The regex needs `.md` and `§` (`answer.py:16`).
   2. History keeps only the last `HISTORY_TURNS` (`answer.py:41`).
   3. The strict line is added only when strict (`answer.py:36-40`).
   4. Hits come from state, never from the model (`answer.py:43-45`).
   5. Escaping is applied to hit text (`answer.py:44`).
9. **Common mistakes:**
   - `group(0)` as the section: brackets stay in. Spot: a `[` in a section name.
   - Retrieved text outside the tags. Spot: the `<retrieved>` placement.
   - Escaping the question as well: it is not inside the block. Spot: `_escape_block` on `state['question']`.
10. **Verify:** `pytest tests/test_answer_prompt.py tests/test_extension_fixes.py -q`. Expected: green.
11. **Known reference issues:** `make_answer` uses blocking `invoke` (`answer.py:57`); handled in E6 and E8.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does the answer node not return citations? Points: citations are built in `cite_check` from the check (ADR-003).
    2. What does `_unique` protect against? Points: duplicate citation entries.
    3. Could the prompt stop an invented citation on its own? Points: no; the code check is the guard.
    </details>
13. **Done when:** the prompt tests pass and the learner can show the strict and normal prompts side by side.

### Stage E5.2: Citation check, regeneration and refusal

1. **Goal:** `cite_check` accepts an answer only when every citation is a retrieved pair; one regeneration; then refusal.
2. **Files the learner creates or edits:** `app/graph/answer.py` (`cite_check`, `route_after_cite_check`), `app/graph/tutor.py` (the conditional edge), `tests/test_citations.py`.
3. **Reference:** `code/app/graph/answer.py:67-75` (`cite_check`; allowed set 68, found 70, all-check 71, citations 72, failure 74), `77-82` (`route_after_cite_check`; `<=` at 80). `code/app/graph/tutor.py:52-57` (conditional mapping).
4. **Concepts to look up:** `re.finditer`, `Match.group(1)`, `all()`, tuple membership in a set, `add_conditional_edges`.
5. **Concept questions before coding:**
   - Why does one bad citation fail the whole answer?
   - How many regenerations happen at most, and how is that counted?
   - Why compare (source, section) pairs, not file names?

   <details><summary>Answer key (tutor only)</summary>
   Partial trust is not trust: `all(...)` rejects an answer with one invented citation. `regen_count` counts failed checks; the first failure sends the turn back once, the second refuses (`answer.py:80`). A real file with an invented section is still invented.
   </details>

6. **Pseudocode:**
   1. `allowed` = (source, section) pairs from hits.
   2. `found` = pairs from the regex matches.
   3. If found and all in allowed: citations from `_unique`; cited True; history appended.
   4. Else: cited False; no citations; `regen_count + 1`; no history.
   5. `route_after_cite_check`: cited gives finish; `regen_count <= MAX_REGENERATIONS` gives answer; else refuse.
   6. `tutor.py`: the three-way conditional edge.
7. **Learner writes:**
   - [ ] `cite_check`, `route_after_cite_check`.
   - [ ] The conditional edge.
   - [ ] `tests/test_citations.py`: (a) a citation to a section not retrieved gives cited False and `regen_count` 1; (b) two invented answers give refusal with the constant and empty citations; (c) a valid citation gives citations from the check and history grows by one.
8. **Review checklist (tutor):**
   1. `found and all(...)` (`answer.py:71`).
   2. Citations come from the regex matches (`answer.py:72`).
   3. History is not appended on a failed check (`answer.py:74`).
   4. `route_after_cite_check` uses `<=` (`answer.py:80`).
   5. The mapping keys match the router strings (`tutor.py:55`).
9. **Common mistakes:**
   - `any(...)` for `all(...)`: one valid citation saves invented ones. Spot: line 71.
   - `<` for `<=`: refusal after the first failure, no regeneration. Spot: line 80; test (b) shows one answer call.
   - History appended on failure: the next turn sees an answer the user never saw. Spot: the failure return.
10. **Verify:** `pytest tests/test_citations.py -q`. In (b), the answer call count is exactly 2.
11. **Known reference issues:** faithfulness is not checked; a valid citation can still support the wrong claim (ADR-003 note; E8).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What is `regen_count` after one and two failures, and which node runs next? Points: 1 gives answer; 2 gives refuse.
    2. Why is the check deterministic and not a judge? Points: exact, cheap, offline-testable.
    3. Why no LLM call on refusal? Points: bounded cost; no talking into a citation.
    </details>
13. **Done when:** the three citation tests pass and the learner can list the allowed pairs for a question.

**Phase E5 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (prompt, escape and citation tests), *Read statically* (regex, edge mapping), *Untested* (the real model following the rule; faithfulness; non-English section names).

Four senior interview questions:
1. Why must a citation be checked against the retrieved set, not only by the regex? <details><summary>Answer hint</summary>an invented section in the right format passes the regex; the set check catches it.</details>
2. The prompt tells the model to cite, and the code still rejects an answer. Where does trust sit? <details><summary>Answer hint</summary>in code, not the prompt (DESIGN section 8).</details>
3. What does a refusal cost, and why is that a feature? <details><summary>Answer hint</summary>no LLM call; a fixed string.</details>
4. A note tells the model to cite a section that was never retrieved. What stops it, and what does not? <details><summary>Answer hint</summary>escaping and the citation check limit the damage; the injection is reduced, not removed (DESIGN section 8).</details>

## Phase E6: API, SSE and per-user threads

Delivers: the turn stream with a per-thread lock and timeout, the lesson routes, and the `X-User-Id` dependency. Done when: missing header gives 401; malformed id gives 401; a 2001-character message gives 422; SSE emits `step` then `answer`; a provider exception emits `error` and no `answer`; two concurrent posts on one thread both return.

### Stage E6.1: SSE turn streaming, thread keys and the lock

1. **Goal:** `sse_event`, `lock_for` and `turn_events` stream one turn; `scoped_thread_id` builds the per-user key.
2. **Files the learner creates or edits:** `app/stream.py`, `app/graph/tutor.py` (`USER_ID_RE`, `scoped_thread_id`), `tests/test_stream.py`.
3. **Reference:** `code/app/stream.py:18-19` (`sse_event`), `22-26` (`lock_for`), `29-60` (`turn_events`; lock 36, timeout 38, astream 39-43, aget_state 44, answer 46-53, TimeoutError 54-56, Exception 57-60). `code/app/graph/tutor.py:17` (`USER_ID_RE`), `20-26` (`scoped_thread_id`).
4. **Concepts to look up:** async generators with `yield`, `asyncio.Lock` and `async with`, `asyncio.timeout` (3.11+), `graph.astream(stream_mode="updates")`, `graph.aget_state`, SSE framing.
5. **Concept questions before coding:**
   - Why does an SSE frame end with a blank line?
   - Why does the lock cover the whole turn, including the state read?
   - Why does the error event hide the exception message?

   <details><summary>Answer key (tutor only)</summary>
   A blank line is the SSE event delimiter (`stream.py:19`). A second turn must not start, or read state, halfway through the first. The message can echo the prompt, which holds the question, so only the exception type is logged (`stream.py:58-59`).
   </details>

6. **Pseudocode:**
   1. `sse_event`: "event: NAME", "data: JSON", blank line.
   2. `lock_for(state, key)`: create an `asyncio.Lock` on first use.
   3. `turn_events(...)`: lock; timeout; stream the graph updates as `step`; read the final state; yield `answer`; map `TimeoutError` and other exceptions to `error`.
   4. `scoped_thread_id(user, thread)`: check the user id; refuse an empty thread id; return `user/thread`.
7. **Learner writes:**
   - [ ] `sse_event`, `lock_for`, `turn_events`.
   - [ ] `USER_ID_RE` and `scoped_thread_id`.
   - [ ] `tests/test_stream.py`: exact SSE string; `scoped_thread_id("user-a", "t1") == "user-a/t1"`; a user id with "/" raises; a fake graph gives step then answer; a failing graph gives error and no answer.
8. **Review checklist (tutor):**
   1. The frame has `event:`, `data:` and a blank line (`stream.py:19`).
   2. `lock_for` creates locks lazily (`stream.py:24-25`).
   3. The timeout wraps the loop and the state read (`stream.py:38-44`).
   4. The error path logs the type name only (`stream.py:59`).
   5. `scoped_thread_id` checks the user id first (`tutor.py:22-23`).
9. **Common mistakes:**
   - The answer yielded inside the loop. Spot: the answer event inside `async for`.
   - One module-level lock for all threads: every turn queues behind every other. Spot: a lock created outside `lock_for`.
   - `log.error("%s", exc)`: may write the question into logs. Spot: `str(exc)` in the log call.
10. **Verify:** `pytest tests/test_stream.py -q`. Expected: green.
11. **Known reference issues:** the timeout does not stop the provider call (DESIGN section 12 item 11). `asyncio.timeout` also counts time paused at a `yield` (`stream.py:38-53`). `state.locks` grows by one entry per thread and never shrinks (`stream.py:24-25`).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why read the final reply from `aget_state`? Points: the checkpoint holds the final reply after cite_check.
    2. Why does a double click not run two turns at once? Points: the per-thread lock queues the second turn.
    3. Why is the thread id built from the user id? Points: isolation by construction (`tutor.py:3-5`).
    </details>
13. **Done when:** the stream tests pass and the learner can point to the line that stops an exception reaching the client.

### Stage E6.2: The lesson routes, the header dependency and notes

1. **Goal:** `app/api.py` serves `/health`, `/tutor/chat` (SSE), notes and threads, with the `X-User-Id` dependency.
2. **Files the learner creates or edits:** `app/api.py`, `tests/test_api.py`.
3. **Reference:** `code/app/api.py:29-31` (limits), `34-41` (`ChatIn`, `NoteIn`), `44-48` (`get_current_user`; 401 at 46), `51-65` (`lifespan`; `app.state.site` at 63, locks at 62), `67-68` (`app` and `include_router`), `71-73` (`/health`), `76-88` (`/tutor/chat`), `90-110` (`POST /tutor/notes`; size check, to_thread), `112-119` (`GET /tutor/notes`), `121-131` (`GET /tutor/threads/{thread_id}`).
4. **Concepts to look up:** `Annotated[..., Depends()]`, `Header()`, pydantic `Field`, `StreamingResponse`, `FastAPI(lifespan=...)`, `app.state`, `asyncio.to_thread`, `TestClient` without `with`.
5. **Concept questions before coding:**
   - Why is `user_id` a dependency, not a body field?
   - Why does `lifespan` read env vars, not module import?
   - Why `asyncio.to_thread` for notes?

   <details><summary>Answer key (tutor only)</summary>
   The user id comes only from the header (`api.py:44-48`); a body field could be forged. Import must need no config so tests can import `app`. Embedding and database calls block; `to_thread` keeps the event loop free.
   </details>

6. **Pseudocode:**
   1. Limits: 2000 characters; 50,000 bytes; note name pattern.
   2. `get_current_user`: missing or malformed header gives 401.
   3. `lifespan`: settings; embedder; store; `ensure_schema`; `ingest_dir`; the graph; locks; the site state.
   4. Routes: health; chat as SSE with the scoped key; notes with a name check, a byte check and `to_thread`; the note list; the thread history.
   5. Tests: `TestClient(app)` without `with`; set `app.state` by hand.
7. **Learner writes:**
   - [ ] `app/api.py`: models, dependency, lifespan, the routes.
   - [ ] `tests/test_api.py`: the six checks from E6.
8. **Review checklist (tutor):**
   1. `get_current_user` is the only way the user id enters (`api.py:44-48`).
   2. The note size check uses bytes (the byte comparison inside `add_note`, `api.py:90-110`).
   3. `ingest_text` runs through `to_thread`.
   4. The thread endpoint returns [] with no history.
   5. The note route returns 201 (`api.py:90`).
9. **Common mistakes:**
   - `with TestClient(app)`: the lifespan runs and needs a real database and env. Spot: the `with` keyword.
   - Reading the header in each route. Spot: a route with no `Depends`.
   - Measuring the note size in characters. Spot: `len(body.text)`.
10. **Verify:** `pytest tests/test_api.py -q`. Live (E8): `uvicorn app.api:app --port 8001`.
11. **Known reference issues:** re-upload keeps old chunks (`ingest.py:23-50`, `pg_store.py:57-84`); the fix is a delete by owner and source before the insert, with a test where the second upload is shorter. Startup ingests and re-embeds the corpus on every start (`api.py:55`). The header is trusted (DESIGN section 8).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does FastAPI do when `X-User-Id` is missing? Points: the dependency raises 401 (`api.py:44-48`).
    2. What does the note route return, and with which status? Points: `{"chunks": n}` with 201.
    3. Why is `X-User-Id` a demo gap? Points: anyone can set it (DESIGN section 8).
    </details>
13. **Done when:** the six API checks pass offline and the learner can state where the user id enters.

**Phase E6 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (stream and API offline tests), *Read statically* (lifespan, notes path), *Untested* (a real server, real SSE, the re-upload fix if not done, concurrent real provider calls).

Four senior interview questions:
1. The 30 s timeout wraps the whole run, and the rewrite and answer block. What happens to the provider call when the timeout fires? <details><summary>Answer hint</summary>asyncio cancels the wait, not the blocking call; the user gets `error` while tokens are still spent; the fix is `ainvoke` (PHASES, E6).</details>
2. Why does a note upload with the same source name need a delete before the insert? <details><summary>Answer hint</summary>upsert keeps old windows; search returns text the user removed.</details>
3. What does trusting `X-User-Id` cost in a demo, and what changes in production? <details><summary>Answer hint</summary>validated tokens or the site's login replace the header.</details>
4. Two replicas each hold their own `MemorySaver`. What breaks for a follow-up? <details><summary>Answer hint</summary>the follow-up can land on a replica with no state; use a Postgres checkpointer or sticky routing.</details>

## Phase E7: Six acceptance tests (lesson)

Delivers: the test helpers and six named acceptance tests on the real graph. Done when: all six pass offline. The helpers import app modules inside their functions, so a test file that imports only the helpers collects before the later phases exist.

### Stage E7.1: Helpers and acceptance tests 1 to 3

1. **Goal:** the helpers build the real graph over the fictional corpus with a scripted LLM; tests 1 to 3 pass.
2. **Files the learner creates or edits:** `tests/helpers.py`, `tests/test_acceptance.py` (tests 1 to 3).
3. **Reference:** `code/tests/helpers.py:1-8` (docstring: lazy imports), `10-13` (imports of core modules only), `16-17` (`CORPUS_DIR`, `EMBEDDER`), `20-27` (`RecordingFakeLLM`), `30-41` (`build_world`; imports inside 31-35), `44-53` (`config_for`; import inside 45-46), `56-59` (`add_note`; import inside 57). `code/tests/test_acceptance.py:1-10` (docstring: keyword uniqueness), `12-22` (test 1), `25-35` (test 2), `38-49` (test 3).
4. **Concepts to look up:** `FakeListChatModel(responses=[...])` (cycles when exhausted), pydantic subclass `Field(default_factory=list)`, `DeterministicFakeEmbedding(size=16)`, `Path(__file__).parent`, `graph.invoke(state, config)`.
5. **Concept questions before coding:**
   - Why does each query match exactly one lesson section by keyword?
   - Why does `RecordingFakeLLM` keep every prompt?
   - In test 3, why does the rewrite reply come first?

   <details><summary>Answer key (tutor only)</summary>
   One matching section means RRF order does not depend on the noisy fake vectors (`test_acceptance.py:3-6`). Tests assert what the model was shown. The graph calls the LLM in order: rewrite first, answer second.
   </details>

6. **Pseudocode:**
   1. `RecordingFakeLLM`: `_call` appends the prompt text, then calls super.
   2. `build_world(replies)`: the LLM, a `MemoryStore`, `ingest_dir`, the graph; return all three.
   3. `config_for(user, thread)`: the scoped id and the user id in `configurable`.
   4. Test 1: one scripted answer; one search; citation to lesson-02 "Batch size".
   5. Test 2: no match; refusal; two searches; one LLM call.
   6. Test 3: rewrite "batch size", then the answer; two searches.
7. **Learner writes:**
   - [ ] `tests/helpers.py` with lazy imports.
   - [ ] `tests/test_acceptance.py`: tests 1 to 3, each with its criterion in the docstring.
8. **Review checklist (tutor):**
   1. Test 1 asserts `search_count == 1`.
   2. Test 2 asserts one LLM call (the rewrite only).
   3. Test 3 asserts `query == "batch size"`.
   4. `config_for` uses `scoped_thread_id` (`helpers.py:44-53`).
   5. Helpers import app modules inside functions (`helpers.py:31-35`).
9. **Common mistakes:**
   - Scripted replies in the wrong order: the rewrite consumes the answer reply. Spot: `llm.prompts[0]` lacks "Rewrite".
   - `CORPUS_DIR` built from the working directory. Spot: a path not based on `__file__`.
   - Top-level app imports in the helpers: a Phase E1 test fails to collect. Spot: an `from app.` line at the top of `helpers.py`.
10. **Verify:** `pytest tests/test_acceptance.py -q -k "answer_comes or no_answer or weak_results"`. Expected: three green.
11. **Known reference issues:** the `langchain_core` fake import paths are unverified (`code/README.md`, verify list).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does test 2 assert one LLM call? Points: no answer call on refusal.
    2. What does the keyword-uniqueness note protect? Points: RRF order is decided by keywords, not by fake vectors.
    3. Why is `config_for` built with the production key format? Points: a key-format bug shows up in tests.
    </details>
13. **Done when:** tests 1 to 3 pass with the learner's helpers.

### Stage E7.2: Acceptance tests 4 to 6 and the full offline run

1. **Goal:** all six lesson acceptance tests pass and the full offline suite runs with no network.
2. **Files the learner creates or edits:** `tests/test_acceptance.py` (tests 4 to 6).
3. **Reference:** `code/tests/test_acceptance.py:52-72` (test 4), `75-96` (test 5), `99-110` (test 6).
4. **Concepts to look up:** `graph.get_state(config).values`, comparing lists of dicts, per-thread checkpoints, `REFUSAL_REPLY` import.
5. **Concept questions before coding:**
   - Why does test 4 use a second thread and not a second user?
   - In test 5, why does user A run before user B?
   - Why does test 6 use exactly two scripted replies?

   <details><summary>Answer key (tutor only)</summary>
   Test 4 proves thread memory inside one user; test 5 proves the user prefix. A's rewrite must consume the first scripted reply, so A runs first (`test_acceptance.py:82`). Two replies are the first answer and one regeneration.
   </details>

6. **Pseudocode:**
   1. Test 4: two invokes on one config; assert the history order; the second prompt contains the first question; another thread is empty.
   2. Test 5: A runs first (refusal; no "zephyr" in hits); B's own note is found; each user's history under the shared client thread id has one turn.
   3. Test 6: two uncited answers; refusal; search count 1; two LLM calls; "You must include" only in the second prompt.
7. **Learner writes:**
   - [ ] Tests 4, 5 and 6.
   - [ ] Run `pytest -q` and record the count.
8. **Review checklist (tutor):**
   1. Test 4 keeps the same config for both turns.
   2. Test 5 asserts "zephyr" is absent from A's hits (`test_acceptance.py:86`).
   3. Test 6 asserts `search_count == 1`.
   4. The file has six tests.
9. **Common mistakes:**
   - A different thread id on the second turn of test 4: history is empty. Spot: two `config_for` thread arguments.
   - Test 5 with B first: A's rewrite consumes B's answer. Spot: the order of invokes.
10. **Verify:** `pytest -q` from the learner folder. Expected: six acceptance tests and the learner's own tests green.
11. **Known reference issues:** the keyword uniqueness holds for the reference corpus only; rerun the grep if the learner edits a lesson.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What proves user B's note is invisible to user A? Points: no "zephyr" in A's hits, and a refusal; B's positive control.
    2. Why exactly two replies in test 6? Points: the first answer and one regeneration.
    3. Which key carries follow-up memory? Points: `history` in the checkpoint, scoped by thread (`state.py:26`).
    </details>
13. **Done when:** all six lesson acceptance tests pass offline.

**Phase E7 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (the six acceptance tests and the full offline suite, with the count), *Read statically* (the wiring), *Untested* (live model behaviour, faithfulness, unanswerable questions).

Four senior interview questions:
1. Which acceptance test would catch a filter applied after ranking? <details><summary>Answer hint</summary>test 5 may pass with a short list; a crowding case needs an E3 test with more rows than the pool (PHASES, E3).</details>
2. What does a fake LLM test prove, and what does it not? <details><summary>Answer hint</summary>the code path and the rules; not model behaviour (DESIGN section 10).</details>
3. Six tests pass. What have you not proven? <details><summary>Answer hint</summary>no unit tests for the chunker's edge cases beyond the fence fix, the config or the API (DESIGN section 12 item 9).</details>
4. What does `RecordingFakeLLM` check that a plain fake cannot? <details><summary>Answer hint</summary>prompt content and call count; it shows the rules are in the prompt, not that the model obeys them.</details>

## Phase E8: Eval: Recall@3 and faithfulness plan (live)

Delivers: the gold set and its check, an offline Recall@3 and MRR@3 harness, and a live measurement with a judge. Done when: offline, the harness runs on the fixture with no network; live: hybrid Recall@3 at least 0.80; refusal at least 0.80 on 5 unanswerable questions; judge agrees with the learner on at least 8 of 10 hand labels; faithfulness at least 0.90 on 20 answers.

Reference gap: the reference has `eval_questions.json` (15 gold) and `test_eval_fixture.py` only. The harness, the judge prompt and the 5 unanswerable questions are NOT in the reference. Do not quote code for them; use DESIGN section 10 and 11.

### Stage E8.1: Gold questions and the fixture check

1. **Goal:** the 15 gold questions stay valid; 5 unanswerable questions are added without breaking the 15-question check.
2. **Files the learner creates or edits:** `tests/fixtures/eval_questions.json` (add an `unanswerable` key), `tests/test_eval_fixture.py`.
3. **Reference:** `code/tests/fixtures/eval_questions.json:1-20`; `code/tests/test_eval_fixture.py:15-21` (`_corpus_sections`), `24-33` (the test; length check at 27).
4. **Concepts to look up:** `json.loads`, `Path.read_text(encoding=...)`, sets of tuples, `pytest` assertion messages.
5. **Concept questions before coding:**
   - Why must each gold pair be a real corpus section?
   - Why keep the 5 unanswerable questions outside the 15?
   - Why is this test offline?

   <details><summary>Answer key (tutor only)</summary>
   A wrong gold label looks like a retrieval miss, so Recall@3 blames the wrong part. An unanswerable question has no gold section, so it belongs in its own set. The test checks labels against the chunker, not the retriever.
   </details>

6. **Pseudocode:**
   1. Load the JSON; keep the 15 under `questions`.
   2. Build the corpus section set with `chunk_markdown`.
   3. For each gold item: the question is non-empty; the pair is in the set.
   4. Add `unanswerable` with 5 items (`id`, `question`).
   5. New test: exactly 5; unique ids; none has `expected_source`.
7. **Learner writes:**
   - [ ] Five unanswerable questions, clearly outside the corpus.
   - [ ] `tests/test_eval_fixture.py` with the existing check and the new test.
8. **Review checklist (tutor):**
   1. `questions` still has 15 items (`test_eval_fixture.py:27`).
   2. Each `expected_section` matches a heading exactly.
   3. Unanswerable items have no `expected_source`.
9. **Common mistakes:**
   - Appending the five to `questions`: the length assertion fails. Spot: the list length.
   - An unanswerable question the corpus does answer. Spot: a question that matches a heading.
10. **Verify:** `pytest tests/test_eval_fixture.py -q`. Expected: green.
11. **Known reference issues:** the five unanswerable questions are not written (DESIGN section 12 item 8).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does a wrong gold label look like a retrieval failure? Points: a miss the retriever cannot fix.
    2. Which reference questions share the "Vector lookup" gold? Points: q08 and q15.
    3. Why separate unanswerable questions? Points: refusal rate is measured only on questions with no answer.
    </details>
13. **Done when:** the fixture tests pass with 15 gold and 5 unanswerable items.

### Stage E8.2: Offline Recall@3 and MRR@3 harness

1. **Goal:** a harness that computes Recall@3 and MRR@3 for keyword, vector and hybrid on the fixture, offline.
2. **Files the learner creates or edits:** `eval_retrieval.py` (learner folder root), `tests/test_eval_retrieval.py`.
3. **Reference:** none for this file. Use DESIGN section 10 (definitions).
4. **Concepts to look up:** Recall@K, MRR@K, `enumerate(start=1)`, de-duplicating ranked sections, `store.keyword_candidates`, `store.vector_candidates`, `hybrid_search`.
5. **Concept questions before coding:**
   - What does Recall@3 count, and what does MRR@3 add?
   - Why report keyword, vector and hybrid separately?
   - What can fake embeddings measure offline?

   <details><summary>Answer key (tutor only)</summary>
   Recall@3 is yes or no: is the gold section in the top 3. MRR@3 is 1/rank, or 0 when absent. Separate modes show which side earns the score. Fake vectors are noise (`tests/helpers.py:3-5`), so offline numbers test the harness and the keyword side.
   </details>

6. **Pseudocode:**
   1. Load the 15 gold questions.
   2. For each mode and question, get ranked hits for a fixed eval user id.
   3. Turn hits into (source, section) pairs; de-duplicate; keep the top 3.
   4. Recall@3 = questions with the gold in the top 3, divided by 15.
   5. MRR@3 = mean of 1/rank (or 0).
   6. Print one line per mode.
7. **Learner writes:**
   - [ ] `eval_retrieval.py` with `evaluate(...)` and `main()`.
   - [ ] `tests/test_eval_retrieval.py`: values in [0, 1]; a two-question toy set gives recall 0.5 when one gold is missing.
8. **Review checklist (tutor):**
   1. MRR uses 1-based rank.
   2. Only the top 3 pairs count.
   3. Recall's denominator is 15.
   4. Vector mode uses `embed_query`.
   5. Offline output is labelled as harness-only.
9. **Common mistakes:**
   - Counting two windows of one section as two hits. Spot: no de-duplication.
   - Passing `user_id=None`. Spot: the store call.
10. **Verify:** `pytest tests/test_eval_retrieval.py -q`, then `python eval_retrieval.py`. Expected: three rows, no network.
11. **Known reference issues:** the harness is not in the reference.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Chunk hit versus section hit for Recall@3? Points: gold is a pair; windows repeat.
    2. Why is MRR more sensitive than Recall? Points: a rank change from 1 to 3 changes MRR only.
    3. Why an eval user id? Points: keeps real users' notes out of the metric.
    </details>
13. **Done when:** the harness prints three modes offline and the learner can explain both metrics.

### Stage E8.3: Live measurement, the judge and the ADR

1. **Goal:** live numbers for Recall@3, refusal, faithfulness (judge calibrated on 10 hand labels), p95 latency and tokens per answer, in the ADR log.
2. **Files the learner creates or edits:** `eval_live.py`, `eval_faithfulness.py`, `eval/hand_labels.json` (learner-written), a new ADR in `docs/adr/`.
3. **Reference:** none. Use DESIGN section 10 and 11.
4. **Concepts to look up:** judge calibration and agreement, `time.perf_counter`, p95 by sorted index, `get_llm(max_tokens=...)`, `AIMessage.usage_metadata` (verify the name).
5. **Concept questions before coding:**
   - Why hand-label 10 answers before trusting the judge?
   - Why report p95 and not the mean?
   - Where do token counts come from?

   <details><summary>Answer key (tutor only)</summary>
   Agreement tests the judge against a human. p95 is the tail users feel. Token counts come from the model response metadata; check the field on the installed version.
   </details>

6. **Pseudocode:**
   1. Run 30 timed questions; record total seconds, time to first step, tokens per call.
   2. p95 = sorted latencies at index `ceil(0.95 * n) - 1`.
   3. Cost = measured tokens times the learner's price.
   4. Hand-label 10 answers first; save them.
   5. Judge prompt on `get_llm`: list each claim, supported or not, given the cited text.
   6. Agreement = X of 10; faithfulness = supported claims over all claims in 20 answers.
   7. Write the numbers, date and command into the ADR.
7. **Learner writes:**
   - [ ] `eval_live.py`, `eval_faithfulness.py`.
   - [ ] `eval/hand_labels.json` with the learner's labels.
   - [ ] One ADR with the measured numbers.
8. **Review checklist (tutor):**
   1. Latency runs from the request start.
   2. The judge uses `get_llm`.
   3. Hand labels are saved before the judge runs.
   4. Every ADR number matches printed output.
9. **Common mistakes:**
   - Silently dropping the warm-up call. Spot: a first timing removed with no note.
   - The judge sees only the reply, not the cited section. Spot: the judge prompt.
   - Faithfulness from 3 samples. Spot: the printed sample count.
10. **Verify:** `python eval_live.py` and `python eval_faithfulness.py` with the learner's `.env` present (never printed or pasted).
11. **Known reference issues:** nothing live has run. The `usage_metadata` name is from memory.
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why is agreement 8 of 10 not 80 percent faithful? Points: different measures.
    2. Why measure first-event time separately from p95? Points: the user waits for the first event.
    3. Which target would a 45-second answer break? Points: p95 at or below 6 s; a blocking call (DESIGN section 12 item 11).
    </details>
13. **Done when:** the four numbers are in the ADR with date and commands, and agreement is X of 10 or the learner writes why not.

**Phase E8 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (offline gold check, harness output), *Read statically* (judge prompt, metric code), *Untested* (any live number not yet measured).

Four senior interview questions:
1. Hybrid Recall@3 is 0.73. Which stage do you change first? <details><summary>Answer hint</summary>check the gold labels, then query terms and coverage; do not move the threshold by feel (ADR-003).</details>
2. Refusal on the 5 unanswerable questions is 0.60. What does that say about the grade? <details><summary>Answer hint</summary>common words may push an unanswerable question over the 0.5 bar.</details>
3. The grade threshold is 0.5. What would change it, and with which numbers? <details><summary>Answer hint</summary>ADR-003 says change it with the Recall@3 and refusal results.</details>
4. Why is p50 from 30 questions not enough? <details><summary>Answer hint</summary>the tail decides the 6 s target; 30 samples give p95 only roughly.</details>

## Phase E9: Ship, durable threads and retro

Delivers: durable threads (Postgres checkpointer), the live API check, and the retro. Done when: the offline suite passes; live, `/health` and one SSE answer work; a restart test shows a thread surviving; the retro is written with the four answers critiqued. The same checkpointer closes the gap in the docs tutor's `InMemorySaver` (`agent/agent.py`).

### Stage E9.1: Durable threads and the restart test

1. **Goal:** thread history survives a restart, with the same keys and the same offline tests.
2. **Files the learner creates or edits:** `app/api.py` (lifespan creates the checkpointer), `requirements.txt`, `app/graph/tutor.py` (only if needed). Tests stay offline with `MemorySaver`.
3. **Reference:** none. Use `code/app/graph/tutor.py:29-62` (`build_tutor_graph(deps, checkpointer)`; default `MemorySaver` at 59-61) and `code/app/agent/agent.py:24-41` (the docs agent's `checkpointer` argument).
4. **Concepts to look up:** the LangGraph Postgres checkpointer (`langgraph-checkpoint-postgres`; verify the class and `setup()` on the installed version), `psycopg` connection, shutdown in lifespan.
5. **Concept questions before coding:**
   - Why does a thread survive a restart only with a durable checkpointer?
   - Why must every replica share it?
   - What must run once before the first write?

   <details><summary>Answer key (tutor only)</summary>
   Thread state lives in the checkpointer, keyed by `thread_id`, not in the process. `setup()` creates the tables and runs once at startup, not per request.
   </details>

6. **Pseudocode:**
   1. Add the checkpointer package to `requirements.txt`.
   2. In lifespan: create the Postgres checkpointer from `DATABASE_URL`; `setup()` once; pass it to `build_tutor_graph` and to `build_agent`; close it on shutdown.
   3. Keep `MemorySaver` and `InMemorySaver` as defaults for the offline tests.
   4. Restart test (manual): post on thread T; restart; post a follow-up; `GET /tutor/threads/T` shows both turns.
7. **Learner writes:**
   - [ ] The lifespan change and the requirement line.
   - [ ] A manual restart procedure with expected output in the learner's README.
8. **Review checklist (tutor):**
   1. The offline default is in-memory (`tutor.py:59-61`).
   2. The checkpointer is created once, in lifespan.
   3. `setup()` runs before the first request.
   4. The thread key is still `user/thread` (`tutor.py:20-26`).
   5. No user id is written into state.
9. **Common mistakes:**
   - A new checkpointer per request: history disappears between turns. Spot: a constructor call inside a route.
   - No `setup()`: the first write fails. Spot: no setup call in lifespan.
   - An async saver with the sync graph. Spot: `aget_state` against a sync saver.
10. **Verify:** offline `pytest -q` still passes. Live: the restart steps; the thread shows both turns after the restart.
11. **Known reference issues:** threads are in memory today (`tutor.py:59-61`; DESIGN section 12 item 1), and the docs tutor's agent is in memory too (`agent/agent.py`).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. Why does the thread key contain the user id? Points: isolation by construction.
    2. What breaks with two replicas and `MemorySaver`? Points: a follow-up lands on a replica without state.
    3. What does the restart test prove that unit tests cannot? Points: real storage across process restart.
    </details>
13. **Done when:** the offline suite passes, the restart test passes live, and the change is logged in the ADR for the checkpointer.

### Stage E9.2: Live API check, container notes and the retro

1. **Goal:** `/health` and one live SSE answer work from the learner's environment; the retro is written from measured numbers.
2. **Files the learner creates or edits:** the learner's `README.md`, `docs/retro.md`, optionally a `Dockerfile` (not in the reference).
3. **Reference:** `code/README.md` (live run, verify list, known gaps).
4. **Concepts to look up:** `uvicorn`, `curl -N`, SSE on the wire, container basics and managed identity (concepts only).
5. **Concept questions before coding:**
   - What does `/health` prove, and not prove?
   - What does `curl -N` show that a normal curl hides?
   - What belongs in a retro?

   <details><summary>Answer key (tutor only)</summary>
   `/health` shows the process is up; it does not call the database or Azure. `-N` turns off buffering so events show as they arrive. A retro lists measured numbers against targets, what broke, and the one change to make first.
   </details>

6. **Pseudocode:**
   1. Start uvicorn; `GET /health` expects `{"status": "ok"}`.
   2. POST one question with `X-User-Id`; expect `step` events and one `answer` event.
   3. Retro table: each target, the measured number, the command, met or missed.
   4. Retro lists the known gaps with status.
   5. Critique the four phase answers, citing lines.
7. **Learner writes:**
   - [ ] A live-run section in the learner's README.
   - [ ] `docs/retro.md`.
8. **Review checklist (tutor):**
   1. Each retro number has a command beside it.
   2. The known gaps are listed with status.
   3. `/health` is not presented as proof that Azure config is right.
   4. No `.env` value appears in any markdown file.
9. **Common mistakes:**
   - Retro numbers copied from targets, not measured. Spot: a number with no command.
   - Claiming the restart test passed without restarting. Spot: no before and after output.
   - Printing `.env` values while debugging. Spot: any value in a log.
10. **Verify:** `uvicorn app.api:app --port 8001`, then `curl http://localhost:8001/health`, then `curl -N -H "X-User-Id: user-a" -H "Content-Type: application/json" -d '{"message": "What is the batch size?"}' http://localhost:8001/tutor/chat`. Expected: `{"status":"ok"}`, then `event: step` lines and one `event: answer`.
11. **Known reference issues:** the reference was never run. It needs PostgreSQL 18 with pgvector on port 5433 and a database named "tutor" (`code/README.md`).
12. **Recall questions after the stage:**
    <details><summary>Recall questions (tutor asks; compare with points)</summary>
    1. What does an SSE answer look like on the wire? Points: `event:` and `data:` lines; a blank line ends each event.
    2. Why is "took too long" not a crash? Points: `TimeoutError` becomes an `error` event (`stream.py:54-56`).
    3. Name the first change you would make. Points: a measured number that missed, with its owner.
    </details>
13. **Done when:** `/health` and one live SSE answer work, the retro is written, and the four answers are critiqued.

**Phase E9 end.**
- **Evidence Ledger prompt:** *Ran & Passed* (offline suite, `/health`, the live SSE answer if run), *Read statically* (checkpointer wiring), *Untested* (the restart test if not run, the Dockerfile if written, any target not measured).

Four senior interview questions:
1. What does "the thread survives a restart" prove that unit tests cannot? <details><summary>Answer hint</summary>real storage across processes; in-memory tests run in one process and always pass.</details>
2. A user reads another user's notes through the header trust. Walk through the fix. <details><summary>Answer hint</summary>validated tokens or the site's login replace the header (DESIGN section 8).</details>
3. What is your measured p95, and what do you do if it misses 6 s? <details><summary>Answer hint</summary>`ainvoke` in async nodes; a per-call timeout that cancels the provider call; the cost of calls that keep running.</details>
4. The checkpointer is created in lifespan. What goes wrong if `setup()` runs on every request? <details><summary>Answer hint</summary>`setup()` creates the tables and belongs once, at startup, before the first write (E9.1). Running it per request adds latency to every turn, and a broken database shows up only when traffic arrives.</details>
