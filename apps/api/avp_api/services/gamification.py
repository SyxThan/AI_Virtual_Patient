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


class Progress(BaseModel):
    version: int = 1
    xp: int
    level: int
    remaining: int
    result: Result | None


def project(rows: list[dict], launch: datetime, target: str | None) -> Progress:
    """Input sorted by end time and UUID. Only one row per session counts."""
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
            if sid == target:
                result = Result(xp=xp, scores=scores[-8:], best=record, improved=improved)
        cases.add(case)
    return Progress(xp=total, level=1 + total // 500, remaining=500 - total % 500, result=result)


def overview(repo, owner: str, launch: datetime, target: str | None) -> Progress:
    return project(repo.history(owner, datetime.now(UTC)), launch, target)
