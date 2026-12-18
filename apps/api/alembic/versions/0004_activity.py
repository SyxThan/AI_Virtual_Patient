"""Private, explicit weekly activity participation."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""create table activity_participants (
        user_id uuid primary key references auth.users(id) on delete cascade,
        alias uuid not null unique default gen_random_uuid()
    )""")
    op.execute("alter table activity_participants enable row level security")
    op.execute("revoke all on activity_participants from anon, authenticated, public")
    op.execute("""create index activity_week_idx on sessions (ended_at, user_id)
                  where status = 'evaluated' and user_id is not null""")


def downgrade() -> None:
    op.drop_index("activity_week_idx", table_name="sessions")
    op.drop_table("activity_participants")
