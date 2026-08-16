#!/usr/bin/env python3
"""
Part 4: baseline melanoma+miraclib+PBMC subset breakdown, plus a separate
query (broader filter, no PBMC/miraclib restriction) for average B-cell
count among melanoma male responders at time=0.
"""

import os
import sqlite3

import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT_DIR, "cell_count.db")
OUTPUT_DIR = os.path.join(ROOT_DIR, "output")


def get_baseline_melanoma_miraclib_pbmc(db_path: str = DB_PATH) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            """
            SELECT
                s.sample_id,
                sub.subject_id,
                sub.project_id,
                sub.sex,
                s.response
            FROM sample s
            JOIN subject sub ON s.subject_id = sub.subject_id
            WHERE sub.condition = 'melanoma'
              AND s.treatment = 'miraclib'
              AND s.sample_type = 'PBMC'
              AND s.time_from_treatment_start = 0
            """,
            conn,
        )
    finally:
        conn.close()
    return df


def summarize_baseline(df: pd.DataFrame) -> dict:
    samples_per_project = df.groupby("project_id")["sample_id"].nunique()

    # subject-level counts (one row per subject, since response/sex are
    # subject-level attributes here and each subject has one baseline sample)
    subjects = df.drop_duplicates(subset="subject_id")
    response_counts = subjects["response"].value_counts()
    sex_counts = subjects["sex"].value_counts()

    return {
        "samples_per_project": samples_per_project,
        "response_counts": response_counts,
        "sex_counts": sex_counts,
        "n_samples": df["sample_id"].nunique(),
        "n_subjects": df["subject_id"].nunique(),
    }


def avg_b_cells_melanoma_male_responders_baseline(db_path: str = DB_PATH) -> float:
    """Melanoma males, all sample types/treatments, responders, time=0."""
    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            """
            SELECT cc.count AS b_cell_count
            FROM sample s
            JOIN subject sub ON s.subject_id = sub.subject_id
            JOIN cell_count cc ON cc.sample_id = s.sample_id
            WHERE sub.condition = 'melanoma'
              AND sub.sex = 'M'
              AND s.response = 'yes'
              AND s.time_from_treatment_start = 0
              AND cc.population = 'b_cell'
            """,
            conn,
        )
    finally:
        conn.close()
    return round(df["b_cell_count"].mean(), 2)


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    df = get_baseline_melanoma_miraclib_pbmc()
    summary = summarize_baseline(df)

    print("=== Melanoma + miraclib + PBMC + baseline (time=0) ===")
    print(f"Total samples: {summary['n_samples']}  "
          f"(subjects: {summary['n_subjects']})\n")

    print("Samples per project:")
    print(summary["samples_per_project"].to_string())
    print()

    print("Subjects by response:")
    print(summary["response_counts"].to_string())
    print()

    print("Subjects by sex:")
    print(summary["sex_counts"].to_string())
    print()

    # Persist a tidy summary table for the dashboard / grading.
    rows = []
    for project, n in summary["samples_per_project"].items():
        rows.append({"metric": "samples_per_project", "category": project, "value": n})
    for resp, n in summary["response_counts"].items():
        rows.append({"metric": "subjects_by_response", "category": resp, "value": n})
    for sex, n in summary["sex_counts"].items():
        rows.append({"metric": "subjects_by_sex", "category": sex, "value": n})
    pd.DataFrame(rows).to_csv(
        os.path.join(OUTPUT_DIR, "part4_baseline_breakdown.csv"), index=False
    )

    avg_b = avg_b_cells_melanoma_male_responders_baseline()
    print("=== Melanoma males, all sample/treatment types, responders, time=0 ===")
    print(f"Average B cell count: {avg_b:.2f}")

    with open(os.path.join(OUTPUT_DIR, "part4_avg_bcell.txt"), "w") as f:
        f.write(f"{avg_b:.2f}\n")


if __name__ == "__main__":
    main()
