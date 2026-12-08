import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
URL = os.getenv("DATABASE_URL", "sqlite:///./krishinetra.db")
engine = create_engine(URL, connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(engine, expire_on_commit=False)
class Base(DeclarativeBase): pass


def ensure_w3_schema():
    """Add W3 columns to databases created before the W3 models existed."""
    from sqlalchemy import inspect, text

    with engine.begin() as conn:
        inspector = inspect(conn)
        table_names = set(inspector.get_table_names())
        additions = {
            "clusters": {
                "crop": "VARCHAR(40)",
                "radius_km": "FLOAT",
                "n_farmers": "INTEGER",
                "avg_severity": "FLOAT",
                "detection_ids": "TEXT",
                "last_case_at": "DATETIME",
            },
            "alerts": {
                "title": "VARCHAR(200)",
                "body": "TEXT",
            },
        }
        for table_name, columns in additions.items():
            if table_name not in table_names:
                continue
            existing = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, column_type in columns.items():
                if column_name not in existing:
                    conn.execute(text(
                        f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
                    ))


def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()
