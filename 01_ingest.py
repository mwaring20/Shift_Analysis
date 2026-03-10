"""
01_ingest.py
────────────
Pulls raw data from two sources and saves to data/raw/:
  1. FanGraphs batting stats via pybaseball → fangraphs_batting.csv
  2. Batter handedness via MLB Stats API    → player_handedness.csv

Run this once. Re-run only if you need to refresh the underlying data.
"""

import os
import pandas as pd
import statsapi
from pybaseball import batting_stats, playerid_reverse_lookup

from config import (
    PRE_BAN_YEARS,
    POST_BAN_YEARS,
    PA_THRESHOLD,
    KEY_METRICS,
    RAW_FG_PATH,
    RAW_HANDEDNESS_PATH,
)

os.makedirs("data/raw", exist_ok=True)


# ── FanGraphs ──────────────────────────────────────────────────────────────────

def fetch_fangraphs() -> pd.DataFrame:
    """
    Pulls FanGraphs batting stats for all seasons (pre + post ban).
    Saves raw output to data/raw/fangraphs_batting.csv.
    """
    all_years = PRE_BAN_YEARS + POST_BAN_YEARS
    frames = []

    for year in all_years:
        print(f"  Fetching FanGraphs stats: {year}...")
        df = batting_stats(year, qual=PA_THRESHOLD)
        df["Season"] = year
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)

    # Retain identifiers + all key metrics (drop anything pybaseball returns
    # that we don't need to keep raw file size manageable)
    id_cols = ["Name", "IDfg", "Season", "Team", "PA"]
    keep = id_cols + [m for m in KEY_METRICS if m in combined.columns]
    combined = combined[keep]

    combined.to_csv(RAW_FG_PATH, index=False)
    print(f"  Saved {len(combined)} rows → {RAW_FG_PATH}")
    return combined


# ── MLBAM ID mapping ───────────────────────────────────────────────────────────

def map_to_mlbam(fg_df: pd.DataFrame) -> pd.DataFrame:
    """
    Converts FanGraphs IDs to MLBAM IDs using pybaseball's reverse lookup.
    MLBAM IDs are required to query the MLB Stats API.
    Returns a small id-map DataFrame: IDfg → mlbam_id.
    """
    fg_ids = fg_df["IDfg"].dropna().unique().tolist()
    print(f"  Mapping {len(fg_ids)} FanGraphs IDs to MLBAM IDs...")

    id_map = playerid_reverse_lookup(fg_ids, key_type="fangraphs")
    id_map = (
        id_map[["key_fangraphs", "key_mlbam"]]
        .drop_duplicates()
        .rename(columns={"key_fangraphs": "IDfg", "key_mlbam": "mlbam_id"})
    )
    return id_map


# ── MLB Stats API ──────────────────────────────────────────────────────────────

def fetch_handedness(mlbam_ids: list) -> pd.DataFrame:
    """
    Queries MLB Stats API for batter handedness (L / R / S) for each MLBAM ID.
    Saves results to data/raw/player_handedness.csv.

    Note: one HTTP request per player — this is the slow step (~1–2 min for
    a full season's worth of qualified batters). Results are cached to disk
    so you only need to run this once.
    """
    records = []
    total = len(mlbam_ids)

    for i, mlbam_id in enumerate(mlbam_ids, 1):
        if i % 50 == 0:
            print(f"  Fetching handedness: {i}/{total}...")
        try:
            info = statsapi.get("person", {"personId": mlbam_id})
            people = info.get("people", [])
            bat_side = people[0].get("batSide", {}).get("code", "Unknown") if people else "Unknown"
        except Exception as e:
            print(f"  Warning: could not fetch MLBAM {mlbam_id} — {e}")
            bat_side = "Unknown"

        records.append({"mlbam_id": mlbam_id, "bat_side": bat_side})

    df = pd.DataFrame(records)
    df.to_csv(RAW_HANDEDNESS_PATH, index=False)
    print(f"  Saved {len(df)} rows → {RAW_HANDEDNESS_PATH}")
    return df


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("\n── Step 1: FanGraphs batting stats ─────────────────────────────────")
    fg_df = fetch_fangraphs()

    print("\n── Step 2: MLBAM ID mapping ─────────────────────────────────────────")
    id_map = map_to_mlbam(fg_df)

    print("\n── Step 3: Batter handedness from MLB Stats API ─────────────────────")
    mlbam_ids = id_map["mlbam_id"].dropna().unique().tolist()
    fetch_handedness(mlbam_ids)

    # Save the ID map alongside raw files so 02_clean.py can use it
    id_map.to_csv("data/raw/id_map.csv", index=False)
    print(f"\n  Saved ID map → data/raw/id_map.csv")
    print("\n✓ Ingestion complete.\n")


if __name__ == "__main__":
    main()

