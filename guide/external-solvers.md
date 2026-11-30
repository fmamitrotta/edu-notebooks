# Notebooks that use external solvers (Abaqus and similar)

## The requirement

A notebook that needs an external analysis must **run it when its results are missing,
and load the saved results when they are present**. So:

- on a machine with the solver and a licence, a fresh clone runs top to bottom;
- on a machine without the solver, it still runs as long as the results are in the repository;
- re-running the notebook never repeats an expensive analysis by accident.

## The pattern: one small helper, not a framework

Put this function in the series' Python package (e.g. `<package>/cache.py`) and import it.
It is used by many notebooks, and it is the same in all of them. Tested; about 25 lines.

```python
import hashlib
import json
import time
from pathlib import Path

import numpy as np


def run_or_load(case, params, run, results_dir="results"):
    """
    Load the saved results of an analysis, or run it and save them if there are none.

    Parameters
    ----------
    case : str
        Short readable name of the analysis, e.g. "open_hole_tension".
    params : dict
        Every input that changes the results (numbers, strings, lists only).
        Include a "model_version" entry and increase it when the model or
        solver script changes, so old results are not reused by mistake.
    run : callable
        run(params) -> dict of NumPy arrays. Called only when no results exist.
    results_dir : str or Path
        Folder where results are stored.

    Returns
    -------
    dict of numpy.ndarray
        The results, loaded from disk or freshly computed.
    """
    # same parameters -> same 8-character key -> same file; any change -> new file
    key = hashlib.sha1(json.dumps(params, sort_keys=True).encode()).hexdigest()[:8]
    path = Path(results_dir) / f"{case}-{key}.npz"
    if path.exists():
        print(f"Loading saved results from {path}")
        with np.load(path) as data:
            return dict(data)
    print(f"No saved results for these parameters: running '{case}' ...")
    t0 = time.time()
    results = run(params)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **results)
    # a JSON file next to the results records how they were made
    meta = {"case": case, "params": params, "run_time_s": round(time.time() - t0, 1),
            "date": time.strftime("%Y-%m-%d %H:%M")}
    path.with_suffix(".json").write_text(json.dumps(meta, indent=2))
    return results
```

Design choices, and why:

- **The file name holds a hash of the parameters.** Changing any parameter gives a new file
  instead of silently reusing results computed with old inputs, and old results are never
  overwritten.
- **A JSON file next to each result** records the inputs, date and run time, so every
  result says how it was made.
- **`model_version` in `params`.** The hash cannot see changes inside the solver script.
  Bump the version when the model changes.
- **Store small, portable, extracted results** (`.npz`, or `.csv`/`.json` if people
  should open them by hand): the arrays the notebook plots and analyses. Do not store or
  commit `.odb` files: they are large and tied to the Abaqus version. Keep them in a
  scratch folder (see `CLAUDE.md`).
- **Why not `joblib.Memory`?** It also hashes the source code of the cached function, so
  editing a comment in the run function would trigger hours of re-analysis. Its pickled
  caches are also opaque. Use it only for cheap pure-Python steps, if at all.
  For cheap computations, do not cache at all (YAGNI).

## The run function

The `run` function wraps the project's own way of launching the solver (an abqpy script,
`abaqus cae noGUI=...`, `abaqus job=... interactive`, then an extraction step that reads the
ODB and writes arrays). The exact commands, licences and known quirks belong in `CLAUDE.md`
and the project's quirk file (e.g. `_<tool>_notes.md`): read them before writing or
changing this code.

Fail clearly when the solver is missing:

```python
import shutil

def run_abaqus_case(params):
    """Run one Abaqus analysis and return the extracted results (see CLAUDE.md for commands)."""
    if shutil.which("abaqus") is None:
        raise RuntimeError(
            "No saved results for these parameters, and Abaqus is not available on this machine. "
            "Run this notebook where Abaqus is installed, or copy the results/ folder from there.")
    ...  # write the input / call the project's solver wrapper / extract arrays
```

## Many analyses (Monte Carlo, parameter sweeps, UQ)

Call `run_or_load` once per sample. An interrupted campaign then resumes where it stopped,
and adding samples only runs the new ones:

```python
samples = sample_inputs(n=200, seed=42)          # one params dict per sample
results = [run_or_load("open_hole_tension", s, run_abaqus_case) for s in samples]
```

## In the notebook

- The markdown cell before the call says, in one or two sentences, that the analysis runs
  only if its results are not already saved, roughly how long one run takes, and where
  results are stored.
- The code cell stays short: build `params` (commented, with units), call `run_or_load`,
  and leave the solver wrapper in the package.
- The markdown cell after it interprets the results like any other output.

## Rules for Claude

- Before executing a notebook, check whether any analysis results are missing. If running
  it would launch solver jobs, tell the user what will run, roughly how long, and which
  licence tokens it uses. Then wait for approval, unless the approved plan already
  included those runs.
- Never delete or overwrite saved results to "refresh" them without asking.
- When a solver quirk costs you time, record it in the project's quirk file before
  finishing (see `knowledge-base.md`, "Living quirk files").
