import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://arifhossain@localhost/cm_brain")
engine = create_engine(DATABASE_URL, echo=os.getenv("SQLALCHEMY_ECHO", "").lower() == "true")

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
