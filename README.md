# MLB Shift Ban Analysis

A data engineering and analytics pipeline examining the impact of MLB's 2023 defensive shift ban on batting outcomes, segmented by batter handedness and pull tendency.

---

## Background

Prior to the 2023 season, MLB teams routinely deployed extreme defensive shifts — positioning three or four infielders on one side of the field — primarily against left-handed pull hitters. The shift demonstrably suppressed BABIP and batting averages for affected hitters, and the ban was introduced as part of a broader set of rule changes aimed at increasing offensive output.

This project investigates whether the ban actually moved the needle, and for whom.

**Core questions:**
- Did BABIP, wOBA, and wRC+ improve meaningfully for left-handed batters post-ban?
- Did high-pull hitters benefit more than spray hitters within each handedness group?
- Did actual batting outcomes converge with expected outcomes (xBA) after the shift was removed?

---

## Data Sources

| Source | Library | Data |
|--------|---------|------|
| FanGraphs | `pybaseball` | Batting stats (BABIP, wOBA, wRC+, GB%, Pull%, Oppo%, xBA, AVG) |
| MLB Stats API | `MLB-StatsAPI` | Batter handedness (L / R / S) |

**Seasons:**
- Pre-ban: 2021, 2022
- Post-ban: 2023, 2024
- Minimum 300 PA per season to qualify

---

## Pipeline

```
01_ingest.py   →   02_clean.py   →   03_features.py   →   04_analysis.py   →   05_visualize.py
     ↓                  ↓                   ↓                    ↓                    ↓
 data/raw/        data/processed/     data/processed/        outputs/            outputs/
                  merged_batting.csv   comparison.csv      summary_*.csv      chart_*.png
```

Each script reads from the previous step's output, so any step can be re-run in isolation without re-fetching data.

| Script | Responsibility |
|--------|---------------|
| `config.py` | Single source of truth — year ranges, PA threshold, metrics, file paths |
| `01_ingest.py` | Fetches raw FanGraphs stats and MLB API handedness data |
| `02_clean.py` | Joins datasets, validates columns, handles missing values |
| `03_features.py` | Classifies pull tendency, computes pre/post averages and deltas |
| `04_analysis.py` | Summary tables and one-sample t-tests by handedness and pull tendency |
| `05_visualize.py` | Generates all charts |

---

## Key Metrics

| Metric | Description |
|--------|-------------|
| `BABIP` | Batting average on balls in play — most directly impacted by defensive positioning |
| `wOBA` | Weighted on-base average — accounts for how a player reached base |
| `wRC+` | Weighted runs created, park and era adjusted — overall offensive value |
| `GB%` | Ground ball rate — grounders were the most shift-targeted ball type |
| `Pull%` | Pull rate — used to classify pull tendency buckets |
| `Oppo%` | Opposite field rate — did approach change post-ban? |
| `xBA` | Expected batting average based on exit velocity and launch angle |
| `xBA vs BA gap` | Derived metric: did actual outcomes converge with expected post-ban? |

---

## Getting Started

**Install dependencies:**
```bash
pip install -r requirements.txt
```

**Run the pipeline:**
```bash
python 01_ingest.py     # ~2-3 min — fetches data from FanGraphs and MLB Stats API
python 02_clean.py
python 03_features.py
python 04_analysis.py
python 05_visualize.py
```

> **Note:** `01_ingest.py` makes one HTTP request per player to the MLB Stats API. Run it once and re-run the downstream steps freely — the raw data is cached to `data/raw/`.

---

## Output

**Summary tables** (saved to `outputs/`):

| File | Contents |
|------|----------|
| `summary_handedness.csv` | Mean metric deltas by bat side (L / R) |
| `summary_pull_tendency.csv` | Mean metric deltas by pull tendency bucket |
| `summary_cross_tab.csv` | Mean metric deltas by handedness × pull tendency |
| `summary_xba_gap.csv` | xBA vs BA gap delta by bat side |
| `significance_handedness.csv` | T-test results by bat side |
| `significance_pull_tendency.csv` | T-test results by pull tendency |

**Charts** (saved to `outputs/`):

| File | Description |
|------|-------------|
| `chart_handedness_bars.png` | 6-panel bar chart of metric deltas by handedness |
| `chart_heatmap.png` | Heatmap of metric deltas — handedness × pull tendency |
| `chart_xba_scatter.png` | Scatter: xBA vs BA gap pre vs post ban |
| `chart_babip_strip.png` | BABIP delta distribution by handedness and pull tendency |

---

## Configuration

All tunable parameters live in `config.py`:

```python
PA_THRESHOLD   = 300               # Minimum plate appearances
PRE_BAN_YEARS  = [2021, 2022]      # Pre-ban seasons
POST_BAN_YEARS = [2023, 2024]      # Post-ban seasons

PULL_TENDENCY_BINS = {
    "Low Pull":  (0.00, 0.35),
    "Mid Pull":  (0.35, 0.45),
    "High Pull": (0.45, 1.01),
}
```

---

## Project Structure

```
mlb-shift-ban-analysis/
├── data/
│   ├── raw/                  # Output of 01_ingest.py
│   └── processed/            # Output of 02_clean.py and 03_features.py
├── outputs/                  # Charts and summary CSVs
├── config.py
├── 01_ingest.py
├── 02_clean.py
├── 03_features.py
├── 04_analysis.py
├── 05_visualize.py
└── requirements.txt
```

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `pybaseball` | FanGraphs batting stats and player ID lookup |
| `MLB-StatsAPI` | Batter handedness from MLB Stats API |
| `pandas` | Data manipulation throughout the pipeline |
| `scipy` | One-sample t-tests in analysis step |
| `matplotlib` | Base charting library |
| `seaborn` | Higher-level chart types (heatmap, strip plot) |
