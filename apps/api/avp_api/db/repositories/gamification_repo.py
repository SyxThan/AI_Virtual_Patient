"""Read one final evaluation per retained session. No writes during grading."""

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

_ELIGIBLE = """
select s.id, s.case_id, s.case_version, s.mode, s.ended_at,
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
