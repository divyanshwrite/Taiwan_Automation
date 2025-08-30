"""
Enhanced DB Setup Script
Creates and manages the Taiwan FDA medical_guidelines schema and table.
"""
import os
import psycopg2

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "quriousri",
    "user": "fda_user",
    "password": os.getenv("PGPASSWORD"),
}
SCHEMA = "source"
TABLE = "medical_guidelines"

SCHEMA_SQL = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE TABLE IF NOT EXISTS {SCHEMA}.{TABLE} (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    date DATE,
    detail_page_url TEXT NOT NULL,
    print_pdf_path TEXT,
    file_paths TEXT[],
    link_urls TEXT[],
    pdf_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

def setup_db():
    with psycopg2.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
            conn.commit()
    print("Database schema and table ensured.")

if __name__ == "__main__":
    setup_db()
