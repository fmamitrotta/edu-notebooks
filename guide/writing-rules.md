# Writing rules, with examples

Each rule names the audit check that enforces it mechanically, where one exists.
Rules 4, 6, 7, 9 and 10 need a reader: the first-time-reader review in `rubric.md`.

---

## Rule 1 — Introduce every code cell (R1, R1b)

The markdown cell right before a code cell answers two questions:
**what will this code do**, and **why do we need it now** (which sub-goal it serves).
It names the variables or functions the reader is about to meet.

Bad: the code follows a heading, or another code cell.

```
## Time stepping
[code cell]
```

Good:

```
## Time stepping

We now advance the solution in time. At every time step we apply the update
formula above to every grid point, using the values from the previous step.
We keep a copy of the previous values in `un`, because the formula needs the
old value at point i-1 after point i-1 has already been updated.
[code cell]
```

Imports and setup cells are code cells too: introduce them in one or two sentences
("We use NumPy for arrays and Matplotlib for plots.").
Two code cells in a row are almost always one cell, or two steps missing an explanation.

---

## Rule 2 — Comment code heavily (R2)

Markdown explains the *why* and the concept. Comments explain the *what*, line by line,
and connect each variable to its symbol in the text (the "coding as translation" pattern,
book §4.10). Target: every statement, or tight group of up to 3 statements, has a comment.

- Every physical quantity: meaning, symbol, units.
- Every line that implements part of an equation: which term.
- Every non-obvious NumPy/SciPy call: what it returns, in words.
- Every function: NumPy-style docstring with parameters, units and return values.
- Avoid compound operators like `+=` in first encounters (book §4.10); spell the update out.

Bad:

```python
nx = 41
dx = 2 / (nx - 1)
for n in range(nt):
    un = u.copy()
    u[1:] = un[1:] - c * dt / dx * (un[1:] - un[:-1])
```

Good:

```python
nx = 41                    # number of grid points
L = 2.0                    # domain length, L [m]
dx = L / (nx - 1)          # grid spacing, Δx [m]

for n in range(nt):        # march forward one time step at a time
    un = u.copy()          # store u^n, the solution at the old time level
    # apply u_i^{n+1} = u_i^n - c Δt/Δx (u_i^n - u_{i-1}^n) at every point i ≥ 1;
    # un[1:] is u_i^n and un[:-1] is u_{i-1}^n (the neighbour to the left)
    u[1:] = un[1:] - c * dt / dx * (un[1:] - un[:-1])
```

Functions:

```python
def natural_frequency(k, m):
    """
    Natural angular frequency of an undamped mass-spring system.

    Parameters
    ----------
    k : float
        Spring stiffness [N/m].
    m : float
        Mass [kg].

    Returns
    -------
    float
        Natural angular frequency, omega_n = sqrt(k/m) [rad/s].
    """
    return np.sqrt(k / m)  # Eq. (1)
```

Functions take everything they need as arguments: no reliance on global variables
(book §5.5.3), so cells can be re-run in any order.

---

## Rule 3 — Discuss every output (R3, R3b)

Any cell that prints, plots or displays is followed by a markdown cell that tells the
reader **what to look at**, **what it means**, and **whether it is what we expected**.
Quote the actual numbers with units. Point to the specific feature of a figure
("the peak near x = 1.2 m", "the curves cross at about 3 s").

Write this only after executing the cell and looking at the output
(`scripts/extract_figures.py` for figures). An interpretation of an output you have not
seen is a guess, and a wrong one teaches the wrong thing.

Bad: the next cell is code, or a new heading, or "Here is the plot."

Good (after a plot of a convected square wave):

```
The square wave has moved to the right, as the equation predicts, but it is
no longer square: its corners have rounded off and its top is lower than 2.
The exact solution would only shift the wave without changing its shape, so
this smoothing comes from our numerical method, not from the physics.
We will see why in the next step.
```

A question can serve as the discussion when it points at the key feature
("Why doesn't the hat function have perfectly straight sides?"), but answer it within
the notebook, at the latest in the next section.

Prediction prompts make results stick (Heagy, book §2.3.2.1): before a key output,
ask the reader what they expect; after it, say whether the expectation was right.

---

## Rule 4 — Introduce what is new; recall what is known (no check; reviewer)

The reader of notebook N knows:
1. **the baseline**: a standard undergraduate engineering degree (calculus, linear
   algebra, ODEs, statics and dynamics, mechanics of materials, basic numerical methods
   and probability, unless `CLAUDE.md` refines it); and
2. **everything earlier notebooks introduced**:
   `python <skill>/scripts/kb.py known <notebook>` lists it from the notes.

**New items** must be explained here, at or before their first use. These are concepts,
terms, methods, symbols and library features in neither list.
**Recalled items** are used freely, with no re-explanation, but always with a short pointer
to the notebook that introduced them, at their first use in this notebook, as Barba does
("Like in [Lesson 9](09_...ipynb), we ...", "the damping ratio $\zeta$
([Notebook 02](02_damped_vibration.ipynb))").

- Using a recalled concept **in a new way** (a new form, regime, dimension or assumption)
  makes the new part a new item: explain the difference, not the whole concept again.
- **Re-explaining** something an earlier notebook introduced is overload (Rule 6): cut it to
  a pointer.

Common failures: "Let's use a CFL number of 0.5" with no earlier introduction; "apply the
Kutta condition" with no explanation; `np.meshgrid` with no sentence on what it returns;
"Sobol indices", "Latin hypercube", "cohesive zone" dropped in as if known.

Technique: in the plan, list every concept the notebook needs and mark it *baseline*,
*recalled from NN*, or *new (step k)*. Each new item needs a note (`knowledge-base.md`).

A good first explanation has three parts, in this order:
1. **Everyday picture**: what it is physically, in plain words.
2. **Precise statement**: definition or equation.
3. **Why it matters here**: what it lets us do in this notebook.

Example:

```
Each grid point only "sees" its neighbours, so information can travel at most one
grid spacing per time step. If the wave moves faster than that, the method cannot
keep up and the solution blows up. The **CFL number** measures this:

$$\sigma = \frac{c\,\Delta t}{\Delta x}$$

where $c$ is the wave speed [m/s], $\Delta t$ the time step [s] and $\Delta x$ the grid
spacing [m]. Our scheme is stable only when $\sigma \le 1$, so we will choose
$\Delta t$ from $\sigma$ instead of guessing it.
```

---

## Rule 5 — Define every symbol (R4)

After each display equation, a "where" list (or sentence) gives each **new** symbol's
meaning and units. Symbols defined earlier in this notebook or in earlier notebooks of the
series are not redefined (the audit counts symbols named in the prose of earlier notebooks
in the same folder as known).

Bad:

$$ C_p = 1 - \left(\frac{u_t}{U_\infty}\right)^2 $$

Good:

```
$$ C_p = 1 - \left(\frac{u_t}{U_\infty}\right)^2 $$

where

- $C_p$ is the pressure coefficient (dimensionless),
- $u_t$ is the flow speed tangent to the surface at the panel centre [m/s],
- $U_\infty$ is the freestream speed, far from the body [m/s].
```

- Use the series notation table (`references/notes/_notation.md`). One symbol, one
  meaning, across notebooks and notes. Add each new symbol to the table.
- Name each equation the first time it matters ("the 1-D linear convection equation") and
  number the ones the code refers to, so comments can cite them (`# Eq. (3)`).
- Say in words what the equation *says* ("the rate of change in time is balanced by the
  transport in space"), not only what the symbols are.
- Subscript indices (i, j, n) need defining too: "where $i$ is the grid-point index and
  $n$ the time level".

---

## Rule 6 — Minimum content for the learning goal (R5 flags long cells; reviewer)

The learning goal decides what goes in. Everything must move the reader toward it.

**Tangent test** for each paragraph, figure, code cell and callout:
> Without this, would the reader fail to reach the learning goal, or misread a step?

If not, it is a tangent. Options, in order of preference:
1. Delete it, keeping the depth in the relevant note (`references/notes/`) if it is worth keeping.
2. Replace it with one sentence and a reference.
3. Move it to a **Going further** list at the end (at most 3 bullets, each one line + reference).

When you cut a topic that later notebooks should also avoid, add it to the out-of-scope
list in `CLAUDE.md`.

Typical tangents: historical notes beyond one sentence; alternative methods the notebook
does not use; generality the example does not need ("this also works in 3-D with
curvilinear grids..."); performance optimisation in a notebook about physics;
library features beyond the one call needed; derivations of results the goal only uses.

Also cut **complication**: the smallest example that shows the idea (1-D before 2-D,
a few grid points before many, a symmetric case before the general one).
One notebook, one learning goal. A second goal means a second notebook.

---

## Rule 7 — Plain English for a first-timer (R6 flags long sentences; reviewer)

Write for a capable reader who is new to *this* topic.

- Intuition first: a physical picture, a simple example, or a figure; then the maths.
- Short sentences (aim for 15–25 words; split anything over 35). One idea per paragraph.
- Introduce a technical term with an everyday description first, then the name in **bold**.
- Concrete over abstract: "the tip of the wing moves up 3 cm", not "the displacement
  field exhibits a non-trivial response".
- Active voice and "we": "we compute", "we see".
- Ban: "obviously", "trivially", "simply", "clearly", "it is easy to show", "it can be
  shown that" (without a reference). If it were obvious it would not need saying.
- Explain abbreviations at first use: "computational fluid dynamics (CFD)".
- Prefer one good figure to a paragraph describing geometry or a flow pattern.

Self-check: read the cell aloud as if to a colleague from a different field. Every place
you would stop to add "I mean..." needs rewriting.

---

## Rule 8 — Runs top to bottom (R9)

- Restart the kernel and run all before saving (`audit_notebook.py --execute`).
- No hidden state: never rely on a cell having been run twice or out of order (book §5.5).
- Put lines that must run together in one cell (open + read a file; set up + plot).
- Fix random seeds; load data with relative paths from the repository.
- List dependencies in `requirements.txt` / `environment.yml` so Binder and Colab work.
- External analyses (e.g. Abaqus) follow **run-or-load**: run if results are missing, load
  if present (`external-solvers.md`). Ask before executing a notebook that would launch
  solver jobs.

---

## Rule 9 — Reuse, don't reinvent; build only what is needed (no check; reviewer)

Use what NumPy, SciPy, Matplotlib and the project's existing dependencies already provide.
Write your own code only for what they do not, or when writing it **is** the learning goal.

| Need | Use | Not |
|---|---|---|
| integrate an ODE | `scipy.integrate.solve_ivp` | a hand-written RK4 loop |
| integrate data | `scipy.integrate.trapezoid` / `simpson` | a manual sum |
| solve linear systems / eigenproblems | `numpy.linalg.solve`, `scipy.linalg.eigh` | Gaussian elimination by hand |
| root finding, optimisation | `scipy.optimize.brentq`, `minimize` | bisection loops |
| statistics, sampling, distributions | `scipy.stats`, `scipy.stats.qmc` (Latin hypercube, Sobol) | custom samplers |
| interpolation, fitting | `scipy.interpolate`, `numpy.polyfit` | manual formulas |
| peaks, filtering, FFT | `scipy.signal.find_peaks`, `numpy.fft` | hand-coded searches |

Comment the library call as carefully as hand-written code (Rule 2): say what it computes,
in the notation of the text, and link its documentation in the markdown cell the first
time it appears.

**Exception: the algorithm is the lesson.** CFD Python writes finite differences by hand
because they are what it teaches. When a method is the learning goal, implement it
step by step, then check it against the library version (that is also its validation),
and use the library from then on.

**YAGNI** (you aren't gonna need it):
- no classes, configuration options, generality or parameters the notebook does not use
  (AeroPython introduces classes only when there are many panels to manage);
- no defensive code, logging or performance tuning beyond what the reader needs;
- no caching of cheap computations (run-or-load is for expensive external analyses);
- a helper used in two or more notebooks moves to the series package; one used once
  stays in the notebook;
- no new dependency without the user's approval.

---

## Rule 10 — Every explanation traces to the reference library (no check; reviewer)

Theory, equations and non-obvious claims come from the notes in `references/notes/`, which
cite exact locations in the PDFs (`knowledge-base.md`). Do not write explanations from
memory alone. If the library does not cover something the notebook needs, stop and ask the
user to add a source.

Citations go **in the text**, APA 7th edition style, hyperlinked to the source's DOI or web
page: "[Rao (2017)](https://...) shows that ..." or "... is constant ([Rao, 2017](https://...))".
Add the chapter or section where it helps the reader find it ("Rao (2017, §2.2)"). Take the
link from `_references.md`. There is no separate References section, and no citation ever
points at a local PDF path: readers
do not have the private library.
