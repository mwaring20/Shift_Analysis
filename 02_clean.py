"""
02_clean.py
───────────
Reads from data/raw/ and produces a single clean DataFrame at:
  data/processed/merged_batting.csv

Responsibilities:
  - Join FanGraphs stats with MLBAM ID map and batter handedness
  - Validate expected columns are present
  - Handle missing values and unknown bat sides
  - Drop duplicate rows
  - Enforce PA threshold per season
"""

import os
import pandas as pd

from config import (
    KEY_METRICS,
    PA_THRESHOLD,
    RAW_FG_PATH,
    RAW_HANDEDNESS_PATH,
    PROCESSED_PATH,
)

os.makedirs("data/processed", exist_ok=True)


# ── Loaders ────────────────────────────────────────────────────────────────────

def load_raw() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Loads the three raw files produced by 01_ingest.py."""
    fg_df = pd.read_csv(RAW_FG_PATH)
    hand_df = pd.read_csv(RAW_HANDEDNESS_PATH)
    id_map = pd.read_csv("data/raw/id_map.csv")
    return fg_df, hand_df, id_map


# ── Validation ─────────────────────────────────────────────────────────────────

def validate(df: pd.DataFrame, label: str, required_cols: list):
    """Raises clearly if expected columns are missing after a join."""
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"[{label}] Missing expected columns: {missing}")
    print(f"  ✓ {label}: {len(df)} rows, all required columns present")


# ── Join logic ─────────────────────────────────────────────────────────────────

def join_datasets(
    fg_df: pd.DataFrame,
    hand_df: pd.DataFrame,
    id_map: pd.DataFrame,
) -> pd.DataFrame:
    """
    Merges FanGraphs stats with MLBAM IDs and handedness.
    Uses left joins so we never silently drop players — rows with missing
    handedness are handled in the cleaning step below.
    """
    # FanGraphs → MLBAM IDs
    merged = fg_df.merge(id_map, on="IDfg", how="left")

    # MLBAM IDs → handedness
    merged = merged.merge(hand_df, on="mlbam_id", how="left")

    return merged


# ── Cleaning ───────────────────────────────────────────────────────────────────

def clean(df: pd.DataFrame) -> pd.DataFrame:
    """
    Applies cleaning rules:
      1. Drop rows where MLBAM ID could not be mapped (can't get handedness)
      2. Drop rows with unknown/missing bat side
      3. Re-enforce PA threshold (pybaseball qual filter is approximate)
      4. Drop full duplicates
      5. Reset index
    """
    n_start = len(df)

    # 1. Missing MLBAM ID (playerid_reverse_lookup couldn't find a match)
    df = df.dropna(subset=["mlbam_id"])
    print(f"  Dropped {n_start - len(df)} rows with missing MLBAM ID")

    # 2. Unknown or missing bat side
    df = df[df["bat_side"].isin(["L", "R", "S"])]
    print(f"  Dropped to {len(df)} rows after removing unknown bat sides")

    # 3. PA threshold
    df = df[df["PA"] >= PA_THRESHOLD]
    print(f"  Dropped to {len(df)} rows after PA >= {PA_THRESHOLD} filter")

    # 4. Duplicates
    before = len(df)
    df = df.drop_duplicates()
    if len(df) < before:
        print(f"  Dropped {before - len(df)} duplicate rows")

    # 5. Clean up metric columns — coerce to numeric, fill NaN with column median
    for col in KEY_METRICS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            if df[col].isna().any():
                median_val = df[col].median()
                n_filled = df[col].isna().sum()
                df[col] = df[col].fillna(median_val)
                print(f"  Filled {n_filled} NaN values in '{col}' with median ({median_val:.4f})")

    df = df.reset_index(drop=True)
    print(f"  ✓ Final clean dataset: {len(df)} rows")
    return df


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("\n── Loading raw files ────────────────────────────────────────────────")
    fg_df, hand_df, id_map = load_raw()

    print("\n── Joining datasets ─────────────────────────────────────────────────")
    merged = join_datasets(fg_df, hand_df, id_map)
    validate(
        merged,
        label="post-join",
        required_cols=["IDfg", "mlbam_id", "bat_side", "Season", "PA"] + KEY_METRICS,
    )

    print("\n── Cleaning ─────────────────────────────────────────────────────────")
    clean_df = clean(merged)

    clean_df.to_csv(PROCESSED_PATH, index=False)
    print(f"\n✓ Clean dataset saved → {PROCESSED_PATH}\n")


if __name__ == "__main__":
    main()

