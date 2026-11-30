# edu-notebooks

A [Claude Code](https://code.claude.com) skill to **create, improve and assess the notebooks
of an engineering-education Jupyter series** that also documents your own learning, so the
next person finds the path smoother.

It is built on *Teaching and Learning with Jupyter* (Barba et al., 2019) and the CFD Python
and AeroPython series. Every explanation traces back to a private reference library through a
wiki of atomic notes, in the style of Karpathy's LLM Wiki.

It exists to prevent seven recurring problems in AI-assisted notebooks:

1. code cells not introduced by a markdown cell;
2. code that is not heavily commented;
3. outputs that are not explained afterwards;
4. concepts used with no earlier explanation (and known ones re-taught);
5. tangents and overload;
6. explanations that are not plain English for a first-timer;
7. equation variables that are not defined.

```
edu-notebooks/
├── SKILL.md                    modes new / improve / assess, the 10 rules, notes-first
├── guide/
│   ├── writing-rules.md        the 10 rules with good/bad examples
│   ├── knowledge-base.md       notes-first protocol, note conventions, citations, quirk files
│   ├── external-solvers.md     run-or-load pattern for external solvers (tested code)
│   ├── design-principles.md    lesson and series design (book + Barba)
│   ├── patterns.md             pedagogical patterns for engineering
│   ├── rubric.md               scores, reader-review brief, report format, series checks
│   └── gold-standard.md        anatomy of CFD Python / AeroPython lessons
├── scripts/                    all read-only except nb_hooks.py state (system temp)
│   ├── audit_notebook.py       mechanical checks R1–R10, series-aware
│   ├── kb.py                   library + notes: toc, find, known, lint
│   ├── extract_figures.py      dump outputs to look at them (to system temp)
│   └── nb_hooks.py             end-of-turn check (SessionStart + Stop hooks)
├── templates/
│   ├── CLAUDE.md.template      per-project instructions (structure, reader, notes protocol, ...)
│   ├── settings.json           hook registration for a project (macOS / Linux)
│   ├── settings.windows.json   the same, for Windows
│   ├── lesson_template.ipynb   notebook skeleton
│   └── references/             starter pdfs/_references.md, notes/_index.md, _notation.md, _template.md
└── examples/free_vibration.ipynb   passes every check
```

## 1. Install

The skill needs Python 3 and a few packages. `pypdf` is for `kb.py toc/find`; the others are
for executing notebooks.

```bash
pip install pypdf nbformat nbconvert ipykernel
```

Clone the repository into your Claude Code skills folder.

```bash
# macOS / Linux
git clone https://github.com/fmamitrotta/edu-notebooks.git ~/.claude/skills/edu-notebooks
```
```powershell
# Windows (PowerShell)
git clone https://github.com/fmamitrotta/edu-notebooks.git "$env:USERPROFILE\.claude\skills\edu-notebooks"
```

Update with `git pull` inside that folder. The skill is then available as `/edu-notebooks`.

To use it only in one project, clone it into `<project>/.claude/skills/edu-notebooks` instead.
The commands in `templates/` assume the personal location `~/.claude/skills/`; change them
if you install elsewhere.

## 2. Set up a series project (once per series)

1. **`CLAUDE.md`**: copy `templates/CLAUDE.md.template` to the repository root and fill it
   in (section 5 below). It also acts as the "schema" of the notes wiki.
2. **`references/`**: copy `templates/references/` into the project (replace the starter
   `_template.md` with your own note template if you have one). It holds `pdfs/` (the private
   library) and `notes/` (the wiki). `notes/_notation.md` is a single symbol table shared by
   notebooks and notes; keeping it is recommended.
3. **Notes → notebooks link**: `kb.py known` works out what each notebook introduces from the
   notes' Sources sections. Write `Notebooks: introduced in 03_x; used in 05_y`. Without the
   words "introduced in", the earliest notebook named is used. Run `kb.py lint` to see notes
   that name no notebook.
4. **Hooks** (recommended): copy `templates/settings.json` (macOS / Linux) or
   `templates/settings.windows.json` (Windows) to `<repo>/.claude/settings.json`, merging if
   one exists. The two files differ only in the interpreter, `python3` or `python`. Check
   that the command you use prints a Python 3 version (`python --version`), and if `~` is not
   expanded in your shell, write the full path to the skill folder.
5. **Solver series**: put `run_or_load` (in `guide/external-solvers.md`) in your
   package, and describe the solver in `CLAUDE.md`.

## 3. Workflow

All three modes are designed to start in plan mode.

| Step | You type (in plan mode) | Plan contains | After approval |
|---|---|---|---|
| Draft | `/edu-notebooks new 04 latin hypercube sampling of material properties` | goal; recalled vs new items; notes status and PDF sections; missing sources; roadmap; validation; libraries; solver runs; out-of-scope | notes first → notebook → execute → inspect outputs → audit → fresh-reader review → report |
| Your manual review | — | — | — |
| Revise | `/edu-notebooks improve notebooks/04_lhs.ipynb` + your points (or a file of points) | point → cells → change; conflicts with rules; notes; outputs and runs affected | apply points → re-execute → rewrite stale interpretations → audit → changelog |
| Check | `/edu-notebooks assess notebooks/04_lhs.ipynb` or `assess notebooks/` | the review itself | saved to `reviews/`; accepted fixes applied as `improve` |

- `improve` changes only what your points ask for. Other problems it notices are listed, not
  silently "fixed", so your manual review isn't undone.
- **Explaining in chat** ("explain how the von Mises yield criterion works") follows the same notes-first
  protocol, because it is in `CLAUDE.md`: check notes, read the PDF if thin, update the note,
  answer from it.

## 4. The end-of-turn check

`nb_hooks.py` runs as two hooks:

- **At session start** it records which audit errors already exist in your notebooks.
- **At the end of each turn** it audits only notebooks modified since then and reports only
  *new* errors: code not introduced, uncommented code, output not discussed, no learning goal.
  - First time: Claude must fix them before finishing (in cells it wrote; cells you wrote are
    listed, not edited).
  - If anything is still there, the turn ends and you see the list once.

A turn that changed no notebook costs about 0.1 s. Edits made any way count, including
`nbformat` scripts and `nbconvert --inplace`. Disable temporarily with `EDU_NB_HOOK=off`.

## 5. Writing the project `CLAUDE.md`

It loads in every session, so it holds **facts and decisions about this series**. The method
stays in the skill. Sections:

- **What this repository is**: topic, audience, payoff; "use the edu-notebooks skill".
- **Notebook type**: one line, *teaching material* (with "Try it yourself" exercises) or
  *learning record* (no exercises). The skeleton and the reviewer follow it.
- **Project structure**: a short tree with one line per folder and special file:
  notebooks, package, results, data, `references/pdfs` and `references/notes` with their
  `_` files, reviews, quirk files. This is how Claude knows where everything lives.
- **Series map**: notebook, one-sentence learning goal, status. Claude updates the status.
- **Reader**: "a standard undergraduate engineering degree; beyond that, only what earlier
  notebooks introduced", plus an optional one-line refinement.
- **Knowledge base**: the notes-first protocol in 5 lines (always loaded, so it also governs
  explanations in chat).
- **Living quirk files**: each file, what it records, its categories (e.g. `_<tool>_notes.md`:
  problems in a wrapper layer vs genuine behaviour of the tool as installed).
- **Scope**: the series goal, and an out-of-scope list that grows as notebooks are written.
  Claude adds an item whenever it cuts a tangent that later notebooks should also avoid.
- **Notation and units**: pointer to `_notation.md`, sign and coordinate conventions, unit
  exceptions.
- **Code**: Python version, imports, "NumPy/SciPy first, no new dependencies without asking,
  YAGNI", seeds, plot style.
- **External solver**: where it runs, licences, how to launch, run-or-load, "ask before
  launching jobs".
- **Commands**: install, run, audit, notes lint.

Keep it under ~120 lines; prefer checkable statements ("angles in degrees in plots, radians
in code") to wishes ("be clear"). A rule that turns out to apply to every series belongs in
the skill instead.

## 6. How each issue is handled

| Issue | Rule | Prevented by | Detected by |
|---|---|---|---|
| Code cell not introduced | 1 | triplet rhythm, template, exemplar | R1, R1b; end-of-turn check |
| Code not heavily commented | 2 | comments tie code to symbols/units | R2; end-of-turn check |
| Output not explained | 3 | look at outputs first; re-interpret after changes | R3, R3b; end-of-turn check |
| New concepts unexplained / known ones re-taught | 4 | series model, `kb.py known`, plan lists recalled vs new | fresh-reader review |
| Equation variables undefined | 5 | "where" lists, `_notation.md` | R4 (series-aware) |
| Tangents / overload | 6 | one goal per notebook, growing out-of-scope list, depth lives in notes | R5; review |
| Not plain English | 7 | picture first, banned words | R6; review |
| Reinvented wheels / over-engineering | 9 | library-first table, YAGNI list | review (D7) |
| Unsourced theory | 10 | notes-first protocol, stop-and-ask for missing sources | `kb.py lint`; review (D10) |

## 7. Tuning

- Audit thresholds: see `audit_notebook.py --help`, e.g. `--comment-coverage 0.6`. Skip one
  check on one cell, with a reason: `# audit: ignore=R2` or `<!-- audit: ignore=R4 -->`.
- R4 is heuristic. It treats symbols written as inline maths in the prose of this notebook or
  of earlier notebooks in the same folder as defined. `--no-series` judges a notebook alone.
- `kb.py lint --max-quote-words 30` sets the long-quotation threshold.


## 8. Acknowledgements

This skill would not exist without the work of others. It summarises and adapts their ideas, see the following attribution:

- Barba, L. A., Barker, L. J., Blank, D. S., Brown, J., Downey, A. B., George, T., Heagy, L. J.,
  Mandli, K. T., Moore, J. K., Lippert, D., Niemeyer, K. E., Watkins, R. R., West, R. H.,
  Wickes, E., Willing, C., & Zingale, M. (2019). *Teaching and Learning with Jupyter*.
  https://jupyter4edu.github.io/jupyter-edu-book/ (CC-BY 4.0). The principles and patterns in
  `guide/design-principles.md` and `guide/patterns.md` are drawn from it, with section references.
  The book's PDF is not included; keep your own copy in your project's `references/pdfs/`.
- Barba, L. A., & Forsyth, G. F. (2018). *CFD Python: the 12 steps to Navier-Stokes equations*.
  Journal of Open Source Education. https://doi.org/10.21105/jose.00021
  ([repository](https://github.com/barbagroup/CFDPython)).
- Barba, L. A., & Mesnard, O. (2019). *Aero Python: classical aerodynamics of potential flow
  using Python*. Journal of Open Source Education. https://doi.org/10.21105/jose.00045
  ([repository](https://github.com/barbagroup/aeropython)).
- The notes wiki follows the pattern of Andrej Karpathy's "LLM Wiki": raw sources, a wiki of
  atomic notes, and a schema file (here, `CLAUDE.md`).

## 9. Licence and citation

Code (the scripts and hook files) is BSD-3-Clause. Everything else (the skill text, guide,
templates and example text) is CC-BY 4.0. See `LICENSE.md`. To cite this skill, use the
"Cite this repository" button on GitHub (from `CITATION.cff`).

Copyright (c) 2026 Francesco Mario Antonio Mitrotta.
