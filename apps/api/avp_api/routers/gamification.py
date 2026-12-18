"""Authenticated progress reads isolated from session completion."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response
from pydantic import StrictBool

from avp_api.auth import require_user_id
from avp_api.config import get_settings
from avp_api.db.repositories.gamification_repo import ProgressRepository
from avp_api.db.session import get_db
from avp_api.services import gamification

router = APIRouter(prefix="/me/gamification", tags=["gamification"])


def enabled(response: Response) -> datetime:
    response.headers["Cache-Control"] = "private, no-store"
    launch = get_settings().gamification_since
    if launch is None:
        raise HTTPException(404, "disabled")
    return launch


def repository(db=Depends(get_db)) -> ProgressRepository:
    return ProgressRepository(db)


@router.get("")
def overview(
    session_id: UUID | None = None,
    owner: str = Depends(require_user_id),
    launch: datetime = Depends(enabled),
    repo: ProgressRepository = Depends(repository),
) -> gamification.Progress:
    return gamification.overview(repo, owner, launch, str(session_id) if session_id else None)


@router.get("/weekly")
def weekly(
    previous: bool = False,
    page: int = Query(0, ge=0, le=10000),
    owner: str = Depends(require_user_id),
    launch: datetime = Depends(enabled),
    repo: ProgressRepository = Depends(repository),
) -> gamification.Board:
    return gamification.board(repo, owner, launch, previous, page)


@router.put("/participation", status_code=204)
def participate(
    join: StrictBool = Body(embed=True),
    owner: str = Depends(require_user_id),
    launch: datetime = Depends(enabled),
    repo: ProgressRepository = Depends(repository),
) -> None:
    gamification.participate(repo, owner, join)
