# FairVision

Does this decision model treat people the same?

**This is a rebuild in progress. It cannot check your data yet.** The plan and its phases are in [FAIRVISION_BUILD_PLAN.md](FAIRVISION_BUILD_PLAN.md). The analysis engine is in `fairvision/engine/`, but neither the interface nor the command line uses it yet. The interface in `web/` runs on synthetic applicants with planted bias, so none of its numbers describe a real lender or model.

The previous version is on the `main` branch.

## Run with Docker

Copy `.env.example` to `.env`, set `POSTGRES_PASSWORD`, then:

```sh
docker compose up -d --build --wait
```

Open http://localhost:8080. The API health check is at `/api/health`.

FairVision has no login yet. It listens on this machine only. Do not expose it to a network or put real records on it.

## Run from source

```sh
uv sync --locked
uv run pytest
cd web
npm ci
npm run dev
```
