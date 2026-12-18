"""Read one final evaluation per retained session. No writes during grading."""

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

_ELIGIBLE = """
select s.user_id, s.id, s.case_id, s.case_version, s.mode, s.ended_at,
       e.rubric_version, e.scoring_version, e.model, e.prompt_version, e.total_score
from sessions s
join lateral (
    select status, total_score, rubric_version, scoring_version, model, prompt_version
    from evaluations
    where session_id = s.id
    order by created_at desc, id desc limit 1
) e on true
where s.status = 'evaluated' and s.consented_at is not null
  and s.ended_at is not null and s.user_id is not null
  and s.case_id !~* '(^|[-_])(test|mock|fake|fixture)([-_]|$)'
  and e.status = 'done' and e.total_score between 0 and 100
  and e.model !~* '^(fake|mock|test|none|$)'
  and exists (select 1 from turns t where t.session_id = s.id
              and t.speaker = 'student' and t.text ~ '[^[:space:]]')
"""


class ProgressRepository:
    def __init__(self, db: Session):
        self.db = db

    def history(self, owner: str, now: datetime) -> list[dict]:
        query = text(
            _ELIGIBLE
            + """
            and s.user_id = cast(:owner as uuid) and s.ended_at <= :now
            order by s.ended_at, s.id
        """
        )
        return [
            dict(row) for row in self.db.execute(query, {"owner": owner, "now": now}).mappings()
        ]

    def participate(self, owner: str, join: bool) -> None:
        sql = (
            "insert into activity_participants(user_id) values(cast(:owner as uuid)) "
            "on conflict do nothing"
            if join
            else "delete from activity_participants where user_id=cast(:owner as uuid)"
        )
        self.db.execute(text(sql), {"owner": owner})
        self.db.commit()

    def board(self, owner: str, start: datetime, end: datetime, offset: int) -> dict:
        sql = text(
            """
        with eligible as ("""
            + _ELIGIBLE
            + """
          and s.ended_at >= :start and s.ended_at < :end
          and exists(select 1 from activity_participants p where p.user_id=s.user_id)
        ), daily as (
          select user_id, least(2,count(distinct case_id))*100 as points
          from eligible group by user_id, (ended_at at time zone 'Asia/Ho_Chi_Minh')::date
        ), ranked as (
          select p.alias, p.user_id=cast(:owner as uuid) as mine, sum(points)::int as xp,
            rank() over(order by sum(points) desc) as rank
          from daily join activity_participants p using(user_id)
          group by p.user_id
        )
        select (select alias from activity_participants where user_id=cast(:owner as uuid)) as self,
          (select rank from ranked where mine) as position,
          coalesce((select json_agg(t) from (
            select left(alias::text,8) as nickname, mine, xp, rank from ranked
            where rank<=10 order by rank,alias limit 21 offset :offset
          ) t),'[]') as entries
        """
        )
        data = (
            self.db.execute(sql, dict(owner=owner, start=start, end=end, offset=offset))
            .mappings()
            .one()
        )
        return dict(
            joined=data["self"] is not None,
            position=data["position"],
            entries=data["entries"][:20],
            more=len(data["entries"]) > 20,
        )
