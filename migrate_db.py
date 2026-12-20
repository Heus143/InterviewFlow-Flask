
from app import app, db


def get_columns(connection, table_name):

    rows = connection.exec_driver_sql(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    return {row[1] for row in rows}


def add_column(connection, table_name, column_name, definition):

    columns = get_columns(connection, table_name)

    if not columns:
        print(f"{table_name} table does not exist.")
        return

    if column_name not in columns:

        connection.exec_driver_sql(
            f"ALTER TABLE {table_name} "
            f"ADD COLUMN {column_name} {definition}"
        )

        print(f"Added {column_name} column to {table_name}.")

    else:

        print(f"{column_name} column already exists in {table_name}.")


def migrate_database():

    with app.app_context():

        with db.engine.begin() as connection:

            # =====================================
            # 1. JOBS TABLE
            # =====================================

            add_column(
                connection,
                "jobs",
                "vacancies",
                "INTEGER NOT NULL DEFAULT 1"
            )

            # =====================================
            # 2. INTERVIEWS TABLE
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
                "INTEGER REFERENCES job_interview_rounds(id)"
            )

            # =====================================
            # 3. CREATE MISSING MODEL TABLES
            # =====================================

            db.metadata.create_all(bind=connection)

            print("Checked and created missing model tables.")

            # =====================================
            # 4. VERIFY IMPORTANT TABLES
            # =====================================

            required_tables = [
                "jobs",
                "interviews",
                "job_interview_rounds",
                "job_offers",
                "applications",
                "feedback",
                "notifications"
            ]

            existing_tables = set(
                connection.exec_driver_sql(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    """
                ).scalars().all()
            )

            for table in required_tables:

                if table in existing_tables:
                    print(f"{table}: Available")
                else:
                    print(f"{table}: Missing")

            # =====================================
            # 5. VERIFY INTERVIEW COLUMNS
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

            print("\nInterview Columns Verification:")

            for column in required_columns:

                if column in interview_columns:
                    print(f"{column}: Available")
                else:
                    print(f"{column}: Missing")

        print("\nDatabase migration completed successfully!")


if __name__ == "__main__":
    migrate_database()

from app import app, db


def get_columns(connection, table_name):

    rows = connection.exec_driver_sql(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    return {row[1] for row in rows}


def add_column(connection, table_name, column_name, definition):

    columns = get_columns(connection, table_name)

    if not columns:
        print(f"{table_name} table does not exist.")
        return

    if column_name not in columns:

        connection.exec_driver_sql(
            f"ALTER TABLE {table_name} "
            f"ADD COLUMN {column_name} {definition}"
        )

        print(f"Added {column_name} column to {table_name}.")

    else:

        print(f"{column_name} column already exists in {table_name}.")


def migrate_database():

    with app.app_context():

        with db.engine.begin() as connection:

            # =====================================
            # 1. JOBS TABLE
            # =====================================

            add_column(
                connection,
                "jobs",
                "vacancies",
                "INTEGER NOT NULL DEFAULT 1"
            )

            # =====================================
            # 2. INTERVIEWS TABLE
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
                "INTEGER REFERENCES job_interview_rounds(id)"
            )

            # =====================================
            # 3. CREATE MISSING MODEL TABLES
            # =====================================

            db.metadata.create_all(bind=connection)

            print("Checked and created missing model tables.")

            # =====================================
            # 4. VERIFY IMPORTANT TABLES
            # =====================================

            required_tables = [
                "jobs",
                "interviews",
                "job_interview_rounds",
                "job_offers",
                "applications",
                "feedback",
                "notifications"
            ]

            existing_tables = set(
                connection.exec_driver_sql(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    """
                ).scalars().all()
            )

            for table in required_tables:

                if table in existing_tables:
                    print(f"{table}: Available")
                else:
                    print(f"{table}: Missing")

            # =====================================
            # 5. VERIFY INTERVIEW COLUMNS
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

            print("\nInterview Columns Verification:")

            for column in required_columns:

                if column in interview_columns:
                    print(f"{column}: Available")
                else:
                    print(f"{column}: Missing")

        print("\nDatabase migration completed successfully!")


if __name__ == "__main__":
    migrate_database()
