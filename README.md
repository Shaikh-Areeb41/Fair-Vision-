# FairVision

Does this decision model treat people the same?

**This is a rebuild in progress.** The plan and its phases are in [FAIRVISION_BUILD_PLAN.md](FAIRVISION_BUILD_PLAN.md).

Upload a CSV of decisions, say which column is the decision and which splits people into groups, and FairVision tests it. The built-in sample is 600 synthetic applicants with planted bias, so its numbers describe no real lender.

What it cannot do yet:

- Test your own model, except through a scoring address on the same computer (`POST {"rows": [...]}` returning `{"answers": [1, 0, null]}`). There is no ONNX or Python-function loader.
- The optional language model (`FAIRVISION_MODEL`, see [DEPLOY.md](DEPLOY.md#5-turn-on-the-language-model-optional)) has not been tried against a real model. Without one, a fixed set of tests runs.
- The Urdu has not been reviewed by a native speaker.

The previous version is in the Git history, up to commit `5814b77`.

## Run with Docker

Copy `.env.example` to `.env`, set `POSTGRES_PASSWORD`, then:

```sh
docker compose up -d --build --wait
```

Open http://localhost:8080. The API health check is at `/api/health`.

FairVision has no login yet. It listens on this machine only. Do not expose it to a network or put real records on it.

To run it on your own server with a domain and automatic updates, see [DEPLOY.md](DEPLOY.md).

## Run from source

```sh
uv sync --locked
uv run pytest
uv run fairvision serve   # keep running; checks are lost on restart without DATABASE_URL
cd web
npm ci
npm run dev
```
