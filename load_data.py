#!/usr/bin/env python3
"""Builds cell_count.db from data/cell-count.csv. Run: python load_data.py"""

import csv
import os
import sqlite3

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(ROOT_DIR, "data", "cell-count.csv")
DB_PATH = os.path.join(ROOT_DIR, "cell_count.db")

POPULATIONS = ["b_cell", "cd8_t_cell", "cd4_t_cell", "nk_cell", "monocyte"]

SCHEMA = """
CREATE TABLE project (
    project_id   TEXT PRIMARY KEY
);

CREATE TABLE subject (
    subject_id   TEXT PRIMARY KEY,
    project_id   TEXT NOT NULL REFERENCES project(project_id),
    condition    TEXT NOT NULL,
    age          INTEGER,
    sex          TEXT
);

CREATE TABLE sample (
    sample_id                   TEXT PRIMARY KEY,
    subject_id                  TEXT NOT NULL REFERENCES subject(subject_id),
    treatment                   TEXT NOT NULL,
    response                    TEXT,
    sample_type                 TEXT NOT NULL,
    time_from_treatment_start   INTEGER NOT NULL
);

-- Counts stored long (one row per sample+population) instead of one
-- column per population, so adding a 6th population needs no schema change.
CREATE TABLE cell_count (
    sample_id    TEXT NOT NULL REFERENCES sample(sample_id),
    population   TEXT NOT NULL,
    count        INTEGER NOT NULL,
    PRIMARY KEY (sample_id, population)
);
"""


def init_db(conn):
    conn.executescript(
        """
        DROP TABLE IF EXISTS cell_count;
        DROP TABLE IF EXISTS sample;
        DROP TABLE IF EXISTS subject;
        DROP TABLE IF EXISTS project;
        """
    )
    conn.executescript(SCHEMA)
    conn.commit()


def load_csv(conn, csv_path):
    cur = conn.cursor()
    seen_projects = set()
    seen_subjects = set()

    with open(csv_path, newline="") as f:
        for row in csv.DictReader(f):
            project_id = row["project"]
            subject_id = row["subject"]
            sample_id = row["sample"]

            if project_id not in seen_projects:
                cur.execute("INSERT INTO project (project_id) VALUES (?)", (project_id,))
                seen_projects.add(project_id)

            if subject_id not in seen_subjects:
                cur.execute(
                    """INSERT INTO subject (subject_id, project_id, condition, age, sex)
                       VALUES (?, ?, ?, ?, ?)""",
                    (subject_id, project_id, row["condition"], int(row["age"]), row["sex"]),
                )
                seen_subjects.add(subject_id)

            response = row["response"] or None  # untreated samples have no response

            cur.execute(
                """INSERT INTO sample
                   (sample_id, subject_id, treatment, response, sample_type, time_from_treatment_start)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (sample_id, subject_id, row["treatment"], response, row["sample_type"],
                 int(row["time_from_treatment_start"])),
            )

            for pop in POPULATIONS:
                cur.execute(
                    "INSERT INTO cell_count (sample_id, population, count) VALUES (?, ?, ?)",
                    (sample_id, pop, int(row[pop])),
                )

    conn.commit()


def main():
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"Could not find source CSV at {CSV_PATH}")

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)  # rebuild from scratch each run

    conn = sqlite3.connect(DB_PATH)
    init_db(conn)
    load_csv(conn, CSV_PATH)

    n_projects = conn.execute("SELECT COUNT(*) FROM project").fetchone()[0]
    n_subjects = conn.execute("SELECT COUNT(*) FROM subject").fetchone()[0]
    n_samples = conn.execute("SELECT COUNT(*) FROM sample").fetchone()[0]
    n_counts = conn.execute("SELECT COUNT(*) FROM cell_count").fetchone()[0]
    conn.close()

    print(f"Database created at: {DB_PATH}")
    print(f"  projects:    {n_projects}")
    print(f"  subjects:    {n_subjects}")
    print(f"  samples:     {n_samples}")
    print(f"  cell_counts: {n_counts}")


if __name__ == "__main__":
    main()
