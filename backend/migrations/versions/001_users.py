from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""CREATE TABLE users (
        id serial PRIMARY KEY, email text UNIQUE NOT NULL,
        password_hash text NOT NULL, is_admin boolean NOT NULL DEFAULT false
    )""")


def downgrade():
    op.drop_table("users")
