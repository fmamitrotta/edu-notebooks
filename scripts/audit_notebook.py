#!/usr/bin/env python3
"""
audit_notebook.py -- mechanical teaching-quality checks for Jupyter notebooks.

Catches the issues that can be detected without understanding the subject:

  R1  code cell not introduced by a markdown cell immediately before it
  R1b introducing markdown cell too thin to actually introduce the code
  R2  code cell not heavily commented (low comment coverage)
  R3  code cell output (print, figure, value) not discussed in a markdown
      cell immediately after it
  R3b interpreting markdown cell too thin to actually discuss the result
  R4  display equation uses symbols never defined in prose (symbols already
      defined in the prose of EARLIER notebooks of the series -- same folder,
      file names sorting before this one -- count as known; --no-series to disable)
  R5  markdown cell too long (overload / tangent risk)
  R6  sentences too long for plain-English reading
  R7  code cell too long (step not small enough)
  R8  notebook structure: title, goal sentence and assumed knowledge in the introduction, summary
  R9  execution order broken (hidden-state risk) or notebook fails to run
  R10 figure without axis labels

Semantic issues (unexplained concepts, tangents, unclear explanations)
need a reader, not a script: see guide/rubric.md.

Suppress a check for one cell by adding a comment (code cells) or an HTML
comment (markdown cells):
    # audit: ignore=R2,R7
    <!-- audit: ignore=R4 -->

Usage:
    python audit_notebook.py lesson.ipynb [more.ipynb ...]
    python audit_notebook.py lessons/ --execute        # also run top-to-bottom
    python audit_notebook.py lesson.ipynb --json       # machine-readable
    python audit_notebook.py lesson.ipynb --errors-only

Exit code: 1 if any ERROR finding (or any WARNING with --strict), else 0.
Only the Python standard library is needed (plus jupyter for --execute).
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, asdict, field
from pathlib import Path

# --------------------------------------------------------------------------
# Thresholds (override from the command line)
# --------------------------------------------------------------------------
DEFAULTS = dict(
    comment_coverage=0.75,   # fraction of code statements explained by a comment
    comment_span=3,          # a comment line covers up to N following statements
    min_intro_words=10,      # words in the markdown cell before a code cell
    min_discuss_words=12,    # words in the markdown cell after an output
    max_md_words=220,        # words in one markdown cell
    max_sentence_words=35,   # words in one sentence
    max_code_lines=30,       # statement lines in one code cell
)

ERROR, WARNING, INFO = "ERROR", "WARNING", "INFO"

# Calls that put something visible under a code cell.
OUTPUT_CALL = re.compile(
    r"\b(print|display|interact|interactive|YouTubeVideo|HTML|Markdown|Math|Image)\s*\("
    r"|\b(plt|pyplot|ax|axs|axes|fig|sns)\s*(\[[^\]]*\])?\s*\.\s*"
    r"(plot|scatter|show|imshow|contour|contourf|streamplot|quiver|bar|barh|hist|"
    r"semilogx|semilogy|loglog|errorbar|fill_between|pcolormesh|plot_surface|stem|"
    r"step|polar|pie|boxplot|violinplot|heatmap|lineplot|scatterplot)\s*\("
    r"|\.plot\s*\(|\.hist\s*\("
)
PLOT_CALL = re.compile(
    r"\b(plt|pyplot|ax|axs|axes|sns)\s*(\[[^\]]*\])?\s*\.\s*"
    r"(plot|scatter|imshow|contour|contourf|streamplot|quiver|bar|barh|hist|semilogx|"
    r"semilogy|loglog|errorbar|fill_between|pcolormesh|plot_surface|stem|step)\s*\("
    r"|\.plot\s*\("
)
LABEL_CALL = re.compile(r"\b(xlabel|ylabel|set_xlabel|set_ylabel|set\s*\(|title|set_title|suptitle|legend)\b")

GREEK = (
    "alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa "
    "lambda mu nu xi pi varpi rho varrho sigma varsigma tau upsilon phi varphi chi "
    "psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega ell hbar"
).split()
# Letters that are almost never "variables needing a definition".
IGNORE_SYMBOLS = {"d", "e", "\\pi", "\\Delta"}
INDEX_CHARS = set("ijklmn0123456789+-, {}^'")

LEARNING_GOAL = re.compile(
    r"learning (goal|objective|outcome)s?|you will learn|you'll learn|"
    r"by the end of this (notebook|lesson)|what you will be able to|goal of this (notebook|lesson)|"
    r"in this (notebook|lesson),? (you|we)(?:'ll| will| are going to)",
    re.I,
)
PREREQ = re.compile(
    r"prerequisite|you should (already )?(know|be familiar)|assumed knowledge|"
    r"before you start|what you need to know|we assume|builds on|previous notebook|"
    r"earlier notebook|this notebook continues|all you need|assumes?|\]\([^)]*\.ipynb",
    re.I,
)
SUMMARY = re.compile(r"summary|key (takeaway|idea|point)s?|what we (have )?learn|recap|wrap[- ]up|in a nutshell", re.I)


@dataclass
class Finding:
    rule: str
    severity: str
    cell: int | None          # 0-based cell index
    anchor: str               # first words of the cell, to locate it
    message: str


@dataclass
class Report:
    path: str
    n_cells: int = 0
    n_code: int = 0
    n_markdown: int = 0
    comment_coverage: float | None = None
    findings: list[Finding] = field(default_factory=list)

    def add(self, *args):
        self.findings.append(Finding(*args))


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def src(cell) -> str:
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def anchor(text: str, n: int = 8) -> str:
    words = re.sub(r"\s+", " ", re.sub(r"[#*`$>|]", " ", text)).strip().split(" ")
    return " ".join(words[:n])[:70]


def ignored(text: str) -> set[str]:
    out = set()
    for m in re.finditer(r"audit:\s*ignore\s*=\s*([A-Za-z0-9_,\s]+)", text):
        out |= {r.strip().upper() for r in m.group(1).split(",") if r.strip()}
    return out


def strip_math_and_code(md: str) -> str:
    md = re.sub(r"```.*?```", " ", md, flags=re.S)
    md = re.sub(r"\$\$.*?\$\$", " EQUATION ", md, flags=re.S)
    md = re.sub(r"\\begin\{(equation|align|eqnarray|gather)\*?\}.*?\\end\{\1\*?\}", " EQUATION ", md, flags=re.S)
    md = re.sub(r"\$[^$\n]+\$", " X ", md)
    md = re.sub(r"`[^`]+`", " CODE ", md)
    md = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    md = re.sub(r"<[^>]+>", " ", md)
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    return md


def prose_words(md: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][\w'-]*", strip_math_and_code(md)))


def sentences(md: str) -> list[str]:
    text = strip_math_and_code(md)
    text = re.sub(r"^\s*#+.*$", " ", text, flags=re.M)        # headings
    text = re.sub(r"^\s*([-*+]|\d+\.)\s+", "\n\n", text, flags=re.M)  # list items end a sentence
    text = re.sub(r"\b(e\.g|i\.e|etc|vs|cf|Fig|Eq|Eqs|Ref|approx)\.", r"\1", text)
    parts = re.split(r"(?<=[.!?:;])\s+|\n\s*\n", text)
    return [p.strip() for p in parts if p.strip()]


# ---- code analysis --------------------------------------------------------
def clean_python(code: str) -> str:
    """Remove IPython magics / shell escapes so ast can parse the cell."""
    lines = []
    for line in code.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("%", "!")):
            lines.append("")
        else:
            lines.append(line)
    return "\n".join(lines)


def statement_lines(code: str):
    """
    Return (statement_lines, comment_lines, docstring_lines) as sets of
    1-based line numbers. A statement line is the first line of a logical
    statement (continuation lines inside brackets are not counted again).
    """
    text = clean_python(code)
    stmt, docs = set(), set()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        # Fall back: every non-blank, non-comment line is a statement.
        for i, line in enumerate(text.splitlines(), 1):
            s = line.strip()
            if s and not s.startswith("#"):
                stmt.add(i)
        return stmt, comment_lines(code), docs

    for node in ast.walk(tree):
        # docstrings: count as documentation, not as statements
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                d = body[0]
                docs.update(range(d.lineno, (d.end_lineno or d.lineno) + 1))
        if isinstance(node, ast.stmt) and hasattr(node, "lineno"):
            if node.lineno not in docs:
                stmt.add(node.lineno)
    # Lines that only open a compound block header are still statements.
    stmt -= docs
    # Pure 'else:' / 'try:' etc. are not ast statements: fine.
    return stmt, comment_lines(code), docs


def comment_lines(code: str):
    """Map line number -> 'full' (comment-only line) or 'inline'."""
    out = {}
    for i, line in enumerate(code.splitlines(), 1):
        s = line.strip()
        if s.startswith("#"):
            if not re.match(r"#\s*audit:", s):
                out[i] = "full"
        elif "#" in line:
            # crude: '#' outside a string literal on this line
            in_str, q = False, ""
            for j, ch in enumerate(line):
                if ch in "\"'" and (j == 0 or line[j - 1] != "\\"):
                    if not in_str:
                        in_str, q = True, ch
                    elif ch == q:
                        in_str = False
                elif ch == "#" and not in_str:
                    out[i] = "inline"
                    break
    return out


def comment_coverage(code: str, span: int):
    stmts, comments, docs = statement_lines(code)
    if not stmts:
        return 1.0, 0, 0
    lines = code.splitlines()
    covered = set()
    for ln, kind in comments.items():
        if kind == "inline":
            # an inline comment covers the statement that this line belongs to
            prev = [s for s in stmts if s <= ln]
            if prev:
                covered.add(max(prev))
        else:
            # a full-line comment covers the next `span` statements, stopping
            # at a blank line or at the next full-line comment
            count, k = 0, ln + 1
            while k <= len(lines) and count < span:
                s = lines[k - 1].strip()
                if not s:
                    break
                if s.startswith("#"):
                    break
                if k in stmts:
                    covered.add(k)
                    count += 1
                k += 1
    # a def/class whose docstring exists is covered by the docstring
    try:
        tree = ast.parse(clean_python(code))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and ast.get_docstring(node):
                covered.add(node.lineno)
    except SyntaxError:
        pass
    n_cov = len(covered & stmts)
    return n_cov / len(stmts), n_cov, len(stmts)


def produces_output(cell) -> bool:
    if cell.get("outputs"):
        return True
    code = src(cell)
    if OUTPUT_CALL.search(code):
        return True
    # bare expression on the last line (Jupyter echoes it) unless ';'
    text = clean_python(code)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last_line = text.splitlines()[tree.body[-1].end_lineno - 1].split("#")[0].rstrip()
        value = tree.body[-1].value
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            return False
        return not last_line.endswith(";")
    return False


# ---- LaTeX symbol extraction ------------------------------------------------
DISPLAY_MATH = re.compile(
    r"\$\$(.+?)\$\$|\\begin\{(equation|align|eqnarray|gather|multline)\*?\}(.+?)\\end\{\2\*?\}", re.S
)
INLINE_MATH = re.compile(r"(?<!\$)\$([^$\n]+?)\$(?!\$)")


def latex_symbols(tex: str) -> set[str]:
    t = tex
    # drop text-like content entirely
    t = re.sub(r"\\(text|textrm|mathrm|operatorname|textit|textbf|mbox|label|tag)\s*\{[^{}]*\}", " ", t)
    t = re.sub(r"\\(left|right|big|Big|bigg|Bigg)(?![A-Za-z])", " ", t)
    t = re.sub(r"\\(begin|end)\{[^}]*\}", " ", t)
    # summation/product dummy indices (\sum_{j=1}) are defined by the sum itself
    t = re.sub(r"_\s*\{\s*[A-Za-z]\s*=", "_{", t)
    # index-only superscripts (time level u^n, u^{n+1}) and powers (x^2)
    t = re.sub(r"\^\s*(\{[ijklmn0-9+\-, ]*\}|[ijklmn0-9])", " ", t)
    syms = set()
    # greek letters (with optional subscript)
    for m in re.finditer(r"\\(" + "|".join(GREEK) + r")(?![A-Za-z])(\s*_\s*(\{[^{}]*\}|\\?[A-Za-z0-9]+))?", t):
        sym = canon("\\" + m.group(1), m.group(3))
        if sym not in IGNORE_SYMBOLS:
            syms.add(sym)
    t = re.sub(r"\\(" + "|".join(GREEK) + r")(?![A-Za-z])(\s*_\s*(\{[^{}]*\}|\\?[A-Za-z0-9]+))?", " ", t)
    # vector / accent commands keep their argument as the symbol
    t = re.sub(r"\\(mathbf|boldsymbol|vec|hat|bar|tilde|dot|ddot|overline|mathcal|mathbb)\s*\{([^{}]*)\}", r" \2 ", t)
    t = re.sub(r"\\(mathbf|boldsymbol|vec|hat|bar|tilde|dot|ddot|overline|mathcal|mathbb)\s+([A-Za-z])", r" \2 ", t)
    # remove every remaining command name (\frac, \partial, \sin, ...)
    t = re.sub(r"\\[A-Za-z]+", " ", t)
    # each remaining letter is a symbol (multi-letter words were commands or \text)
    for m in re.finditer(r"([A-Za-z])(\s*_\s*(\{[^{}]*\}|[A-Za-z0-9]))?", t):
        base = m.group(1)
        if base in IGNORE_SYMBOLS:
            continue
        syms.add(canon(base, m.group(3)))
    return syms


def canon(base: str, sub: str | None) -> str:
    if not sub:
        return base
    s = sub.strip("{} ")
    # index-only subscripts (u_i, x_{i+1}, u_0) collapse onto the base symbol
    if set(s) <= INDEX_CHARS:
        return base
    s = re.sub(r"\\[A-Za-z]+", lambda m: m.group(0), s)
    return f"{base}_{{{s}}}"


def prose_math_mentions(md: str) -> set[str]:
    """Symbols mentioned inside inline math within prose (not display eqs)."""
    no_display = DISPLAY_MATH.sub(" ", md)
    out = set()
    for m in INLINE_MATH.finditer(no_display):
        out |= latex_symbols(m.group(1))
    # symbols written in plain words count too, e.g. 'the speed c'
    return out


def text_after_display(md: str) -> str:
    """Prose that follows the last display equation in a markdown cell."""
    last = None
    for m in DISPLAY_MATH.finditer(md):
        last = m
    return md[last.end():] if last else ""


# --------------------------------------------------------------------------
# Series awareness
# --------------------------------------------------------------------------
_KNOWN_CACHE: dict[str, frozenset] = {}


def defined_in(path: Path) -> frozenset:
    """Symbols a notebook mentions in prose (inline maths outside display equations)."""
    key = str(path.resolve())
    if key not in _KNOWN_CACHE:
        out = set()
        try:
            cells = json.loads(path.read_text(encoding="utf-8")).get("cells", [])
        except Exception:
            cells = []
        for c in cells:
            if c.get("cell_type") == "markdown":
                out |= prose_math_mentions(src(c))
        _KNOWN_CACHE[key] = frozenset(out)
    return _KNOWN_CACHE[key]


def series_known(path: Path) -> set[str]:
    """Symbols defined in the earlier notebooks of the same series folder."""
    known = set()
    for sib in sorted(path.parent.glob("*.ipynb")):
        if sib.stem < path.stem:
            known |= defined_in(sib)
    return known


# --------------------------------------------------------------------------
# The audit
# --------------------------------------------------------------------------
def audit(path: Path, opt) -> Report:
    nb = json.loads(path.read_text(encoding="utf-8"))
    cells = nb.get("cells", [])
    rep = Report(str(path), n_cells=len(cells))
    kinds = [c.get("cell_type") for c in cells]
    rep.n_code = kinds.count("code")
    rep.n_markdown = kinds.count("markdown")

    total_cov = total_stmt = 0
    # symbols mentioned in prose so far; in a series, earlier notebooks count
    defined: set[str] = set() if getattr(opt, "no_series", False) else set(series_known(path))

    for i, cell in enumerate(cells):
        kind = cell.get("cell_type")
        text = src(cell)
        if not text.strip():
            continue
        skip = ignored(text)
        anc = anchor(text)
        prev = cells[i - 1] if i > 0 else None
        nxt = cells[i + 1] if i + 1 < len(cells) else None

        if kind == "code":
            # ---- R1: introduced by markdown -----------------------------------
            if "R1" not in skip:
                if prev is None or prev.get("cell_type") != "markdown":
                    rep.add("R1", ERROR, i, anc,
                            "Code cell is not introduced by a markdown cell right before it. "
                            "Add a markdown cell saying what this code does and why.")
                elif "R1B" not in skip and prose_words(src(prev)) < opt.min_intro_words:
                    rep.add("R1b", WARNING, i, anc,
                            f"The markdown cell before this code has fewer than {opt.min_intro_words} words; "
                            "it is probably a heading, not an introduction of the code.")
            # ---- R2: comments --------------------------------------------------
            cov, n_cov, n_stmt = comment_coverage(text, opt.comment_span)
            total_cov += n_cov
            total_stmt += n_stmt
            if "R2" not in skip and n_stmt >= 1 and cov < opt.comment_coverage:
                sev = ERROR if (n_cov == 0 and n_stmt >= 2) else WARNING
                rep.add("R2", sev, i, anc,
                        f"Comment coverage {cov:.0%} ({n_cov}/{n_stmt} statements explained; "
                        f"target {opt.comment_coverage:.0%}). Comment each step, linking variables "
                        "to the symbols and equations in the text.")
            # ---- R3: output discussed ---------------------------------------
            if "R3" not in skip and produces_output(cell):
                if nxt is None or nxt.get("cell_type") != "markdown":
                    rep.add("R3", ERROR, i, anc,
                            "This cell produces output (printed values, a figure, or a displayed object) "
                            "but no markdown cell follows to explain what the reader should see in it.")
                elif "R3B" not in skip and prose_words(src(nxt)) < opt.min_discuss_words:
                    rep.add("R3b", WARNING, i, anc,
                            f"The markdown cell after this output has fewer than {opt.min_discuss_words} words; "
                            "check that it actually interprets the result.")
            # ---- R7: cell length -------------------------------------------------
            stmts, _, _ = statement_lines(text)
            if "R7" not in skip and len(stmts) > opt.max_code_lines:
                rep.add("R7", WARNING, i, anc,
                        f"{len(stmts)} statements in one cell (limit {opt.max_code_lines}). "
                        "Split into smaller steps, each with its own introduction and interpretation.")
            # ---- R10: plot labels ----------------------------------------------
            if "R10" not in skip and PLOT_CALL.search(text) and not re.search(r"\b(xlabel|ylabel|set_xlabel|set_ylabel)\b|\.set\(", text):
                rep.add("R10", WARNING, i, anc,
                        "Figure without axis labels. Label both axes with quantity and units.")

        elif kind == "markdown":
            # ---- R4: equation symbols -------------------------------------
            if "R4" not in skip:
                # prose in this cell before / after the equations
                displays = list(DISPLAY_MATH.finditer(text))
                if displays:
                    before = text[: displays[0].start()]
                    defined |= prose_math_mentions(before)
                    after = text_after_display(text)
                    if nxt is not None and nxt.get("cell_type") == "markdown":
                        after += "\n" + src(nxt)
                    later = prose_math_mentions(after)
                    eq_syms = set()
                    for m in displays:
                        eq_syms |= latex_symbols(m.group(1) or m.group(3) or "")
                    # symbols defined between displays in the same cell count too
                    between = DISPLAY_MATH.sub(" ", text)
                    local = prose_math_mentions(between)
                    undefined = sorted(eq_syms - defined - later - local)
                    if undefined:
                        rep.add("R4", WARNING, i, anc,
                                "Equation symbols never named in the prose before or right after the "
                                f"equation: {', '.join('$'+s+'$' for s in undefined)}. "
                                "Add a 'where ...' list defining each symbol (meaning and units).")
                    defined |= eq_syms & (later | local)
                defined |= prose_math_mentions(text)
            # ---- R5: length -----------------------------------------------------
            words = prose_words(text)
            if "R5" not in skip and words > opt.max_md_words:
                rep.add("R5", WARNING, i, anc,
                        f"{words} words in one markdown cell (limit {opt.max_md_words}). Check every "
                        "sentence is needed for the learning goal; split or cut tangents.")
            # ---- R6: sentence length -----------------------------------------
            if "R6" not in skip:
                long = [s for s in sentences(text) if len(s.split()) > opt.max_sentence_words]
                for s in long[:3]:
                    rep.add("R6", INFO, i, anc,
                            f"Long sentence ({len(s.split())} words), hard for a first-time reader: "
                            f"\"{' '.join(s.split()[:12])} ...\". Split it.")

    rep.comment_coverage = (total_cov / total_stmt) if total_stmt else None

    # ---- R8: structure --------------------------------------------------------
    md_cells = [(i, src(c)) for i, c in enumerate(cells) if c.get("cell_type") == "markdown"]
    head = "\n".join(t for _, t in md_cells[:6])
    tail = "\n".join(t for _, t in md_cells[-6:])
    if not any(re.match(r"\s*#\s+\S", t) for _, t in md_cells[:4]):
        rep.add("R8", WARNING, None, "(start)", "No level-1 title ('# ...') near the top of the notebook.")
    if not LEARNING_GOAL.search(head):
        rep.add("R8", ERROR, None, "(start)",
                "No goal sentence in the introduction (e.g. 'In this notebook, you will ...').")
    if not PREREQ.search(head):
        rep.add("R8", WARNING, None, "(start)",
                "The introduction does not say what the reader is assumed to know: link the notebooks it builds on, or state the assumptions.")
    if not SUMMARY.search(tail):
        rep.add("R8", WARNING, None, "(end)", "No summary / key takeaways near the end.")

    # ---- R9: execution order ------------------------------------------------
    counts = [c.get("execution_count") for c in cells if c.get("cell_type") == "code" and src(c).strip()]
    executed = [x for x in counts if x is not None]
    if executed:
        if len(executed) != len(counts):
            rep.add("R9", WARNING, None, "(notebook)",
                    "Some code cells were run and others were not. Restart the kernel and run all cells "
                    "before saving, so outputs match the code.")
        elif executed != list(range(1, len(executed) + 1)):
            rep.add("R9", WARNING, None, "(notebook)",
                    "Cells were not run once, top to bottom (execution counts are "
                    f"{executed[:8]}{'...' if len(executed) > 8 else ''}). Restart and run all to rule out hidden state.")
    if opt.execute:
        ok, msg = execute(path, opt.timeout)
        if not ok:
            rep.add("R9", ERROR, None, "(notebook)", f"Restart-and-run-all failed: {msg}")
    return rep


def execute(path: Path, timeout: int):
    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["jupyter", "nbconvert", "--to", "notebook", "--execute",
               f"--ExecutePreprocessor.timeout={timeout}", "--output-dir", tmp, str(path.resolve())]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, cwd=path.resolve().parent)
        except FileNotFoundError:
            return False, "jupyter not found on PATH (pip install nbconvert ipykernel)"
        if r.returncode != 0:
            tail = [l for l in r.stderr.strip().splitlines() if l.strip()][-4:]
            return False, " | ".join(tail)
    return True, ""


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------
ORDER = {ERROR: 0, WARNING: 1, INFO: 2}


def print_report(rep: Report, errors_only: bool, max_items: int | None):
    f = [x for x in rep.findings if not errors_only or x.severity == ERROR]
    f.sort(key=lambda x: (x.cell if x.cell is not None else -1, ORDER[x.severity]))
    n = {s: sum(1 for x in rep.findings if x.severity == s) for s in ORDER}
    cov = f"{rep.comment_coverage:.0%}" if rep.comment_coverage is not None else "n/a"
    print(f"\n=== {rep.path}")
    print(f"    {rep.n_cells} cells ({rep.n_markdown} markdown, {rep.n_code} code) | "
          f"comment coverage {cov} | {n[ERROR]} errors, {n[WARNING]} warnings, {n[INFO]} info")
    for x in f[:max_items] if max_items else f:
        where = f"cell {x.cell + 1}" if x.cell is not None else "notebook"
        print(f"  [{x.severity}] {x.rule} {where} \"{x.anchor}\"")
        print(f"      {x.message}")
    if max_items and len(f) > max_items:
        print(f"  ... {len(f) - max_items} more")
    by_rule = {}
    for x in rep.findings:
        by_rule[x.rule] = by_rule.get(x.rule, 0) + 1
    if by_rule:
        print("    by rule: " + ", ".join(f"{k}={v}" for k, v in sorted(by_rule.items())))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="+", help="notebooks or folders of notebooks")
    p.add_argument("--execute", action="store_true", help="also run each notebook top to bottom")
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    p.add_argument("--errors-only", action="store_true")
    p.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    p.add_argument("--max-items", type=int, default=None)
    p.add_argument("--no-series", action="store_true",
                   help="treat each notebook alone (ignore symbols defined in earlier notebooks)")
    for k, v in DEFAULTS.items():
        p.add_argument("--" + k.replace("_", "-"), type=type(v), default=v)
    opt = p.parse_args(argv)

    files = []
    for s in opt.paths:
        q = Path(s)
        if q.is_dir():
            files += sorted(x for x in q.rglob("*.ipynb") if ".ipynb_checkpoints" not in x.parts)
        else:
            files.append(q)
    reports = [audit(f, opt) for f in files]

    if opt.json:
        print(json.dumps([{**asdict(r)} for r in reports], indent=1))
    else:
        for r in reports:
            print_report(r, opt.errors_only, opt.max_items)
    bad = any(x.severity == ERROR or (opt.strict and x.severity == WARNING)
              for r in reports for x in r.findings)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
