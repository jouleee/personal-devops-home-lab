import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("POSTGRES_USER", "inventory_user"),
    password=os.getenv("POSTGRES_PASSWORD"),
    host=os.getenv("DATABASE_HOST", "127.0.0.1"),
    port=int(os.getenv("DATABASE_PORT", "5433")),
    database=os.getenv("POSTGRES_DB", "inventory_db"),
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()