import argparse

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import User
from app.services.scheme_seed import seed_default_schemes


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed official government welfare schemes into CivicAI."
    )
    parser.add_argument(
        "--admin-email",
        default=None,
        help="Optional admin email to attribute SchemeUpdateHistory records.",
    )
    args = parser.parse_args()

    if SessionLocal is None:
        raise RuntimeError(
            "Set DATABASE_URL in backend/.env before seeding government schemes."
        )

    with SessionLocal() as db:
        actor_id: int | None = None
        if args.admin_email:
            actor = db.scalar(
                select(User).where(
                    User.email == args.admin_email.strip().lower(),
                    User.role == "admin",
                    User.is_active.is_(True),
                )
            )
            if actor is None:
                raise RuntimeError(f"Active admin user not found: {args.admin_email}")
            actor_id = actor.id
        else:
            actor = db.scalar(
                select(User)
                .where(User.role == "admin", User.is_active.is_(True))
                .order_by(User.id)
            )
            if actor is not None:
                actor_id = actor.id

        created = seed_default_schemes(db, actor_user_id=actor_id)
        print(f"Seeded {len(created)} new government schemes.")


if __name__ == "__main__":
    main()
