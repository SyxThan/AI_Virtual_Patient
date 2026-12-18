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
|6|Browser E2E, responsive and regression QA|DONE|See log below|
|7|Local validation, diff, secret scan, remote check and PR preparation|DONE|2dc2a0a tested, delivery and CI tracked on GitHub|

## Evidence log

2026-12-18 · Baseline on unchanged source. Sandbox blocked child processes, reran outside sandbox. Isolated apps/api/.venv-gam with dev extra. Docker Desktop initially unavailable. Next verify database and app smoke.

|Check|Command|Result|Evidence / Notes|
|---|---|---|---|
|Baseline API|ruff check . ../../evals --statistics and python -m pytest -q --tb=no --disable-warnings|PASS|No lint findings, 411 passed, 8 skipped, 1 warning. Optional SDK and real DB checks need separate verification|
|Baseline web|npm test, npm run lint, npm run typecheck, npm run build|PASS|78 tests, no diagnostics, 12 pages generated|
|Unit|python -m pytest -q -rs --tb=short and npm test|PASS|427 backend including integration, 78 web|
|Integration|python -m alembic upgrade head, downgrade 0003, upgrade head and python ../../scripts/check_rls.py|PASS|Disposable pgvector PG16, no anon/authenticated grants|
|E2E|Edge Playwright + API requests|PASS|Offline harness below, 150 XP vs 100 activity points, refresh, opt-out and injected 503/404|
|Lint / Typecheck / Build|ruff check . ../../evals, ruff format --check (new Python modules), npm run lint, npm run typecheck, npm run build|PASS|12 pages, no diagnostics|
|Manual UI QA|Edge 1440 and 390|PASS|Screenshots below, keyboard disclosure, no viewport overflow, all panel images decoded|

2026-12-18 · Phase 0–1. GET /api/v1/health via TestClient 200. Edge Playwright /history signed out and three-view HTML prototype at 390 and 1440 matched viewport widths. Reviewed actual history and debrief layout source. Next run projection tests and isolated migrations.
2026-12-18 · Phase 2 · config, main, gamification router/service/repository, migration 0004 and tests. Docker recovered. PostgreSQL 16 pgvector with auth stub. alembic upgrade head → downgrade 0003 → upgrade head PASS. pytest tests/test_privacy.py tests/test_e2e_flow.py 38 passed, tests/test_gamification.py 5 passed including DB. GET /api/v1/me/gamification?session_id=UUID gated by GAMIFICATION_SINCE aware timestamp. Next integrate web.
2026-12-18 · Phase 3 · Generated schema via scripts/export_openapi.py and openapi-typescript. Progress.tsx, history/profile/debrief pages, vi.json. npm run typecheck and eslint affected views passed. Phase 2 tests cover caps and comparisons. Browser states assigned to Phase 6. Next ranking.
2026-12-18 · Phase 4 · Repository, router, service, generated client, Progress and vi. GET /me/gamification/weekly?previous=false&page=0 and PUT /me/gamification/participation with boolean join. PostgreSQL rank, 20 rows per page plus independent own position. pytest tests/test_gamification.py 6 passed, npm run typecheck and targeted eslint passed. Next goals and artwork.
2026-12-18 · Phase 5 · Service, tests, Progress, schema, vi and assets. First repeat exposed shared test data. Scoped assertions to fixture IDs and cleaned seeded ranking rows. PostgreSQL tests 7 passed twice, npm run typecheck and targeted eslint passed. draw.py verified 10 RGBA files. P2 deferred as above. Next browser QA.

## Review guide

Local commits 3b5f0be (plan), 7ad0e5c (projection), d45b050 (results), 8fe6f1f (rank), 2958db4 (awards). For a separate checkout use git fetch origin gamification followed by git worktree add --detach ../avp-review-gamification origin/gamification in a terminal with an unused sibling path.

1. In apps/api use Python 3.12, install editable .[dev,llm] in a dedicated venv. Use a disposable PostgreSQL 16 with vector, auth.users(id uuid primary key), anon and authenticated roles. Set DATABASE_URL and AVP_TEST_DATABASE_URL only for this isolated DB. Tests seed and remove synthetic users' application data. Run python -m alembic upgrade head, python ../../scripts/check_rls.py and python -m pytest -q. Tests in tests/test_gamification.py seed synthetic sessions through test_privacy helpers.
2. GAMIFICATION_SINCE accepts an offset-aware launch timestamp such as 2026-12-01T00:00:00+07:00. Keep it fixed. Unset and restart to disable the three endpoints (404), leaving stored data intact. Existing sessions before the cutoff establish personal baselines and seen cases only. No backfill. Roll back app before any optional downgrade, since downgrade removes opt-ins. DB reads use current ownership, including sessions claimed by a signed-in user. Default fake-heuristic and case IDs with test/mock/fake/fixture segments do not qualify. No guest activity is ranked.
3. For local application review use scripts/load_cases.py with an isolated database, then python -m uvicorn avp_api.main:app --port 8000. In apps/web use Node 22+, npm ci, npm run dev and dev-only auth settings per README. No provider or analytics dependencies added. A normal offline fake run intentionally does not earn XP. Use the PostgreSQL tests to verify thresholds without paid providers.
4. In an isolated harness, test both modes with a consenting synthetic owner. Verify no reward UI during the session, no credit on error, then open the reward disclosure under the rubric. Compare repeated attempts and change one rubric/model key to check for a fresh baseline. Refresh history, remove a session and verify recomputation. Check the three-day goal, open the badge list by keyboard and inspect activity counts. Opt in on Profile, switch week and opt out. Confirm only weekly points and random aliases appear. Test a second user, guest denial, disabled feature and failed requests.
5. Browser evidence uses Edge with reduced motion, synthetic Supabase login and a loopback FastAPI dependency override. Session creation, one text turn and finish used Playwright HTTP calls. The offline evaluator used a distinct fixture model ID in the isolated test process to exercise the eligible branch. No deployed changes or live AI/Auth verification. Screenshots are component crops from the built app, not mockups. The existing suite covers voice WS, exam timing, actions, history, avatar helpers and PDF. Physical audio devices and live model quality were not assessed.
6. Personal reads scale with one user's retained sessions. Ranking aggregates a filtered week, limits rows and uses the partial index from 0004. Monitor query plans at pilot scale. Competition counts activity only. No stable cohort, snapshots, weekly bonus or skill certification. Do not infer learning or retention gains from these checks.

|View|Desktop|Mobile|
|---|---|---|
|History|[1440](assets/gamification/qa/history-1440.png)|[390](assets/gamification/qa/history-390.png)|
|Profile|[1440](assets/gamification/qa/profile-1440.png)|[390](assets/gamification/qa/profile-390.png)|
|Debrief|[1440](assets/gamification/qa/result-1440.png)|[390](assets/gamification/qa/result-390.png)|
2026-12-18 · Phase 6 · Real rendered component crops in qa, privacy and gamification repositories, Progress and history. Excluded dev test case IDs, cleared participation on app data deletion, refresh projection after deletion, retry once across worker commit gap. 427 pytest passed including own position 22 outside tied top, 78 web passed. See evidence. Next audit final diff and remote.

2026-12-18 · Phase 7 · Tested 2dc2a0a with the checks above. git diff --check origin/main...HEAD clean, 35 changed files, no matches in added lines for credential patterns or generated junk. Verified remote main unchanged and gamification absent. Local QA processes and disposable DB stopped. This final documentation commit records pre-push checks. Review state and CI are tracked on the draft PR after publication. No auto-merge or deployment.
