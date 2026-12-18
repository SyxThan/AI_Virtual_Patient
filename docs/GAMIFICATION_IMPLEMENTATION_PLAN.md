# Lightweight practice progress

2026-12-18 · SyxThan/AI_Virtual_Patient · clean main → gamification → main
Base 7c1693b735434b9f842c02a9e97e01f3c0a706c5 verified with fetch and ls-remote. Owner mandates this branch and local-only commits until release checks pass. No deployment.

## Audit and decisions

- README.md and .github/workflows/ci.yml define Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL, Next 16 App Router, React 19, Tailwind 4, npm (CI Node 22, local 26.13). No browser E2E script. apps/api/tests/test_e2e_flow.py covers the fake flow. Supabase JWT via avp_api/auth.py. No new analytics provider.
- apps/web/src/app/cases → setup → session/[id] uses REST and WS. apps/api/avp_api/routers/sessions.py and db/repositories/job_repo.py finish sessions, jobs/worker.py evaluates guided and exam with pinned case, saves via evaluation_repo.py then marks evaluated. debrief/[id] polls the evaluation. history_repo.py reads latest evaluation. /history already hosts ProgressSection, / is marketing. No dedicated leaderboard or class membership. Preserve existing score, history, exam timing, avatar, PDF and voice.
- Read-time projection from committed rows avoids another transaction in grading, extra model calls, reward replay and orphaned rewards after privacy deletion. A new read retries after failure. Session PK + v1 and deterministic ordering by completion and UUID give one reward per retained session. Deleted sessions disappear and progress recalculates. Keep feature disabled without an explicit UTC launch instant. No historical XP. Pre-launch comparable results can establish bests.
- Require owner, consent, ended session, evaluated status, substantive student turn, latest done numeric score (0–100), exclude fake-heuristic and test providers. No client scores. Compare only same case ID/version, guided or exam, rubric, scoring version, model and prompt. Model drift can still occur. Feedback is practice only (ADR-0010).
- Proposed authenticated /api/v1/me endpoints for progress and ranking preferences. SQL only in repositories. Generated OpenAPI types for web. Add private opt-in storage via Alembic after 0003 with user PK, cascade, RLS and browser revokes. No write to core. Roll back by disabling config and reverting app, leave preference intact.

## Stories and acceptance

1. As a learner I see XP and next level after refresh. V1 gives 100 per first eligible case/day, max two cases/day, 50 for first ever case OR 50 for beating previous best by ≥5 points. Level 1 + floor(XP/500). No passive credit. Repeats still update practice history.
2. I see current, previous, best and trend on a saved result. Empty series says so. A different scoring key starts a new series. Existing domain feedback stays primary.
3. I may join or leave weekly activity ranking without losing learning access. Anonymous aliases only. Current/previous ISO week from Monday Asia/Ho_Chi_Minh (components/history/format.ts), 100 base XP only per credited case, top 10 plus ties and own rank, equal XP shares rank. No speed, score, transcript or identity. No rank delta without snapshots.
4. I see six dated first unlocks for first completion, three distinct cases, beating a best, first weekly goal, ten sessions and two consecutive goal weeks. Goal is three practice days/week. Count consecutive completed weeks with current week grace. Heatmap includes repeated practice, readable date and count.
5. P2 deferred. Six case files plus a draft do not establish equally calibrated attempts. Future challenge needs reviewed common version, window and unique official attempt per student. No clinical ranks, currency or in-session UI.

## UI and QA

[Prototype](assets/gamification/mockups/index.html) · [Artwork](assets/gamification/manifest.md). Bento Clinical surface, mint and ink, responsive stacked cards. History summary and profile collection, optional result disclosure below feedback. Keyboard native controls, text labels, no motion. Skeleton or status during load, retry on failure, explicit empty state, hide when disabled. Check 390 and 1440 pixels.

Review with an isolated pgvector DB, auth.users stub and anon/authenticated roles. Run alembic upgrade head, launch uvicorn avp_api.main:app and npm run dev. Use synthetic users and test doubles only. Check signed-out denial, consent, pending/failure, real-shaped test fixture, retry, refresh, cross-account isolation, opt-out, weekly boundary, deletion and flag off. Exercise login through feedback and regression suite. Compare QA captures with prototype. Measure D7, valid sessions/week, goals, opt-in, comparable improvements and cost only after pilot. Never log clinical content.

## Ordered gates

Each row depends on its predecessor. Evidence and acceptance are required to close a row.

|Phase|Work and exit check|Status|Evidence / commit|
|---|---|---|---|
|0|Git isolation, audit, baseline and app smoke|DONE|Git + baseline below|
|1|Plan, prototype and layout review|DONE|Prototype checked|
|2|Projection, flag, auth, migration, replay and failure tests|DONE|See log below|
|3|XP and comparable results, refresh and boundary tests|DONE|See log below|
|4|Ranking, ties, rollover, privacy and query tests|DONE|See log below|
|5|Goals, activity, six badges, graphics and threshold tests|DONE|See log below|
|6|Browser E2E, responsive and regression QA|TODO| |
|7|Rerun all gates, diff, secret scan, remote check, PR and CI|TODO| |

## Evidence log

2026-12-18 · Baseline on unchanged source. Sandbox blocked child processes, reran outside sandbox. Isolated apps/api/.venv-gam with dev extra. Docker Desktop initially unavailable. Next verify database and app smoke.

|Check|Command|Result|Evidence / Notes|
|---|---|---|---|
|Baseline API|ruff check . ../../evals --statistics and python -m pytest -q --tb=no --disable-warnings|PASS|No lint findings, 411 passed, 8 skipped, 1 warning. Optional SDK and real DB checks need separate verification|
|Baseline web|npm test, npm run lint, npm run typecheck, npm run build|PASS|78 tests, no diagnostics, 12 pages generated|
|Unit|pytest and npm test|NOT RUN|Feature pending|
|Integration|alembic upgrade head and pytest|NOT RUN|Isolated DB required|
|E2E|browser flow|NOT RUN|Pending|
|Lint / Typecheck / Build|CI commands above|NOT RUN|Final pass pending|
|Manual UI QA|desktop and mobile|NOT RUN|Pending|

2026-12-18 · Phase 0–1. GET /api/v1/health via TestClient 200. Edge Playwright /history signed out and three-view HTML prototype at 390 and 1440 matched viewport widths. Reviewed actual history and debrief layout source. Next run projection tests and isolated migrations.
2026-12-18 · Phase 2 · config, main, gamification router/service/repository, migration 0004 and tests. Docker recovered. PostgreSQL 16 pgvector with auth stub. alembic upgrade head → downgrade 0003 → upgrade head PASS. pytest tests/test_privacy.py tests/test_e2e_flow.py 38 passed, tests/test_gamification.py 5 passed including DB. GET /api/v1/me/gamification?session_id=UUID gated by GAMIFICATION_SINCE aware timestamp. Next integrate web.
2026-12-18 · Phase 3 · Generated schema via scripts/export_openapi.py and openapi-typescript. Progress.tsx, history/profile/debrief pages, vi.json. npm run typecheck and eslint affected views passed. Phase 2 tests cover caps and comparisons. Browser states assigned to Phase 6. Next ranking.
2026-12-18 · Phase 4 · Repository, router, service, generated client, Progress and vi. GET /me/gamification/weekly?previous=false&page=0 and PUT /me/gamification/participation with boolean join. PostgreSQL rank, 20 rows per page plus independent own position. pytest tests/test_gamification.py 6 passed, npm run typecheck and targeted eslint passed. Next goals and artwork.
2026-12-18 · Phase 5 · Service, tests, Progress, schema, vi and assets. First repeat exposed shared test data. Scoped assertions to fixture IDs and cleaned seeded ranking rows. PostgreSQL tests 7 passed twice, npm run typecheck and targeted eslint passed. draw.py verified 10 RGBA files. P2 deferred as above. Next browser QA.
