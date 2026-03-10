"""
config.py
─────────
Single source of truth for the MLB shift ban analysis pipeline.
Adjust these values to change behavior across all pipeline steps.
"""

# ── Years ──────────────────────────────────────────────────────────────────────
PRE_BAN_YEARS = [2021, 2022]   # Pre-shift-ban seasons
POST_BAN_YEARS = [2023, 2024]   # Post-shift-ban seasons (ban effective 2023)

# ── Filtering ──────────────────────────────────────────────────────────────────
PA_THRESHOLD = 300              # Minimum plate appearances per season

# ── Metrics to track ───────────────────────────────────────────────────────────
KEY_METRICS = [
    "BABIP",    # Batting average on balls in play
    "Pull%",    # Pull rate
    "Oppo%",    # Opposite field rate
    "GB%",      # Ground ball rate
    "wOBA",     # Weighted on-base average
    "wRC+",     # Weighted runs created (park/era adjusted)
    "xBA",      # Expected batting average
    "AVG",      # Actual batting average (used to compute xBA vs BA gap)
]

# ── Pull tendency buckets ──────────────────────────────────────────────────────
# Bounds are [inclusive_low, exclusive_high) on Pull%
PULL_TENDENCY_BINS = {
    "Low Pull":  (0.00, 0.35),
    "Mid Pull":  (0.35, 0.45),
    "High Pull": (0.45, 1.01),
}

# ── File paths ─────────────────────────────────────────────────────────────────
RAW_FG_PATH = "data/raw/fangraphs_batting.csv"
RAW_HANDEDNESS_PATH = "data/raw/player_handedness.csv"
PROCESSED_PATH = "data/processed/merged_batting.csv"
FEATURES_PATH = "data/processed/features.csv"
COMPARISON_PATH = "data/processed/comparison.csv"
OUTPUT_DIR = "outputs/"

