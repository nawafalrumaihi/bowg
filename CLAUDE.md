# CLAUDE.md — BOWG project conventions

This file orients an AI assistant working on BOWG. Read it first. If a `CLAUDE.local.md` exists, read it too (it's local-only).

## Public repo

This repository is **public**. Everything committed is published: keep personal details (names of machines, local paths, employers, personal relationships, correspondence) out of tracked files. The README is written for visitors.

## How changes land

- Never commit or push to `main` directly; it is protected. Work on a branch, open a pull request with `gh pr create`, and let the maintainer merge it. Don't merge pull requests yourself.
- Run `.venv/bin/python -m unittest discover -s tests -v` before opening a pull request; add a test for any API behaviour change.
- Add notable changes to `CHANGELOG.md` under "Unreleased".
- Commits use the maintainer's GitHub handle and no-reply email, never a personal address.
- Deploy: `gcloud run deploy bowg --source . --region us-central1 --allow-unauthenticated --max-instances 2 --min-instances 0 --concurrency 20 --cpu 1 --memory 1Gi --timeout 60 --cpu-boost`, from `main` after a merge. Check `gcloud meta list-files-for-upload .` lists only the six whitelisted files (including `phase1/static/og.png`) first. Ask the maintainer before any change that could raise costs.
- Credit everyone: a new data source, paper, dataset or tool gets a `CREDITS.md` entry (verified citation or required licence notice) in the same pull request that first uses it.

## Project state

Phase 1 is working (the `/point` API with a correction validated over 10 summers); Phase 2 is in progress. Build when asked; still ask before adding dependencies or services (see below).

## Layout

- Top level: `README.md` (for visitors), `LICENSE` (MIT, code), `LICENSE-DOCS.md` (CC BY 4.0, docs + data), `CITATION.cff`, `requirements.txt`, this file.
- `phase0/`, `phase1/`: code. `phase1/cache/` is gitignored and regenerable.
- `docs/`: the living docs.

## Reading order when resuming

1. `docs/LOG.md`: what was done last and what's next (newest at top).
2. `docs/DECISIONS.md`: locked-in design choices and why.
3. `docs/EXPERIMENTS.md`: every experiment with its result and the predictions made beforehand.
4. `README.md`: the public face. Keep its numbers in step with the latest results.

## Experiments

Before each experiment, state the hypothesis and what result would falsify it; record predictions in `docs/EXPERIMENTS.md` before running. Record results whether they support the hypothesis or not, and retract earlier verdicts explicitly when new evidence overturns them.

## Stack minimalism (hard rule)

Phase 1 stack ceiling: `cdsapi`, `xarray`, `zarr`, `fastapi`. Nothing else without a written decision in `docs/DECISIONS.md`.

Do **not** add the following before they're causing real pain:
- Airflow — use cron until cron breaks
- Kubernetes — Docker Compose, or a single VPS, is enough
- Redis, TimescaleDB, GraphQL, WebSocket — all premature
- Prometheus / Grafana stack
- ORMs, migration tools, complex deps

Before adding any dependency, library, service, or piece of infrastructure: **ask first**. Justify in `docs/DECISIONS.md` if accepted.

## Honesty notes

- **0.25° will not resolve Bahrain micro-climates.** ERA5 native is the floor; downscaling is a real research project, not a checkbox.
- **ERA5 lag** is ~5–6 days for ERA5T (preliminary) and 2–3 months for the final reanalysis.
- **Ground truth is thin.** Hourly open temperature data in Bahrain is effectively one station (OBBI). Corrections elsewhere are unvalidated transfers (E14 showed a transfer can halve or double the error).
- **"Legacy-grade" + solo project is a tension.** Whatever ships needs to still have value if untouched for 2 years.

## Tone

- Be direct. Push back when an idea is bad. Don't sycophantically agree.
- Short responses. No filler, no recap of what was just done.
- Terminal-friendly markdown. No emojis unless the user uses them first.
- When discussing tradeoffs, give a recommendation — don't just list options.

## What to ask before deciding

- Anything that touches `docs/DECISIONS.md`.
- Anything that adds a dependency or external service.
- Anything that involves data volume / storage commitments.
- Anything that locks in API schema before real users exist.
