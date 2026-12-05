
from sqlalchemy import inspect
from app.db import engine

new_columns = {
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

with engine.begin() as conn:
    inspector = inspect(conn)

    for table, columns in new_columns.items():
        existing = {col["name"] for col in inspector.get_columns(table)}

        for name, sql_type in columns.items():
            if name not in existing:
                conn.exec_driver_sql(
                    f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"
                )
                print(f"Added {table}.{name}")

print("W3 database migration completed!")
