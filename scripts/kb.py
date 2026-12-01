#!/usr/bin/env python3
"""
kb.py -- read-only helper for a notebook series' reference library and notes wiki.

Expected layout (override with --root / --notes / --pdfs):

    <root>/references/_references.md        list of library items (PDFs, web pages), one line each
    <root>/references/pdfs/*.pdf            the books and papers
    <root>/references/notes/_index.md       map of content (grouped by theme)
    <root>/references/notes/_template.md    note template
    <root>/references/notes/_notation.md    series notation table (optional)
    <root>/references/notes/*.md            atomic notes, kebab-case

Commands:
    kb.py toc  BOOK.pdf [--depth 3]          outline of a PDF with printed page numbers
    kb.py find TERM [TERM ...] [--pdf NAME] [--fulltext]
                                             where a topic is covered: notes, library
                                             list, PDF outlines, optionally PDF text
    kb.py known NOTEBOOK                     what the reader already knows before this
                                             notebook (notes introduced earlier) and what
                                             this notebook introduces
    kb.py lint                               health check of the notes wiki

Each TERM may be a quoted phrase; an item matches when it contains all terms
(case-insensitive). Nothing is ever written to disk, so it is safe in plan mode.
toc/find need pypdf (pip install pypdf).

Which notebook introduces a note's concept: the notebook named after the words
"introduced in" in the note's Sources section; otherwise the earliest notebook
the Sources section names.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SKIP_DIRS = {".git", ".ipynb_checkpoints", "node_modules", "site-packages", "__pycache__", ".venv", "venv"}
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
SOURCES_HEAD = re.compile(r"^(#{1,6})\s*\**\s*Sources\b.*$|^\s*\*\*Sources:?\*\*.*$", re.I | re.M)
LOCATION = re.compile(
    r"§|\bch(?:ap(?:ter)?)?\.?\s*\d|\bsec(?:tion)?\.?\s*\d|\bpp?\.\s*\d|\bpages?\s*\d|#page=\d|"
    r"\beqs?\.?\s*\(?\d|\btable\s*\d|\bfig(?:ure)?\.?\s*\d|\bappendix\b",
    re.I,
)
PDF_NAME = re.compile(
    r"`([^`]+?\.pdf)`|\[\[([^\]|#]+?\.pdf)|\]\(([^)]+?\.pdf)[^)]*\)|(?<![\w/`\[])([\w.\-+()]+\.pdf)\b",
    re.I,
)

ERROR, WARNING, INFO = "ERROR", "WARNING", "INFO"


# ---------------------------------------------------------------------------
# Project discovery
# ---------------------------------------------------------------------------
def find_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "references").is_dir():
            return p
    return start


def notebooks(root: Path) -> dict[str, Path]:
    out = {}
    for dirpath, dirnames, files in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            if f.endswith(".ipynb"):
                out.setdefault(Path(f).stem, Path(dirpath) / f)
    return dict(sorted(out.items()))


def refs_file(pdfs_dir: Path) -> Path:
    """The library list, next to pdfs/ (it also lists web pages, which have no file)."""
    return pdfs_dir.parent / "_references.md"


def pdf_names(text: str) -> list[str]:
    names = []
    for m in PDF_NAME.finditer(text):
        raw = next(g for g in m.groups() if g)
        names.append(Path(raw.strip()).name)
    return names


# ---------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------
class Note:
    def __init__(self, path: Path, nb_stems: list[str]):
        self.path = path
        self.name = path.stem
        text = path.read_text(encoding="utf-8", errors="replace")
        self.text = text
        fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.frontmatter = fm.group(1) if fm else ""
        self.body = text[fm.end():] if fm else text
        h = re.search(r"^#\s+(.+)$", self.body, re.M)
        self.title = h.group(1).strip() if h else self.name
        self.aliases = self._aliases()
        d = re.search(r"^description:\s*(.+)$", self.frontmatter, re.M)
        self.description = d.group(1).strip().strip("'\"") if d else ""
        self.links = [m.group(1).strip() for m in WIKILINK.finditer(self.body)]
        self.sources = self._sources()
        self.pdfs = pdf_names(self.sources)
        self.notebooks = [s for s in nb_stems
                          if re.search(r"(?<![\w-])" + re.escape(s) + r"(?![\w-])", self.sources)]
        self.introduced_in = self._introduced(nb_stems)

    def _aliases(self):
        m = re.search(r"^aliases:\s*\[(.*?)\]", self.frontmatter, re.M)
        if m:
            return [a.strip().strip("'\"") for a in m.group(1).split(",") if a.strip()]
        m = re.search(r"^aliases:\s*\n((?:\s*-\s*.+\n?)+)", self.frontmatter, re.M)
        if m:
            return [l.strip()[1:].strip().strip("'\"") for l in m.group(1).splitlines() if l.strip()]
        return []

    def _sources(self):
        m = SOURCES_HEAD.search(self.body)
        if not m:
            return ""
        rest = self.body[m.end():]
        level = len(m.group(1)) if m.group(1) else 6
        nxt = re.search(r"^#{1,%d}\s+\S" % level, rest, re.M)
        return rest[: nxt.start()] if nxt else rest

    def _introduced(self, nb_stems):
        for line in self.sources.splitlines():
            if re.search(r"introduc", line, re.I):
                after = line[re.search(r"introduc", line, re.I).start():]
                for s in nb_stems:
                    if re.search(r"(?<![\w-])" + re.escape(s) + r"(?![\w-])", after):
                        return s
        return min(self.notebooks) if self.notebooks else None


def load_notes(notes_dir: Path, nb_stems):
    notes = {}
    for p in sorted(notes_dir.glob("*.md")):
        if p.name.startswith("_"):
            continue
        notes[p.stem] = Note(p, nb_stems)
    return notes


def index_entries(notes_dir: Path):
    """Return {note_name: (theme, hook)} from _index.md."""
    p = notes_dir / "_index.md"
    out = {}
    if not p.exists():
        return out
    theme = ""
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        h = re.match(r"^#{1,6}\s+(.+)$", line)
        if h:
            theme = h.group(1).strip()
            continue
        for m in WIKILINK.finditer(line):
            hook = WIKILINK.sub(lambda x: x.group(1), line.replace(m.group(0), ""))
            hook = re.sub(r"^\s*[-*+]\s*", "", hook).strip(" -—–:|\t")
            out.setdefault(m.group(1).strip(), (theme, hook))
    return out


def hook_of(note: Note, index):
    if note.name in index and index[note.name][1]:
        return index[note.name][1]
    if note.description:
        return note.description
    for line in note.body.splitlines():
        s = line.strip()
        if s and not s.startswith(("#", "---", ">")):
            return s[:110]
    return ""


# ---------------------------------------------------------------------------
# PDFs
# ---------------------------------------------------------------------------
def open_pdf(path: Path):
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("pypdf is needed for this command: pip install pypdf")
    return PdfReader(str(path))


def label(reader, i):
    try:
        return reader.page_labels[i]
    except Exception:
        return str(i + 1)


def outline(reader):
    """Yield (depth, title, page_index)."""
    def walk(items, depth):
        for it in items:
            if isinstance(it, list):
                yield from walk(it, depth + 1)
            else:
                try:
                    page = reader.get_destination_page_number(it)
                except Exception:
                    page = None
                yield depth, str(it.title).strip(), page
    try:
        yield from walk(reader.outline, 0)
    except Exception:
        return


def where(reader, page):
    if page is None:
        return "p. ?"
    lab = label(reader, page)
    return f"p. {lab}" if lab == str(page + 1) else f"p. {lab} (PDF p. {page + 1})"


def resolve_pdf(name: str, pdfs_dir: Path) -> Path:
    p = Path(name)
    if p.exists():
        return p
    cands = [q for q in pdfs_dir.glob("*.pdf") if name.lower() in q.name.lower()]
    if len(cands) == 1:
        return cands[0]
    if not cands:
        sys.exit(f"No PDF matching '{name}' in {pdfs_dir}")
    sys.exit(f"'{name}' matches several PDFs: " + ", ".join(c.name for c in cands))


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def cmd_toc(a, root, notes_dir, pdfs_dir):
    path = resolve_pdf(a.pdf, pdfs_dir)
    reader = open_pdf(path)
    items = [x for x in outline(reader) if x[0] < a.depth]
    print(f"{path.name}: {len(reader.pages)} PDF pages")
    if not items:
        print("No bookmarks. Read the contents pages (usually within the first 15 PDF pages) "
              "with the Read tool, then map printed page numbers to PDF pages.")
        return 0
    for depth, title, page in items:
        print(f"{'  ' * depth}{title}  [{where(reader, page)}]")
    return 0


def matches_all(text: str, terms) -> bool:
    t = text.lower()
    return all(term.lower() in t for term in terms)


def cmd_find(a, root, notes_dir, pdfs_dir):
    terms = a.terms
    nbs = list(notebooks(root))
    index = index_entries(notes_dir)

    print(f"== Notes matching {terms}")
    hits = []
    for n in load_notes(notes_dir, nbs).values():
        head = " ".join([n.name.replace("-", " "), n.title, *n.aliases])
        if matches_all(head + " " + n.body, terms):
            score = 5 * sum(t.lower() in head.lower() for t in terms) + \
                sum(n.body.lower().count(t.lower()) for t in terms)
            hits.append((score, n))
    for score, n in sorted(hits, key=lambda x: -x[0])[: a.max]:
        print(f"  [[{n.name}]] — {hook_of(n, index)}  (sources: {len(n.pdfs)} PDF citations)")
    if not hits:
        print("  none: no note covers this yet")

    ref = refs_file(pdfs_dir)
    print("== _references.md entries")
    found = False
    if ref.exists():
        for line in ref.read_text(encoding="utf-8", errors="replace").splitlines():
            if any(t.lower() in line.lower() for t in terms) and line.strip():
                print("  " + line.strip()[:160])
                found = True
    if not found:
        print("  none mention these terms (check descriptions by hand)")

    pdfs = [resolve_pdf(p, pdfs_dir) for p in a.pdf] if a.pdf else sorted(pdfs_dir.glob("*.pdf"))
    print("== PDF hits (outline titles; page text with --fulltext)")
    found = False
    for path in pdfs:
        try:
            reader = open_pdf(path)
        except Exception as exc:
            print(f"  {path.name}: cannot open ({exc})")
            continue
        for depth, title, page in outline(reader):
            if matches_all(title, terms):
                print(f"  {path.name}: {title}  [{where(reader, page)}]")
                found = True
        if a.fulltext:
            shown = 0
            for i, pg in enumerate(reader.pages):
                try:
                    txt = pg.extract_text() or ""
                except Exception:
                    continue
                if matches_all(txt, terms):
                    k = txt.lower().find(terms[0].lower())
                    snip = re.sub(r"\s+", " ", txt[max(0, k - 60): k + 100])
                    print(f"  {path.name} [{where(reader, i)}] text: ...{snip}...")
                    shown += 1
                    found = True
                    if shown >= a.max:
                        print(f"  {path.name}: more pages match; narrow the terms")
                        break
    if not found:
        print("  none" + ("" if a.fulltext else " (try --fulltext --pdf NAME for a page-level search)"))
    return 0


def cmd_known(a, root, notes_dir, pdfs_dir):
    nbs = notebooks(root)
    stems = list(nbs)
    target = Path(a.notebook).stem
    if target not in nbs:
        print(f"note: '{target}' is not an existing notebook; treating it as a future notebook name")
    notes = load_notes(notes_dir, stems)
    index = index_entries(notes_dir)
    before, here, unassigned = defaultdict(list), [], []
    for n in notes.values():
        if n.introduced_in is None:
            unassigned.append(n)
        elif n.introduced_in < target:
            before[n.introduced_in].append(n)
        elif n.introduced_in == target:
            here.append(n)

    print("Reader baseline: a standard undergraduate engineering degree (see CLAUDE.md), plus:")
    if not before:
        print("  (no notes are introduced by earlier notebooks)")
    for nb in sorted(before):
        print(f"\n## Introduced in {nb}")
        for n in sorted(before[nb], key=lambda x: x.name):
            print(f"  [[{n.name}]] — {hook_of(n, index)}")
    print(f"\n## Introduced in {target} (this notebook)")
    for n in sorted(here, key=lambda x: x.name):
        print(f"  [[{n.name}]] — {hook_of(n, index)}")
    if not here:
        print("  (none yet)")

    notation = notes_dir / "_notation.md"
    if notation.exists():
        rows = []
        for line in notation.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip().startswith("|"):
                continue
            named = [s for s in stems if re.search(r"(?<![\w-])" + re.escape(s) + r"(?![\w-])", line)]
            if named and min(named) < target:
                rows.append(line.strip())
        print(f"\n## Notation already introduced ({len(rows)} symbols, from _notation.md)")
        for r in rows:
            print("  " + r)
    if unassigned:
        print(f"\n({len(unassigned)} notes name no notebook in their Sources and are not counted: "
              + ", ".join(n.name for n in unassigned[:12]) + (" ..." if len(unassigned) > 12 else "") + ")")
    return 0


def cmd_lint(a, root, notes_dir, pdfs_dir):
    stems = list(notebooks(root))
    notes = load_notes(notes_dir, stems)
    index = index_entries(notes_dir)
    found = []

    def add(sev, where_, msg):
        found.append((sev, where_, msg))

    for special in ("_index.md", "_template.md"):
        if not (notes_dir / special).exists():
            add(ERROR, special, f"missing {notes_dir / special}")
    ref_file = refs_file(pdfs_dir)
    listed = set()
    if ref_file.exists():
        listed = {x.lower() for x in pdf_names(ref_file.read_text(encoding="utf-8", errors="replace"))}
    elif (pdfs_dir / "_references.md").exists():
        add(ERROR, "_references.md", f"found in {pdfs_dir.name}/: move it to {ref_file}")
    else:
        add(ERROR, "_references.md", f"missing {ref_file}")
    on_disk = {p.name.lower(): p.name for p in pdfs_dir.glob("*.pdf")}
    for low, name in on_disk.items():
        if ref_file.exists() and low not in listed:
            add(WARNING, name, "PDF in the library but not listed in _references.md")
    for low in listed - set(on_disk):
        add(WARNING, "_references.md", f"lists '{low}', which is not in {pdfs_dir.name}/")

    inbound = Counter()
    dangling = Counter()
    for n in notes.values():
        for t in set(n.links):
            if t in notes:
                if t != n.name:
                    inbound[t] += 1
            elif not t.lower().endswith(".pdf") and t not in stems and not (notes_dir / f"{t}.md").exists():
                dangling[t] += 1

    for n in notes.values():
        f = n.path.name
        if not KEBAB.match(f):
            add(WARNING, f, "filename is not kebab-case (e.g. damage-initiation.md)")
        if n.name not in index:
            add(ERROR, f, "not listed in _index.md (add it under its theme with a one-line hook)")
        if not n.sources.strip():
            add(ERROR, f, "no Sources section at the end")
            continue
        if not n.pdfs and "http" not in n.sources:
            add(WARNING, f, "Sources cite no PDF or web page from the library")
        for line in n.sources.splitlines():
            for p in pdf_names(line):
                if p.lower() not in on_disk:
                    add(ERROR, f, f"cites '{p}', which is not in {pdfs_dir.name}/")
                elif ref_file.exists() and p.lower() not in listed:
                    add(ERROR, f, f"cites '{p}', which is not listed in _references.md")
                if not LOCATION.search(line):
                    add(WARNING, f, f"citation of '{p}' has no exact location (chapter/section/page)")
        for m in re.finditer(r"([\w\-]+)\.ipynb", n.sources):
            if m.group(1) not in stems:
                add(WARNING, f, f"Sources name '{m.group(0)}', which does not exist")
        if not n.notebooks:
            add(INFO, f, "Sources name no notebook that this note supports")
        # long quotations (copyright): quoted runs or blockquotes over the limit
        for q in re.findall(r"[\"“]([^\"”]{40,})[\"”]", n.body):
            if len(q.split()) > a.max_quote_words:
                add(WARNING, f, f"quotation of {len(q.split())} words: paraphrase and cite instead")
        block = []
        for line in n.body.splitlines() + [""]:
            if line.startswith(">") and not re.match(r">\s*\*\*\w+", line):
                block.append(line[1:])
            else:
                words = len(" ".join(block).split())
                if words > a.max_quote_words * 2:
                    add(WARNING, f, f"block quotation of {words} words: paraphrase and cite instead")
                block = []
        if inbound[n.name] == 0:
            add(INFO, f, "no other note links here: link it from related notes")

    for name in index:
        if name not in notes and not (notes_dir / f"{name}.md").exists():
            add(INFO, "_index.md", f"lists [[{name}]], which has no note yet")

    order = {ERROR: 0, WARNING: 1, INFO: 2}
    n_by = Counter(s for s, _, _ in found)
    print(f"Notes wiki: {len(notes)} notes, {len(on_disk)} PDFs | "
          f"{n_by[ERROR]} errors, {n_by[WARNING]} warnings, {n_by[INFO]} info")
    for sev, w, msg in sorted(found, key=lambda x: (order[x[0]], x[1])):
        if a.errors_only and sev != ERROR:
            continue
        print(f"  [{sev}] {w}: {msg}")
    if dangling and not a.errors_only:
        print("Future notes (linked but not written yet), most-linked first:")
        for t, c in dangling.most_common(a.max):
            print(f"  [[{t}]] ({c} links)")
    return 1 if n_by[ERROR] else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=os.environ.get("CLAUDE_PROJECT_DIR", "."))
    ap.add_argument("--notes", default=None, help="notes folder (default <root>/references/notes)")
    ap.add_argument("--pdfs", default=None, help="PDF folder (default <root>/references/pdfs)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("toc")
    p.add_argument("pdf")
    p.add_argument("--depth", type=int, default=3)
    p = sub.add_parser("find")
    p.add_argument("terms", nargs="+")
    p.add_argument("--pdf", action="append", default=[], help="limit PDF search to this file (repeatable)")
    p.add_argument("--fulltext", action="store_true", help="also search PDF page text (slow for big books)")
    p.add_argument("--max", type=int, default=12)
    p = sub.add_parser("known")
    p.add_argument("notebook")
    p = sub.add_parser("lint")
    p.add_argument("--errors-only", action="store_true")
    p.add_argument("--max-quote-words", type=int, default=30)
    p.add_argument("--max", type=int, default=25)
    a = ap.parse_args(argv)

    root = find_root(Path(a.root).resolve())
    notes_dir = Path(a.notes) if a.notes else root / "references" / "notes"
    pdfs_dir = Path(a.pdfs) if a.pdfs else root / "references" / "pdfs"
    if a.cmd != "toc" and not notes_dir.is_dir():
        sys.exit(f"No notes folder at {notes_dir} (use --root or --notes)")
    return {"toc": cmd_toc, "find": cmd_find, "known": cmd_known, "lint": cmd_lint}[a.cmd](
        a, root, notes_dir, pdfs_dir)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # output piped into head/less that closed early
        sys.exit(0)
