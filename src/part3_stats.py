#!/usr/bin/env python3
"""
Part 3: melanoma + miraclib + PBMC responders vs non-responders.

Uses Mann-Whitney U (non-parametric, two-sided) instead of a t-test because
relative-frequency data is bounded in [0, 100] and often skewed; Mann-Whitney
only assumes independent observations, which holds since each sample comes
from a distinct subject/timepoint.
"""

import os
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import mannwhitneyu

from part2_frequencies import compute_frequencies

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT_DIR, "cell_count.db")
OUTPUT_DIR = os.path.join(ROOT_DIR, "output")

POPULATIONS = ["b_cell", "cd8_t_cell", "cd4_t_cell", "nk_cell", "monocyte"]
ALPHA = 0.05


def get_responder_subset(db_path: str = DB_PATH) -> pd.DataFrame:
    """Melanoma, miraclib, PBMC samples with a non-null response."""
    conn = sqlite3.connect(db_path)
    try:
        meta = pd.read_sql_query(
            """
            SELECT
                s.sample_id AS sample,
                s.response,
                s.sample_type,
                s.treatment,
                sub.condition
            FROM sample s
            JOIN subject sub ON s.subject_id = sub.subject_id
            WHERE sub.condition = 'melanoma'
              AND s.treatment = 'miraclib'
              AND s.sample_type = 'PBMC'
              AND s.response IS NOT NULL
            """,
            conn,
        )
    finally:
        conn.close()

    freq = compute_frequencies(db_path)
    merged = freq.merge(meta[["sample", "response"]], on="sample", how="inner")
    return merged


def run_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Mann-Whitney U test per population: responders vs non-responders."""
    rows = []
    for pop in POPULATIONS:
        sub = df[df["population"] == pop]
        responders = sub.loc[sub["response"] == "yes", "percentage"]
        non_responders = sub.loc[sub["response"] == "no", "percentage"]

        stat, p_value = mannwhitneyu(
            responders, non_responders, alternative="two-sided"
        )

        rows.append(
            {
                "population": pop,
                "n_responders": len(responders),
                "n_non_responders": len(non_responders),
                "median_responders_pct": round(responders.median(), 2),
                "median_non_responders_pct": round(non_responders.median(), 2),
                "u_statistic": round(stat, 2),
                "p_value": round(p_value, 5),
                "significant_at_0.05": bool(p_value < ALPHA),
            }
        )
    return pd.DataFrame(rows)


def make_boxplots(df: pd.DataFrame, output_dir: str = OUTPUT_DIR) -> list:
    os.makedirs(output_dir, exist_ok=True)
    paths = []
    for pop in POPULATIONS:
        sub = df[df["population"] == pop]
        data = [
            sub.loc[sub["response"] == "no", "percentage"].values,
            sub.loc[sub["response"] == "yes", "percentage"].values,
        ]
        fig, ax = plt.subplots(figsize=(5, 4))
        try:  # `tick_labels` renamed from `labels` in matplotlib 3.9
            ax.boxplot(data, tick_labels=["Non-responder", "Responder"])
        except TypeError:
            ax.boxplot(data, labels=["Non-responder", "Responder"])
        ax.set_title(f"{pop} relative frequency\n(melanoma, miraclib, PBMC)")
        ax.set_ylabel("% of total cell count")
        fig.tight_layout()
        path = os.path.join(output_dir, f"boxplot_{pop}.png")
        fig.savefig(path, dpi=120)
        plt.close(fig)
        paths.append(path)
    return paths


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    df = get_responder_subset()
    df.to_csv(os.path.join(OUTPUT_DIR, "responder_frequencies.csv"), index=False)
    print(f"Filtered subset: {df['sample'].nunique()} samples "
          f"({(df['response'] == 'yes').sum() // len(POPULATIONS)} responder-rows, "
          f"{(df['response'] == 'no').sum() // len(POPULATIONS)} non-responder-rows)")

    stats_df = run_stats(df)
    stats_df.to_csv(os.path.join(OUTPUT_DIR, "stats_summary.csv"), index=False)
    print()
    print(stats_df.to_string(index=False))

    make_boxplots(df)
    print(f"\nBoxplots written to {OUTPUT_DIR}/boxplot_<population>.png")

    sig = stats_df[stats_df["significant_at_0.05"]]
    print("\n--- Conclusion ---")
    if len(sig) > 0:
        pops = ", ".join(sig["population"])
        print(f"Statistically significant difference (p < {ALPHA}) between "
              f"responders and non-responders found in: {pops}")
    else:
        print(f"No population showed a statistically significant difference "
              f"at p < {ALPHA}.")


if __name__ == "__main__":
    main()
