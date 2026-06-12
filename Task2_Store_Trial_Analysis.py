"""Quantium Task 2: Store Trial Performance and Uplift Analysis.

This module extends the Part 1 customer analytics project. It selects control
stores from pre-trial performance, assesses February-April 2019 uplift, tests
statistical significance, and generates all Task 2 portfolio deliverables.
"""

from __future__ import annotations

import json
import math
import shutil
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat as nbf
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages
from scipy import stats


ROOT = Path(__file__).resolve().parent
SOURCE_DATA = Path(r"C:\Users\lenovo\Downloads\QVI_data.csv")
RAW_DATA = ROOT / "data" / "raw" / "QVI_data.csv"
TABLE_DIR = ROOT / "tables" / "task2"
VIS_DIR = ROOT / "visualizations" / "task2"
PREVIEW_DIR = ROOT / "reports" / "task2_report_pages"
NOTEBOOK_PATH = ROOT / "Task2_Store_Trial_Analysis.ipynb"
REPORT_PATH = ROOT / "Task2_Report.pdf"
README_PATH = ROOT / "README_Task2.md"

TRIAL_STORES = [77, 86, 88]
PRE_TRIAL_END = 201901
TRIAL_MONTHS = [201902, 201903, 201904]
ALL_MONTHS = list(range(201807, 201813)) + list(range(201901, 201907))
METRICS = ["TOT_SALES", "N_CUSTOMERS"]
METRIC_LABELS = {
    "TOT_SALES": "Total Sales",
    "N_CUSTOMERS": "Customer Count",
}

NAVY = "#16324F"
BLUE = "#2A6F97"
ORANGE = "#E76F51"
GREEN = "#2A9D8F"
GREY = "#AAB7C4"
LIGHT = "#F4F7F9"
TEXT = "#263238"


def setup_directories() -> None:
    for directory in [RAW_DATA.parent, TABLE_DIR, VIS_DIR, PREVIEW_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
    if not RAW_DATA.exists():
        shutil.copy2(SOURCE_DATA, RAW_DATA)


def load_and_validate_data() -> tuple[pd.DataFrame, dict]:
    """Load Task 1 output, validate quality, and create YEARMONTH."""
    data = pd.read_csv(RAW_DATA)
    profile = {
        "rows": int(data.shape[0]),
        "columns": int(data.shape[1]),
        "dtypes": {column: str(dtype) for column, dtype in data.dtypes.items()},
        "missing_values": {column: int(value) for column, value in data.isna().sum().items()},
        "duplicate_rows": int(data.duplicated().sum()),
    }
    data["DATE"] = pd.to_datetime(data["DATE"], errors="raise")
    data["YEARMONTH"] = data["DATE"].dt.year * 100 + data["DATE"].dt.month
    data = data.drop_duplicates().copy()
    profile["rows_after_duplicate_removal"] = int(len(data))
    profile["date_min"] = data["DATE"].min().strftime("%Y-%m-%d")
    profile["date_max"] = data["DATE"].max().strftime("%Y-%m-%d")
    profile["stores"] = int(data["STORE_NBR"].nunique())
    (TABLE_DIR / "data_quality_profile.json").write_text(
        json.dumps(profile, indent=2), encoding="utf-8"
    )
    return data, profile


def build_monthly_store_metrics(data: pd.DataFrame) -> pd.DataFrame:
    """Aggregate the transaction data to one row per store and month."""
    monthly = (
        data.groupby(["STORE_NBR", "YEARMONTH"], as_index=False)
        .agg(
            TOT_SALES=("TOT_SALES", "sum"),
            N_CUSTOMERS=("LYLTY_CARD_NBR", "nunique"),
            N_TRANSACTIONS=("TXN_ID", "nunique"),
            TOTAL_CHIPS=("PROD_QTY", "sum"),
        )
    )
    monthly["TXNS_PER_CUSTOMER"] = monthly["N_TRANSACTIONS"] / monthly["N_CUSTOMERS"]
    monthly["CHIPS_PER_CUSTOMER"] = monthly["TOTAL_CHIPS"] / monthly["N_CUSTOMERS"]
    monthly["AVG_PRICE_PER_UNIT"] = monthly["TOT_SALES"] / monthly["TOTAL_CHIPS"]
    monthly = monthly.sort_values(["STORE_NBR", "YEARMONTH"]).reset_index(drop=True)
    monthly.to_csv(TABLE_DIR / "monthly_store_metrics.csv", index=False)
    return monthly


def full_observation_stores(monthly: pd.DataFrame) -> list[int]:
    """Return stores observed in every pre-trial month."""
    pre = monthly.loc[monthly["YEARMONTH"] <= PRE_TRIAL_END]
    expected_months = pre["YEARMONTH"].nunique()
    counts = pre.groupby("STORE_NBR")["YEARMONTH"].nunique()
    return counts.loc[counts == expected_months].index.astype(int).tolist()


def calculateCorrelation(
    monthly: pd.DataFrame,
    trial_store: int,
    candidate_store: int,
    metric: str,
) -> float:
    """Calculate Pearson correlation between two stores during pre-trial."""
    subset = monthly.loc[
        (monthly["YEARMONTH"] <= PRE_TRIAL_END)
        & monthly["STORE_NBR"].isin([trial_store, candidate_store]),
        ["STORE_NBR", "YEARMONTH", metric],
    ]
    pivot = subset.pivot(index="YEARMONTH", columns="STORE_NBR", values=metric).dropna()
    if len(pivot) < 2 or pivot[trial_store].std() == 0 or pivot[candidate_store].std() == 0:
        return np.nan
    return float(pivot[trial_store].corr(pivot[candidate_store]))


def calculateMagnitudeDistance(
    monthly: pd.DataFrame,
    trial_store: int,
    candidate_store: int,
    metric: str,
) -> float:
    """Return a 0-1 similarity score based on standardized monthly distance.

    This follows the Quantium-style approach: absolute trial-control distances
    are standardized across all candidate controls for each month, converted to
    similarity, and then averaged across the pre-trial period.
    """
    eligible = full_observation_stores(monthly)
    pre = monthly.loc[
        (monthly["YEARMONTH"] <= PRE_TRIAL_END)
        & monthly["STORE_NBR"].isin(eligible),
        ["STORE_NBR", "YEARMONTH", metric],
    ]
    pivot = pre.pivot(index="YEARMONTH", columns="STORE_NBR", values=metric)
    trial_values = pivot[trial_store]
    distances = pivot.subtract(trial_values, axis=0).abs().drop(columns=[trial_store])
    row_min = distances.min(axis=1)
    row_range = distances.max(axis=1) - row_min
    standardized = 1 - distances.subtract(row_min, axis=0).div(row_range.replace(0, np.nan), axis=0)
    return float(standardized[candidate_store].mean())


def rank_control_stores(monthly: pd.DataFrame, trial_store: int) -> pd.DataFrame:
    """Rank eligible control stores using equal correlation and magnitude weights."""
    candidates = [
        store
        for store in full_observation_stores(monthly)
        if store not in TRIAL_STORES and store != trial_store
    ]
    rows: list[dict] = []
    for candidate in candidates:
        sales_corr = calculateCorrelation(monthly, trial_store, candidate, "TOT_SALES")
        customer_corr = calculateCorrelation(monthly, trial_store, candidate, "N_CUSTOMERS")
        sales_mag = calculateMagnitudeDistance(monthly, trial_store, candidate, "TOT_SALES")
        customer_mag = calculateMagnitudeDistance(monthly, trial_store, candidate, "N_CUSTOMERS")
        correlation_score = np.nanmean([sales_corr, customer_corr])
        magnitude_score = np.nanmean([sales_mag, customer_mag])
        rows.append(
            {
                "TRIAL_STORE": trial_store,
                "CONTROL_STORE": candidate,
                "SALES_CORRELATION": sales_corr,
                "CUSTOMER_CORRELATION": customer_corr,
                "CORRELATION_SCORE": correlation_score,
                "SALES_MAGNITUDE": sales_mag,
                "CUSTOMER_MAGNITUDE": customer_mag,
                "MAGNITUDE_SCORE": magnitude_score,
                "COMBINED_SCORE": 0.5 * correlation_score + 0.5 * magnitude_score,
            }
        )
    ranking = pd.DataFrame(rows).sort_values("COMBINED_SCORE", ascending=False).reset_index(drop=True)
    ranking["RANK"] = np.arange(1, len(ranking) + 1)
    ranking.to_csv(TABLE_DIR / f"control_ranking_store_{trial_store}.csv", index=False)
    return ranking


def select_controls(monthly: pd.DataFrame) -> tuple[dict[int, int], dict[int, pd.DataFrame]]:
    rankings = {trial: rank_control_stores(monthly, trial) for trial in TRIAL_STORES}
    controls = {
        trial: int(ranking.iloc[0]["CONTROL_STORE"])
        for trial, ranking in rankings.items()
    }
    return controls, rankings


def metric_assessment(
    monthly: pd.DataFrame,
    trial_store: int,
    control_store: int,
    metric: str,
) -> tuple[pd.DataFrame, dict]:
    """Scale a control store and calculate uplift, t-statistics, and confidence bounds."""
    pair = monthly.loc[
        monthly["STORE_NBR"].isin([trial_store, control_store]),
        ["STORE_NBR", "YEARMONTH", metric],
    ].pivot(index="YEARMONTH", columns="STORE_NBR", values=metric)
    pair = pair.reindex(ALL_MONTHS)
    pair.columns = ["CONTROL" if col == control_store else "TRIAL" for col in pair.columns]
    pair = pair[["TRIAL", "CONTROL"]].reset_index()

    pre = pair.loc[pair["YEARMONTH"] <= PRE_TRIAL_END]
    scaling_factor = float(pre["TRIAL"].sum() / pre["CONTROL"].sum())
    pair["SCALED_CONTROL"] = pair["CONTROL"] * scaling_factor
    pair["PCT_DIFFERENCE"] = (pair["TRIAL"] - pair["SCALED_CONTROL"]) / pair["SCALED_CONTROL"]

    pre_difference = pair.loc[pair["YEARMONTH"] <= PRE_TRIAL_END, "PCT_DIFFERENCE"]
    standard_deviation = float(pre_difference.std(ddof=1))
    degrees_freedom = max(len(pre_difference) - 1, 1)
    critical_value = float(stats.t.ppf(0.95, degrees_freedom))
    pair["T_STATISTIC"] = pair["PCT_DIFFERENCE"] / standard_deviation
    pair["LOWER_BOUND"] = pair["SCALED_CONTROL"] * (1 - critical_value * standard_deviation)
    pair["UPPER_BOUND"] = pair["SCALED_CONTROL"] * (1 + critical_value * standard_deviation)
    pair["SIGNIFICANT_POSITIVE"] = pair["T_STATISTIC"] > critical_value
    pair["SIGNIFICANT_NEGATIVE"] = pair["T_STATISTIC"] < -critical_value
    pair["PERIOD"] = np.where(
        pair["YEARMONTH"].isin(TRIAL_MONTHS),
        "Trial",
        np.where(pair["YEARMONTH"] <= PRE_TRIAL_END, "Pre-trial", "Post-trial"),
    )
    pair.insert(0, "METRIC", metric)
    pair.insert(0, "CONTROL_STORE", control_store)
    pair.insert(0, "TRIAL_STORE", trial_store)

    trial_rows = pair.loc[pair["YEARMONTH"].isin(TRIAL_MONTHS)]
    summary = {
        "trial_store": trial_store,
        "control_store": control_store,
        "metric": metric,
        "scaling_factor": scaling_factor,
        "pretrial_std_pct_difference": standard_deviation,
        "degrees_freedom": degrees_freedom,
        "critical_value_95pct": critical_value,
        "trial_period_uplift_pct": float(
            (trial_rows["TRIAL"].sum() - trial_rows["SCALED_CONTROL"].sum())
            / trial_rows["SCALED_CONTROL"].sum()
        ),
        "significant_months": trial_rows.loc[
            trial_rows["SIGNIFICANT_POSITIVE"], "YEARMONTH"
        ].astype(int).tolist(),
        "negative_significant_months": trial_rows.loc[
            trial_rows["SIGNIFICANT_NEGATIVE"], "YEARMONTH"
        ].astype(int).tolist(),
    }
    return pair, summary


def assess_all_trials(
    monthly: pd.DataFrame,
    controls: dict[int, int],
) -> tuple[dict[tuple[int, str], pd.DataFrame], pd.DataFrame]:
    details: dict[tuple[int, str], pd.DataFrame] = {}
    summaries: list[dict] = []
    for trial_store, control_store in controls.items():
        for metric in METRICS:
            detail, summary = metric_assessment(monthly, trial_store, control_store, metric)
            details[(trial_store, metric)] = detail
            summaries.append(summary)
            detail.to_csv(
                TABLE_DIR / f"trial_{trial_store}_{metric.lower()}_assessment.csv",
                index=False,
            )
    summary_df = pd.DataFrame(summaries)
    summary_df.to_csv(TABLE_DIR / "trial_metric_summary.csv", index=False)
    return details, summary_df


def month_label(yearmonth: int) -> str:
    return pd.to_datetime(str(yearmonth), format="%Y%m").strftime("%b %Y")


def make_validation_charts(
    monthly: pd.DataFrame,
    controls: dict[int, int],
) -> list[Path]:
    sns.set_theme(style="whitegrid")
    paths: list[Path] = []
    for trial, control in controls.items():
        pre = monthly.loc[monthly["YEARMONTH"] <= PRE_TRIAL_END].copy()
        pre["GROUP"] = np.select(
            [pre["STORE_NBR"].eq(trial), pre["STORE_NBR"].eq(control)],
            [f"Trial Store {trial}", f"Control Store {control}"],
            default="Other Stores Average",
        )
        other = (
            pre.loc[pre["GROUP"].eq("Other Stores Average")]
            .groupby("YEARMONTH", as_index=False)[METRICS]
            .mean()
        )
        pair = pre.loc[pre["STORE_NBR"].isin([trial, control])].copy()
        pair["GROUP"] = pair["STORE_NBR"].map(
            {trial: f"Trial Store {trial}", control: f"Control Store {control}"}
        )
        combined = pd.concat(
            [
                pair[["YEARMONTH", "GROUP", *METRICS]],
                other.assign(GROUP="Other Stores Average"),
            ],
            ignore_index=True,
        )
        fig, axes = plt.subplots(2, 1, figsize=(11, 9), sharex=True)
        for ax, metric in zip(axes, METRICS):
            for group, color, width in [
                (f"Trial Store {trial}", NAVY, 2.8),
                (f"Control Store {control}", ORANGE, 2.8),
                ("Other Stores Average", GREY, 1.8),
            ]:
                rows = combined.loc[combined["GROUP"].eq(group)]
                ax.plot(rows["YEARMONTH"].astype(str), rows[metric], marker="o", label=group, color=color, lw=width)
            ax.set_title(f"{METRIC_LABELS[metric]}: Pre-trial Similarity", weight="bold")
            ax.set_ylabel(METRIC_LABELS[metric])
            ax.legend(frameon=True)
        axes[-1].set_xlabel("Month")
        axes[-1].tick_params(axis="x", rotation=35)
        fig.suptitle(
            f"Control Validation: Trial Store {trial} vs Control Store {control}",
            fontsize=16,
            weight="bold",
        )
        fig.tight_layout()
        path = VIS_DIR / f"control_validation_store_{trial}.png"
        fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        paths.append(path)
    return paths


def make_uplift_charts(
    details: dict[tuple[int, str], pd.DataFrame],
    controls: dict[int, int],
) -> list[Path]:
    paths: list[Path] = []
    for trial, control in controls.items():
        for metric in METRICS:
            frame = details[(trial, metric)].copy()
            labels = frame["YEARMONTH"].map(month_label)
            x = np.arange(len(frame))
            fig, ax = plt.subplots(figsize=(12, 6.5))
            ax.plot(x, frame["TRIAL"], marker="o", color=NAVY, lw=2.7, label=f"Trial Store {trial}")
            ax.plot(x, frame["SCALED_CONTROL"], marker="o", color=ORANGE, lw=2.4, label=f"Scaled Control {control}")
            ax.plot(x, frame["UPPER_BOUND"], color=GREEN, ls="--", lw=1.8, label="95% Confidence Upper Bound")
            ax.plot(x, frame["LOWER_BOUND"], color=GREEN, ls=":", lw=1.8, label="5% Confidence Lower Bound")
            trial_start = frame.index[frame["YEARMONTH"].eq(TRIAL_MONTHS[0])][0] - 0.5
            trial_end = frame.index[frame["YEARMONTH"].eq(TRIAL_MONTHS[-1])][0] + 0.5
            ax.axvspan(trial_start, trial_end, color="#F4A261", alpha=0.17, label="Trial Period")
            significant = frame["YEARMONTH"].isin(TRIAL_MONTHS) & frame["SIGNIFICANT_POSITIVE"]
            ax.scatter(x[significant], frame.loc[significant, "TRIAL"], color="#C1121F", s=75, zorder=5, label="Significant Positive Uplift")
            ax.set_xticks(x)
            ax.set_xticklabels(labels, rotation=40, ha="right")
            ax.set_title(
                f"Store {trial}: {METRIC_LABELS[metric]} Trial Assessment",
                fontsize=15,
                weight="bold",
            )
            ax.set_xlabel("Month")
            ax.set_ylabel(METRIC_LABELS[metric])
            ax.legend(ncol=2, fontsize=8.5)
            fig.tight_layout()
            path = VIS_DIR / f"store_{trial}_{metric.lower()}_uplift.png"
            fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            paths.append(path)
    return paths


def build_comparative_summary(
    controls: dict[int, int],
    rankings: dict[int, pd.DataFrame],
    metric_summary: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    for trial, control in controls.items():
        sales = metric_summary.query("trial_store == @trial and metric == 'TOT_SALES'").iloc[0]
        customers = metric_summary.query("trial_store == @trial and metric == 'N_CUSTOMERS'").iloc[0]
        significant = bool(sales["significant_months"]) or bool(customers["significant_months"])
        control_score = float(rankings[trial].iloc[0]["COMBINED_SCORE"])
        sales_correlation = float(rankings[trial].iloc[0]["SALES_CORRELATION"])
        if control_score < 0.85 or sales_correlation < 0.50:
            recommendation = "Promising; validate with extended test"
        elif sales["trial_period_uplift_pct"] > 0.03 and customers["trial_period_uplift_pct"] > 0.02 and significant:
            recommendation = "Roll out / retain trial layout"
        elif sales["trial_period_uplift_pct"] > 0 and customers["trial_period_uplift_pct"] > 0:
            recommendation = "Promising; extend test and investigate"
        else:
            recommendation = "Do not roll out without further testing"
        rows.append(
            {
                "TRIAL_STORE": trial,
                "CONTROL_STORE": control,
                "SALES_UPLIFT_PCT": sales["trial_period_uplift_pct"] * 100,
                "CUSTOMER_UPLIFT_PCT": customers["trial_period_uplift_pct"] * 100,
                "SALES_SIGNIFICANT_MONTHS": ", ".join(map(str, sales["significant_months"])) or "None",
                "CUSTOMER_SIGNIFICANT_MONTHS": ", ".join(map(str, customers["significant_months"])) or "None",
                "CONTROL_MATCH_SCORE": control_score,
                "SALES_CORRELATION": sales_correlation,
                "SIGNIFICANT": "Yes" if significant else "No",
                "RECOMMENDATION": recommendation,
            }
        )
    result = pd.DataFrame(rows).sort_values("TRIAL_STORE")
    result.to_csv(TABLE_DIR / "comparative_trial_summary.csv", index=False)
    return result


def write_analysis_summary(
    profile: dict,
    controls: dict[int, int],
    rankings: dict[int, pd.DataFrame],
    metric_summary: pd.DataFrame,
    comparative: pd.DataFrame,
) -> dict:
    summary = {
        "data_profile": profile,
        "controls": {str(key): value for key, value in controls.items()},
        "control_scores": {
            str(trial): rankings[trial].head(5).to_dict(orient="records")
            for trial in TRIAL_STORES
        },
        "metric_summary": metric_summary.to_dict(orient="records"),
        "comparative_summary": comparative.to_dict(orient="records"),
    }
    (TABLE_DIR / "task2_analysis_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


def format_code(code: str, width: int = 92) -> str:
    lines = []
    for line in code.strip().splitlines():
        if len(line) <= width:
            lines.append(line)
        else:
            lines.extend(textwrap.wrap(line, width=width, subsequent_indent="    "))
    return "\n".join(lines)


def notebook_header(fig: plt.Figure, title: str, page: int) -> None:
    fig.text(0.065, 0.965, "In [ ]:", color="#2B6CB0", fontsize=8.5, family="monospace")
    fig.text(0.13, 0.965, title, fontsize=17, color=NAVY, weight="bold", va="top")
    fig.add_artist(plt.Line2D([0.06, 0.94], [0.935, 0.935], color="#D9E2EC", lw=1))
    fig.text(0.94, 0.018, str(page), fontsize=8, color="#6B7C87", ha="right")


def code_box(fig: plt.Figure, y: float, code: str, height: float) -> None:
    fig.add_artist(plt.Rectangle((0.08, y - height), 0.84, height, color="#F7F7F7", ec="#D8DEE4", lw=0.7))
    fig.text(0.035, y - 0.016, "In [ ]:", color="#2B6CB0", fontsize=7.8, family="monospace", va="top")
    fig.text(
        0.095,
        y - 0.018,
        format_code(code),
        fontsize=7.4,
        family="monospace",
        color="#24292F",
        va="top",
        linespacing=1.35,
    )


def markdown_text(fig: plt.Figure, y: float, text: str, size: float = 9.0, weight: str = "normal") -> None:
    fig.text(0.08, y, textwrap.fill(text, 106), fontsize=size, color=TEXT, va="top", weight=weight)


def output_table(
    fig: plt.Figure,
    rows: list[list[str]],
    position: list[float],
    widths: list[float],
    size: float = 7.2,
) -> None:
    ax = fig.add_axes(position)
    ax.axis("off")
    table = ax.table(cellText=rows, cellLoc="left", loc="center", colWidths=widths)
    table.auto_set_font_size(False)
    table.set_fontsize(size)
    table.scale(1, 1.35)
    for (row, _), cell in table.get_celld().items():
        cell.set_edgecolor("#D8DEE4")
        cell.set_linewidth(0.5)
        if row == 0:
            cell.set_facecolor("#EAF2F8")
            cell.set_text_props(weight="bold")
        elif row % 2 == 0:
            cell.set_facecolor("#FAFBFC")


def save_pdf_page(pdf: PdfPages, fig: plt.Figure, page: int) -> None:
    pdf.savefig(fig)
    fig.savefig(PREVIEW_DIR / f"page_{page:02d}.png", dpi=120, facecolor="white")
    plt.close(fig)


def generate_notebook_style_pdf(
    profile: dict,
    controls: dict[int, int],
    rankings: dict[int, pd.DataFrame],
    metric_summary: pd.DataFrame,
    comparative: pd.DataFrame,
) -> None:
    """Build a notebook-style PDF with code, outputs, figures, and interpretation."""
    for path in PREVIEW_DIR.glob("page_*.png"):
        path.unlink()
    page = 1
    with PdfPages(REPORT_PATH) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        fig.text(0.08, 0.88, "Retail Purchase Behavior Analysis", fontsize=13, color=BLUE, weight="bold")
        fig.text(0.08, 0.79, "Part 2: Store Trial Performance\n& Uplift Analysis", fontsize=27, color=NAVY, weight="bold")
        markdown_text(
            fig,
            0.64,
            "Quantium Virtual Internship Task 2 | Evaluating whether the new trial-store layout should be rolled out across additional stores.",
            12,
        )
        fig.add_artist(plt.Rectangle((0.08, 0.43), 0.84, 0.12, color="#EAF2F8"))
        fig.text(0.11, 0.515, "TRIAL STORES", fontsize=8.5, color=BLUE, weight="bold")
        fig.text(0.11, 0.47, "77   |   86   |   88", fontsize=21, color=NAVY, weight="bold")
        markdown_text(fig, 0.34, "Analysis period: July 2018 to June 2019\nTrial period: February to April 2019", 10)
        fig.text(0.08, 0.10, "Python | pandas | NumPy | Matplotlib | Seaborn | SciPy", fontsize=9, color="#6B7C87")
        fig.text(0.94, 0.018, str(page), fontsize=8, color="#6B7C87", ha="right")
        save_pdf_page(pdf, fig, page)
        page += 1

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        notebook_header(fig, "1. Business Objective and Data Preparation", page)
        markdown_text(
            fig,
            0.90,
            "The objective is to identify comparable control stores, quantify trial-period uplift in sales and customers, test whether the uplift exceeds normal pre-trial variation, and recommend whether the layout should be rolled out.",
            9.2,
        )
        code_box(
            fig,
            0.79,
            """data = pd.read_csv("data/raw/QVI_data.csv")
data["DATE"] = pd.to_datetime(data["DATE"])
data["YEARMONTH"] = data["DATE"].dt.year * 100 + data["DATE"].dt.month
data = data.drop_duplicates()""",
            0.16,
        )
        rows = [
            ["Validation item", "Result"],
            ["Raw shape", f"{profile['rows']:,} rows x {profile['columns']} columns"],
            ["Missing values", str(sum(profile["missing_values"].values()))],
            ["Exact duplicates", str(profile["duplicate_rows"])],
            ["Stores", str(profile["stores"])],
            ["Date range", f"{profile['date_min']} to {profile['date_max']}"],
        ]
        output_table(fig, rows, [0.08, 0.38, 0.84, 0.22], [0.42, 0.54], 7.8)
        markdown_text(
            fig,
            0.28,
            "Interpretation: The source covers a complete retail year with no missing values. One exact duplicate is removed to avoid overstating store performance.",
            9.0,
        )
        save_pdf_page(pdf, fig, page)
        page += 1

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        notebook_header(fig, "2. Monthly Store Metrics", page)
        markdown_text(
            fig,
            0.90,
            "Store performance is aggregated monthly so trial stores and candidate controls are compared on the same time grain.",
            9.2,
        )
        code_box(
            fig,
            0.82,
            """monthly = data.groupby(["STORE_NBR", "YEARMONTH"]).agg(
    TOT_SALES=("TOT_SALES", "sum"),
    N_CUSTOMERS=("LYLTY_CARD_NBR", "nunique"),
    N_TRANSACTIONS=("TXN_ID", "nunique"),
    TOTAL_CHIPS=("PROD_QTY", "sum")
).reset_index()
monthly["TXNS_PER_CUSTOMER"] = monthly.N_TRANSACTIONS / monthly.N_CUSTOMERS
monthly["CHIPS_PER_CUSTOMER"] = monthly.TOTAL_CHIPS / monthly.N_CUSTOMERS
monthly["AVG_PRICE_PER_UNIT"] = monthly.TOT_SALES / monthly.TOTAL_CHIPS""",
            0.245,
        )
        sample = pd.read_csv(TABLE_DIR / "monthly_store_metrics.csv").head(8)
        rows = [["Store", "Month", "Sales", "Customers", "Txn/Cust", "Chips/Cust", "Avg Price"]]
        for _, row in sample.iterrows():
            rows.append(
                [
                    str(int(row["STORE_NBR"])),
                    str(int(row["YEARMONTH"])),
                    f"${row['TOT_SALES']:.1f}",
                    str(int(row["N_CUSTOMERS"])),
                    f"{row['TXNS_PER_CUSTOMER']:.2f}",
                    f"{row['CHIPS_PER_CUSTOMER']:.2f}",
                    f"${row['AVG_PRICE_PER_UNIT']:.2f}",
                ]
            )
        output_table(fig, rows, [0.06, 0.30, 0.88, 0.22], [0.09, 0.13, 0.15, 0.13, 0.14, 0.15, 0.15], 6.7)
        markdown_text(
            fig,
            0.23,
            "These metrics separate category value, customer reach, visit frequency, packet intensity, and average unit price.",
            9.0,
        )
        save_pdf_page(pdf, fig, page)
        page += 1

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        notebook_header(fig, "3. Control Store Selection Method", page)
        markdown_text(
            fig,
            0.90,
            "Only stores with all seven pre-trial months are eligible. Each candidate is scored on sales and customer similarity using Pearson correlation and standardized magnitude distance.",
            9.2,
        )
        code_box(
            fig,
            0.80,
            """def calculateCorrelation(trial, control, metric):
    return pretrial[trial][metric].corr(pretrial[control][metric])

def calculateMagnitudeDistance(trial, control, metric):
    distance = abs(trial_values - control_values)
    return mean(1 - standardize_across_candidates(distance))

combined_score = 0.5 * correlation_score + 0.5 * magnitude_score""",
            0.23,
        )
        rows = [["Trial", "Selected control", "Combined score", "Second-best control", "Score"]]
        for trial in TRIAL_STORES:
            top_two = rankings[trial].head(2)
            rows.append(
                [
                    str(trial),
                    str(int(top_two.iloc[0]["CONTROL_STORE"])),
                    f"{top_two.iloc[0]['COMBINED_SCORE']:.3f}",
                    str(int(top_two.iloc[1]["CONTROL_STORE"])),
                    f"{top_two.iloc[1]['COMBINED_SCORE']:.3f}",
                ]
            )
        output_table(fig, rows, [0.08, 0.33, 0.84, 0.16], [0.14, 0.22, 0.20, 0.25, 0.15], 7.5)
        markdown_text(
            fig,
            0.25,
            f"Selected pairs: Store 77 -> {controls[77]}, Store 86 -> {controls[86]}, and Store 88 -> {controls[88]}. The controls emerge from the ranking algorithm and are not hardcoded.",
            9.0,
        )
        save_pdf_page(pdf, fig, page)
        page += 1

        for trial in TRIAL_STORES:
            fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
            notebook_header(fig, f"4.{TRIAL_STORES.index(trial)+1} Control Validation: Store {trial}", page)
            top_five = rankings[trial].head(5)
            rows = [["Rank", "Control", "Sales corr.", "Customer corr.", "Magnitude", "Combined"]]
            for _, row in top_five.iterrows():
                rows.append(
                    [
                        str(int(row["RANK"])),
                        str(int(row["CONTROL_STORE"])),
                        f"{row['SALES_CORRELATION']:.3f}",
                        f"{row['CUSTOMER_CORRELATION']:.3f}",
                        f"{row['MAGNITUDE_SCORE']:.3f}",
                        f"{row['COMBINED_SCORE']:.3f}",
                    ]
                )
            output_table(fig, rows, [0.08, 0.73, 0.84, 0.14], [0.10, 0.14, 0.18, 0.20, 0.17, 0.17], 6.8)
            ax = fig.add_axes([0.07, 0.25, 0.86, 0.43])
            ax.imshow(plt.imread(VIS_DIR / f"control_validation_store_{trial}.png"))
            ax.axis("off")
            markdown_text(
                fig,
                0.19,
                f"Interpretation: Control Store {controls[trial]} provides the strongest balanced match for Store {trial}. Its pre-trial sales and customer patterns track the trial store more closely than the average of other stores.",
                8.8,
            )
            save_pdf_page(pdf, fig, page)
            page += 1

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        notebook_header(fig, "5. Trial Assessment and Statistical Testing", page)
        markdown_text(
            fig,
            0.90,
            "Control performance is scaled to the trial store's pre-trial level. Percentage differences are compared with pre-trial variation using a t-statistic and a 95% confidence threshold.",
            9.2,
        )
        code_box(
            fig,
            0.80,
            """scaling_factor = pretrial_trial.sum() / pretrial_control.sum()
scaled_control = control_metric * scaling_factor
pct_difference = (trial_metric - scaled_control) / scaled_control
std_dev = pretrial_pct_difference.std()
t_statistic = pct_difference / std_dev
critical_value = scipy.stats.t.ppf(0.95, df=6)
significant = t_statistic > critical_value""",
            0.23,
        )
        rows = [["Store", "Control", "Sales uplift", "Customer uplift", "Sales sig. months", "Customer sig. months"]]
        for _, row in comparative.iterrows():
            rows.append(
                [
                    str(int(row["TRIAL_STORE"])),
                    str(int(row["CONTROL_STORE"])),
                    f"{row['SALES_UPLIFT_PCT']:.1f}%",
                    f"{row['CUSTOMER_UPLIFT_PCT']:.1f}%",
                    row["SALES_SIGNIFICANT_MONTHS"],
                    row["CUSTOMER_SIGNIFICANT_MONTHS"],
                ]
            )
        output_table(fig, rows, [0.055, 0.34, 0.89, 0.16], [0.09, 0.10, 0.15, 0.16, 0.24, 0.24], 6.5)
        markdown_text(
            fig,
            0.25,
            "A month is marked significant when the trial result rises above the scaled control's 95% upper confidence bound.",
            9.0,
        )
        save_pdf_page(pdf, fig, page)
        page += 1

        for trial in TRIAL_STORES:
            for metric in METRICS:
                row = metric_summary.query("trial_store == @trial and metric == @metric").iloc[0]
                fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
                notebook_header(fig, f"6. Store {trial}: {METRIC_LABELS[metric]} Uplift", page)
                ax = fig.add_axes([0.06, 0.35, 0.88, 0.52])
                ax.imshow(plt.imread(VIS_DIR / f"store_{trial}_{metric.lower()}_uplift.png"))
                ax.axis("off")
                significant = row["significant_months"]
                interpretation = (
                    f"During February-April 2019, Store {trial} delivered "
                    f"{row['trial_period_uplift_pct'] * 100:+.1f}% {METRIC_LABELS[metric].lower()} uplift "
                    f"versus scaled Control Store {controls[trial]}. "
                    f"Significant positive months: {', '.join(map(str, significant)) if significant else 'none'}."
                )
                markdown_text(fig, 0.29, interpretation, 9.0, "bold")
                markdown_text(
                    fig,
                    0.22,
                    f"Scaling factor: {row['scaling_factor']:.3f}. Pre-trial standard deviation of percentage difference: {row['pretrial_std_pct_difference']:.3f}. 95% t-threshold: {row['critical_value_95pct']:.3f}.",
                    8.6,
                )
                save_pdf_page(pdf, fig, page)
                page += 1

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        notebook_header(fig, "7. Comparative Summary", page)
        rows = [["Trial", "Control", "Sales uplift", "Customer uplift", "Significant?", "Recommendation"]]
        for _, row in comparative.iterrows():
            rows.append(
                [
                    str(int(row["TRIAL_STORE"])),
                    str(int(row["CONTROL_STORE"])),
                    f"{row['SALES_UPLIFT_PCT']:.1f}%",
                    f"{row['CUSTOMER_UPLIFT_PCT']:.1f}%",
                    row["SIGNIFICANT"],
                    row["RECOMMENDATION"],
                ]
            )
        output_table(fig, rows, [0.05, 0.67, 0.90, 0.18], [0.09, 0.10, 0.15, 0.17, 0.13, 0.31], 6.3)
        strongest = comparative.sort_values("SALES_UPLIFT_PCT", ascending=False).iloc[0]
        weakest = comparative.sort_values("SALES_UPLIFT_PCT").iloc[0]
        markdown_text(
            fig,
            0.58,
            f"Most successful trial: Store {int(strongest['TRIAL_STORE'])}, with {strongest['SALES_UPLIFT_PCT']:.1f}% sales uplift and {strongest['CUSTOMER_UPLIFT_PCT']:.1f}% customer uplift.",
            9.3,
            "bold",
        )
        markdown_text(
            fig,
            0.49,
            f"Weakest trial: Store {int(weakest['TRIAL_STORE'])}, with {weakest['SALES_UPLIFT_PCT']:.1f}% sales uplift and {weakest['CUSTOMER_UPLIFT_PCT']:.1f}% customer uplift.",
            9.3,
            "bold",
        )
        markdown_text(
            fig,
            0.39,
            "The comparative decision considers both aggregate trial uplift and whether individual trial months exceed the confidence threshold.",
            9.0,
        )
        save_pdf_page(pdf, fig, page)
        page += 1

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        notebook_header(fig, "8. Business Recommendations for Julia", page)
        recommendations = []
        for _, row in comparative.iterrows():
            recommendations.append(
                f"Store {int(row['TRIAL_STORE'])}: {row['RECOMMENDATION']}. "
                f"Sales uplift was {row['SALES_UPLIFT_PCT']:.1f}% and customer uplift was {row['CUSTOMER_UPLIFT_PCT']:.1f}%."
        )
        y = 0.88
        for idx, recommendation in enumerate(recommendations, 1):
            fig.text(
                0.08,
                y,
                textwrap.fill(f"{idx}. {recommendation}", 88),
                fontsize=9.5,
                color=TEXT,
                va="top",
                weight="bold",
            )
            y -= 0.13
        fig.text(
            0.08,
            y - 0.01,
            textwrap.fill(
                "Rollout decision: proceed selectively where both sales and customer acquisition improved and confidence testing supports the result. Do not treat a positive aggregate uplift alone as proof of causality.",
                88,
            ),
            fontsize=10,
            color=TEXT,
            va="top",
            weight="bold",
        )
        markdown_text(
            fig,
            y - 0.16,
            "Likely uplift drivers include increased customer counts, higher visit frequency, and greater packet purchasing. Future rollout measurement should add gross margin, promotion exposure, stock availability, and store-level operational context.",
            9.2,
        )
        save_pdf_page(pdf, fig, page)


def build_notebook(
    profile: dict,
    controls: dict[int, int],
    comparative: pd.DataFrame,
) -> None:
    """Create an executable notebook with narrative, code, outputs, and charts."""
    nb = nbf.v4.new_notebook()
    nb["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3"},
    }
    cells = [
        nbf.v4.new_markdown_cell(
            """# Retail Purchase Behavior Analysis
## Part 2: Store Trial Performance & Uplift Analysis

This notebook extends Part 1 customer analytics. It evaluates trial stores **77, 86, and 88**, selects comparable control stores using pre-trial data, measures February-April 2019 uplift, tests statistical significance, and recommends whether the layout should be rolled out."""
        ),
        nbf.v4.new_markdown_cell(
            """## 1. Business Objective

Determine whether the trial layout improved total sales and customer counts beyond normal store-to-store variation. The analysis follows the Quantium Task 2 structure: data preparation, monthly metrics, control matching, visual validation, scaled-control testing, confidence bounds, and store-specific recommendations."""
        ),
        nbf.v4.new_code_cell(
            """from pathlib import Path
import json
import sys
import pandas as pd
from IPython.display import Image, display

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from Task2_Store_Trial_Analysis import (
    calculateCorrelation, calculateMagnitudeDistance, PRE_TRIAL_END, TRIAL_MONTHS
)
pd.set_option("display.max_columns", 50)"""
        ),
        nbf.v4.new_markdown_cell("## 2. Data Preparation and Validation"),
        nbf.v4.new_code_cell(
            """data = pd.read_csv(ROOT / "data" / "raw" / "QVI_data.csv")
display(data.head())
print("Shape:", data.shape)
print("Missing values:", data.isna().sum().sum())
print("Duplicate rows:", data.duplicated().sum())
display(data.dtypes.to_frame("dtype"))
data["DATE"] = pd.to_datetime(data["DATE"])
data["YEARMONTH"] = data["DATE"].dt.year * 100 + data["DATE"].dt.month
data = data.drop_duplicates()"""
        ),
        nbf.v4.new_markdown_cell(
            f"""The source contains **{profile['rows']:,} rows**, no missing values, and one exact duplicate. The date range is **{profile['date_min']} to {profile['date_max']}**."""
        ),
        nbf.v4.new_markdown_cell("## 3. Monthly Store Metrics"),
        nbf.v4.new_code_cell(
            """monthly = pd.read_csv(ROOT / "tables" / "task2" / "monthly_store_metrics.csv")
display(monthly.head(10))
print("Monthly store rows:", len(monthly))
print("Stores:", monthly.STORE_NBR.nunique())
print("Months:", monthly.YEARMONTH.nunique())"""
        ),
        nbf.v4.new_markdown_cell(
            """Metrics include total sales, unique customers, transactions per customer, chips per customer, and average price per unit. These distinguish customer acquisition, repeat visits, purchase intensity, and price effects."""
        ),
        nbf.v4.new_markdown_cell("## 4. Control Store Selection"),
        nbf.v4.new_code_cell(
            """# Reusable functions are implemented in Task2_Store_Trial_Analysis.py.
# Pearson correlation measures pattern similarity.
# Magnitude distance measures similarity in absolute performance levels.
controls = json.loads((ROOT / "tables" / "task2" / "task2_analysis_summary.json").read_text())["controls"]
controls"""
        ),
    ]
    for trial in TRIAL_STORES:
        cells.extend(
            [
                nbf.v4.new_markdown_cell(f"### Trial Store {trial}: Control Ranking"),
                nbf.v4.new_code_cell(
                    f"""ranking_{trial} = pd.read_csv(ROOT / "tables" / "task2" / "control_ranking_store_{trial}.csv")
display(ranking_{trial}.head(10))"""
                ),
                nbf.v4.new_code_cell(
                    f"""display(Image(filename=str(ROOT / "visualizations" / "task2" / "control_validation_store_{trial}.png"), width=900))"""
                ),
                nbf.v4.new_markdown_cell(
                    f"""**Interpretation:** Store **{controls[trial]}** is the strongest balanced control for Trial Store **{trial}**, based on equal weighting of correlation and magnitude similarity across sales and customer counts."""
                ),
            ]
        )
    cells.extend(
        [
            nbf.v4.new_markdown_cell("## 5. Trial Assessment and Statistical Significance"),
            nbf.v4.new_code_cell(
                """metric_summary = pd.read_csv(ROOT / "tables" / "task2" / "trial_metric_summary.csv")
display(metric_summary)"""
            ),
            nbf.v4.new_markdown_cell(
                """For each metric, the control store is scaled to the trial store's pre-trial level. Percentage differences are divided by the pre-trial standard deviation to create t-statistics. A trial month is significant when it exceeds the 95% confidence threshold."""
            ),
        ]
    )
    for trial in TRIAL_STORES:
        row = comparative.loc[comparative["TRIAL_STORE"].eq(trial)].iloc[0]
        cells.extend(
            [
                nbf.v4.new_markdown_cell(f"## 6. Store {trial} Analysis"),
                nbf.v4.new_code_cell(
                    f"""sales_{trial} = pd.read_csv(ROOT / "tables" / "task2" / "trial_{trial}_tot_sales_assessment.csv")
customers_{trial} = pd.read_csv(ROOT / "tables" / "task2" / "trial_{trial}_n_customers_assessment.csv")
display(sales_{trial}[sales_{trial}.YEARMONTH.isin(TRIAL_MONTHS)])
display(customers_{trial}[customers_{trial}.YEARMONTH.isin(TRIAL_MONTHS)])"""
                ),
                nbf.v4.new_code_cell(
                    f"""display(Image(filename=str(ROOT / "visualizations" / "task2" / "store_{trial}_tot_sales_uplift.png"), width=900))
display(Image(filename=str(ROOT / "visualizations" / "task2" / "store_{trial}_n_customers_uplift.png"), width=900))"""
                ),
                nbf.v4.new_markdown_cell(
                    f"""**Result:** Sales uplift was **{row['SALES_UPLIFT_PCT']:.1f}%** and customer uplift was **{row['CUSTOMER_UPLIFT_PCT']:.1f}%**.  
**Recommendation:** {row['RECOMMENDATION']}."""
                ),
            ]
        )
    cells.extend(
        [
            nbf.v4.new_markdown_cell("## 7. Comparative Summary"),
            nbf.v4.new_code_cell(
                """summary = pd.read_csv(ROOT / "tables" / "task2" / "comparative_trial_summary.csv")
display(summary)"""
            ),
            nbf.v4.new_markdown_cell(
                """## 8. Business Recommendations

- Roll out selectively where both sales and customer uplift are positive and trial months exceed confidence bounds.
- Retain successful trial layouts and monitor performance after rollout.
- Extend or redesign inconclusive trials rather than assuming that positive aggregate uplift is causal.
- Add margin, promotion exposure, stock availability, and operational context to future evaluation.
- Use customer-count uplift to distinguish genuine acquisition from higher spending by existing shoppers."""
            ),
        ]
    )
    nb["cells"] = cells
    nbf.write(nb, NOTEBOOK_PATH)


def write_readme(
    controls: dict[int, int],
    comparative: pd.DataFrame,
) -> None:
    rows = "\n".join(
        f"| {int(row.TRIAL_STORE)} | {int(row.CONTROL_STORE)} | {row.SALES_UPLIFT_PCT:.1f}% | "
        f"{row.CUSTOMER_UPLIFT_PCT:.1f}% | {row.SIGNIFICANT} | {row.RECOMMENDATION} |"
        for row in comparative.itertuples()
    )
    text = f"""# Retail Purchase Behavior Analysis - Part 2

## Store Trial Performance & Uplift Analysis

This is Part 2 of the existing Quantium retail analytics project. Part 1 analyzed customer purchasing behavior; Part 2 evaluates whether trial-store layouts should be rolled out.

## Business Objective

Select appropriate controls for stores 77, 86, and 88, quantify February-April 2019 uplift, test whether results exceed pre-trial variation, and recommend rollout actions.

## Methodology

1. Validated `QVI_data.csv` and created `YEARMONTH`.
2. Calculated monthly sales, customers, transactions per customer, chips per customer, and average price per unit.
3. Restricted control candidates to stores with all seven pre-trial months.
4. Ranked controls using Pearson correlation and normalized magnitude distance across sales and customers.
5. Applied equal 0.5 correlation and 0.5 magnitude weights.
6. Scaled controls to trial-store pre-trial levels.
7. Calculated percentage differences, t-statistics, and 95% confidence bounds.

## Selected Controls

- Store 77: Control Store {controls[77]}
- Store 86: Control Store {controls[86]}
- Store 88: Control Store {controls[88]}

## Comparative Results

| Trial Store | Control Store | Sales Uplift | Customer Uplift | Significant? | Recommendation |
|---:|---:|---:|---:|---|---|
{rows}

## Deliverables

- `Task2_Store_Trial_Analysis.ipynb`
- `Task2_Store_Trial_Analysis.py`
- `Task2_Report.pdf`
- `visualizations/task2/`
- `tables/task2/`
- `README_Task2.md`

## Technologies

Python, pandas, NumPy, Matplotlib, Seaborn, SciPy, OpenPyXL, Jupyter, and nbformat.

## Reproduce

```bash
python Task2_Store_Trial_Analysis.py
```

The command rebuilds all Task 2 tables, figures, notebook, report, and summary files without changing Part 1 outputs.
"""
    README_PATH.write_text(text, encoding="utf-8")


def main() -> dict:
    setup_directories()
    data, profile = load_and_validate_data()
    monthly = build_monthly_store_metrics(data)
    controls, rankings = select_controls(monthly)
    details, metric_summary = assess_all_trials(monthly, controls)
    make_validation_charts(monthly, controls)
    make_uplift_charts(details, controls)
    comparative = build_comparative_summary(controls, rankings, metric_summary)
    summary = write_analysis_summary(profile, controls, rankings, metric_summary, comparative)
    build_notebook(profile, controls, comparative)
    generate_notebook_style_pdf(profile, controls, rankings, metric_summary, comparative)
    write_readme(controls, comparative)
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    main()
