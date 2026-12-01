# Anatomy of the gold standards

> This is an analysis of two open lesson series, not a copy of them. CFD Python is by
> Barba & Forsyth (2018, https://doi.org/10.21105/jose.00021) and AeroPython by Barba & Mesnard
> (2019, https://doi.org/10.21105/jose.00045). Their text is CC-BY 4.0 and their code BSD-3-Clause.
> Short excerpts below are attributed; read the originals at the links.

CFD Python (Barba & Forsyth, 16 notebooks, JOSE 2018) and AeroPython (Barba & Mesnard,
16 notebooks, JOSE 2019). Text CC-BY 4.0, code BSD-3. Read a lesson or two directly when
you need to calibrate tone:

- https://github.com/barbagroup/CFDPython/blob/master/lessons/01_Step_1.ipynb
- https://github.com/barbagroup/aeropython/blob/master/lessons/01_Lesson01_sourceSink.ipynb
- https://github.com/barbagroup/aeropython/blob/master/lessons/10_Lesson10_sourcePanelMethod.ipynb

## What to copy

**Opening.** Licence line; title; a welcoming paragraph, with no headings for goals or
prerequisites, that places the lesson in the series, says what the course assumes (basic
programming, some PDEs and fluid mechanics) and recalls earlier lessons with links; a pointer
to "lesson zero" for anyone new to Python. AeroPython lesson 1 states its goal in one
sentence: "In this notebook, you will learn two elementary potential-flow solutions ...".
Our introduction copies this: hook, recall, one goal sentence. AeroPython lesson 1 then
gives an *Overview* of the physical assumptions (steady, incompressible, inviscid,
irrotational), each in plain words, before any maths.

**Equation, then the idea in words.** Step 1 states the 1-D linear convection equation
and immediately says what it represents: an initial wave moving at speed $c$ without
changing shape, with the exact solution $u(x,t)=u_0(x-ct)$. The discretisation is then
derived in small visible moves (forward difference in time, backward in space, solve for
the unknown).

**Small code cells, each a step.** Typical cells are 1–8 lines: define the grid; set the
initial condition; plot it; march in time; plot again. Parameters carry inline comments,
often with an invitation to experiment:

```python
nx = 41  # try changing this number from 41 to 81 and Run All ... what happens?
dt = .025  #dt is the amount of time each timestep covers (delta t)
```

**Results provoke questions.** After the first plot: a one-line question asking why the
hat function's sides are not perfectly straight. After time-stepping: the hat has moved
right but is no longer a hat — what's going on? The surprise motivates the next lesson.

**Function docstrings** (AeroPython from lesson 2 on): NumPy style, every parameter with
type and meaning, and a Returns section. Classes (`Panel`, `Freestream`) appear when there
are many objects with shared attributes, and the text justifies the choice.

**Equations followed by "where".** The panel-method pressure coefficient is followed by a
definition of the tangential velocity at the panel centre, itself written out in full.

**Validation at the payoff.** The source-panel lesson compares computed $C_p$ with
Theodorsen's values tabulated in NACA Report 824.

**Active learning.** "Challenge question" and "Challenge task" mini-sections; prompts to
move a source or change a strength and see what happens; the instruction to retype the
code in your own notebook rather than copy it.

**Learn more / last but not least.** Links to video lessons and readings instead of
expanding the notebook; a link to the next lesson.

## Where they fall short of our rules

Running `scripts/audit_notebook.py` on all 32 lessons:

| Check | CFD Python (148 code cells) | AeroPython (187 code cells) |
|---|---|---|
| R1 code cell not introduced by markdown | 49 | 53 |
| R3 output with no markdown discussion after it | 31 | 22 |
| R2 comment coverage below 75% | 137 cells; mean 23% | 126 cells; mean 32% |
| R4 equation symbols never named in prose (here or in an earlier lesson) | 26 | 33 |
| R8 no goal sentence / assumed knowledge / summary | most lessons | most lessons |

Typical cases:
- An imports cell followed directly by a `%matplotlib inline` cell; several solver
  cells chained (`A = build_matrix(...)`, then `sigma = numpy.linalg.solve(A, b)`)
  without a sentence between them.
- Plots of the solution followed by a new heading instead of an interpretation.
- $\nu$ appearing in the diffusion equation (Step 3) and Burgers' equation (Step 4)
  without ever being named as the viscosity;
  $A$, $\sigma$, $b$ in the panel-method linear system left undefined.
- The goal is often implied by the welcome paragraph rather than stated in one sentence.

These gaps are tolerable in a classroom, where a lecturer fills them. A self-paced reader
has no lecturer, so our notebooks close them.
