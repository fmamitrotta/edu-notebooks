# Design principles for lessons and series

Sources: Barba et al., *Teaching and Learning with Jupyter* (2019), cited as "book §";
Barba & Forsyth (2018), *CFD Python*, JOSE 1(9):21; Barba & Mesnard (2019), *AeroPython*,
JOSE 2(15):45.

## 1. Start from the goal, not from the tool (book §3.2)

Before any cell is written, settle four things. The lesson plan template records them.

1. **Teaching goal**: what the reader will be able to *do* afterwards. One sentence,
   observable ("compute the pressure coefficient on an airfoil with a source panel
   method and compare it with the exact solution"). Not "understand panel methods".
2. **The reader** (book §3.2.2): entry skills, prior topic knowledge, motivation. In a
   series, the reader of notebook N has a standard undergraduate engineering degree plus
   everything notebooks 1…N−1 introduced (`kb.py known`). For self-learning documentation,
   picture "the author before starting this topic".
3. **Content strategy** (book §3.2.4): which content serves the goal, and which
   activities (prediction prompts, exercises, validation) check it was reached.
4. **Context** (book §3.2.5): self-paced online reading? classroom? Binder/Colab?
   Self-paced reading means every explanation must be in the notebook: no lecturer
   fills the gaps.

The notebook is a means, never the goal (book §3.2.4).

## 2. The CFD Python design pattern (book §2.3.3.1, §7.2; JOSE papers)

1. **Break it down into small steps.** Each step does one thing the reader can check.
2. **Chunk small steps into bigger steps.** Sections = sub-goals; the roadmap lists them.
3. **Add narrative and connect.** Text explains why each step follows from the last and
   links back to earlier steps and lessons.
4. **Link out to documentation** for library calls and for theory beyond the goal.
5. **Interleave easy exercises** ("try changing `nx` from 41 to 81 and re-run").
6. **Spice with challenge questions/tasks** (a "Challenge" section at the end).
7. **Publish openly online** (GitHub + Binder/Colab; CC-BY text, BSD-3 code).

Why it works: the **worked-example effect** (Sweller 2006; Chen, Kalyuga & Sweller 2015).
Novices facing complex, high-element-interactivity material learn more from fully worked
examples with high guidance than from unguided problem solving (book §2.3.4.1).
Sub-goal labelling (the section headings) helps them see the structure of the solution.
In Barba's 2-day workshop, learners working through the notebooks at their own pace
covered what a classroom took 5 weeks to do (book §2.3.3.1).

## 3. Incremental series design (from CFD Python and AeroPython)

- **Lesson zero**: a crash course on the Python needed (NumPy arrays, plotting), so
  lessons never stop to teach syntax. Later lessons link back to it.
- **Each lesson adds one new idea** to the previous one: linear convection → nonlinear
  → diffusion → Burgers' → 2-D → ... → cavity flow. Source → sink → superposition →
  doublet → vortex → panels → lifting airfoil.
- **Programming ideas arrive when the physics needs them**: functions when code starts
  repeating (AeroPython lesson 2), classes when objects multiply (lesson 7), SciPy
  integration when integrals appear (lesson 8), array operations when loops get slow
  (CFD Python lesson 6). Never front-load programming.
- **Bonus/interlude notebooks** for side topics that some learners need (CFD Python's CFL
  lesson): they keep tangents out of the main line.
- **Assignments** between lessons consolidate (AeroPython: Joukowski transform, etc.).
- **Validation at the payoff**: AeroPython compares the panel-method $C_p$ with
  Theodorsen's tabulated values from NACA Report 824.
- **Learn more** sections point to videos and readings instead of including them.
- **Recall, don't re-teach**: later lessons refer back ("Like in Lesson 9, ...") and add
  only the new idea. A concept is taught once, in the notebook where it is first needed.
- **The out-of-scope list grows with the series**: each tangent cut from a notebook is a
  decision about the whole series, recorded in `CLAUDE.md`.

## 4. Conversations with data (book §2.3.1.1)

Treat each result as a turn in a conversation: show it, ask what it says, follow the
question with the next computation. Barba's life-expectancy example: a messy plot,
"which country had that dip? why?", then code to find out. Results drive the narrative.

## 5. Prediction before reveal (book §2.3.2.1, Heagy)

Ask the reader to form an expectation before a key result. If the result matches,
the concept is reinforced; if not, that gap is the learning opportunity. In a
self-paced notebook: a short "Before running the next cell..." prompt, and an explicit
comparison after the output.

## 6. Order of presentation

- **Default for STEM is bottom-up** (how it works, then what it is for). Notebooks make
  **top-down** possible (book §4.8): use a tool first, see why it matters, then open it up.
- **Win day one** (book §4.7): show the end-to-end result early with details hidden in
  functions, then take it apart. Good for motivating a long series; risky if the "win"
  is too magical.
- **Replace analysis with numerical methods** (book §4.12) where the analysis is not the
  learning goal; use **symbolic maths** (SymPy) for algebra that is necessary but not the
  point (book §4.11).
- Expose **interesting failures** (instability, non-convergence) to motivate theory
  (book §4.8): CFD Python lets the solution blow up before introducing the CFL condition.

## 7. Notebook types: pick one per notebook (book §3.1)

| Type | Reader's activity | Use for |
|---|---|---|
| Textbook / worked example | read and run | new concepts (most lessons) |
| Workbook | read, run, modify, complete | practising a workflow in context |
| Worksheet / drill | small focused exercises | syntax and procedures |
| App | move sliders, no code | building intuition about parameters |
| Lab report / assignment | create | assessment, consolidation |

Mixing types inside one notebook confuses the reader about what they are meant to do.

## 8. Cell design (book §5.4)

- Keep cells short; put code that forms one meaningful unit in one cell (book §5.4.4).
- Use the markdown cell above a code cell for explanation; keep comments for the
  line-level translation (book §5.4.3; Rule 2).
- Use standard markdown headings, not HTML styling (book §5.4.5).
- Short, self-contained notebooks on one topic each, so they can be remixed (book §5.4.6).
- Teach that the notebook is not the language (book §5.5.1): in later lessons, move
  reusable functions into a `.py` module and import them.

## 9. The knowledge layer behind the series

The book treats notebooks as both teaching material and a record of reproducible
computational work (§4.15, §4.17), made for reuse and sharing (§6.5). For a series that also documents the author's learning, a
second layer sits behind the notebooks: a wiki of atomic notes compiled from a private PDF
library, following Karpathy's LLM Wiki pattern (raw sources, maintained wiki, schema in
`CLAUDE.md`). Notes hold depth, alternatives and exact citations. Notebooks hold the
minimum path to each learning goal, written from the notes. See `knowledge-base.md`.

## 10. Sharing (book §6.5–6.6)

- Open repository, clear licence (CC-BY 4.0 text, BSD-3 code is Barba's choice).
- Save notebooks with outputs so GitHub/nbviewer render them; ship data files and an
  environment file (`requirements.txt`/`environment.yml`) so Binder/Colab run them.
- Consider publishing the series in the Journal of Open Source Education (JOSE), as both
  gold-standard collections did.
