from sqlalchemy import select

from app.database.session import SessionLocal
from app.models.doctor import Doctor
from app.schemas.doctor import DoctorCreate


def seed_doctors(count: int = 5):
    """Insert fictional doctors, skipping any whose email already exists."""
    db = SessionLocal()
    try:
        existing = set(db.execute(select(Doctor.email)).scalars().all())
        created = 0
        for i in range(1, count + 1):
            email = f"doctor{i}.test@example.com"
            if email in existing:
                continue
            doctor = Doctor(
                **DoctorCreate(name=f"Dr. Test Doctor {i}", email=email).model_dump()
            )
            db.add(doctor)
            db.commit()
            existing.add(email)
            created += 1
        return created
    finally:
        db.close()


if __name__ == "__main__":
    created = seed_doctors(5)
    print(f"Seeded {created} doctors")
