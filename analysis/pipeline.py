"""AQU-01 analysis pipeline for the supplied Nile tilapia dataset."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.express as px

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "source_dataset" / "data" / "processed" / "aggregated_data.csv"
OUT = ROOT / "outputs"
STATIC, ANIM, TABLES = OUT / "static", OUT / "animations", OUT / "tables"

def load_dataset(path=DATA_FILE):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    df = pd.read_csv(path)
    if df.empty:
        raise ValueError("The supplied aggregated dataset contains no rows.")
    return df

def standardize_columns(df):
    required = ["timestamp", "node_id", "do_mean", "temp_mean", "ph_mean"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError("The supplied aggregated CSV is missing required columns: " + ", ".join(missing))
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    for col in ["do_mean", "temp_mean", "ph_mean"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["node_id"] = df["node_id"].astype("string").str.strip()
    if "valid_window" in df.columns:
        df["valid_window"] = pd.to_numeric(df["valid_window"], errors="coerce")
    return df

def apply_unique_filter(df, node_filter=None):
    """Apply an optional approved sensor-node subset; otherwise retain all nodes."""
    if node_filter:
        selected = df[df["node_id"].str.casefold() == str(node_filter).casefold()].copy()
        if selected.empty:
            raise ValueError(f"No records matched sensor node {node_filter!r}.")
        return selected
    return df.copy()

def clean_dataset(df):
    before = len(df)
    required = ["timestamp", "node_id", "do_mean", "temp_mean", "ph_mean"]
    missing_cells = int(df[required].isna().sum().sum())
    df = df.dropna(subset=required).copy()
    after_missing = len(df)
    df = df.drop_duplicates().copy()
    after_duplicates = len(df)
    # Flag and exclude physically invalid negative sensor values; IQR outliers remain flagged only.
    invalid = (df["do_mean"] < 0) | (df["temp_mean"] < 0)
    invalid_count = int(invalid.sum())
    df = df.loc[~invalid].sort_values("timestamp").reset_index(drop=True)
    summary = {
        "input_rows": int(before),
        "missing_cells_in_required_columns": missing_cells,
        "rows_removed_for_missing_required_fields": int(before-after_missing),
        "duplicate_rows_removed": int(after_missing-after_duplicates),
        "negative_measurement_rows_removed": invalid_count,
        "final_rows": int(len(df)),
    }
    if len(df) < 3:
        raise ValueError("Fewer than three valid records remain after cleaning.")
    return df, summary

def descriptive_statistics(df):
    rows = []
    for col, label, unit in [
        ("do_mean", "Dissolved oxygen (5-minute mean)", "mg/L"),
        ("temp_mean", "Water temperature (5-minute mean)", "°C"),
        ("ph_mean", "pH (5-minute mean)", "pH units"),
    ]:
        x = df[col].dropna().to_numpy(dtype=float)
        if len(x) < 2:
            continue
        q1, q3 = np.percentile(x, [25, 75])
        iqr = q3-q1
        rows.append({
            "variable": label, "unit": unit, "count": int(len(x)),
            "mean": float(np.mean(x)), "median": float(np.median(x)),
            "std_sample": float(np.std(x, ddof=1)),
            "variance_sample": float(np.var(x, ddof=1)),
            "min": float(np.min(x)), "max": float(np.max(x)),
            "range": float(np.ptp(x)), "iqr": float(iqr),
            "skewness": float(pd.Series(x).skew()),
            "iqr_outliers": int(((x < q1-1.5*iqr) | (x > q3+1.5*iqr)).sum()),
        })
    return rows

def analyze_groups(df):
    grouped = df.groupby("node_id")["do_mean"].agg(["count","mean","median","std"]).reset_index()
    return grouped.round(4).to_dict(orient="records")

def correlation_result(df):
    if df["do_mean"].nunique() < 2 or df["temp_mean"].nunique() < 2:
        return None
    return float(df["do_mean"].corr(df["temp_mean"], method="pearson"))

def create_visualizations(df):
    STATIC.mkdir(parents=True, exist_ok=True)
    ANIM.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(8,4.5))
    ax.hist(df["do_mean"], bins=25, edgecolor="black")
    ax.set(title="Dissolved Oxygen Distribution", xlabel="5-minute mean dissolved oxygen (mg/L)", ylabel="Frequency")
    fig.tight_layout(); fig.savefig(STATIC/"do_distribution.png", dpi=160); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8,4.5))
    ax.plot(df["timestamp"], df["do_mean"], linewidth=1)
    ax.set(title="Dissolved Oxygen Over Time", xlabel="Timestamp", ylabel="5-minute mean dissolved oxygen (mg/L)")
    fig.autofmt_xdate(); fig.tight_layout()
    fig.savefig(STATIC/"do_timeline.png", dpi=160); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8,4.5))
    ax.scatter(df["temp_mean"], df["do_mean"], alpha=.55)
    ax.set(title="Water Temperature vs. Dissolved Oxygen", xlabel="5-minute mean temperature (°C)", ylabel="5-minute mean dissolved oxygen (mg/L)")
    fig.tight_layout(); fig.savefig(STATIC/"temperature_do_scatter.png", dpi=160); plt.close(fig)

    anim = df[["timestamp","do_mean","temp_mean","node_id"]].copy()
    if len(anim) > 400:
        anim = anim.iloc[::max(1, len(anim)//400)].copy()
    anim["frame"] = np.arange(len(anim))
    fig1 = px.scatter(anim, x="timestamp", y="do_mean", color="node_id", animation_frame="frame",
                      title="Dissolved Oxygen: Chronological Observation Reveal")
    fig1.update_layout(xaxis_title="Timestamp", yaxis_title="Dissolved oxygen (mg/L)")
    fig1.write_html(ANIM/"do_timeline.html", include_plotlyjs="cdn", full_html=True)

    fig2 = px.scatter(anim, x="temp_mean", y="do_mean", color="node_id", animation_frame="frame",
                      title="Temperature and Dissolved Oxygen: Observation Progression")
    fig2.update_layout(xaxis_title="Water temperature (°C)", yaxis_title="Dissolved oxygen (mg/L)")
    fig2.write_html(ANIM/"temperature_do_progression.html", include_plotlyjs="cdn", full_html=True)

def run_pipeline(node_filter=None):
    raw = load_dataset()
    standardized = standardize_columns(raw)
    subset = apply_unique_filter(standardized, node_filter)
    # Keep only source-marked valid aggregation windows when that field is available.
    if "valid_window" in subset.columns:
        subset = subset[subset["valid_window"] == 1].copy()
    clean, cleaning = clean_dataset(subset)
    stats = descriptive_statistics(clean)
    groups = analyze_groups(clean)
    corr = correlation_result(clean)
    create_visualizations(clean)
    clean.to_csv(TABLES/"cleaned_data.csv", index=False)
    pd.DataFrame(stats).to_csv(TABLES/"descriptive_statistics.csv", index=False)
    pd.DataFrame(groups).to_csv(TABLES/"node_group_comparison.csv", index=False)
    result = {
        "rows": int(len(clean)),
        "nodes": sorted(clean["node_id"].astype(str).unique().tolist()),
        "start": clean["timestamp"].min().isoformat(),
        "end": clean["timestamp"].max().isoformat(),
        "cleaning": cleaning,
        "statistics": stats,
        "groups": groups,
        "correlation": corr,
        "filter": node_filter or "All sensor nodes (source dataset)",
        "source_file": "data/source_dataset/data/processed/aggregated_data.csv",
        "source_note": "5-minute aggregated sensor measurements; this dashboard performs descriptive analysis, not a newly trained forecast model.",
    }
    (TABLES/"analysis_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
