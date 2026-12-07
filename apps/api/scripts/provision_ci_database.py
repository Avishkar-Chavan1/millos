import os

import psycopg
from psycopg import sql

admin_url = os.environ["MILLOS_PG_ADMIN_TEST_URL"].replace(
    "postgresql+psycopg://", "postgresql://", 1
)
app_password = os.environ["MILLOS_PG_APP_PASSWORD"]

with psycopg.connect(admin_url) as connection:
    connection.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'millos_app') THEN
                CREATE ROLE millos_app;
            END IF;
        END
        $$;
        """
    )
    connection.execute(
        sql.SQL(
            "ALTER ROLE millos_app WITH LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB "
            "NOCREATEROLE NOINHERIT NOBYPASSRLS"
        ).format(sql.Literal(app_password))
    )
    connection.execute("GRANT CONNECT ON DATABASE millos TO millos_app")
    connection.execute("GRANT USAGE ON SCHEMA public TO millos_app")
    connection.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO millos_app"
    )
    connection.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO millos_app")
    connection.execute(
        "ALTER DEFAULT PRIVILEGES FOR ROLE millos_admin IN SCHEMA public "
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO millos_app"
    )
    connection.execute(
        "ALTER DEFAULT PRIVILEGES FOR ROLE millos_admin IN SCHEMA public "
        "GRANT USAGE, SELECT ON SEQUENCES TO millos_app"
    )
