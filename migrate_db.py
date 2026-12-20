
from sqlalchemy import inspect, text

from app import app, db


# =========================================
# DATABASE MIGRATION
# SQLite and PostgreSQL compatible
# =========================================

def get_columns(connection, table_name):

    inspector = inspect(connection)

    if not inspector.has_table(table_name):
        return set()

    return {
        column["name"]
        for column in inspector.get_columns(table_name)
    }


def add_column(
    connection,
    table_name,
    column_name,
    definition
):

    columns = get_columns(connection, table_name)

    if not columns:
        print(f"{table_name}: Table not found.")
        return

    if column_name in columns:
        print(
            f"{table_name}.{column_name}: Already exists."
        )
        return

    connection.execute(
        text(
            f"ALTER TABLE {table_name} "
            f"ADD COLUMN {column_name} {definition}"
        )
    )

    print(
        f"Added {table_name}.{column_name}"
    )


def add_interview_foreign_key(connection):

    inspector = inspect(connection)

    if not inspector.has_table("interviews"):
        return

    if not inspector.has_table("job_interview_rounds"):
        return

    foreign_keys = inspector.get_foreign_keys("interviews")

    already_exists = any(
        fk.get("constrained_columns") == ["job_round_id"]
        and fk.get("referred_table") == "job_interview_rounds"
        for fk in foreign_keys
    )

    if already_exists:
        print("Interview job_round_id foreign key already exists.")
        return

    dialect = connection.dialect.name

    if dialect == "postgresql":

        connection.execute(
            text(
                """
                ALTER TABLE interviews
                ADD CONSTRAINT fk_interviews_job_round
                FOREIGN KEY (job_round_id)
                REFERENCES job_interview_rounds(id)
                """
            )
        )

        print("Added interview job_round_id foreign key.")

    elif dialect == "sqlite":

        print(
            "SQLite does not support adding a foreign key "
            "to an existing table using ALTER TABLE. "
            "Existing ORM relationship can still be used."
        )


def migrate_database():

    with app.app_context():

        print("\nStarting database migration...\n")

        with db.engine.begin() as connection:

            # =====================================
            # 1. CREATE MISSING TABLES
            # =====================================

            db.metadata.create_all(bind=connection)

            print("Checked and created missing model tables.")

            # =====================================
            # 2. JOBS TABLE
            # =====================================

            add_column(
                connection,
                "jobs",
                "vacancies",
                "INTEGER NOT NULL DEFAULT 1"
            )

            # =====================================
            # 3. INTERVIEWS TABLE
            # =====================================

            add_column(
                connection,
                "interviews",
                "round_number",
                "INTEGER NOT NULL DEFAULT 1"
            )

            add_column(
                connection,
                "interviews",
                "round_name",
                "VARCHAR(100) NOT NULL DEFAULT 'Technical Round'"
            )

            add_column(
                connection,
                "interviews",
                "round_label",
                "VARCHAR(50)"
            )

            add_column(
                connection,
                "interviews",
                "job_round_id",
                "INTEGER"
            )

            # =====================================
            # 4. FOREIGN KEY
            # =====================================

            add_interview_foreign_key(connection)

            # =====================================
            # 5. VERIFY TABLES
            # =====================================

            inspector = inspect(connection)

            required_tables = [
                "users",
                "password_reset_tokens",
                "jobs",
                "job_interview_rounds",
                "applications",
                "interviews",
                "feedback",
                "job_offers",
                "notifications"
            ]

            existing_tables = set(
                inspector.get_table_names()
            )

            print("\nDatabase Table Verification:")

            for table in required_tables:

                if table in existing_tables:
                    print(f"{table}: Available")
                else:
                    print(f"{table}: Missing")

            # =====================================
            # 6. VERIFY INTERVIEW COLUMNS
            # =====================================

            interview_columns = get_columns(
                connection,
                "interviews"
            )

            required_columns = [
                "round_number",
                "round_name",
                "round_label",
                "job_round_id"
            ]

            print("\nInterview Column Verification:")

            for column in required_columns:

                status = (
                    "Available"
                    if column in interview_columns
                    else "Missing"
                )

                print(f"{column}: {status}")

        print("\nDatabase schema migration completed!")


if __name__ == "__main__":
    migrate_database()
