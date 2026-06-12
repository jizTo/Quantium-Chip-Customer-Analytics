"""Generate the polished Quantium Task 1 business report."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages


ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "cleaned"
VIS_DIR = ROOT / "visualizations"
REPORT_DIR = ROOT / "reports"
PAGE_DIR = REPORT_DIR / "report_pages"
REPORT_PATH = REPORT_DIR / "Quantium_Task1_Report.pdf"

NAVY = "#16324F"
BLUE = "#2A6F97"
LIGHT_BLUE = "#EEF5F9"
ORANGE = "#E76F51"
TEXT = "#263238"
MUTED = "#526777"
GRID = "#D9E3EA"


def money(value: float) -> str:
    return f"${value:,.0f}"


def wrapped(
    fig: plt.Figure,
    x: float,
    y: float,
    text: str,
    width: int = 90,
    size: float = 9.0,
    color: str = TEXT,
    weight: str = "normal",
) -> None:
    fig.text(
        x,
        y,
        textwrap.fill(text, width),
        fontsize=size,
        color=color,
        weight=weight,
        va="top",
    )


def header(fig: plt.Figure, title: str, subtitle: str) -> None:
    fig.text(0.07, 0.945, title, fontsize=21, weight="bold", color=NAVY)
    fig.text(0.07, 0.912, subtitle, fontsize=9.5, color=MUTED)
    fig.add_artist(plt.Line2D([0.07, 0.93], [0.895, 0.895], color=BLUE, lw=2))


def footer(fig: plt.Figure, page: int) -> None:
    fig.add_artist(plt.Line2D([0.07, 0.93], [0.045, 0.045], color=GRID, lw=0.8))
    fig.text(0.07, 0.022, "Quantium | Chip Customer Analytics", fontsize=7.5, color=MUTED)
    fig.text(0.93, 0.022, str(page), fontsize=8, color=MUTED, ha="right")


def section(fig: plt.Figure, x: float, y: float, label: str) -> None:
    fig.text(x, y, label.upper(), fontsize=8.5, color=BLUE, weight="bold")


def save_page(pdf: PdfPages, fig: plt.Figure, page: int) -> None:
    footer(fig, page)
    pdf.savefig(fig)
    fig.savefig(PAGE_DIR / f"page_{page:02d}.png", dpi=130, facecolor="white")
    plt.close(fig)


def table(
    fig: plt.Figure,
    rows: list[list[str]],
    position: list[float],
    widths: list[float],
    size: float = 8.0,
    scale: float = 1.6,
) -> None:
    ax = fig.add_axes(position)
    ax.axis("off")
    obj = ax.table(cellText=rows, cellLoc="left", loc="center", colWidths=widths)
    obj.auto_set_font_size(False)
    obj.set_fontsize(size)
    obj.scale(1, scale)
    for (row, _), cell in obj.get_celld().items():
        cell.set_edgecolor(GRID)
        cell.set_linewidth(0.6)
        if row == 0:
            cell.set_facecolor(NAVY)
            cell.set_text_props(color="white", weight="bold")
        elif row % 2 == 0:
            cell.set_facecolor("#F5F8FA")


def figure(
    fig: plt.Figure,
    path: Path,
    position: list[float],
    caption: str,
    caption_y: float,
) -> None:
    ax = fig.add_axes(position)
    ax.imshow(plt.imread(path))
    ax.axis("off")
    fig.text(position[0], caption_y, caption, fontsize=7.7, color=MUTED, style="italic")


def insight(
    fig: plt.Figure,
    y: float,
    title: str,
    evidence: str,
    impact: str,
    height: float = 0.14,
) -> None:
    fig.add_artist(plt.Rectangle((0.07, y - height), 0.86, height, color="#F3F7FA"))
    fig.add_artist(plt.Rectangle((0.07, y - height), 0.012, height, color=ORANGE))
    fig.text(0.10, y - 0.022, title, fontsize=10.2, color=NAVY, weight="bold", va="top")
    wrapped(fig, 0.10, y - 0.052, f"Evidence: {evidence}", width=87, size=8.4)
    wrapped(fig, 0.10, y - 0.090, f"Business impact: {impact}", width=87, size=8.4, color=MUTED)


def load_data() -> dict:
    return {
        "summary": json.loads((REPORT_DIR / "analysis_summary.json").read_text(encoding="utf-8")),
        "profile": json.loads((CLEAN_DIR / "raw_data_profile.json").read_text(encoding="utf-8")),
        "segment": pd.read_csv(CLEAN_DIR / "segment_metrics.csv"),
        "lifestage": pd.read_csv(CLEAN_DIR / "lifestage_metrics.csv"),
        "premium": pd.read_csv(CLEAN_DIR / "premium_customer_metrics.csv"),
        "brand": pd.read_csv(CLEAN_DIR / "brand_metrics.csv"),
        "pack": pd.read_csv(CLEAN_DIR / "pack_size_metrics.csv"),
        "opportunity": pd.read_csv(CLEAN_DIR / "growth_opportunities.csv"),
        "premium_brand": pd.read_csv(CLEAN_DIR / "premium_brand_preferences.csv"),
    }


def generate_report() -> Path:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    PAGE_DIR.mkdir(parents=True, exist_ok=True)
    for old_page in PAGE_DIR.glob("page_*.png"):
        old_page.unlink()

    data = load_data()
    summary = data["summary"]
    profile = data["profile"]
    segment = data["segment"]
    lifestage = data["lifestage"]
    premium = data["premium"]
    brand = data["brand"]
    pack = data["pack"]
    opportunity = data["opportunity"]
    premium_brand = data["premium_brand"]
    audit = summary["cleaning_audit"]
    tests = summary["statistical_tests"]

    top = segment.iloc[0]
    second = segment.iloc[1]
    largest = segment.sort_values("CUSTOMERS", ascending=False).iloc[0]
    life_leader = lifestage.iloc[0]
    tier_leader = premium.iloc[0]
    material_growth = opportunity.loc[opportunity["TOTAL_SALES"] > 100000].iloc[0]
    top_three_brand_share = brand.head(3)["SALES_CONTRIBUTION_PCT"].sum()
    top_two_pack_share = pack.head(2)["SALES_CONTRIBUTION_PCT"].sum()
    average_transaction = summary["total_sales"] / summary["total_transactions"]

    with PdfPages(REPORT_PATH) as pdf:
        # 1. Title page
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        fig.add_artist(plt.Rectangle((0, 0.70), 1, 0.30, color=NAVY))
        fig.add_artist(plt.Rectangle((0, 0.68), 1, 0.02, color=ORANGE))
        fig.text(0.08, 0.90, "QUANTIUM", fontsize=15, color="#89C2D9", weight="bold")
        fig.text(0.08, 0.82, "Chip Customer Analytics", fontsize=29, color="white", weight="bold")
        fig.text(0.08, 0.765, "Task 1 | Data Preparation and Customer Analytics", fontsize=13, color="white")
        fig.text(0.08, 0.61, "Prepared for Julia, Category Manager", fontsize=15, color=NAVY, weight="bold")
        wrapped(
            fig,
            0.08,
            0.555,
            "A retail analytics assessment of customer purchasing behavior in the Chips category, translating transaction data into customer, brand, pack-size, and growth recommendations.",
            width=72,
            size=13,
        )
        section(fig, 0.08, 0.38, "Analysis period")
        fig.text(0.08, 0.345, f"{audit['date_min']} to {audit['date_max']}", fontsize=13, color=NAVY)
        section(fig, 0.08, 0.285, "Data coverage")
        fig.text(
            0.08,
            0.25,
            f"{summary['total_transactions']:,} transactions | {summary['total_customers']:,} customers | {money(summary['total_sales'])} sales",
            fontsize=12,
            color=NAVY,
        )
        fig.text(0.08, 0.10, "Business Analytics Portfolio Report", fontsize=10, color=MUTED)
        save_page(pdf, fig, 1)

        # 2. Executive summary and objective
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Executive Summary", "Clear priorities emerge across segments, brands, and pack sizes.")
        cards = [
            ("TOTAL CHIP SALES", money(summary["total_sales"])),
            ("ACTIVE CUSTOMERS", f"{summary['total_customers']:,}"),
            ("TRANSACTIONS", f"{summary['total_transactions']:,}"),
            ("PACKETS SOLD", f"{summary['total_packets']:,}"),
        ]
        for idx, (label, value) in enumerate(cards):
            x = 0.07 + (idx % 2) * 0.45
            y = 0.79 - (idx // 2) * 0.115
            fig.add_artist(plt.Rectangle((x, y), 0.40, 0.085, color=LIGHT_BLUE))
            fig.text(x + 0.02, y + 0.057, label, fontsize=8.3, color=MUTED, weight="bold")
            fig.text(x + 0.02, y + 0.018, value, fontsize=18, color=NAVY, weight="bold")
        section(fig, 0.07, 0.59, "Business objective")
        wrapped(
            fig,
            0.07,
            0.56,
            "Identify which customers drive chip-category performance, determine the brand and pack-size preferences behind their value, and recommend actions for targeting, shelf placement, and promotions.",
            width=96,
            size=9.8,
        )
        insight(
            fig,
            0.47,
            f"Highest-value segment: {top['SEGMENT']}",
            f"{money(top['TOTAL_SALES'])} sales, {top['SALES_CONTRIBUTION_PCT']:.1f}% category share, and {top['PURCHASE_FREQUENCY']:.2f} transactions per customer.",
            "Defend this value pool with family-oriented stock-up messaging and loyalty activity.",
            0.125,
        )
        insight(
            fig,
            0.33,
            "Category leadership is concentrated",
            f"Kettle contributes {brand.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}% of sales; 175g contributes {pack.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}%.",
            "Protect availability and visibility for proven category leaders.",
            0.125,
        )
        insight(
            fig,
            0.19,
            "Value is driven by repeat volume, not premium pricing",
            f"The top segment buys {tests['quantity']['top_mean']:.3f} packets per transaction but pays ${tests['price_per_unit']['top_mean']:.2f} per packet.",
            "Reward frequency and stock-up behavior rather than relying on premium-price positioning.",
            0.125,
        )
        save_page(pdf, fig, 2)

        # 3. Dataset, cleaning, and feature engineering
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Data Preparation", "Dataset overview, quality controls, and analytical feature design.")
        section(fig, 0.07, 0.855, "Dataset overview")
        dataset_rows = [
            ["Dataset", "Rows", "Columns", "Role", "Missing"],
            ["Transactions", f"{profile['transactions']['rows']:,}", "8", "Product-level purchases", "0"],
            ["Customer behavior", f"{profile['customers']['rows']:,}", "3", "Life stage and value tier", "0"],
        ]
        table(fig, dataset_rows, [0.07, 0.705, 0.86, 0.13], [0.22, 0.12, 0.10, 0.40, 0.10], 8.1)
        section(fig, 0.07, 0.67, "Data cleaning and preparation")
        cleaning_rows = [
            ["Issue", "Action", "Rows", "Reason"],
            ["Excel serial dates", "Converted to datetime", "All", "Time-based analysis"],
            ["Exact duplicate", "Removed", str(audit["exact_duplicates_removed"]), "Prevent double counting"],
            ["Commercial purchase", "Removed card 226000", str(audit["commercial_rows_removed"]), "Household behavior only"],
            ["Salsa products", "Excluded", f"{audit['salsa_rows_removed']:,}", "Consistent chip scope"],
            ["Customer labels", "Validated", "0 invalid", "Reliable segmentation"],
        ]
        table(fig, cleaning_rows, [0.07, 0.385, 0.86, 0.255], [0.22, 0.23, 0.12, 0.36], 7.7)
        section(fig, 0.07, 0.34, "Feature engineering")
        feature_rows = [
            ["Feature", "Business use"],
            ["PACK_SIZE", "Evaluates formats and shelf-space priorities."],
            ["BRAND_STANDARDIZED", "Consolidates aliases for accurate brand contribution."],
            ["PRICE_PER_UNIT", "Separates quantity from price paid."],
            ["CUSTOMER_TOTAL_SPEND", "Measures annual customer value."],
            ["CUSTOMER_TOTAL_PACKETS", "Measures category volume."],
            ["CUSTOMER_TRANSACTION_COUNT", "Measures purchase frequency."],
        ]
        table(fig, feature_rows, [0.07, 0.095, 0.86, 0.225], [0.29, 0.66], 7.7)
        fig.text(
            0.07,
            0.062,
            f"Final analytical dataset: {audit['transaction_rows_final']:,} chip line items, fully matched to customer segments.",
            fontsize=8.3,
            color=MUTED,
            weight="bold",
        )
        save_page(pdf, fig, 3)

        # 4. Exploratory data analysis
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Exploratory Data Analysis", "Overall performance and the customer groups shaping category demand.")
        rows = [
            ["Metric", "Result", "Interpretation"],
            ["Total sales", money(summary["total_sales"]), "Annual category value"],
            ["Average transaction value", f"${average_transaction:.2f}", "Typical value per transaction"],
            ["Leading life stage", life_leader["LIFESTAGE"].title(), f"{money(life_leader['TOTAL_SALES'])} sales"],
            ["Leading value tier", tier_leader["PREMIUM_CUSTOMER"], f"{money(tier_leader['TOTAL_SALES'])} sales"],
        ]
        table(fig, rows, [0.07, 0.73, 0.86, 0.14], [0.25, 0.25, 0.44], 7.9)
        figure(
            fig,
            VIS_DIR / "01_total_sales_by_segment.png",
            [0.07, 0.31, 0.86, 0.39],
            "Figure 1. Total chip sales by combined life-stage and premium-customer segment.",
            0.295,
        )
        insight(
            fig,
            0.265,
            f"Finding: {top['SEGMENT']} is the largest sales pool",
            f"{money(top['TOTAL_SALES'])} sales, {int(top['CUSTOMERS']):,} customers, and {top['SALES_CONTRIBUTION_PCT']:.1f}% category share.",
            "Allocate the first wave of targeted retention and stock-up activity to this segment.",
            0.17,
        )
        save_page(pdf, fig, 4)

        # 5. Customer segmentation analysis
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Customer Segmentation Analysis", "Scale and frequency explain why different customer groups matter.")
        figure(
            fig,
            VIS_DIR / "02_customer_count_by_segment.png",
            [0.07, 0.535, 0.86, 0.335],
            "Figure 2. Unique customers by segment; scale identifies the broadest addressable audiences.",
            0.52,
        )
        figure(
            fig,
            VIS_DIR / "05_purchase_frequency_by_segment.png",
            [0.07, 0.16, 0.86, 0.315],
            "Figure 3. Transactions per customer; frequency identifies habitual category buyers.",
            0.145,
        )
        wrapped(
            fig,
            0.07,
            0.105,
            f"Finding: {largest['SEGMENT']} is the largest audience with {int(largest['CUSTOMERS']):,} customers, while {top['SEGMENT']} purchases more frequently at {top['PURCHASE_FREQUENCY']:.2f} transactions per customer. Business impact: use the former for reach and acquisition, and the latter for retention and stock-up programs.",
            width=98,
            size=8.6,
        )
        save_page(pdf, fig, 5)

        # 6. Brand analysis
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Brand Analysis", "Brand contribution is concentrated and consistent across value tiers.")
        figure(
            fig,
            VIS_DIR / "06_top_brands.png",
            [0.07, 0.52, 0.86, 0.35],
            "Figure 4. Top chip brands ranked by total sales.",
            0.505,
        )
        brand_rows = [["Brand", "Sales", "Share"]]
        for _, row in brand.head(5).iterrows():
            brand_rows.append(
                [row["BRAND_STANDARDIZED"].title(), money(row["TOTAL_SALES"]), f"{row['SALES_CONTRIBUTION_PCT']:.1f}%"]
            )
        table(fig, brand_rows, [0.07, 0.265, 0.50, 0.205], [0.43, 0.31, 0.22], 7.9)
        fig.text(0.62, 0.44, "Tier consistency", fontsize=10, color=NAVY, weight="bold")
        wrapped(
            fig,
            0.62,
            0.405,
            "Kettle ranks first in Budget, Mainstream, and Premium tiers, contributing approximately 21%-22% within each tier.",
            width=36,
            size=8.4,
        )
        insight(
            fig,
            0.245,
            "Finding: Kettle is the clear category leader",
            f"{money(brand.iloc[0]['TOTAL_SALES'])} sales and {brand.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}% share; the top three brands contribute {top_three_brand_share:.1f}%.",
            "Prioritize Kettle visibility and availability, with Doritos and Smiths as core alternatives.",
            0.16,
        )
        save_page(pdf, fig, 6)

        # 7. Pack size analysis
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Pack Size Analysis", "Core mid-size packs dominate value and should anchor the range.")
        figure(
            fig,
            VIS_DIR / "08_pack_size_distribution.png",
            [0.07, 0.53, 0.86, 0.34],
            "Figure 5. Packet volume by pack size.",
            0.515,
        )
        pack_rows = [["Pack size", "Sales", "Share", "Packets"]]
        for _, row in pack.head(6).iterrows():
            pack_rows.append(
                [
                    f"{int(row['PACK_SIZE'])}g",
                    money(row["TOTAL_SALES"]),
                    f"{row['SALES_CONTRIBUTION_PCT']:.1f}%",
                    f"{int(row['PACKETS']):,}",
                ]
            )
        table(fig, pack_rows, [0.07, 0.235, 0.60, 0.235], [0.23, 0.27, 0.22, 0.23], 7.7)
        insight(
            fig,
            0.215,
            "Finding: 175g and 150g are the category anchors",
            f"175g contributes {pack.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}% and 150g contributes {pack.iloc[1]['SALES_CONTRIBUTION_PCT']:.1f}%; together they deliver {top_two_pack_share:.1f}% of sales.",
            "Protect facings and replenishment; use larger packs for stock-up and smaller packs for trial.",
            0.15,
        )
        save_page(pdf, fig, 7)

        # 8. Key findings and statistical validation
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Key Findings and Validation", "Commercial conclusions supported by descriptive and statistical evidence.")
        finding_rows = [
            ["Finding", "Supporting number", "Business impact"],
            ["Top value segment", f"{top['SEGMENT']}: {money(top['TOTAL_SALES'])}", "Retention priority"],
            ["Largest audience", f"{largest['SEGMENT']}: {int(largest['CUSTOMERS']):,}", "Acquisition pool"],
            ["Top brand", f"Kettle: {brand.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}% share", "Lead visibility"],
            ["Top pack size", f"175g: {pack.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}% share", "Protect availability"],
        ]
        table(fig, finding_rows, [0.07, 0.64, 0.86, 0.215], [0.24, 0.42, 0.28], 7.5)
        section(fig, 0.07, 0.60, "Statistical validation")
        test_rows = [
            ["Measure", "Top segment", "Rest", "Difference", "p-value"],
            [
                "Packets / transaction",
                f"{tests['quantity']['top_mean']:.3f}",
                f"{tests['quantity']['rest_mean']:.3f}",
                f"{tests['quantity']['difference']:+.3f}",
                f"{tests['quantity']['p_value']:.2e}",
            ],
            [
                "Price / packet",
                f"${tests['price_per_unit']['top_mean']:.2f}",
                f"${tests['price_per_unit']['rest_mean']:.2f}",
                f"${tests['price_per_unit']['difference']:+.2f}",
                f"{tests['price_per_unit']['p_value']:.2e}",
            ],
        ]
        table(fig, test_rows, [0.07, 0.43, 0.86, 0.145], [0.28, 0.17, 0.15, 0.17, 0.18], 7.7)
        insight(
            fig,
            0.39,
            "Finding: the top segment buys slightly more, but at a lower price",
            f"Quantity is +{tests['quantity']['difference']:.3f} packets and price is ${abs(tests['price_per_unit']['difference']):.2f} lower per packet; both p-values are below 0.05.",
            "Its value comes from repeat volume rather than premium pricing. Commercial effect size matters more than significance alone.",
            0.19,
        )
        section(fig, 0.07, 0.16, "Method note")
        wrapped(
            fig,
            0.07,
            0.13,
            "Welch's independent-samples t-test was used because it does not assume equal variances or equal sample sizes. Tests compare transaction-level quantity and price after category and outlier cleaning.",
            width=98,
            size=8.6,
        )
        save_page(pdf, fig, 8)

        # 9. Recommendations and conclusion
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Strategic Recommendations", "Actions for Julia linked directly to the evidence.")
        recommendations = [
            (
                "1. Target the highest-value household segment",
                f"Prioritize {top['SEGMENT']}, worth {money(top['TOTAL_SALES'])} and {top['SALES_CONTRIBUTION_PCT']:.1f}% of sales. Use family, sharing, and stock-up messages aligned to its {top['PURCHASE_FREQUENCY']:.2f} annual transactions per customer.",
            ),
            (
                "2. Use the largest audience for scalable reach",
                f"{largest['SEGMENT']} contains {int(largest['CUSTOMERS']):,} customers and generates {money(largest['TOTAL_SALES'])}. Use digital and impulse campaigns to improve conversion without blanket discounting.",
            ),
            (
                "3. Give Kettle lead shelf visibility",
                f"Kettle contributes {brand.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}% of sales and leads every value tier. Maintain eye-level placement, availability, and adjacent Doritos/Smiths facings.",
            ),
            (
                "4. Anchor assortment around 175g and 150g",
                f"These two sizes contribute {top_two_pack_share:.1f}% of sales. Protect facings and replenishment; use larger packs for stock-up and smaller packs for trial.",
            ),
            (
                "5. Run controlled promotional tests",
                "Test segment-specific brand and pack-size bundles. Measure incremental packets, gross margin, repeat rate, and cannibalization rather than sales uplift alone.",
            ),
            (
                "6. Validate growth before structural changes",
                f"{material_growth['SEGMENT']} grew {material_growth['GROWTH_PCT']:+.1f}% from first to last month among material segments. Confirm with a longer time series before changing permanent shelf space.",
            ),
        ]
        y = 0.83
        for title, body in recommendations:
            fig.text(0.08, y, title, fontsize=10.3, color=NAVY, weight="bold")
            wrapped(fig, 0.08, y - 0.029, body, width=95, size=8.4)
            y -= 0.113
        fig.add_artist(plt.Rectangle((0.07, 0.075), 0.86, 0.105, color=NAVY))
        fig.text(0.09, 0.145, "CONCLUSION", fontsize=8.5, color="#89C2D9", weight="bold")
        wrapped(
            fig,
            0.09,
            0.12,
            "Focus investment where customer scale, repeat frequency, brand leadership, and core pack sizes align. Test growth ideas with controlled measurement before committing long-term resources.",
            width=88,
            size=9.0,
            color="white",
        )
        save_page(pdf, fig, 9)

        # 10. Appendix
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        header(fig, "Appendix", "Technical environment and portfolio deliverables.")
        section(fig, 0.07, 0.84, "Tools and Python libraries")
        tool_rows = [
            ["Tool / library", "Use"],
            ["Python", "End-to-end analytics and reporting workflow"],
            ["pandas / NumPy", "Preparation, aggregation, and feature engineering"],
            ["Matplotlib / Seaborn", "Business charts and PDF page design"],
            ["SciPy", "Welch t-tests"],
            ["OpenPyXL", "Excel ingestion"],
            ["Jupyter / nbformat", "Portfolio notebook"],
        ]
        table(fig, tool_rows, [0.07, 0.54, 0.86, 0.27], [0.29, 0.66], 7.9)
        section(fig, 0.07, 0.49, "Files generated")
        file_rows = [
            ["Artifact", "Location"],
            ["Final business report", "reports/Quantium_Task1_Report.pdf"],
            ["Portfolio notebook", "notebooks/customer_analytics.ipynb"],
            ["Final analytical dataset", "data/cleaned/merged_dataset.csv"],
            ["Cleaned source tables", "data/cleaned/*_cleaned.csv"],
            ["Analysis metric tables", "data/cleaned/*_metrics.csv"],
            ["Ten PNG visualizations", "visualizations/"],
            ["Reproducible pipeline", "src/analysis.py"],
            ["Portfolio documentation", "README.md"],
        ]
        table(fig, file_rows, [0.07, 0.17, 0.86, 0.29], [0.35, 0.60], 7.6)
        section(fig, 0.07, 0.13, "Scope note")
        wrapped(
            fig,
            0.07,
            0.105,
            "Recommendations are based on observed transaction behavior. Margin, promotion history, store availability, and a longer time series should be incorporated before production rollout.",
            width=98,
            size=8.5,
        )
        save_page(pdf, fig, 10)

    print(f"Created {REPORT_PATH}")
    return REPORT_PATH


if __name__ == "__main__":
    generate_report()
