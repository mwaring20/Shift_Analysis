"""
04_analysis.py
──────────────
Reads data/processed/comparison.csv and produces summary tables with
statistical significance testing. Outputs are printed and saved to outputs/.

Analysis views:
  1. By batter handedness (L vs R)
  2. By pull tendency (Low / Mid / High)
  3. Handedness × pull tendency cross-tab
  4. Paired t-tests on key metric deltas per group
"""

import os
import pandas as pd
from scipy import stats

from config import (
    KEY_METRICS,
    COMPARISON_PATH,
    OUTPUT_DIR,
)

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Metrics to highlight in significance testing
FOCUS_METRICS = ["BABIP", "wOBA", "wRC+", "GB%"]


# ── Summary helpers ────────────────────────────────────────────────────────────

def delta_cols(df: pd.DataFrame) -> list:
    return [c for c in df.columns if c.endswith("_delta")]


def summarize_by_group(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Mean delta for every metric, grouped by group_col."""
    return (
        df.groupby(group_col)[delta_cols(df)]
        .agg(["mean", "count"])
        .round(4)
    )


# ── Statistical testing ────────────────────────────────────────────────────────

def paired_ttest(df: pd.DataFrame, group_col: str, metrics: list) -> pd.DataFrame:
    """
    For each group and each metric, runs a one-sample t-test on the delta
    (i.e. tests whether mean delta is significantly different from 0).
    Returns a tidy results DataFrame with columns:
      group | metric | mean_delta | t_stat | p_value | significant
    """
    records = []
    for group, gdf in df.groupby(group_col):
        for metric in metrics:
            col = f"{metric}_delta"
            if col not in gdf.columns:
                continue
            deltas = gdf[col].dropna()
            if len(deltas) < 5:      # too few players for a meaningful test
                continue
            t_stat, p_val = stats.ttest_1samp(deltas, popmean=0)
            records.append({
                "group":       group,
                "metric":      metric,
                "n_players":   len(deltas),
                "mean_delta":  round(deltas.mean(), 4),
                "t_stat":      round(t_stat, 3),
                "p_value":     round(p_val, 4),
                "significant": p_val < 0.05,
            })

    return pd.DataFrame(records)


# ── Print helpers ──────────────────────────────────────────────────────────────

def section(title: str):
    print(f"\n{'='*65}")
    print(f"  {title}")
    print(f"{'='*65}")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("\n── Loading comparison dataset ───────────────────────────────────────")
    df = pd.read_csv(COMPARISON_PATH)
    lr = df[df["bat_side"].isin(["L", "R"])]   # Exclude switch hitters for handedness views
    print(f"  {len(df)} players total | {len(lr)} L/R batters")

    # ── View 1: Handedness ────────────────────────────────────────────────────
    section("SHIFT BAN IMPACT — BY BATTER HANDEDNESS (mean deltas)")
    h_summary = lr.groupby("bat_side")[[f"{m}_delta" for m in KEY_METRICS if f"{m}_delta" in lr.columns]].mean().round(4)
    h_summary.index = h_summary.index.map({"L": "Left", "R": "Right"})
    h_summary.columns = [c.replace("_delta", "") for c in h_summary.columns]
    print(h_summary.to_string())
    h_summary.to_csv(f"{OUTPUT_DIR}summary_handedness.csv")

    # ── View 2: Pull tendency ─────────────────────────────────────────────────
    section("SHIFT BAN IMPACT — BY PULL TENDENCY (mean deltas)")
    p_summary = df.groupby("pull_tendency")[[f"{m}_delta" for m in KEY_METRICS if f"{m}_delta" in df.columns]].mean().round(4)
    p_summary.columns = [c.replace("_delta", "") for c in p_summary.columns]
    print(p_summary.to_string())
    p_summary.to_csv(f"{OUTPUT_DIR}summary_pull_tendency.csv")

    # ── View 3: Cross-tab ─────────────────────────────────────────────────────
    section("SHIFT BAN IMPACT — HANDEDNESS × PULL TENDENCY (mean deltas)")
    cross = (
        lr.groupby(["bat_side", "pull_tendency"])
        [[f"{m}_delta" for m in KEY_METRICS if f"{m}_delta" in lr.columns]]
        .mean()
        .round(4)
    )
    cross.columns = [c.replace("_delta", "") for c in cross.columns]
    print(cross.to_string())
    cross.to_csv(f"{OUTPUT_DIR}summary_cross_tab.csv")

    # ── View 4: xBA vs BA gap ─────────────────────────────────────────────────
    if "xBA_BA_gap_delta" in df.columns:
        section("xBA vs BA GAP DELTA — DID OUTCOMES CONVERGE WITH EXPECTED?")
        gap = lr.groupby("bat_side")["xBA_BA_gap_delta"].agg(["mean", "count"]).round(4)
        gap.index = gap.index.map({"L": "Left", "R": "Right"})
        print(gap.to_string())
        gap.to_csv(f"{OUTPUT_DIR}summary_xba_gap.csv")

    # ── Significance testing ──────────────────────────────────────────────────
    section("SIGNIFICANCE TESTS — BY HANDEDNESS (one-sample t-test, H0: delta = 0)")
    h_sig = paired_ttest(lr, "bat_side", FOCUS_METRICS)
    h_sig["bat_side"] = h_sig["group"].map({"L": "Left", "R": "Right"})
    print(h_sig.drop(columns="group").to_string(index=False))
    h_sig.to_csv(f"{OUTPUT_DIR}significance_handedness.csv", index=False)

    section("SIGNIFICANCE TESTS — BY PULL TENDENCY (one-sample t-test, H0: delta = 0)")
    p_sig = paired_ttest(df, "pull_tendency", FOCUS_METRICS)
    print(p_sig.to_string(index=False))
    p_sig.to_csv(f"{OUTPUT_DIR}significance_pull_tendency.csv", index=False)

    print(f"\n✓ Analysis complete. Tables saved to {OUTPUT_DIR}\n")


if __name__ == "__main__":
    main()

