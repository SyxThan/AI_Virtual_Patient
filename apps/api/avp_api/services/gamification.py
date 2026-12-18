"""V1 deterministic projection. Removing a source removes its credit."""

from datetime import UTC, datetime, timedelta, timezone

from pydantic import BaseModel

# Same civil time as Asia/Ho_Chi_Minh for all AVP launch dates.
LOCAL = timezone(timedelta(hours=7))


class Result(BaseModel):
    xp: int
    scores: list[float]
    best: float
    improved: bool
    unlocked: list[str]


class Progress(BaseModel):
    version: int = 1
    xp: int
    level: int
    remaining: int
    result: Result | None
    awards: dict[str, str]
    days: int
    streak: int
    activity: dict[str, int]


def project(
    rows: list[dict], launch: datetime, target: str | None, now: datetime | None = None
) -> Progress:
    """Input sorted by end time and UUID. Only one row per session counts."""
    today_local = (now or datetime.now(LOCAL)).astimezone(LOCAL).date()
    monday = today_local - timedelta(days=today_local.weekday())
    week = timedelta(days=7)
    activity = {}
    weeks = {}
    awards = {}
    distinct = set()
    count = 0
    processed = set()
    cases = set()
    series = {}
    credited = {}
    total = 0
    result = None
    for row in rows:
        sid = str(row["id"])
        if sid in processed:
            continue
        processed.add(sid)
        case = row["case_id"]
        key = (
            case,
            row["case_version"],
            row["mode"],
            row["rubric_version"],
            row["scoring_version"],
            row["model"],
            row["prompt_version"],
        )
        scores, best = series.setdefault(key, ([], None))
        score = float(row["total_score"])
        improved = best is not None and score > best
        scores.append(score)
        record = score if best is None else max(best, score)
        series[key] = (scores, record)
        if row["ended_at"] >= launch:
            day = row["ended_at"].astimezone(LOCAL).date()
            today = credited.setdefault(day, set())
            xp = 0
            if case not in today and len(today) < 2:
                today.add(case)
                bonus = case not in cases or (best is not None and score >= best + 5)
                xp = 150 if bonus else 100
                total += xp
            count += 1
            distinct.add(case)
            activity[day] = activity.get(day, 0) + 1
            start = day - timedelta(days=day.weekday())
            weeks.setdefault(start, set()).add(day)
            goal = len(weeks[start]) >= 3
            unlocked = []
            for name, ok in (
                ("first", True),
                ("explore", len(distinct) >= 3),
                ("record", improved),
                ("goal", goal),
                ("ten", count >= 10),
                ("steady", goal and len(weeks.get(start - week, ())) >= 3),
            ):
                if ok and name not in awards:
                    awards[name] = day.isoformat()
                    unlocked.append(name)
            if sid == target:
                result = Result(
                    unlocked=unlocked, xp=xp, scores=scores[-8:], best=record, improved=improved
                )
        cases.add(case)
    days = len(weeks.get(monday, ()))
    cursor = monday if days >= 3 else monday - week
    streak = 0
    while len(weeks.get(cursor, ())) >= 3:
        streak += 1
        cursor -= week
    recent = {}
    for i in reversed(range(28)):
        d = today_local - timedelta(days=i)
        recent[d.isoformat()] = activity.get(d, 0)
    return Progress(
        days=days,
        streak=streak,
        activity=recent,
        awards=awards,
        xp=total,
        level=1 + total // 500,
        remaining=500 - total % 500,
        result=result,
    )


def overview(repo, owner: str, launch: datetime, target: str | None) -> Progress:
    return project(repo.history(owner, datetime.now(UTC)), launch, target)


class Entry(BaseModel):
    nickname: str
    mine: bool
    xp: int
    rank: int


class Board(BaseModel):
    start: str
    end: str
    joined: bool
    position: int | None
    entries: list[Entry]
    more: bool


def board(repo, owner: str, launch: datetime, previous: bool, page: int) -> Board:
    now = datetime.now(LOCAL)
    monday = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(
        days=now.weekday() + 7 * previous
    )
    end = monday + timedelta(days=7)
    return Board(
        start=monday.strftime("%d/%m/%Y"),
        end=(end - timedelta(days=1)).strftime("%d/%m/%Y"),
        **repo.board(owner, max(launch, monday), min(end, now), page * 20),
    )


def participate(repo, owner: str, join: bool) -> None:
    repo.participate(owner, join)
