#!/usr/bin/env python3
"""Part 2: per-sample relative frequency of each cell population."""

import os
import sqlite3

import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT_DIR, "cell_count.db")
OUTPUT_PATH = os.path.join(ROOT_DIR, "output", "frequencies.csv")


def compute_frequencies(db_path: str = DB_PATH) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            """
            SELECT
                sample_id AS sample,
                population,
                count
            FROM cell_count
            ORDER BY sample_id, population
            """,
            conn,
        )
    finally:
        conn.close()

    totals = df.groupby("sample")["count"].transform("sum")
    df["total_count"] = totals
    df["percentage"] = (df["count"] / df["total_count"] * 100).round(2)

    return df[["sample", "total_count", "population", "count", "percentage"]]


def main() -> None:
    df = compute_frequencies()
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Wrote {len(df)} rows to {OUTPUT_PATH}")
    print(df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
