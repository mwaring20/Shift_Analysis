"""
03_features.py
──────────────
Reads data/processed/merged_batting.csv and produces two outputs:
  data/processed/features.csv    — per player-season with pull tendency label
  data/processed/comparison.csv  — one row per player with pre/post deltas

Feature engineering steps:
  1. Classify pull tendency (Low / Mid / High) from Pull%
  2. Compute per-player pre-ban and post-ban averages
  3. Calculate deltas (post − pre) for every key metric
  4. Compute xBA vs BA gap (did actual outcomes converge with expected?)
"""

import pandas as pd

from config import (
    KEY_METRICS,
    PRE_BAN_YEARS,
    POST_BAN_YEARS,
    PULL_TENDENCY_BINS,
    PROCESSED_PATH,
    FEATURES_PATH,
    COMPARISON_PATH,
)


# ── Pull tendency ──────────────────────────────────────────────────────────────

def classify_pull_tendency(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds a 'pull_tendency' column by binning Pull% into Low / Mid / High buckets.
    Players without a Pull% value are labelled 'Unknown'.
    """
    def _bucket(val):
        if pd.isna(val):
            return "Unknown"
        for label, (lo, hi) in PULL_TENDENCY_BINS.items():
            if lo <= val < hi:
                return label
        return "High Pull"  # catches exactly 1.0 edge case

    df["pull_tendency"] = df["Pull%"].apply(_bucket)
    counts = df["pull_tendency"].value_counts().to_dict()
    print(f"  Pull tendency distribution: {counts}")
    return df


# ── Pre / post averages ────────────────────────────────────────────────────────

def build_period_averages(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Groups by player identity columns and averages key metrics within each era.
    Returns (pre_avg, post_avg) DataFrames.
    """
    id_cols = ["IDfg", "Name", "mlbam_id", "bat_side", "pull_tendency"]
    metric_agg = {m: "mean" for m in KEY_METRICS if m in df.columns}
    pa_agg = {"PA": "sum"}
    agg_map = {**metric_agg, **pa_agg}

    pre = df[df["Season"].isin(PRE_BAN_YEARS)]
    post = df[df["Season"].isin(POST_BAN_YEARS)]

    def _agg(subset, suffix):
        return (
            subset
            .groupby(id_cols)
            .agg(agg_map)
            .reset_index()
            .rename(columns={k: f"{k}_{suffix}" for k in agg_map})
        )

    pre_avg = _agg(pre,  "pre")
    post_avg = _agg(post, "post")

    print(f"  Pre-ban players:  {len(pre_avg)}")
    print(f"  Post-ban players: {len(post_avg)}")
    return pre_avg, post_avg


# ── Deltas ─────────────────────────────────────────────────────────────────────

def compute_deltas(comparison: pd.DataFrame) -> pd.DataFrame:
    """
    Adds a '<metric>_delta' column (post − pre) for every key metric.
    Also computes the xBA vs BA gap and its delta as a derived feature.
    """
    for metric in KEY_METRICS:
        pre_col = f"{metric}_pre"
        post_col = f"{metric}_post"
        if pre_col in comparison.columns and post_col in comparison.columns:
            comparison[f"{metric}_delta"] = comparison[post_col] - comparison[pre_col]

    # Derived: how much did BA deviate from xBA, and did that change?
    # Positive gap = outperforming expected; negative = underperforming
    if all(c in comparison.columns for c in ["AVG_pre", "xBA_pre", "AVG_post", "xBA_post"]):
        comparison["xBA_BA_gap_pre"] = comparison["AVG_pre"] - comparison["xBA_pre"]
        comparison["xBA_BA_gap_post"] = comparison["AVG_post"] - comparison["xBA_post"]
        comparison["xBA_BA_gap_delta"] = comparison["xBA_BA_gap_post"] - comparison["xBA_BA_gap_pre"]
        print("  ✓ xBA vs BA gap computed")

    return comparison


def build_comparison(pre_avg: pd.DataFrame, post_avg: pd.DataFrame) -> pd.DataFrame:
    """
    Inner joins pre and post averages — retains only players present in both eras.
    This keeps the pre/post comparison apples-to-apples.
    """
    id_cols = ["IDfg", "Name", "mlbam_id", "bat_side", "pull_tendency"]
    comparison = pre_avg.merge(post_avg, on=id_cols, how="inner")
    print(f"  Players with data in both eras: {len(comparison)}")
    comparison = compute_deltas(comparison)
    return comparison


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("\n── Loading clean data ───────────────────────────────────────────────")
    df = pd.read_csv(PROCESSED_PATH)
    print(f"  {len(df)} player-season rows loaded")

    print("\n── Classifying pull tendency ────────────────────────────────────────")
    df = classify_pull_tendency(df)
    df.to_csv(FEATURES_PATH, index=False)
    print(f"  Saved per-season features → {FEATURES_PATH}")

    print("\n── Building pre/post comparison ─────────────────────────────────────")
    pre_avg, post_avg = build_period_averages(df)
    comparison        = build_comparison(pre_avg, post_avg)
    comparison.to_csv(COMPARISON_PATH, index=False)
    print(f"  Saved comparison dataset → {COMPARISON_PATH}")

    print("\n✓ Feature engineering complete.\n")


if __name__ == "__main__":
    main()

