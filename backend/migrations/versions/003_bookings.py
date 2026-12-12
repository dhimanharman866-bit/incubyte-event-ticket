from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.execute("""CREATE TABLE bookings (
      id serial PRIMARY KEY, user_id integer NOT NULL REFERENCES users,
      event_id integer NOT NULL REFERENCES events, tickets integer NOT NULL CHECK(tickets>0),
      total_price numeric(24,2) NOT NULL, booked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      status text NOT NULL DEFAULT 'confirmed' CHECK(status IN ('confirmed','cancelled')))""")
    op.create_index("bookings_by_user", "bookings", ["user_id"])


def downgrade():
    op.drop_table("bookings")
