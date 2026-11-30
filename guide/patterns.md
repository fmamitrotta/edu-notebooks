# Pedagogical patterns (book ch. 4), for engineering notebooks

Pick 1–2 patterns per notebook and name them in the lesson plan. Each entry: what it is,
an engineering example, when to use it, and the pitfall to avoid.

## Patterns for explaining (the core of a lesson)

**Coding as translation** (§4.10). Take an equation and translate it to code term by term,
with comments mapping symbols to variables.
*Example*: the finite-difference update $u_i^{n+1} = u_i^n - \sigma(u_i^n - u_{i-1}^n)$
becomes a loop whose comment names each term.
*Use*: whenever code implements an equation — i.e. almost always. This is why Rule 2
asks for heavy, symbol-linked comments.
*Pitfall*: too many steps at once; compound operators (`+=`) that hide the update.

**Top-down sequence** (§4.8). Use the tool (a library FFT, `scipy.integrate.solve_ivp`)
to see what it is for, then open it up.
*Example*: plot a modal response with `scipy.linalg.eigh`, then explain the eigenproblem.
*Use*: to motivate theory that is otherwise dry. *Pitfall*: readers may not see why to
look inside; show a failure case the black box cannot explain.

**Win day one** (§4.7). First notebook shows the full workflow end-to-end with details
behind functions (`get_mesh`, `assemble`, `solve`); later notebooks open each one.
*Example*: a 2-D truss solved in 10 lines, then one notebook each on element stiffness,
assembly, boundary conditions. *Pitfall*: a "win" so magical, or so detailed, it explains nothing.

**Replace analysis with numerical methods** (§4.12). Simulate where closed-form analysis
is hard or not the point.
*Example*: forced response of a nonlinear oscillator by time integration rather than
perturbation theory. *Pitfall*: implementation and debugging swallow the physics;
give more scaffolding to weaker programmers.

**Symbolic maths over pencil and paper** (§4.11). Let SymPy do necessary-but-incidental
algebra (eigenvalues of a flux Jacobian, shape-function integrals).
*Pitfall*: only when the algebra is not itself the learning goal.

**Proof by example, disproof by counterexample** (§4.14). Check a theorem's assumptions
numerically and break them.
*Example*: show second-order convergence of a central-difference scheme, then lose it
with a discontinuous coefficient. *Pitfall*: costs time; use where the assumption matters.

**The API is the lesson** (§4.13). A well-designed interface teaches the concepts
(`Wave` ↔ `Spectrum`; `Panel` objects with `xc, yc, beta, sigma`).
*Pitfall*: readers see the cost of learning the API, not the benefit; say why it is shaped so.

## Patterns for active practice (end-of-notebook "Try it yourself")

**Tweak, twiddle, and frob** (§4.5). Changes at three scales: a parameter (tweak), a
setting or input set (twiddle), a model or algorithm (frob).
*Example*: change the damping ratio; change the load case; replace explicit Euler with RK4.
*Use*: the default structure for exercises. *Pitfall*: unstructured changes teach nothing;
say what to look for.

**Now you try (with different data or process)** (§4.16). Graded options: green circle
(new airfoil file), blue square (new boundary condition), black diamond (new physics).
*Pitfall*: learners pick untested extensions that cannot work in the time available.

**Fill in the blanks** (§4.3) / **Target practice** (§4.4). Workflow provided, one line
(fill-in) or one whole step (target practice) left to the learner, with a check value.
*Use*: assignments and workbooks, not lessons. *Pitfall*: too easy feels like make-work.

**Notebook as an app** (§4.6). Widgets drive a simulation; code hidden.
*Example*: a slider for angle of attack updating streamlines and $C_p$.
*Use*: intuition about parameters; non-programming audiences. Put the questions in a
separate document so readers read them (book's advice). Not for teaching programming.

**Bug hunt** (§4.22), **Test-driven development** (§4.20), **Code reviews** (§4.21),
**Adversarial programming** (§4.23). For courses that also teach programming practice.

## Patterns for context and motivation

**The world is your dataset** (§4.15). Load real data from its source inside the notebook
(airfoil coordinates from the UIUC database, flight-test logs, NACA report tables).
*Pitfall*: time lost hunting for data; provide it.

**Connect to external audiences** (§4.17). Publish the notebook with data and environment
so others can reproduce it; this is the point of documented self-learning.

**Two bites at every apple** (§4.9). One activity, two audiences: the integral definition
for physicists, the discrete loop for programmers, then compare.

**Shift-Enter for the win** (§4.2). A complete notebook run cell by cell: a readable,
executable textbook. *Pitfall*: passive; fast readers race through. Break long notebooks
into short ones and add prediction prompts.

**Hello, world!** (§4.19). First-day confidence: a 3-line cell that draws something.
For lesson zero.

**There can be only one** (§4.18). A competition with a metric (lowest drag, best
surrogate accuracy). For courses; Kaggle in-class for ML.
