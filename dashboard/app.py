#!/usr/bin/env python3
"""Flask dashboard serving cell_count.db via the src/ analysis functions."""

import os
import sys

from flask import Flask, jsonify, render_template
from scipy.stats import mannwhitneyu

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "src"))

from part2_frequencies import compute_frequencies  # noqa: E402
from part3_stats import get_responder_subset, POPULATIONS  # noqa: E402
from part4_subset import (  # noqa: E402
    get_baseline_melanoma_miraclib_pbmc,
    summarize_baseline,
    avg_b_cells_melanoma_male_responders_baseline,
)

DB_PATH = os.path.join(ROOT_DIR, "cell_count.db")

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/frequencies")
def api_frequencies():
    """Part 2: full per-sample per-population frequency table."""
    df = compute_frequencies(DB_PATH)
    return jsonify(df.to_dict(orient="records"))


@app.route("/api/responder_comparison")
def api_responder_comparison():
    """Part 3: boxplot data + Mann-Whitney U stats per population."""
    df = get_responder_subset(DB_PATH)

    boxplot_data = {}
    stats_rows = []
    for pop in POPULATIONS:
        sub = df[df["population"] == pop]
        responders = sub.loc[sub["response"] == "yes", "percentage"]
        non_responders = sub.loc[sub["response"] == "no", "percentage"]

        boxplot_data[pop] = {
            "responder": responders.round(2).tolist(),
            "non_responder": non_responders.round(2).tolist(),
        }

        stat, p_value = mannwhitneyu(
            responders, non_responders, alternative="two-sided"
        )
        stats_rows.append(
            {
                "population": pop,
                "n_responders": int(len(responders)),
                "n_non_responders": int(len(non_responders)),
                "median_responders_pct": round(float(responders.median()), 2),
                "median_non_responders_pct": round(float(non_responders.median()), 2),
                "p_value": round(float(p_value), 5),
                "significant": bool(p_value < 0.05),
            }
        )

    return jsonify({"boxplot_data": boxplot_data, "stats": stats_rows})


@app.route("/api/baseline_subset")
def api_baseline_subset():
    """Part 4: baseline melanoma + miraclib + PBMC breakdown, and the
    melanoma-male-responder average B-cell count."""
    df = get_baseline_melanoma_miraclib_pbmc(DB_PATH)
    summary = summarize_baseline(df)
    avg_b = avg_b_cells_melanoma_male_responders_baseline(DB_PATH)

    return jsonify(
        {
            "n_samples": int(summary["n_samples"]),
            "n_subjects": int(summary["n_subjects"]),
            "samples_per_project": summary["samples_per_project"].to_dict(),
            "response_counts": summary["response_counts"].to_dict(),
            "sex_counts": summary["sex_counts"].to_dict(),
            "avg_b_cell_melanoma_male_responders_t0": avg_b,
        }
    )


if __name__ == "__main__":
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Run `python load_data.py` first."
        )
    app.run(host="0.0.0.0", port=5000, debug=False)
