
import os
import sqlite3
from sqlalchemy import create_engine, MetaData, text

# Local SQLite database containing the old recruiter account
SOURCE_DB = os.path.join(
    "instance",
    "interviewflow_temp.db"
)

# Parent tables must be migrated before child tables
TABLE_ORDER = [
    "users",
    "jobs",
    "job_interview_rounds",
    "applications",
    "interviews",
    "feedback",
    "job_offers",
    "notifications",
    "password_reset_tokens",
]


def main():
    database_url = os.environ.get("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL environment variable is missing.")

    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    if not os.path.exists(SOURCE_DB):
        raise FileNotFoundError(SOURCE_DB)

    # Read source SQLite database
    source = sqlite3.connect(SOURCE_DB)
    source.row_factory = sqlite3.Row

    # Connect to Neon PostgreSQL
    engine = create_engine(
        database_url,
        pool_pre_ping=True
    )

    try:
        metadata = MetaData()
        metadata.reflect(bind=engine)

        # Verify all required tables exist in Neon
        missing = [
            name for name in TABLE_ORDER
            if name not in metadata.tables
        ]

        if missing:
            raise RuntimeError(
                f"Missing Neon tables: {missing}"
            )

        # Safety check: do not overwrite existing Neon records
        with engine.connect() as conn:
            for name in TABLE_ORDER:
                count = conn.execute(
                    text(f'SELECT COUNT(*) FROM "{name}"')
                ).scalar()

                if count != 0:
                    raise RuntimeError(
                        f"Neon table '{name}' already contains "
                        f"{count} records. Migration stopped."
                    )

        # One transaction: all tables migrate or none do
        with engine.begin() as conn:

            for name in TABLE_ORDER:
                source_columns = {
                    row["name"]
                    for row in source.execute(
                        f'PRAGMA table_info("{name}")'
                    ).fetchall()
                }

                target_table = metadata.tables[name]

                target_columns = {
                    column.name
                    for column in target_table.columns
                }

                common_columns = (
                    source_columns & target_columns
                )

                if not common_columns:
                    raise RuntimeError(
                        f"No matching columns in {name}"
                    )

                rows = source.execute(
                    f'SELECT * FROM "{name}"'
                ).fetchall()

                records = []

                for row in rows:
                    record = {
                        column: row[column]
                        for column in common_columns
                    }
                    records.append(record)

                if records:
                    conn.execute(
                        target_table.insert(),
                        records
                    )

                print(
                    f"{name}: {len(records)} records migrated"
                )

            # Synchronize PostgreSQL auto-increment sequences
            for name in TABLE_ORDER:
                if "id" not in metadata.tables[name].columns:
                    continue

                conn.execute(
                    text("""
                        SELECT setval(
                            pg_get_serial_sequence(:table_name, 'id'),
                            COALESCE(
                                (SELECT MAX(id) FROM """ + name + """),
                                1
                            ),
                            (SELECT MAX(id) IS NOT NULL FROM """ + name + """)
                        )
                    """),
                    {"table_name": name}
                )

        print("\nMigration completed successfully!")

    finally:
        source.close()
        engine.dispose()


if __name__ == "__main__":
    main()
