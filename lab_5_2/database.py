
"""
Laboratory Work No. 5.2
PostgreSQL database connection and session management.
"""

import os

from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# ==========================================
# Database configuration
# ==========================================

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.getenv("DB_HOST", "postgres"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.environ["DB_NAME"]
)


# ==========================================
# SQLAlchemy engine
# ==========================================

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    echo=False
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


class Base(DeclarativeBase):
    pass


# ==========================================
# Transaction management
# ==========================================

@contextmanager
def get_session():

    session = SessionLocal()

    try:

        yield session

        session.commit()

    except Exception:

        session.rollback()

        raise

    finally:

        session.close()


# ==========================================
# Database health check
# ==========================================

def check_database_connection():

    with engine.connect() as connection:

        version = connection.execute(
            text("SELECT version()")
        ).scalar_one()

        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        return {
            "status": "connected",
            "database": database_name,
            "version": version
        }


if __name__ == "__main__":

    print("=" * 65)
    print("POSTGRESQL CONNECTION TEST")
    print("=" * 65)

    result = check_database_connection()

    for key, value in result.items():

        print(f"{key}: {value}")

    print("=" * 65)
    print("DATABASE CONNECTION SUCCESSFUL")
    print("=" * 65)
