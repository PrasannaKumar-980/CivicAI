from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import Department

def main() -> None:
    if SessionLocal is None:
        raise RuntimeError(
            "Set DATABASE_URL in backend/.env before testing database CRUD."
        )

    with SessionLocal() as db:
        department = db.scalar(
            select(Department).where(
                Department.department_name == "Municipal Administration"
            )
        )
        if department is None:
            department = Department(
                department_name="Municipal Administration",
                description="Handles municipal public services",
            )
            db.add(department)
            db.commit()
            db.refresh(department)

        print("Department record is available.")
        print("Department ID:", department.id)
        print("Department Name:", department.department_name)


if __name__ == "__main__":
    main()
