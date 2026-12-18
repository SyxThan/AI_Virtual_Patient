from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from avp_api.auth import require_user_id
from avp_api.db import models
from avp_api.db.repositories.gamification_repo import ProgressRepository
from avp_api.db.repositories.privacy_repo import SqlPrivacyRepository
from avp_api.main import create_app
from avp_api.routers.gamification import enabled, repository
from avp_api.services.gamification import project
from tests.test_privacy import REAL_DB_URL, USER_A, USER_B, seed_session
from tests.test_privacy import real_db as practice_db  # noqa: F401

START = datetime(2026, 1, 1, tzinfo=UTC)


def attempt(i=0, **kw):
    return dict(
        dict(
            id=str(i),
            case_id="a",
            case_version=1,
            mode="exam",
            rubric_version=1,
            scoring_version="v1",
            model="fixture",
            prompt_version="p",
            total_score=50,
            ended_at=START + timedelta(days=i),
        ),
        **kw,
    )


def test_replay_and_concurrent_reads():
    rows = [attempt()] * 5
    with ThreadPoolExecutor(4) as pool:
        reads = list(pool.map(lambda _: project(rows, START, "0"), range(10)))
    assert all(p.xp == 150 and p.result.scores == [50] for p in reads)


def test_caps_and_level():
    rows = [
        attempt(),
        attempt(1, case_id="b", ended_at=START),
        attempt(2, case_id="c", ended_at=START),
        attempt(3),
        attempt(4),
    ]
    p = project(rows, START, "2")
    assert (p.xp, p.level, p.remaining, p.result.xp) == (500, 2, 500, 0)
    assert project([], START, None).xp == 0


def test_history_and_comparability():
    rows = [attempt(-1), attempt(1, total_score=55)]
    assert project(rows, START, "-1").result is None
    assert project(rows, START, "1").xp == 150
    for field in (
        "case_version",
        "mode",
        "rubric_version",
        "scoring_version",
        "prompt_version",
        "model",
    ):
        p = project([rows[0], dict(rows[1], **{field: 2})], START, "1")
        assert p.xp == 100 and p.result.scores == [55] and not p.result.improved


def test_owner_and_flag(monkeypatch):
    from avp_api.config import get_settings

    app = create_app()
    client = TestClient(app)
    path = "/api/v1/me/gamification"
    assert client.get(path).status_code == 401
    owner = str(uuid4())
    app.dependency_overrides[require_user_id] = lambda: owner
    monkeypatch.setattr(get_settings(), "gamification_since", None)
    assert client.get(path).status_code == 404

    class Repo:
        def history(self, uid, now):
            assert uid == owner
            return [attempt()]

    app.dependency_overrides[repository] = Repo
    app.dependency_overrides[enabled] = lambda: START
    res = client.get(path, params={"session_id": str(uuid4())})
    assert res.status_code == 200 and res.json()["result"] is None


@pytest.mark.skipif(not REAL_DB_URL, reason="requires disposable PostgreSQL")
def test_source_conditions(practice_db):  # noqa: F811
    sid, _ = seed_session(practice_db, user_id=USER_A)
    with practice_db() as db:
        repo = ProgressRepository(db)
        s = db.get(models.Session, UUID(sid))
        ev = db.query(models.Evaluation).filter_by(session_id=s.id).one()
        now = datetime.now(UTC)
        s.ended_at = now
        db.flush()
        assert s.id not in {r["id"] for r in repo.history(USER_A, now)}
        ev.model = "fixture"
        db.flush()
        assert [r["id"] for r in repo.history(USER_A, now)].count(s.id) == 1
        assert s.id not in {r["id"] for r in repo.history(USER_B, now)}
        original = s.case_id
        fixture = "case-90-test-2d"
        if not db.get(models.Case, (fixture, 1)):
            db.add(models.Case(id=fixture, version=1, content={}, content_hash="qa"))
            db.flush()
        s.case_id = fixture
        db.flush()
        assert s.id not in {r["id"] for r in repo.history(USER_A, now)}
        s.case_id = original
        for state in ("active", "evaluating", "failed", "abandoned"):
            s.status = state
            db.flush()
            assert s.id not in {r["id"] for r in repo.history(USER_A, now)}
        s.status = "evaluated"
        ev.status = "failed"
        db.flush()
        assert s.id not in {r["id"] for r in repo.history(USER_A, now)}


@pytest.mark.skipif(not REAL_DB_URL, reason="requires disposable PostgreSQL")
def test_weekly_privacy_and_ties(practice_db):  # noqa: F811
    monday = datetime(2026, 1, 4, 17, tzinfo=UTC)
    seeded = []
    for uid in (USER_A, USER_B):
        sid, _ = seed_session(practice_db, user_id=uid)
        with practice_db() as db:
            seeded.append(UUID(sid))
            db.get(models.Session, UUID(sid)).ended_at = monday
            db.query(models.Evaluation).filter_by(session_id=UUID(sid)).one().model = "fixture"
            db.commit()
    with practice_db() as db:
        repo = ProgressRepository(db)

        def read(offset=0):
            return repo.board(USER_A, monday, monday + timedelta(days=7), offset)

        try:
            assert not read()["entries"]
            for uid in (USER_A, USER_A, USER_B):
                repo.participate(uid, True)
            data = read()
            assert data["position"] == 1 and data["joined"]
            assert [r["rank"] for r in data["entries"]] == [1, 1]
            assert all(set(r) == {"nickname", "mine", "xp", "rank"} for r in data["entries"])
            assert not read(20)["entries"]
            assert not repo.board(USER_A, START, monday, 0)["entries"]
            repo.participate(USER_A, False)
            assert read()["position"] is None and len(read()["entries"]) == 1
            SqlPrivacyRepository(db).delete_user_data(USER_B)
            assert not repo.board(USER_B, monday, monday + timedelta(days=7), 0)["joined"]
        finally:
            db.rollback()
            for uid in (USER_A, USER_B):
                repo.participate(uid, False)
            db.query(models.Session).filter(models.Session.id.in_(seeded)).delete()
            db.commit()


def test_unlocks_and_weekly_grace():
    start = datetime(2026, 1, 5, tzinfo=UTC)
    rows = [
        attempt(i, ended_at=start + timedelta(days=i), case_id=str(i % 3), total_score=50 + i)
        for i in range(10)
    ]
    p = project(rows + rows, start, "9", start + timedelta(days=14))
    assert p.days == 0 and p.streak == 2 and len(p.awards) == 6
    assert set(p.result.unlocked) == {"steady", "ten"}
    assert sum(p.activity.values()) == 10 and len(p.activity) == 28
    assert project(rows, start, None, start + timedelta(days=21)).streak == 0
    assert not project(rows, start + timedelta(days=10), None).awards


@pytest.mark.skipif(not REAL_DB_URL, reason="requires disposable PostgreSQL")
def test_own_rank_outside_top_and_large_tie(practice_db):  # noqa: F811
    from sqlalchemy import MetaData, Table

    from tests.test_privacy import SYNTHETIC_CASE

    with practice_db() as db:
        # One rollback-only transaction, including every temporary auth stub.
        meta = MetaData()
        users = Table("users", meta, schema="auth", autoload_with=db.connection())
        participants = Table("activity_participants", meta, autoload_with=db.connection())
        ids = [uuid4() for _ in range(22)]
        db.execute(users.insert(), [{"id": u} for u in ids])
        db.execute(participants.insert(), [{"user_id": u} for u in ids])
        for user in ids:
            for i in range(1 if user == ids[-1] else 2):
                sid = uuid4()
                end = START + timedelta(days=i)
                db.add(
                    models.Session(
                        id=sid,
                        user_id=user,
                        case_id=SYNTHETIC_CASE,
                        case_version=1,
                        consented_at=START,
                        status="evaluated",
                        ended_at=end,
                    )
                )
                db.flush()
                db.add(
                    models.Turn(session_id=sid, speaker="student", idx=0, text="QA", t_start_ms=0)
                )
                db.add(
                    models.Evaluation(
                        session_id=sid,
                        status="done",
                        model="fixture",
                        prompt_version="p",
                        rubric_version=1,
                        scoring_version="s",
                        total_score=50,
                    )
                )
        db.flush()
        repo = ProgressRepository(db)
        first, second = [
            repo.board(str(ids[-1]), START, START + timedelta(days=3), offset) for offset in (0, 20)
        ]
        assert first["position"] == 22 and first["more"] and not second["more"]
        assert len(first["entries"]) == 20 and len(second["entries"]) == 1
        assert all(r["rank"] == 1 and not r["mine"] for r in first["entries"] + second["entries"])
