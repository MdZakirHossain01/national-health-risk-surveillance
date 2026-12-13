"""Matplotlib figures, each with a JSON sidecar stating its filters and row count."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from .provenance import write_json  # noqa: E402

# Okabe-Ito colorblind-safe palette
BLUE, ORANGE, GREEN, PURPLE = "#0072B2", "#E69F00", "#009E73", "#CC79A7"

FIGURES = {
    1: "figure_01_cancer_trend",
    2: "figure_02_kidney_states",
    3: "figure_03_cancer_by_sex",
    4: "figure_04_kidney_by_age",
    5: "figure_05_footnotes_by_year",
    6: "figure_06_state_percentile",
    7: "figure_07_topic_percentile",
    8: "figure_08_integrated",
}


def periods(table: pd.DataFrame) -> pd.Series:
    start, end = table["year_start"].astype(str), table["year_end"].astype(str)
    return start.where(start == end, start + "–" + end)


def draw_trend(ax, t):
    t = t.sort_values("year_start")
    x = range(len(t))
    ax.plot(x, t["data_value_num"], color=BLUE, marker="o")
    if t["low_confidence_limit_num"].notna().all():
        ax.fill_between(
            x,
            t["low_confidence_limit_num"],
            t["high_confidence_limit_num"],
            color=BLUE,
            alpha=0.2,
            label="95% CI",
        )
        ax.legend()
    ax.set_xticks(list(x), periods(t), rotation=45, ha="right")
    ax.set_ylabel("Age-adjusted rate per 100,000")


def draw_states(ax, t):
    t = t.dropna(subset=["data_value_num"]).sort_values("data_value_num", ascending=False)
    colors = [ORANGE if a == "US" else BLUE for a in t["locationabbr"]]
    ax.bar(t["locationabbr"], t["data_value_num"], color=colors)
    ax.tick_params(axis="x", rotation=90, labelsize=7)
    ax.set_ylabel("Age-adjusted prevalence (%)")


def draw_sex(ax, t):
    wide = t.assign(period=periods(t)).pivot_table(
        index="period", columns="stratification1", values="data_value_num", aggfunc="first"
    )
    wide.plot.bar(ax=ax, color=[PURPLE, GREEN], rot=45)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_ylabel("Average annual number of new cases")
    ax.set_xlabel("")
    ax.set_ylim(0, wide.max().max() * 1.18)
    ax.legend(title="", ncols=2, loc="upper left")


def draw_age(ax, t):
    t = t[t["year_start"] == t["year_start"].max()]
    ax.bar(t["stratification1"], t["data_value_num"], color=GREEN)
    ax.set_ylabel("Crude prevalence (%)")


def draw_footnotes(ax, t):
    ax.plot(t["year_start"], t["footnote_records"], color=BLUE, marker="o")
    ax.set_xticks(t["year_start"], t["year_start"].astype(str), rotation=90, fontsize=7)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_ylabel("Rows with a footnote")


def draw_state_percentile(ax, t):
    t = t.sort_values("name")
    ax.bar(t["name"], t["percentile_of_summed_high_limit"], color=BLUE)
    ax.tick_params(axis="x", rotation=90, labelsize=6)
    ax.set_ylabel("Percentile rank (%)")


def draw_topic_percentile(ax, t):
    t = t.sort_values("name")
    ax.plot(range(len(t)), t["percentile_of_summed_high_limit"], color=BLUE, marker="o")
    short = [n if len(n) <= 24 else n[:22] + "…" for n in t["name"]]
    ax.set_xticks(range(len(t)), short, rotation=60, ha="right", fontsize=7)
    ax.set_ylabel("Percentile rank (%)")


NOT_RELIABILITY = "Reflects volume of data, NOT reliability"
SINGLE = {
    1: (
        draw_trend,
        (9, 5),
        "Invasive cancer incidence, all sites, United States",
        "Overlapping 5-year averages. Incidence, not prevalence",
    ),
    2: (
        draw_states,
        (13, 5),
        "Chronic kidney disease prevalence by location",
        "BRFSS, adults, latest year. US value in orange",
    ),
    3: (
        draw_sex,
        (9, 5),
        "Invasive cancer cases by sex, United States",
        "Average annual counts, overlapping 5-year periods",
    ),
    4: (draw_age, (7, 5), "Chronic kidney disease prevalence by age group", "BRFSS"),
    5: (draw_footnotes, (10, 5), "Rows carrying a data footnote, by start year", "All CDI topics"),
    6: (
        draw_state_percentile,
        (13, 5),
        "Percentile rank of summed upper confidence limits, by location",
        NOT_RELIABILITY,
    ),
    7: (
        draw_topic_percentile,
        (11, 6),
        "Percentile rank of summed upper confidence limits, by topic",
        NOT_RELIABILITY,
    ),
}


def _save(fig, out_dir: Path, number: int, dpi: int, sidecar: dict) -> None:
    name = FIGURES[number]
    fig.savefig(out_dir / f"{name}.png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    write_json(out_dir / f"{name}.json", {"figure": number, "available": True, **sidecar})


def plot_figure(number: int, table: pd.DataFrame, out_dir: Path, dpi: int, meta: dict) -> None:
    draw, size, title, subtitle = SINGLE[number]
    fig, ax = plt.subplots(figsize=size)
    draw(ax, table)
    ax.set_title(f"{title}\n{subtitle}", fontsize=11)
    ax.grid(axis="y", alpha=0.3)
    fig.text(
        0.5,
        -0.02,
        f"Source: CDC Chronic Disease Indicators | {meta['snapshot_label']}",
        fontsize=7,
        ha="center",
        va="top",
    )
    fig.tight_layout()
    _save(fig, out_dir, number, dpi, {"title": title, "note": subtitle, **meta})


def plot_integrated(topics, states, notes, out_dir: Path, dpi: int, meta: dict) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(13, 15))
    panels = (
        (draw_topic_percentile, topics, "Percentile of summed upper limits by topic"),
        (draw_state_percentile, states, "Percentile of summed upper limits by location"),
        (draw_footnotes, notes, "Rows with a footnote, by start year"),
    )
    for ax, (draw, table, title) in zip(axes, panels, strict=True):
        draw(ax, table)
        ax.set_title(title)
        ax.grid(axis="y", alpha=0.3)
    fig.suptitle("Integrated view. Percentiles reflect data volume, not reliability")
    fig.tight_layout()
    _save(fig, out_dir, 8, dpi, {"title": "Integrated view", **meta})


def mark_unavailable(number: int, out_dir: Path, reason: str, meta: dict) -> None:
    (out_dir / f"{FIGURES[number]}.png").unlink(missing_ok=True)
    write_json(
        out_dir / f"{FIGURES[number]}.json",
        {"figure": number, "available": False, "reason": reason, **meta},
    )
