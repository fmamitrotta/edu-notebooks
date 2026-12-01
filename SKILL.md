---
name: edu-notebooks
description: Create, improve and assess the Jupyter notebooks of an engineering-education notebook series that also documents the author's own learning, following "Teaching and Learning with Jupyter" and Barba's CFD Python and AeroPython lessons, with a notes-first reference wiki in references/. Use when writing a new notebook in a series, revising a notebook from review points, or reviewing a notebook or a whole series.
argument-hint: "new|improve|assess  <notebook | series folder | topic>  [review points]"
---

# Teaching notebook series for engineering education and self-learning

A series teaches a topic across consecutive notebooks, each a guided conversation between a
newcomer and a computation. It is also the author's documented learning, so the next person
finds the path smoother. Each notebook teaches only what is new. What earlier notebooks
taught is recalled, never re-taught.

Method: Barba's design pattern and the book's principles (`guide/design-principles.md`).
Small steps, worked examples, narrative, links out, exercises, and a validated payoff.
Knowledge: a reference library of PDFs and a wiki of atomic notes built from it
(`guide/knowledge-base.md`).
Gold standards: CFD Python and AeroPython (`guide/gold-standard.md`). The rules below are
stricter than those repositories, because a self-paced reader has no lecturer to fill gaps.

Paths: `guide/`, `scripts/`, `templates/` and `examples/` are in this skill's folder,
`${CLAUDE_SKILL_DIR}` (written `<skill>` in the guide files). `references/` always means the
project's library and notes.

## Load the context first (every mode)

1. The project `CLAUDE.md`: notebook type (teaching material or learning record), series
   map, reader baseline, project structure, scope, conventions, solver, quirk files.
2. `references/notes/_index.md`, and `_notation.md` if present.
3. What the reader already knows before the target notebook:
   `python ${CLAUDE_SKILL_DIR}/scripts/kb.py known <notebook>`.
4. The previous notebook (at least its summary and "What's next"), and the next one if it exists.
5. Before writing or debugging code that uses a tool with a quirk file (e.g. `_<tool>_notes.md`),
   read that file.

If `CLAUDE.md` does not state the notebook type, or the series map does not give the
notebook's learning goal, ask.

## The reader: a series model

- **Known:** a standard undergraduate engineering degree, plus everything introduced by
  earlier notebooks (`kb.py known`).
- **New items** must be explained here, at or before first use.
- **Recalled items** are used freely, with a short pointer to the notebook that introduced them.
- Using a recalled item **in a new way** makes the difference a new item.
- Re-teaching a recalled item is overload: cut it to a pointer.

## Notes first (every time a topic is developed or explained)

Full protocol and note conventions: `guide/knowledge-base.md`.

1. Check `references/notes/` first (`_index.md`, `kb.py find "<topic>"`).
2. If the note is absent or thin, read the relevant PDF section(s): `kb.py toc`,
   `kb.py find --pdf X --fulltext`, then the Read tool with page ranges. Create or update the
   atomic note from `_template.md`, citing PDF file + chapter/section/printed page and the
   notebook(s) it supports. Update `_index.md` and `_notation.md`.
3. If a needed source turns up only through web search and is not in
   `references/_references.md`: **stop and ask the user to add it**.
4. Notes are living: when a PDF yields more detail, a correction or a better explanation,
   enrich every note it touches.
5. Paraphrase and cite. Never paste long passages; never copy figures.
6. Write notebook text from the notes. Cite in the text, APA 7th edition style, either
   "Author et al. (Year)" or "(Author et al., Year)", with the citation hyperlinked to the
   source's DOI or web page (from `_references.md`). Never cite local PDF files. There is no
   separate References section.

## The rules (every notebook, every edit)

Details, with good and bad examples: `guide/writing-rules.md`. Read it before writing.

1. **Introduce every code cell.** The markdown cell right before it says what the code
   does and why this step is needed now. A heading alone is not an introduction.
2. **Comment code heavily.** A comment for every statement, or tight group of up to 3,
   tying code to symbols, equations and units. NumPy-style docstrings with units.
3. **Discuss every output.** The markdown cell right after any printed value, figure or
   table says what to notice, why, and whether it matches expectations. Write it only after
   seeing the real output.
4. **Introduce what is new; recall what is known** (series model above).
5. **Define every new symbol.** "Where" list after each display equation: meaning and
   units. Notation from `_notation.md`; one symbol, one meaning.
6. **Minimum content for the learning goal.** Tangent test for every paragraph, figure and
   cell: "Without this, would the reader fail to reach the goal or misread a step?" If not,
   cut it (the depth can live in a note) or move it to "Going further". Record topics ruled
   out for the series in `CLAUDE.md` → Scope.
7. **Plain English for a first-timer.** Picture and intuition first, then formalism. Short
   sentences, everyday words before the technical word. No "obviously", "simply", "clearly".
8. **Runs top to bottom.** No hidden state; functions do not use globals. External
   analyses are run-or-load (`guide/external-solvers.md`).
9. **Reuse, don't reinvent; YAGNI.** NumPy, SciPy and the existing dependencies first. Hand-code
   an algorithm only when it is the learning goal, then validate it against the library. No
   unused generality, options, classes or dependencies.
10. **Trace every explanation to the library.** Theory and equations come from notes that cite
    PDF locations. Nothing from memory alone.

## Modes

Mode = first word of the arguments.
- No mode, given a topic or a new notebook name → `new`.
- No mode, given an existing notebook plus change requests → `improve`.
- No mode, given a notebook or folder only → `assess`.

The user plans in **plan mode**: the plan is written to the plan file, and nothing else may
be written until it is approved. If not in plan mode, present the same plan and wait for
approval before writing anything.

### `new`: create the next notebook of the series

**Plan.** Read and search freely (notes, PDFs, notebooks); run the read-only scripts. The
plan contains:

1. **Learning goal**: one sentence with an observable outcome; its place in the series map.
2. **Reader state**: the recalled items it relies on (from `kb.py known`).
3. **New items**, in order of first use. For each: note status (ok / thin / missing) and
   the PDF sections to read or cite.
4. **Missing sources** to be added to the library (if any, ask now).
5. **Roadmap**: 3–6 steps (the section headings), each a sub-goal, with its code steps.
6. **Payoff and validation**: the result the notebook builds to, and the known result
   it is checked against.
7. **Libraries**: the NumPy/SciPy/other functions to use (Rule 9); any new dependency.
8. **Solver runs**: analyses needed, whether results already exist, and the expected
   time and licence use.
9. **Patterns** (`guide/patterns.md`) and **notebook type** (`design-principles.md` §7).
10. **Out of scope**: topics deliberately left out (to add to `CLAUDE.md`).

**Implement**, in this order:

1. Notes first: create or update notes, `_index.md`, `_notation.md`.
2. Write the notebook from `templates/lesson_template.ipynb`, step by step, each step as a
   triplet: markdown (introduce) → code (commented) → markdown (interpret). Build or
   restructure whole notebooks with a short `nbformat` script; use NotebookEdit for single cells.
3. Execute: `jupyter nbconvert --to notebook --execute --inplace <nb>`. Solver jobs run only
   if the plan approved them.
4. Look at every output (`python ${CLAUDE_SKILL_DIR}/scripts/extract_figures.py <nb>`, then
   Read the PNGs) before writing its interpretation. Quote real numbers with units.
5. Audit: `python ${CLAUDE_SKILL_DIR}/scripts/audit_notebook.py <nb>`. Fix every ERROR;
   review every WARNING.
6. First-time-reader review in a fresh subagent (brief in `guide/rubric.md`); fix what
   it finds. Skip only if the user says so.
7. Update `CLAUDE.md` (series map status, out-of-scope list) and run `kb.py lint`.
8. Report briefly: what was built, judgement calls and uncertainties for the user's manual
   review, notes created or updated, and anything cut as a tangent.

### `improve`: revise a notebook from review points

Inputs: the user's points (in the message or a file), and/or a review report from `assess`.

**Plan:**
- A table with one row per point: point → cells affected (by heading or first words) →
  proposed change.
- Conflicts between a point and the rules: the user's point wins; say how you will keep
  the rest compliant.
- Notes to consult, create or update.
- Outputs that will change, and any solver re-runs.

**Implement:**

1. Apply each point. Every new or changed cell follows the rules, and keeps the triplet
   rhythm.
2. Re-execute. For every output whose code or inputs changed, look at it again and rewrite
   its interpretation: stale interpretations are the most common regression.
3. Keep the author's voice. Do not touch cells outside the points; list other problems you
   noticed in the report instead.
4. Update notes, `_index.md`, `_notation.md`, `CLAUDE.md` as needed. Audit.
5. Report a point-by-point changelog: point → what changed → where.

The user's own review is the semantic check here. Run the reader-review subagent only if
asked.

### `assess`: review a notebook or the whole series

Read-only, so it suits plan mode. The review is the plan. On approval, save it to
`reviews/<name>-review-<YYYY-MM-DD>.md` and apply the fixes the user accepts, as in `improve`.

- **One notebook:**
  1. `audit_notebook.py <nb>`. Add `--execute` only if no solver job would start.
  2. First-time-reader review in a fresh subagent.
  3. Correctness against the notes and PDFs.
  4. Report in the format in `guide/rubric.md`.
- **Series folder:**
  1. `audit_notebook.py <folder>` and `kb.py lint`.
  2. The cross-notebook checks in `guide/rubric.md` (order, duplication, notation
     drift, note coverage, code reuse, series map, wiki health).
  3. A per-notebook table and a prioritised fix list.
  4. Per-notebook reader reviews only on request.

## End-of-turn check (if the project has the hooks)

When a turn changed notebooks, a hook audits them and reports only problems that appeared
this session. Fix those in cells you wrote or changed. For cells you did not touch, do not
edit them: list them for the user. Plan-mode turns are not affected.

## Notebook skeleton

1. Licence line (if the project uses one), `# Title`.
2. **Introduction** (no headings, as in Barba's lessons), three short parts:
   - a hook: the physical picture and why an engineer cares;
   - a recall: the earlier notebooks this one builds on (linked, in a sentence), and anything
     beyond the undergraduate baseline. For the first notebook, what is assumed;
   - the goal, one sentence: "In this notebook, you will ...".
3. **Roadmap**: the 3–6 steps.
4. One `##` section per step, made of triplets. Add a prediction prompt before key results.
5. **Validation** against a known result.
6. **Try it yourself**: 1–3 tasks of increasing depth (tweak, twiddle, frob). Only when
   `CLAUDE.md` says the series is **teaching material**; leave it out of a **learning record**.
7. **Summary**: 3–5 takeaways tied to the learning goal.
8. **What's next**: a link to the next notebook. (Citations are inline and hyperlinked, so
   there is no References section.)

One learning goal per notebook (book §5.4.6). A second goal means a second notebook.

## Conventions (CLAUDE.md overrides these)

- Callouts as blockquotes: `> **Note:**`, `> **Pitfall:**`, `> **Try it:**`. No custom HTML/CSS.
- Markdown headings only. Refer to cells by heading or text, never by `In [n]`.
- SI units. Axis labels with quantity, symbol and units: `"Time, $t$ [s]"`.
- End plotting cells with `plt.show()`. Save notebooks with outputs.
- When the author mentions something that confused them while learning, turn it into a
  `> **Pitfall:**` callout in the right section (at most one per section).

## Reference files

- `guide/writing-rules.md`: the 10 rules in depth, with examples.
- `guide/knowledge-base.md`: notes-first protocol, note conventions, citations,
  copyright, lint, living quirk files.
- `guide/external-solvers.md`: run-or-load pattern (tested code) for Abaqus and similar.
- `guide/design-principles.md`: lesson and series design, from the book and Barba.
- `guide/patterns.md`: pedagogical patterns for engineering.
- `guide/rubric.md`: scoring, reader-review brief, report format, series checks.
- `guide/gold-standard.md`: anatomy of the CFD Python and AeroPython lessons.
- `scripts/`: `audit_notebook.py`, `kb.py`, `extract_figures.py`, `nb_hooks.py`.
- `templates/`: `CLAUDE.md.template`, `lesson_template.ipynb`, `settings.json`,
  `templates/references/` skeleton for a new series. `examples/free_vibration.ipynb`: target quality.
