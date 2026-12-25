# FairVision

**Does this decision model treat people the same?**

[![CI](https://github.com/Shaikh-Areeb41/Fair-Vision-/actions/workflows/ci.yml/badge.svg)](https://github.com/Shaikh-Areeb41/Fair-Vision-/actions/workflows/ci.yml)

FairVision tests yes/no decisions, such as loan approvals, for unfair treatment between two groups. It changes one thing about each person, checks whose answer changes, looks for the cause and compares fairer options.

![FairVision workspace: changing only gender changes the answer for 130 of 600 synthetic applicants](docs/images/workspace.png)

*The built-in sample: 600 synthetic applicants with bias planted on purpose. The numbers describe no real lender.*

> **Status: rebuild in progress.** It began as a final year project by Areeb Ahmed Shaikh and Faiz Khan. This version is rewritten from scratch. The plan is in [FAIRVISION_BUILD_PLAN.md](FAIRVISION_BUILD_PLAN.md).

## What it does

| Test | Question it answers |
| --- | --- |
| **Compare approvals** | How often is each group approved, and how certain is the gap? |
| **Flip and rescore** | If only the group changes, does the model's answer change? |
| **Compare similar people** | Do people with the same legitimate features get the same answer? |
| **Look for stand-ins** | Which other columns give the group away, such as SIM ownership for gender? |
| **Test fairer models** | What does a smaller gap cost in unpaid loans? |

It then gives one of three verdicts: **unfair treatment found**, **no meaningful gap found** or **not enough data**. A group with fewer than 30 people is never read as "no problem".

You can also move the model's settings, open a single applicant, record a decision and export the record as HTML or JSON. The interface is in English and Urdu.

![Flipping everyone's gender changes 130 answers](docs/images/flip-gender.png)

## Quick start

You need [Docker](https://docs.docker.com/get-docker/).

```sh
git clone https://github.com/Shaikh-Areeb41/Fair-Vision-.git
cd Fair-Vision-
cp .env.example .env      # then set POSTGRES_PASSWORD in .env
docker compose up -d --build --wait
```

Open http://localhost:8080 and choose **Investigate 600 sample loans**, or upload your own CSV with one column for the decision and one for the group.

> **Warning:** FairVision has no login yet and listens on this machine only. Do not expose it to a network or put real records on it.

## What it can say

| You provide | FairVision can say |
| --- | --- |
| A CSV of past decisions | "Similar people in this group were approved less often." |
| A CSV and a scoring URL | "Changing only gender changes the answer." |

With only a CSV, it never claims to know how the model works.

## Known limits

- Your own model can only be tested through a scoring address on the same computer: `POST {"rows": [...]}` returning `{"answers": [1, 0, null]}`. There is no ONNX or Python-function loader.
- The optional language model (`FAIRVISION_MODEL`) has not been tried against a real model. Without one, a fixed set of tests runs.
- The Urdu has not been reviewed by a native speaker.

## Built with

- **Engine:** Python, pandas, SciPy, scikit-learn, Fairlearn
- **API:** FastAPI, PostgreSQL
- **Interface:** React, TypeScript, Vite
- **Tests:** pytest, Playwright, axe

```text
fairvision/engine/   statistical tests and verdicts
fairvision/agent/    runs the tests, rejects any number no test produced
fairvision/server/   API, storage and decision records
web/                 interface
benchmarks/          synthetic data with planted bias
```

## Run from source

You need [uv](https://docs.astral.sh/uv/) and Node.js 24.

```sh
uv sync --locked
uv run pytest
uv run fairvision serve   # keep running; checks are lost on restart without DATABASE_URL
```

In a second terminal:

```sh
cd web
npm ci
npm run dev
```

To run it on your own server, see [DEPLOY.md](DEPLOY.md). The first version is in the Git history, up to commit `5814b77`.
