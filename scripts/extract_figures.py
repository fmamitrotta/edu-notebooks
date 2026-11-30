#!/usr/bin/env python3
"""
extract_figures.py -- save every image output of an executed notebook as PNG,
and print every text output, so they can be inspected before writing the
markdown cell that interprets them (rule 3: never describe an unseen output).

Usage:
    python extract_figures.py lesson.ipynb [--out figures_dir]

Files are named cell<NN>_<k>.png (NN = 1-based cell number) and go to a folder
in the system temp directory (never inside the project) unless --out is given. The text outputs
are printed with the same cell numbers, followed by the first words of the
markdown cell that comes next, so output and interpretation can be compared.
"""
import argparse
import base64
import json
import re
import tempfile
from pathlib import Path


def text_of(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("notebook")
    ap.add_argument("--out", default=None, help="output folder (default: <temp>/edu-notebooks/figures/<nb>)")
    ap.add_argument("--max-chars", type=int, default=600, help="truncate long text outputs")
    a = ap.parse_args()

    nb_path = Path(a.notebook)
    cells = json.loads(nb_path.read_text(encoding="utf-8"))["cells"]
    out = Path(a.out) if a.out else Path(tempfile.gettempdir()) / "edu-notebooks" / "figures" / nb_path.stem
    out.mkdir(parents=True, exist_ok=True)

    n_img = 0
    for i, c in enumerate(cells):
        if c.get("cell_type") != "code" or not c.get("outputs"):
            continue
        k = 0
        texts = []
        for o in c["outputs"]:
            data = o.get("data", {})
            if "image/png" in data:
                k += 1
                f = out / f"cell{i + 1:02d}_{k}.png"
                f.write_bytes(base64.b64decode(text_of(data["image/png"])))
                texts.append(f"[figure saved: {f}]")
                n_img += 1
            if o.get("output_type") == "stream":
                texts.append(text_of(o.get("text")))
            elif "text/plain" in data and "image/png" not in data:
                texts.append(text_of(data["text/plain"]))
            elif o.get("output_type") == "error":
                texts.append(f"ERROR {o.get('ename')}: {o.get('evalue')}")
        body = "\n".join(t.rstrip() for t in texts)
        if len(body) > a.max_chars:
            body = body[: a.max_chars] + " ...[truncated]"
        nxt = cells[i + 1] if i + 1 < len(cells) else None
        follow = ""
        if nxt and nxt.get("cell_type") == "markdown":
            follow = re.sub(r"\s+", " ", text_of(nxt.get("source")))[:160]
        print(f"--- cell {i + 1} output:\n{body}")
        print(f"    next markdown: {follow or '(none!)'}\n")
    print(f"{n_img} figure(s) saved in {out}")


if __name__ == "__main__":
    main()
