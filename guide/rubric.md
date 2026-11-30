# Assessment rubric

Score each dimension 0–3:

- **3**: meets the rule everywhere.
- **2**: minor lapses that do not block a reader.
- **1**: lapses that would confuse or mislead a first-time reader.
- **0**: rule absent or systematically broken.

Any dimension at 0 or 1 must appear in the findings with concrete fixes.

| # | Dimension | What a 3 looks like | Rule | Checks |
|---|---|---|---|---|
| D1 | Goal and focus | One explicit, observable learning goal; every section serves it; no tangents; nothing already taught is re-taught | 6 | R8, R5 |
| D2 | Sequencing in the series | Every new item explained at or before first use; recalled items used without re-explanation but with a pointer to the notebook that introduced them; extensions of recalled items explained | 4 | `kb.py known` |
| D3 | Plain-English explanations | Picture before formalism; short sentences; jargon introduced in everyday words | 7 | R6 |
| D4 | Equations and notation | Each equation said in words; every new symbol defined with units; notation matches `_notation.md` | 5 | R4 |
| D5 | Code–narrative rhythm | Every code cell introduced; every output discussed with its actual numbers and features | 1, 3 | R1, R3 |
| D6 | Code comments | Line-level comments tie code to symbols and units; docstrings; small cells | 2 | R2, R7 |
| D7 | Code economy | Library functions instead of reinvented ones (unless the algorithm is the lesson); no YAGNI code | 9 | — |
| D8 | Results and validation | Labelled axes with units; result checked against a known solution; prediction prompts | 3 | R10 |
| D9 | Active learning | Prediction prompts; for **teaching material**, 1–3 graded "Try it yourself" tasks tied to the goal (a **learning record** has none, and is not marked down for it) | — | — |
| D10 | Correctness and traceability | Claims and equations trace to notes that cite PDF locations; inline APA 7th citations hyperlinked to DOI or web page; no local PDF paths | 10 | `kb.py lint` |
| D11 | Reproducibility | Runs top to bottom; solver results run-or-load; dependencies and data provided | 8 | R9 |

## First-time-reader brief (for the reviewer subagent)

Give the subagent these inputs:
- the notebook path, and this skill's folder path (for `<skill>/scripts/`);
- `CLAUDE.md` (it says whether the series is teaching material or a learning record);
- the output of `kb.py known <notebook>`;
- `references/notes/_notation.md` (if present);
- this file.

Then paste the brief:

> You are reviewing one notebook of an educational Jupyter notebook series, as a reader
> meeting this notebook's topic for the first time.
>
> **What you know:** a standard undergraduate engineering degree (as refined in CLAUDE.md),
> plus everything listed in the `kb.py known` output, which the earlier notebooks taught.
> Treat those items as known: never flag them for lacking an explanation. If unsure what an
> earlier item covered, open its note in `references/notes/`. Do not use your own expertise
> to fill other gaps: a gap you can fill is still a gap for the reader.
>
> Read the notebook top to bottom, one cell at a time, outputs included. Extract figures with
> `python <skill>/scripts/extract_figures.py <notebook>` and look at them. For each cell, record any of these
> problems, quoting the words involved:
>
> 1. **Undefined**: a concept, term, abbreviation, method, symbol or library function that is
>    neither known (above) nor explained at or before first use. Also a known item used in a
>    new way without explaining the difference (D2, D4).
> 2. **Re-taught or unpointed**: a known item explained again at length (propose cutting it to
>    a pointer, D1), or a known item used for the first time in this notebook with no pointer to
>    the notebook that introduced it (propose the pointer, D2).
> 3. **Unclear**: text a newcomer could not follow on first reading. Say what is confusing
>    and propose a plain-English rewrite (D3).
> 4. **Tangent**: content that fails the test "without this, would the reader fail to reach
>    the learning goal or misread a step?" Propose: cut, one line plus a reference, or move
>    to a note (D1).
> 5. **Rhythm**: code with no introduction saying what it does and why; an output with no
>    discussion of what to notice; a discussion that does not match the actual output (D5).
> 6. **Comment gap**: code lines whose purpose or link to the equations is not explained (D6).
> 7. **Reinvented**: hand-written code for something NumPy/SciPy already does, when the
>    algorithm is not the learning goal; code the notebook does not need (D7).
> 8. **Leap**: a step too big, where the reader cannot see how the code or equation follows
>    from what came before (D2).
> 9. **Doubt**: a technical statement that looks wrong, inconsistent in units, or not backed by
>    a note or reference; a citation that is not APA 7th style or not hyperlinked (D10).
>
> Then answer:
> - (a) Could you now achieve the stated learning goal? What stopped you?
> - (b) Which single change would help a newcomer most?
>
> Report in the format below. Be specific: never write "consider clarifying" without the
> clarified text.

## Report format

```markdown
# Review: <notebook name>  (<date>)

Learning goal (as stated): "..."
Reader: undergraduate engineering + <earlier notebooks, from kb.py known>

## Scores
| Dimension | Score | Note |
|---|---|---|
| D1 Goal and focus | 2 | re-explains Weibull distributions (introduced in 02) |

## Mechanical checks
<summary line from audit_notebook.py: errors / warnings by rule>

## Findings (most severe first)
| # | Severity | Cell (heading / first words) | Rule | Problem | Fix |
|---|---|---|---|---|---|
| 1 | High | "Building the linear system" | R4 / D4 | $A$, $\sigma$, $b$ never defined | Add: "where $A$ is the N×N influence matrix..." |

## Could a newcomer reach the learning goal?
<yes/no and why>

## Top 3 changes
1. ...
```

Severity:
- **High**: blocks or misleads the reader (undefined new item, wrong statement, missing step).
- **Medium**: slows the reader (unclear text, missing interpretation, thin comments, re-teaching).
- **Low**: polish.

## Series assessment

Run on the whole series folder. Mechanical:

```bash
python <skill>/scripts/audit_notebook.py <notebooks folder>
python <skill>/scripts/kb.py lint
```

Then check across notebooks (read the notebooks' headings, Prerequisites, and new-item
explanations, not every cell):

| Check | What goes wrong |
|---|---|
| Order | an item used in notebook N but introduced only in a later notebook, or never |
| Duplication | the same concept introduced in two notebooks |
| Notation drift | a symbol used with a meaning different from `_notation.md`, or two symbols for one quantity |
| Note coverage | a new item in a notebook with no note; a note whose Sources name no notebook |
| Code reuse | the same helper copied into several notebooks instead of the series package |
| Series map | `CLAUDE.md` series map out of date with the notebook files |
| Wiki health | contradictions between notes; stale claims; missing cross-links |

Report: a table with one row per notebook (errors, warnings and comment coverage from the
audit; main problem), then the series-level findings, then a prioritised fix list (which
notebook to improve first, and why). A per-notebook reader review is run only when the user
asks for it, one fresh subagent per notebook.
