from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""CREATE TABLE events (
    id serial PRIMARY KEY, code text NOT NULL UNIQUE, name text NOT NULL,
    venue text NOT NULL, category text NOT NULL, starts_at timestamptz NOT NULL,
    price numeric(12,2) NOT NULL CHECK(price>=0),
    seats integer NOT NULL CHECK(seats>=0))""")


def downgrade():
    op.drop_table("events")
