"""
SQL Runner Utility
==================
Executes .sql files against the SQLite database and returns results
as pandas DataFrames. Supports multi-statement files separated by
blank-line delimiters and named query extraction.
"""

import re
import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "ecommerce.db"
SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Return a connection to the SQLite database."""
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database not found at {db_path}. "
            "Run `python data/generate_data.py` first."
        )
    return sqlite3.connect(db_path)


def parse_sql_file(filepath: Path) -> list[dict]:
    """
    Parse a .sql file into named query blocks.

    Each block starts with a comment like:
        -- ─── 2.1  Monthly Revenue with MoM & YoY Growth ───
    and continues until the next such header or EOF.

    Returns a list of dicts: {"name": str, "sql": str}
    """
    text = filepath.read_text(encoding="utf-8")

    # Split on section headers ( -- ─── N.N  Title ─── )
    pattern = r"--\s*───.*?(\d+\.\d+)\s+(.*?)─+"
    sections = re.split(f"({pattern})", text)

    queries = []
    # Walk through sections finding query blocks
    header_pattern = re.compile(pattern)

    raw_blocks = re.split(r"\n(?=--\s*───)", text)
    for block in raw_blocks:
        match = header_pattern.search(block)
        if match:
            name = match.group(2).strip()
            # Extract SQL after the header line
            sql_lines = []
            for line in block.split("\n"):
                if line.strip().startswith("-- ───") or line.strip().startswith("-- =="):
                    continue
                if line.strip().startswith("--") and not line.strip().startswith("-- "):
                    continue
                sql_lines.append(line)
            sql = "\n".join(sql_lines).strip()
            # Remove comment-only lines at the start
            sql = re.sub(r"^--.*\n", "", sql, flags=re.MULTILINE).strip()
            if sql:
                queries.append({"name": name, "sql": sql})

    return queries


def run_query(sql: str, db_path: Path = DB_PATH) -> pd.DataFrame:
    """Execute a single SQL query and return results as DataFrame."""
    conn = get_connection(db_path)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


def run_sql_file(
    filename: str, db_path: Path = DB_PATH
) -> dict[str, pd.DataFrame]:
    """
    Execute all queries in a .sql file and return named results.

    Parameters
    ----------
    filename : str
        Name of the SQL file (e.g., "02_revenue_analysis.sql")
    db_path : Path
        Path to SQLite database

    Returns
    -------
    dict mapping query name → DataFrame
    """
    filepath = SQL_DIR / filename
    if not filepath.exists():
        raise FileNotFoundError(f"SQL file not found: {filepath}")

    queries = parse_sql_file(filepath)
    results = {}

    conn = get_connection(db_path)
    try:
        for q in queries:
            try:
                df = pd.read_sql_query(q["sql"], conn)
                results[q["name"]] = df
            except Exception as e:
                print(f"⚠  Error in query '{q['name']}': {e}")
                results[q["name"]] = pd.DataFrame()
    finally:
        conn.close()

    return results


def get_table_summary(db_path: Path = DB_PATH) -> pd.DataFrame:
    """Return row counts for all tables in the database."""
    conn = get_connection(db_path)
    tables = pd.read_sql_query(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name",
        conn,
    )
    rows = []
    for table in tables["name"]:
        count = pd.read_sql_query(f"SELECT COUNT(*) AS cnt FROM {table}", conn)
        rows.append({"table": table, "row_count": count["cnt"].iloc[0]})
    conn.close()
    return pd.DataFrame(rows)


if __name__ == "__main__":
    # Quick demo: run all SQL files and show results
    print("Database Tables:")
    print(get_table_summary().to_string(index=False))
    print()

    for sql_file in sorted(SQL_DIR.glob("*.sql")):
        if sql_file.name == "01_schema.sql":
            continue
        print(f"\n{'='*60}")
        print(f"  {sql_file.name}")
        print(f"{'='*60}")
        results = run_sql_file(sql_file.name)
        for name, df in results.items():
            print(f"\n  > {name}")
            print(f"    ({len(df)} rows)")
            if not df.empty:
                print(df.head(5).to_string(index=False))
