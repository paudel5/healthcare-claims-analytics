"""Run every query in sql/queries, print the results and save the charts."""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from build_database import DEFAULT_DB, ROOT

BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e7e7e7"


def run_queries(db_path=DEFAULT_DB):
    """Return {query file name: DataFrame}."""
    con = sqlite3.connect(db_path)
    try:
        return {f.stem: pd.read_sql_query(f.read_text(), con)
                for f in sorted((ROOT / "sql" / "queries").glob("*.sql"))}
    finally:
        con.close()


def _finish(fig, ax, title, path):
    ax.set_title(title, loc="left", color=INK, fontsize=13, pad=14)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors=MUTED)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def bar_chart(df, label, value, title, suffix, path):
    df = df.sort_values(value)
    fig, ax = plt.subplots(figsize=(8, 3.6))
    bars = ax.barh(df[label], df[value], color=BLUE, height=0.55)
    ax.bar_label(bars, labels=[f"{v:g}{suffix}" for v in df[value]], padding=5, color=INK)
    ax.set_xticks([])
    ax.margins(x=0.12)
    _finish(fig, ax, title, path)


def trend_chart(df, path):
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(df["quarter"], df["denial_rate_pct"], color=BLUE, linewidth=2, marker="o", markersize=7)
    for i in (0, len(df) - 1):
        ax.annotate(f"{df['denial_rate_pct'][i]:g}%", (i, df["denial_rate_pct"][i]),
                    xytext=(0, 10), textcoords="offset points", ha="center", color=INK)
    ax.set_ylim(0, df["denial_rate_pct"].max() * 1.3)
    ax.yaxis.set_major_formatter("{x:g}%")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    _finish(fig, ax, "Denial rate by submission quarter (synthetic data)", path)


def main():
    if not DEFAULT_DB.exists():
        raise SystemExit("No database found. Run: python src/build_database.py")
    results = run_queries()
    for name, df in results.items():
        print(f"\n== {name} ==\n{df.to_string(index=False)}")
    out = ROOT / "charts"
    out.mkdir(exist_ok=True)
    bar_chart(results["01_denial_rate_by_payer"], "payer_name", "denial_rate_pct",
              "Denial rate by payer (synthetic data)", "%", out / "denial_rate_by_payer.png")
    bar_chart(results["02_payment_lag_by_payer"], "payer_name", "median_days",
              "Median days from submission to payment (synthetic data)", " days",
              out / "payment_lag_by_payer.png")
    trend_chart(results["05_quarterly_trend"], out / "quarterly_denial_rate.png")
    print(f"\nCharts saved to {out}")


if __name__ == "__main__":
    main()
