"""
05_visualize.py
───────────────
Reads data/processed/comparison.csv and produces all charts, saved to outputs/.

Charts:
  1. Bar chart grid  — metric deltas by handedness
  2. Heatmap         — metric deltas by handedness × pull tendency
  3. Scatter plot    — xBA vs BA gap (pre vs post) by handedness
  4. Strip plot      — BABIP delta distribution by handedness & pull tendency
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

from config import (
    KEY_METRICS,
    COMPARISON_PATH,
    OUTPUT_DIR,
)

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Style ──────────────────────────────────────────────────────────────────────
COLORS = {"L": "#2271B3", "R": "#E7471D"}       # Blue = left, red = right
PALETTE = {"Low Pull": "#8ecae6", "Mid Pull": "#219ebc", "High Pull": "#023047"}
sns.set_theme(style="whitegrid", font_scale=1.1)

VIZ_METRICS = ["BABIP", "wOBA", "wRC+", "GB%", "Pull%", "Oppo%"]


# ── Chart 1: Bar grid — metric deltas by handedness ───────────────────────────

def plot_handedness_bars(df: pd.DataFrame):
    """
    6-panel bar chart showing the mean post − pre delta for each key metric,
    split by batter handedness (L vs R).
    """
    lr = df[df["bat_side"].isin(["L", "R"])].copy()
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    axes = axes.flatten()

    for i, metric in enumerate(VIZ_METRICS):
        col = f"{metric}_delta"
        if col not in lr.columns:
            continue

        ax = axes[i]
        means = lr.groupby("bat_side")[col].mean()

        bars = ax.bar(
            ["Left", "Right"],
            [means.get("L", 0), means.get("R", 0)],
            color=[COLORS["L"], COLORS["R"]],
            edgecolor="white",
            linewidth=0.8,
            width=0.5,
        )

        # Value labels on bars
        for bar, val in zip(bars, [means.get("L", 0), means.get("R", 0)]):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + (0.0005 if val >= 0 else -0.0010),
                f"{val:+.4f}",
                ha="center", va="bottom" if val >= 0 else "top",
                fontsize=9, fontweight="bold",
            )

        ax.axhline(0, color="black", linewidth=0.8, linestyle="--", alpha=0.5)
        ax.set_title(metric, fontsize=12, fontweight="bold")
        ax.set_ylabel(f"Δ {metric}")
        ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.4f"))

    fig.suptitle(
        "MLB Shift Ban Impact by Batter Handedness\nMean Δ (2023–24) − (2021–22)",
        fontsize=14, fontweight="bold", y=1.01,
    )
    plt.tight_layout()
    path = f"{OUTPUT_DIR}chart_handedness_bars.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {path}")


# ── Chart 2: Heatmap — handedness × pull tendency ─────────────────────────────

def plot_heatmap(df: pd.DataFrame):
    """
    Heatmap of mean metric deltas broken down by bat side × pull tendency.
    Red = negative delta, green = positive delta, white = no change.
    """
    lr = df[df["bat_side"].isin(["L", "R"])].copy()

    delta_map = {f"{m}_delta": m for m in VIZ_METRICS if f"{m}_delta" in lr.columns}
    pivot = (
        lr.groupby(["bat_side", "pull_tendency"])[list(delta_map.keys())]
        .mean()
        .round(4)
        .rename(columns=delta_map)
    )
    pivot.index = pivot.index.set_levels(
        ["Left", "Right"], level="bat_side"
    ).rename(["Bat Side", "Pull Tendency"])

    fig, ax = plt.subplots(figsize=(13, 5))
    sns.heatmap(
        pivot,
        annot=True, fmt=".4f",
        cmap="RdYlGn", center=0,
        linewidths=0.5, linecolor="white",
        ax=ax, cbar_kws={"label": "Mean Δ (Post − Pre)"},
    )
    ax.set_title(
        "Shift Ban Impact: Handedness × Pull Tendency\nMean Δ per Metric",
        fontsize=13, fontweight="bold",
    )
    plt.tight_layout()
    path = f"{OUTPUT_DIR}chart_heatmap.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {path}")


# ── Chart 3: Scatter — xBA vs BA gap pre vs post ──────────────────────────────

def plot_xba_scatter(df: pd.DataFrame):
    """
    Scatter plot of xBA–BA gap pre-ban (x) vs post-ban (y) for L and R batters.
    Points above the diagonal improved (BA converging toward xBA).
    """
    lr = df[df["bat_side"].isin(["L", "R"])].copy()

    if not all(c in lr.columns for c in ["xBA_BA_gap_pre", "xBA_BA_gap_post"]):
        print("  Skipping xBA scatter — gap columns not found.")
        return

    fig, ax = plt.subplots(figsize=(8, 7))

    for side, label in [("L", "Left"), ("R", "Right")]:
        sub = lr[lr["bat_side"] == side]
        ax.scatter(
            sub["xBA_BA_gap_pre"],
            sub["xBA_BA_gap_post"],
            label=label,
            alpha=0.55,
            s=40,
            color=COLORS[side],
        )

    # Diagonal y = x line (no change)
    lims = [
        min(lr["xBA_BA_gap_pre"].min(), lr["xBA_BA_gap_post"].min()) - 0.01,
        max(lr["xBA_BA_gap_pre"].max(), lr["xBA_BA_gap_post"].max()) + 0.01,
    ]
    ax.plot(lims, lims, "k--", linewidth=1, alpha=0.5, label="No change")
    ax.set_xlim(lims); ax.set_ylim(lims)

    ax.set_xlabel("BA − xBA Gap  (Pre-Ban, 2021–22)", fontsize=11)
    ax.set_ylabel("BA − xBA Gap  (Post-Ban, 2023–24)", fontsize=11)
    ax.set_title(
        "Did Actual Outcomes Converge with Expected?\nxBA vs BA Gap: Pre vs Post Shift Ban",
        fontsize=12, fontweight="bold",
    )
    ax.legend()
    ax.axhline(0, color="gray", linewidth=0.6, linestyle=":")
    ax.axvline(0, color="gray", linewidth=0.6, linestyle=":")

    plt.tight_layout()
    path = f"{OUTPUT_DIR}chart_xba_scatter.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {path}")


# ── Chart 4: Strip plot — BABIP delta distribution ────────────────────────────

def plot_babip_strip(df: pd.DataFrame):
    """
    Strip plot showing the distribution of individual BABIP deltas by
    handedness and pull tendency — reveals spread, not just means.
    """
    lr = df[df["bat_side"].isin(["L", "R"])].copy()
    lr["Bat Side"] = lr["bat_side"].map({"L": "Left", "R": "Right"})

    if "BABIP_delta" not in lr.columns:
        print("  Skipping BABIP strip — column not found.")
        return

    fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharey=True)

    for ax, (side, label) in zip(axes, [("L", "Left"), ("R", "Right")]):
        sub = lr[lr["bat_side"] == side]
        sns.stripplot(
            data=sub,
            x="pull_tendency",
            y="BABIP_delta",
            order=["Low Pull", "Mid Pull", "High Pull"],
            palette=PALETTE,
            alpha=0.6,
            size=5,
            jitter=True,
            ax=ax,
        )
        sns.pointplot(
            data=sub,
            x="pull_tendency",
            y="BABIP_delta",
            order=["Low Pull", "Mid Pull", "High Pull"],
            color="black",
            markers="D",
            scale=0.7,
            errwidth=1.5,
            ax=ax,
        )
        ax.axhline(0, color="red", linewidth=1, linestyle="--", alpha=0.7)
        ax.set_title(f"{label}-Handed Batters", fontsize=12, fontweight="bold")
        ax.set_xlabel("Pull Tendency")
        ax.set_ylabel("BABIP Δ (Post − Pre)" if side == "L" else "")

    fig.suptitle(
        "Distribution of BABIP Δ by Handedness & Pull Tendency",
        fontsize=13, fontweight="bold",
    )
    plt.tight_layout()
    path = f"{OUTPUT_DIR}chart_babip_strip.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {path}")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("\n── Loading comparison dataset ───────────────────────────────────────")
    df = pd.read_csv(COMPARISON_PATH)
    print(f"  {len(df)} players loaded")

    print("\n── Generating charts ────────────────────────────────────────────────")
    plot_handedness_bars(df)
    plot_heatmap(df)
    plot_xba_scatter(df)
    plot_babip_strip(df)

    print(f"\n✓ All charts saved to {OUTPUT_DIR}\n")


if __name__ == "__main__":
    main()

