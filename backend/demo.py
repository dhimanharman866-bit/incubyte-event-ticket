"""Create a new local administrator and optional sample calendar."""

import argparse
from datetime import datetime, timedelta, timezone
from getpass import getpass

import bcrypt
from sqlalchemy import text

from backend.auth import Credentials
from backend.database import engine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("email")
    parser.add_argument("--sample", action="store_true")
    args = parser.parse_args()
    account = Credentials(email=args.email, password=getpass("New admin password: "))
    with engine.begin() as db:
        db.execute(
            text("""INSERT INTO users(email,password_hash,is_admin)
            VALUES(:email,:password,true)"""),
            {
                "email": account.email.lower(),
                "password": bcrypt.hashpw(
                    account.password.encode(), bcrypt.gensalt()
                ).decode(),
            },
        )
        if args.sample:
            seed(db)


def seed(db):
    calendar = [
        ("Midnight Frequencies", "Concert", "Echo Arena, Mumbai", 850, 42),
        ("The Glass House", "Theatre", "Prithvi Theatre, Mumbai", 600, 18),
        ("Design Futures", "Conference", "The Pavilion, Pune", 1250, 64),
        ("City Sprint 10K", "Sports", "Marine Drive, Mumbai", 450, 0),
        ("Punchline Club", "Comedy", "The Habitat, Mumbai", 499, 28),
        ("Clay & Colour", "Workshop", "Studio 12, Pune", 900, 12),
    ]
    for i, (name, category, venue, price, seats) in enumerate(calendar):
        start = datetime.now(timezone.utc).replace(
            hour=13, minute=30, second=0, microsecond=0
        ) + timedelta(days=7 + 3 * i)
        db.execute(
            text("""INSERT INTO events(code,name,category,venue,price,seats,starts_at)
            VALUES(:code,:name,:category,:venue,:price,:seats,:start) ON CONFLICT(code) DO NOTHING"""),
            {
                "code": f"DEMO-{i}",
                "name": name,
                "category": category,
                "venue": venue,
                "price": price,
                "seats": seats,
                "start": start,
            },
        )


if __name__ == "__main__":
    main()
