# The knowledge base: reference library and notes wiki

Every notebook series has a private reference library and a wiki of atomic notes built
from it. This follows Karpathy's "LLM Wiki" pattern
(https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f):

- **Raw sources** are immutable: PDFs in `references/pdfs/`, and web pages. All are listed in
  `references/_references.md`.
- **The wiki** is maintained by Claude: `references/notes/`, flat atomic notes linked with
  `[[wikilinks]]`, plus a map of content in `_index.md`.
- **The schema** is the project `CLAUDE.md`: it says where things live and points here.

Knowledge compounds: each topic is read from the sources once, captured in a note, and
reused and enriched. Notebooks are written from the notes, so every explanation traces
back to an exact page of a source the author owns.

```
references/
├── _references.md          one line per item: file name (PDFs only), full reference, DOI or URL, short description
├── pdfs/
│   └── *.pdf
└── notes/
    ├── _index.md           map of content: notes grouped by theme, one-line hook each
    ├── _template.md        start every new note from this
    ├── _notation.md        series notation table (recommended; see below)
    └── kebab-case.md       one concept per note
```

## The notes-first loop (every time a topic is developed or explained)

This applies to writing notebooks and also to explaining a topic in conversation.

1. **Check the notes first.** Read `_index.md`, then search:
   `python <skill>/scripts/kb.py find "<topic>" ["<synonym>"]`
   (or Grep in `references/notes/`). Open the candidate notes.
2. **Judge the note.** It is *thin* if it lacks any of:
   - a plain-English explanation of the idea;
   - the equations and symbols the notebook needs, in the series notation;
   - the assumptions and limits of validity;
   - exact source locations for each of these.

   A note that covers the topic fully is used as it is.
3. **If the note is absent or thin, go to the PDFs.**
   - Find candidate items in `references/_references.md`.
   - Locate the section: `kb.py toc <file>` (outline with printed page numbers) and
     `kb.py find "<term>" --pdf <file> --fulltext` (page-level hits).
   - Read only the relevant pages with the Read tool (`pages: "45-52"`, at most 20 pages
     per call). Read the section, not just the hit: definitions and assumptions are often
     a page earlier.
4. **Create or update the note** (conventions below), then update `_index.md` and,
   for new symbols, `_notation.md`.
5. **Then write the notebook text or the answer**, from the note.

**Missing sources.** Web search may be used to discover sources. If a source that is needed
is not in `_references.md`, **stop and ask the user to add it**. Give the full reference,
why it is needed, and a link to a legal copy if one is visible. Do not write notes or
notebook text from sources outside the library, and do not explain from memory instead.

**In plan mode** nothing can be written. Do steps 1–3 (reading is allowed), then list in the
plan the notes to create or update, the PDF sections behind each, and any missing sources.
Write the notes at the start of the implementation.

## Notes are living documents

Whenever a PDF yields new detail, a correction, or a better explanation, revisit the
notes it touches and enrich them, even if the current task only needed one of them.

- **Corrections:** fix the text, cite the source of the correction, and check notebooks
  that rely on the old statement (their file names are in the note's Sources).
- **Growth:** if a note starts covering a second concept, split it into two notes and
  link them.
- **Contradictions between sources:** keep both views in the note, each cited, and say
  which one the series uses and why.

## Note conventions

- **One concept per note.** Thematic, not per source: a note may draw on several PDFs.
- **File name:** `kebab-case.md`, named after the concept (`damage-initiation.md`,
  `latin-hypercube-sampling.md`).
- **Start from `references/notes/_template.md`** and keep its structure.
- **Interlink** related notes with `[[wikilinks]]`. A link to a note that does not exist
  yet is fine: it marks a future note. `kb.py lint` lists them, most-linked first.
- **Same notation as the notebooks.** `_notation.md` is authoritative. A symbol means one
  thing across notes and notebooks.
- **Keep `_index.md` current:** every note listed once, under its theme, with a one-line hook.
- **End with a Sources section:**
  - each source as file name plus exact location, e.g.
    `` `Rao2017_MechanicalVibrations.pdf` — Ch. 2, §2.2, pp. 45–47 ``. Use the
    **printed** page numbers (`kb.py toc` shows them next to the PDF page index).
    A web page has no file: give its URL and the section or heading;
  - the notebook(s) the note supports, e.g.
    `Notebooks: introduced in 03_damage_onset; used in 05_uq_setup, 07_sobol`.
    The words "introduced in" mark the notebook that teaches the concept. Without them,
    the earliest notebook named is taken as the one that introduces it.

Which notebook introduces what is how the series knows what its reader already knows:
`kb.py known <notebook>` lists the notes introduced in earlier notebooks.

### Notation table (`_notation.md`)

Recommended. It is one table, kept by Claude:

| Symbol | Meaning | Units | Introduced in | Note |
|---|---|---|---|---|
| $\omega_n$ | natural angular frequency | rad/s | 01_free_vibration | [[natural-frequency]] |

New symbols are added when a notebook introduces them. A clash (one symbol, two meanings)
is resolved before writing.

## Copyright and scholarly practice

- **Paraphrase and cite.** Never paste long passages from the PDFs into notes or notebooks.
  A short quotation (a phrase or a single sentence, in quotes, with its page) is acceptable
  when the exact wording matters, e.g. a definition. `kb.py lint` flags quotations over 30 words.
- **Do not copy figures or tables as images.** Redraw the idea, or plot it from the data,
  and cite the source.
- Numerical data taken from a source (e.g. tabulated material properties) may be used with
  a citation.
- **Notebooks cite published sources inline, never local PDF files.** Readers do not have the
  private library. Citations follow APA 7th edition ("Author et al. (Year)" or
  "(Author et al., Year)") and are hyperlinked to the DOI or web page in `_references.md`.
  There is no References section. If an entry has no DOI or URL, find it (web search), add it
  to the entry, and mention it in your report.

## Notes versus notebooks

| | Notes | Notebooks |
|---|---|---|
| Reader | the author and Claude | a newcomer following the series |
| Content | the full concept: derivations, caveats, alternatives, all sources | the minimum for this notebook's learning goal |
| Style | compact, precise, linked | narrative, plain English, worked example |

Notes are where depth lives. Content cut from a notebook as a tangent is often worth keeping
in a note, and the notebook can point to the published source instead.

## Lint (health check)

`python <skill>/scripts/kb.py lint` checks mechanically:

- notes missing from `_index.md`;
- file names not in kebab-case;
- missing Sources sections;
- citations without an exact location;
- cited PDFs that are missing from `pdfs/` or not listed in `_references.md`;
- a `_references.md` still in `pdfs/` (it now lives in `references/`);
- PDFs not listed in `_references.md`;
- notebooks named in Sources that do not exist;
- isolated notes (nothing links to them);
- long quotations;
- the queue of future notes.

During a series assessment, also check what a script cannot:

- contradictions between notes;
- statements made stale by a better source;
- related notes that should link to each other;
- notation that drifted between notes and notebooks.

## Living quirk files

Some series keep low-level, living notes on getting the repository's code running, e.g.
`_<tool>_notes.md`. `CLAUDE.md` lists each one and its categories. They are operational logs,
not concept notes:

- **Read the relevant quirk file before writing or debugging code** that uses that tool.
- **When you discover a new quirk**, one that needed a workaround or explains an error, add
  an entry before finishing, in the file's existing structure and category. If the file has
  no entry format, use: symptom; cause (and which category, e.g. bug in a wrapper layer versus real
  solver behaviour); workaround; versions where it was seen.
- **Correct or remove entries** that turn out wrong, as with notes.
- A quirk enters a notebook only if the reader needs it to run that notebook, as a short
  `> **Note:**` callout.
