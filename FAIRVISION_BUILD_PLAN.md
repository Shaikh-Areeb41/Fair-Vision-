# FairVision v2: build plan for Claude Code

Unzip `fairvision-web.zip` into the root of the Fair-Vision- repository, so it creates `web/`. Put this file beside it, then paste the prompt below.

## Changes agreed on 24 December 2026

Where the text below disagrees with this section, this section wins.

- The backend and frontend run in Docker containers (`compose.yaml`), on a server Areeb hosts. That server stores the data.
- PostgreSQL replaces SQLite, including the records described in section 6.
- "Local-first" now means self-hosted: data stays on the server the user runs.

**Proposed, not yet agreed:** add a login before real records go on a hosted server. Section 1 leaves accounts out and section 10 refuses a public address. Until this is decided, the containers listen on `127.0.0.1` only.

## 0. Paste this first

```text
Read FAIRVISION_BUILD_PLAN.md completely, then run the app in web/ and open it with Playwright at 1440px and 390px wide, in light and dark. Run the investigation, load all four views, move the slider, select an applicant, open the action menu and record a decision. That React app is both the design target and the starting code for the interface. Its data comes from web/src/sim.ts, which is synthetic and must be replaced by the real engine.

You are rebuilding FairVision as an open-source, local-first tool. Work on a new branch called v2. Do phase 0 only, then stop and show me what you did, what failed, and screenshots if there is any interface. Wait for my "go" before each later phase.

Rules:
- Never invent a number, a result, a citation, a badge or a progress bar.
- Write the failing test before the fix.
- If this plan is wrong or unclear, say so and propose a change. Do not quietly work around it.
- Do not push, publish a package, rewrite git history or make anything public without asking me.
- Use the installed design skills, but this plan wins when they disagree.
```

## 1. What we are building

FairVision answers one question: **does this decision model treat people the same?**

A user gives it past decisions and, if they can, the model. FairVision changes one thing about each person, watches whether the answer changes, looks for the cause, and shows a fairer option. The first use case is loan decisions in Pakistan. The engine works on any yes/no decision.

**Two actions, then one workspace**

1. Load a file, or try the sample.
2. Answer the agent's one question.
3. Work in a single screen where the agent, the 3D stage, the model controls and the evidence stay in sync.

**Not in version 1:** accounts, admin panel, teams, email, hosting, a score out of 100, compliance claims, chat, scheduled monitoring.

### Why it is local-first

People will not upload loan records to a stranger's website. Running on their own machine removes that problem. It also deletes login, email verification, password reset, OAuth and the admin panel, which held several security faults.

```bash
uvx fairvision                      # opens the interface in a browser
uvx fairvision check loans.csv      # same engine, in the terminal
```

These commands work only after the package is published. Until then, run it from source.

## 2. What to delete, keep and write

| Old | Decision |
| --- | --- |
| `routers/auth.py`, `routers/admin.py`, `security.py`, all login pages | Delete |
| `risk_scoring.py`, compliance score, risk level | Delete. Do not replace with another score |
| `mitigation_service.py` (a separate cutoff per gender) | Delete |
| `governance_report_generator.py`, `reports.py` | Delete. Write a plain decision record |
| `LoadingScreen.tsx`, `TrainingPage.tsx`, authority badges | Delete |
| Dashboard, Mitigation, Reports, History, Audit Intelligence, Settings pages | Delete. One page replaces them |
| `components/ui/*` | Delete. Add a component only when something uses it |
| `stored_datasets/`, `generated_reports/` | Remove from the branch and add to `.gitignore`. They stay in git history: ask before rewriting it |
| MongoDB | Replace with PostgreSQL |
| Sample-size warnings and bootstrap intervals | Keep the idea, rewrite with tests |

## 3. Skills

Install these inside the project so contributors get the same ones. Each was opened and checked on 24 December 2026. Recheck the commands if they fail.

```bash
npx skills add anthropics/skills --skill frontend-design --skill webapp-testing -a claude-code
npx skills add vercel-labs/agent-skills --skill web-design-guidelines --skill vercel-react-best-practices -a claude-code
npx skills add emilkowalski/skills --skill emil-design-eng --skill review-animations --skill animation-performance --skill break-ui -a claude-code
npx skills add cloudai-x/threejs-skills --skill threejs-react-three-fiber --skill threejs-performance -a claude-code
```

| Skill | Use it for | When |
| --- | --- | --- |
| frontend-design | Holding the visual direction | Before any interface code |
| threejs-react-three-fiber | Current React Three Fiber code | Phase 4 |
| threejs-performance | Instancing, fill rate, shadows | Phase 4 |
| emil-design-eng | Small interaction details | Phases 3 and 4 |
| review-animations, animation-performance | Rejecting weak or slow motion. Invoke `review-animations` by name | End of phase 4 |
| break-ui | Long names, Urdu text, empty data | End of phase 3 |
| web-design-guidelines | Accessibility and interface review. It fetches Vercel's rules from the web | End of phases 3 and 4 |
| vercel-react-best-practices | Bundle and render performance | Phases 3 and 4 |
| webapp-testing | Playwright checks and screenshots | Every interface phase |

**Optional: Impeccable** (`npx impeccable install`). It detects generic-looking design. It downloads an engine binary, and its hook runs outside Claude Code's approval prompts, so decide that yourself. Declining the hook is fine.

Do not install several "make it beautiful" skills together. They give conflicting advice and the result becomes average. If another skill seems necessary, read its `SKILL.md` and scripts first, tell the user why, and ask.

## 4. Stack

Check for current stable versions before installing, then pin them.

| Part | Choice | Seen on 24 Dec 2026 |
| --- | --- | --- |
| Engine | Python 3.12+, pandas, SciPy, scikit-learn, Fairlearn | scikit-learn 1.10, Fairlearn 0.16 |
| API | FastAPI, bound to `127.0.0.1` | 0.168 |
| Storage | PostgreSQL, in a container | 18.7 |
| Agent | Pydantic AI with typed tools. Any provider, or a local model through Ollama | 2.84 |
| Interface | React, TypeScript, Vite, Motion, Lucide icons, CSS custom properties. Already set up in `web/` | React 19.3, Vite 8.4 |
| 3D | three, @react-three/fiber, only the drei helpers used | 0.188, 9.8, 10.7 |
| Tests | pytest, Hypothesis, Vitest, Playwright, axe | |

The skills and `web/` both use three r186. Keep it pinned unless there is a reason to move.

```text
fairvision/
  engine/        pure Python. No web, database or language-model imports
    load.py  schema.py  rates.py  flip.py  match.py  proxies.py  alternatives.py  verdict.py
  agent/         tools.py  runner.py  number_check.py  prompts/
  adapters/      python_callable.py  onnx.py  http.py
  packs/         pakistan.toml  generic.toml
  server/        app.py  store.py
  cli.py
web/src/         main.tsx  Stage.tsx  Charts.tsx  sim.ts  app.css   (split into files as it grows)
benchmarks/      planted-bias generator and scorer
tests/
```

## 5. Engine

### 5.1 Two modes, never blurred

| Mode | User gives | FairVision may say |
| --- | --- | --- |
| **Decisions only** | A CSV | "Similar women were approved less often." It must **not** say the model reacts to gender |
| **Decisions and model** | A CSV plus an ONNX file, a local scoring URL or a Python function | "Changing only gender changes the answer" |

Never train a substitute model and present it as the user's. That was the central mistake in version 1.

**Never load an uploaded pickle or joblib file.** Opening one can run arbitrary code.

### 5.2 Functions

| Function | Requirement |
| --- | --- |
| `load` | Detect candidate columns. Return a proposal, never a silent decision. Count and report dropped rows |
| `schema` | The user names the positive outcome. A group value missing from the data is an error with suggestions, never a zero |
| `rates` | Approval rate per group with Wilson intervals. Difference with a 95% interval |
| `flip` | Change the protected field only, rescore, and count changes in both directions |
| `match` | Compare people with similar legitimate features. Report how many had no match |
| `proxies` | For each feature: how well it predicts the group (cross-validated AUC), and how much the gap moves when it is neutralised. Test combinations too |
| `alternatives` | Compare candidate models on data not used to build them. Return several options with trade-offs |
| `verdict` | Return one of the three verdicts below |

`alternatives` may drop or neutralise a feature, or retrain under a fairness constraint with Fairlearn. It must never use a separate cutoff per group. Without training data, it explains what to change and shows no invented result.

### 5.3 Verdicts

The user can set the smallest gap that matters. The default is 5 percentage points. This is a product default, not a legal threshold.

- **Unfair treatment found:** the whole interval lies beyond the margin, after Holm correction for multiple tests. For a flip test, report the count and share of changed answers.
- **No meaningful gap found:** the whole interval lies inside the margin.
- **Not enough data:** anything else, or any compared group under 30 people.

A wide interval must never become "no problem".

### 5.4 Repayment data has a hole

Lenders know repayment only for people they funded. A fairer model approves some people who were declined, so their outcome is unknown. Show a range with the assumption stated, never a single figure. The starter shows one figure only because its data is synthetic.

### 5.5 Version 1 faults that must become tests

Write these first.

1. Women approved 49% less often must not produce any reassuring result.
2. Missing outcomes or history must never improve a result.
3. `Approved`/`Rejected`, `Approved`/`Denied` and `1`/`0` give identical rates once the outcome is confirmed.
4. `male` against `Male` raises a helpful error or asks to merge. It never returns a gap of zero.
5. Observed rates and model-predicted rates have different names and never share a label.
6. A numeric rule such as `age >= 30` produces the same groups in every function.
7. Anything tuned on a split is reported on a different split.
8. Two unrelated files never appear as a trend.

Also test: protected fields excluded from fairer candidates, missing values unequal between groups, one-hot encoding of categories, an empty file, a single group, and Urdu column names and values.

## 6. Agent

The engine works without a language model by running a fixed set of tests. The agent adds judgement: which test to run next, how to challenge its own explanation, and how to say it plainly.

**One agent with typed tools.** Tools: `describe_data`, `compare_rates`, `flip_field`, `match_people`, `find_proxies`, `neutralise_feature`, `try_alternatives`, `finish`.

**Loop**

1. State a hypothesis.
2. Choose a test and give a one-line reason.
3. Read the result.
4. Run at least one test that could prove the leading explanation wrong.
5. Finish with a verdict from `verdict.py`. The model cannot override it.

**Hard limits**

- At most 12 tool calls and a visible stop button.
- The language model receives column names, types and group totals. It never receives rows.
- Suppress any group under 10 people in what it receives.
- Column names and category values are untrusted input. Quote them as data and ignore any instruction inside them.
- `number_check.py` rejects any sentence containing a number no tool returned. After two failures, use the template text.
- Show the user exactly what will leave the machine before the first request to a hosted model. Default to no hosted model.
- Record every tool call, input hash, result and version in PostgreSQL.

## 7. Design direction

### The idea

Many Pakistani bank customers will know the metal token handed over at the counter while they wait. **Every applicant is a token.** The 3D scene is the data, not decoration: one token, one person. Change a person's gender and their token flips over and lands on the other side.

That moment is the one bold thing. Everything around it stays quiet.

### Colour

Dark is the default. Light is equally finished. The tokens live in `web/src/app.css`.

| Token | Dark | Light | Use |
| --- | --- | --- | --- |
| `--bg` | `#03171c` | `#dfeaeb` | Behind the panels |
| `--panel` | `#08252c` | `#ffffff` | Panels |
| `--ink` | `#f0f8f8` | `#08222a` | Text |
| `--mute` | `#a6c3c8` | `#45616a` | Secondary text |
| `--women` | `#f3b340` | `#c47a00` | First group in charts |
| `--men` | `#cfe0e5` | `#4d7480` | Second group in charts |
| `--hot` | `#ff5c8e` | `#c4124f` | Only for an answer that changed, or its cause |

Measured contrast:

| Pair | Ratio |
| --- | --- |
| Text on panel, dark | 14.8:1 |
| Secondary text on panel, dark | 8.5:1 |
| Pink on panel, dark | 5.4:1 |
| Pink on verdict, dark | 5.1:1 |
| Text on panel, light | 16.5:1 |
| Secondary text on panel, light | 6.6:1 |
| Pink on verdict, light | 4.9:1 |
| Main button, dark | 8.9:1 |
| Women line on panel, light (graphic, needs 3) | 3.4:1 |

Pink means "this answer changed" and nothing else. Do not use red and green for bad and good. Group names always appear beside colours.

### Type

Familjen Grotesk for everything, Noto Nastaliq Urdu for Urdu. Self-host both, with their licence files. Body text is 16px and nothing is below 13px. Urdu needs line height of at least 2.2 and correct right-to-left layout.

### Do not ship

- More pages, a menu of pages, or rows of identical metric tiles.
- A panel that does not react when the model changes.
- Purple gradients, glass panels, glow, dot grids or floating blobs.
- Small capital labels above headings, or one coloured word in a headline.
- Fade-and-rise animation as sections scroll in.
- Icons beside every heading, emoji, sparkles or a robot.
- The words privileged, unprivileged, disparate impact or parity in the main interface. Put formal terms in the exported record.
- Any 3D object that does not represent data.

## 8. Screens

There are two addresses: `/` and `/check/:id`. Keep the layout, wording and behaviour of `web/`.

**Landing.** One question, one main button, the pile of tokens. Add "Choose a CSV" beside the button once the engine can read one. Dropping a file anywhere works. Recent checks appear as a plain list only when some exist.

**Workspace.** One screen on a desktop, one scroll on a phone.

| Area | Job | Behaviour to keep |
| --- | --- | --- |
| Investigation | The agent's question, then each test with its reason and result | Each step drives the stage. Pause, continue, replay, or select an old step to return to it |
| Stage | One token per applicant | Four views. Select a token to inspect that person |
| Finding | One sentence, both rates, answers changed, Urdu | Updates with every change. Becomes the applicant view when a token is selected |
| Applicant | Same person, two answers, and what moved the score | Opens from any token |
| Change the model | Switches and the number of loans | Recalculates everything at once |
| Same strength, same answer? | Approval by repayment strength, with 95% ranges | Hover for values |
| What does fairness cost? | Gap against unpaid loans | Select a point to load that model |
| Action menu | Ctrl K or Cmd K | Every main action by keyboard |
| Record decision | Model, name, reason, record | Slides over. Never leaves the workspace |

**Connecting the real engine**

- Replace `sim.ts` with typed API calls that return the same shapes. Remove invented fields.
- `web/` plays a scripted investigation with a fixed pause between steps. Replace it with real streamed steps. Never add delays to look busy.
- The model switches need the user's real model. In decisions-only mode, hide them, hide "Flip gender", and say why in one line.
- "What moved the score" must come from the model or a stated explanation method. If neither is possible, show only the two answers.
- Unpaid rates for people who were never funded are a range, not a dot. See section 5.4.
- Applicant details are sensitive. They stay on the machine and are never sent to a language model.

**States that need design, not a toast:** wrong file type, unreadable file, no usable group column, a group too small, model connection failed, agent unavailable, stopped by the user, no gap found, and not enough data. "No gap found" must look as finished as a bad result.

**Labels must match the data.** The word "loan" comes from the loan pack. For hiring data the generic pack says "decision".

## 9. Three.js

- One `InstancedMesh` for all tokens, with one shared geometry and material.
- Show at most 600 tokens. Above that, one token stands for several people. Use the same scale for both groups and print it: "1 token = 20 people".
- Rounding must never contradict the printed counts. Counts always come from the engine.
- Render on demand (`frameloop="demand"`). Nothing moves while the user reads.
- `web/` already includes instancing, picking, a reflective floor and a fallback. Turn the reflection off on phones, as now.
- Load 3D after the first text is visible. The page must be usable before it arrives and if it never does.
- Tokens that changed turn pink, rotate once and move in an arc for about 0.95 seconds. Tokens that did not change barely move.
- If the user switches view during a move, continue from the current position.
- With reduced motion, jump straight to the final position.
- Cap pixel ratio at 2. Dispose geometry, materials and environment maps.
- Handle a lost WebGL context by showing the four counts as plain bars.
- The canvas is hidden from screen readers. The four counts and the finding are real text, announced when the view changes.
- On narrow screens, use two rows as in `web/`. Labels must never overlap tokens.

**Budgets:** first text under 1.5 seconds on a mid-range Android phone over 4G in Lighthouse; interface JavaScript under 150 KB compressed before 3D loads (the starter bundles everything in one file of about 420 KB, so split it); no dropped-frame stretch over 50 ms during a flip on that phone. Record real measurements, including failures.

## 10. API

| Route | Job |
| --- | --- |
| `POST /api/files` | Read a CSV and return a proposed setup |
| `POST /api/checks` | Start a check with a confirmed setup |
| `GET /api/checks/{id}/events` | Stream completed tests |
| `GET /api/checks/{id}` | Return the result |
| `POST /api/checks/{id}/stop` | Stop |
| `POST /api/checks/{id}/decision` | Save name, choice and reason |
| `GET /api/checks/{id}/record` | Export HTML or JSON |
| `DELETE /api/checks/{id}` | Delete the check and its file |

Generate TypeScript types from the OpenAPI schema. Run model work outside the event loop. Limit uploads to 200 MB. Reject requests with an unexpected `Host` or `Origin`. Escape cells that begin with `=`, `+`, `-` or `@` in exported CSV files.

FairVision has no login, so it must refuse to bind to a public address unless the user passes an explicit unsafe flag.

## 11. Pakistan pack

`pakistan.toml` holds labels, Urdu text and extra checks. Nothing about Pakistan belongs in the engine.

- SIM or wallet registered to someone else.
- Occupation values that stand in for gender, such as housewife.
- District, and urban or rural.
- A CNIC column. Its last digit is commonly understood to indicate gender. Confirm this from an official source before shipping the check, and always advise removing CNICs.

Label these as **things to check**, not established facts about lenders. Every pack entry needs a source or the word "hypothesis". A native Urdu speaker must review all Urdu text.

## 12. Open source

Add these before the first public release:

- `README.md`: a short recording of a flip, one install command, a 60-second example, what it cannot prove, and how it works.
- `LICENSE`: Apache-2.0 is a sensible default because it includes a patent grant. **Areeb and Faiz co-authored the original, so both must agree first.**
- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CITATION.cff`, issue templates.
- `METHODS.md`: every test, its formula, assumptions and paper.
- `docs/adding-a-country.md`: how to contribute a pack without touching Python.
- GitHub Actions for tests, linting, type checks, accessibility and a secret scan.
- Five starter issues that a newcomer can finish.

**Name:** `fairvision` was unclaimed on PyPI and npm on 24 December 2026. As far as we know, a Harvard group already uses FairVision for eye-disease fairness research. Search for conflicts before publishing under this name.

**Never claim** certification, regulator approval, or compliance with State Bank of Pakistan rules.

## 13. Phases

| Phase | Dates | Build | Gate |
| --- | --- | --- | --- |
| 0. Foundation | 24-25 Dec | Branch, deletions, skills, empty package, CI | A clean clone installs and tests run |
| 1. Truth | 26-30 Dec | Engine, planted-bias generator, eight fault tests | All pass. Engine imports no web or AI code |
| 2. Agent | 31 Dec - 3 Jan | Tools, loop, number checker, no-AI mode | Finds planted bias, clears clean data, survives hostile column names |
| 3. Interface | 4-7 Jan | Connect `web/` to the engine. Build every state in section 8 | Works by keyboard, at 360px, in both themes and in Urdu |
| 4. Polish | 8-9 Jan | 3D speed, motion, code splitting | Meets section 9 on a real phone |
| 5. Proof | 10-11 Jan | Blind benchmark, fresh-user test, docs | Results published whatever they are |
| 6. Demo | 12-13 Jan | Rehearsal, offline copy, recording | Runs from a clean machine with no internet |

If time runs short, cut in this order: the fairer-model search, ONNX support, the terminal command. Never cut the engine tests, the "not enough data" verdict, or the number checker.

### Benchmark

Generate 30 datasets with hidden answers: 20 with planted bias (direct, proxy, combined and small-effect) and 10 clean. Someone other than the agent holds the answers. Report detection rate, false alarms, wrong causes and "not enough data" results. Keep the seeds in the repository.

### Prompt to start each phase

```text
Go for phase N. Re-read its row, its gate and the sections it depends on. List the tests you will write, write them, watch them fail, then build. Finish by running the full suite, reviewing your own diff as a hostile reviewer, and reporting: what passes, what fails, what you cut, and anything in the plan that turned out to be wrong.
```

### Prompt for the design review after phases 3 and 4

```text
Compare the build with the original web/ starter at 1280, 768 and 360px, in light and dark, with reduced motion on and off, and in Urdu. Run web-design-guidelines, break-ui and review-animations. List every difference and every sign of generic design, worst first. Fix them, then take new screenshots. Do not add anything while fixing. Remove something if you can.
```

## 14. Finished means

- A first-time user reaches a finding from the sample in under 60 seconds without help.
- Every number on screen can be traced to an engine result.
- The product works with the internet off and no AI key.
- Text contrast is at least 4.5:1, and axe reports no serious issues.
- The README says what FairVision cannot prove.

## 15. Questions only Areeb can answer

1. Do the hackathon rules allow work started before the event?
2. Does Faiz agree to the rebuild, the licence and the credit?
3. Was the `sample.csv` behind three committed PDF reports real or synthetic?
4. Can one real lender spend 20 minutes with the workspace before phase 3?
