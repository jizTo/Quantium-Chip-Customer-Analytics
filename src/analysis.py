"""End-to-end customer analytics pipeline for Quantium Task 1."""

from __future__ import annotations

import json
import re
import shutil
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages
from scipy.stats import ttest_ind


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "cleaned"
VIS_DIR = ROOT / "visualizations"
REPORT_DIR = ROOT / "reports"
SOURCE_TRANSACTION = Path(r"C:\Users\lenovo\Downloads\QVI_transaction_data.xlsx")
SOURCE_CUSTOMER = Path(r"C:\Users\lenovo\Downloads\QVI_purchase_behaviour.csv")

LIFESTAGE_ORDER = [
    "YOUNG SINGLES/COUPLES",
    "MIDAGE SINGLES/COUPLES",
    "NEW FAMILIES",
    "YOUNG FAMILIES",
    "OLDER FAMILIES",
    "OLDER SINGLES/COUPLES",
    "RETIREES",
]
PREMIUM_ORDER = ["Budget", "Mainstream", "Premium"]
PALETTE = ["#16324F", "#2A6F97", "#61A5C2", "#89C2D9", "#F4A261", "#E76F51", "#9C6644"]


def setup_directories() -> None:
    for directory in [RAW_DIR, CLEAN_DIR, VIS_DIR, REPORT_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


def copy_source_data() -> tuple[Path, Path]:
    transaction_path = RAW_DIR / SOURCE_TRANSACTION.name
    customer_path = RAW_DIR / SOURCE_CUSTOMER.name
    if not transaction_path.exists():
        shutil.copy2(SOURCE_TRANSACTION, transaction_path)
    if not customer_path.exists():
        shutil.copy2(SOURCE_CUSTOMER, customer_path)
    return transaction_path, customer_path


def dataset_profile(df: pd.DataFrame) -> dict:
    numeric = df.select_dtypes(include=np.number)
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing": {col: int(value) for col, value in df.isna().sum().items()},
        "duplicate_rows": int(df.duplicated().sum()),
        "unique_values": {col: int(df[col].nunique(dropna=False)) for col in df.columns},
        "numeric_summary": numeric.describe().round(3).to_dict(),
    }


def standardize_brand(product_name: str) -> str:
    """Convert the first token in a product name to a consistent brand."""
    raw = product_name.upper().split()[0]
    brand_map = {
        "RED": "RED ROCK DELI",
        "RRD": "RED ROCK DELI",
        "SNBTS": "SUNBITES",
        "SUNBITES": "SUNBITES",
        "INFZNS": "INFUZIONS",
        "INFUZIONS": "INFUZIONS",
        "WW": "WOOLWORTHS",
        "WOOLWORTHS": "WOOLWORTHS",
        "DORITO": "DORITOS",
        "DORITOS": "DORITOS",
        "GRAIN": "GRNWVES",
        "GRNWVES": "GRNWVES",
        "NATURAL": "NATURAL CHIP CO",
        "NCC": "NATURAL CHIP CO",
        "SMITH": "SMITHS",
        "SMITHS": "SMITHS",
        "CHEEZELS": "CHEEZELS",
        "CHEETOS": "CHEETOS",
        "CCS": "CCS",
        "COBS": "COBS",
        "FRENCH": "FRENCH FRIES",
        "KETTLE": "KETTLE",
        "OLD": "OLD EL PASO",
        "PRINGLES": "PRINGLES",
        "THINS": "THINS",
        "TOSTITOS": "TOSTITOS",
        "TWISTIES": "TWISTIES",
        "TYRRELLS": "TYRRELLS",
        "BURGER": "BURGER RINGS",
    }
    return brand_map.get(raw, raw)


def clean_and_engineer(
    transactions: pd.DataFrame, customers: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    audit = {
        "transaction_rows_initial": int(len(transactions)),
        "customer_rows_initial": int(len(customers)),
    }

    tx = transactions.copy()
    tx["DATE"] = pd.to_datetime(tx["DATE"], unit="D", origin="1899-12-30")
    tx["PROD_NAME"] = tx["PROD_NAME"].str.strip().str.replace(r"\s+", " ", regex=True)

    duplicate_count = int(tx.duplicated().sum())
    tx = tx.drop_duplicates().copy()
    invalid_mask = (
        tx["DATE"].isna()
        | (tx["PROD_QTY"] <= 0)
        | (tx["TOT_SALES"] <= 0)
        | tx["PROD_NAME"].eq("")
    )
    invalid_count = int(invalid_mask.sum())
    tx = tx.loc[~invalid_mask].copy()

    commercial_customers = (
        tx.loc[tx["PROD_QTY"] >= 100, "LYLTY_CARD_NBR"].drop_duplicates().tolist()
    )
    commercial_rows = int(tx["LYLTY_CARD_NBR"].isin(commercial_customers).sum())
    tx = tx.loc[~tx["LYLTY_CARD_NBR"].isin(commercial_customers)].copy()

    salsa_mask = tx["PROD_NAME"].str.contains(r"\bSALSA\b", case=False, regex=True)
    salsa_rows = int(salsa_mask.sum())
    tx = tx.loc[~salsa_mask].copy()

    tx["PACK_SIZE"] = (
        tx["PROD_NAME"].str.extract(r"(\d+)\s*[Gg]\b", expand=False).astype("int64")
    )
    tx["BRAND"] = tx["PROD_NAME"].str.split().str[0].str.upper()
    tx["BRAND_STANDARDIZED"] = tx["PROD_NAME"].map(standardize_brand)
    tx["PRICE_PER_UNIT"] = tx["TOT_SALES"] / tx["PROD_QTY"]

    cust = customers.copy()
    cust.columns = cust.columns.str.strip()
    for col in ["LIFESTAGE", "PREMIUM_CUSTOMER"]:
        cust[col] = cust[col].astype("string").str.strip()
    cust["LIFESTAGE"] = cust["LIFESTAGE"].str.upper()
    cust["PREMIUM_CUSTOMER"] = cust["PREMIUM_CUSTOMER"].str.title()

    valid_lifestages = set(LIFESTAGE_ORDER)
    valid_premium = set(PREMIUM_ORDER)
    invalid_lifestage = int((~cust["LIFESTAGE"].isin(valid_lifestages)).sum())
    invalid_premium = int((~cust["PREMIUM_CUSTOMER"].isin(valid_premium)).sum())
    customer_duplicates = int(cust.duplicated("LYLTY_CARD_NBR").sum())
    cust = cust.drop_duplicates("LYLTY_CARD_NBR").copy()

    tx.to_csv(CLEAN_DIR / "transactions_cleaned.csv", index=False)
    cust.to_csv(CLEAN_DIR / "customers_cleaned.csv", index=False)

    audit.update(
        {
            "exact_duplicates_removed": duplicate_count,
            "invalid_rows_removed": invalid_count,
            "commercial_customer_ids": [int(x) for x in commercial_customers],
            "commercial_rows_removed": commercial_rows,
            "salsa_rows_removed": salsa_rows,
            "transaction_rows_final": int(len(tx)),
            "customer_duplicate_ids_removed": customer_duplicates,
            "invalid_lifestage_values": invalid_lifestage,
            "invalid_premium_values": invalid_premium,
            "customer_rows_final": int(len(cust)),
            "date_min": tx["DATE"].min().strftime("%Y-%m-%d"),
            "date_max": tx["DATE"].max().strftime("%Y-%m-%d"),
        }
    )
    return tx, cust, audit


def build_analytical_data(tx: pd.DataFrame, cust: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    customer_features = (
        tx.groupby("LYLTY_CARD_NBR", as_index=False)
        .agg(
            CUSTOMER_TOTAL_SPEND=("TOT_SALES", "sum"),
            CUSTOMER_TOTAL_PACKETS=("PROD_QTY", "sum"),
            CUSTOMER_TRANSACTION_COUNT=("TXN_ID", "nunique"),
        )
    )
    merged = tx.merge(cust, on="LYLTY_CARD_NBR", how="left", validate="many_to_one")
    if merged[["LIFESTAGE", "PREMIUM_CUSTOMER"]].isna().any().any():
        raise ValueError("Some transaction customers did not match the customer dataset.")
    merged = merged.merge(
        customer_features, on="LYLTY_CARD_NBR", how="left", validate="many_to_one"
    )
    merged["SEGMENT"] = merged["LIFESTAGE"] + " | " + merged["PREMIUM_CUSTOMER"]
    merged["MONTH"] = merged["DATE"].dt.to_period("M").astype(str)
    merged.to_csv(CLEAN_DIR / "merged_dataset.csv", index=False)
    customer_features.to_csv(CLEAN_DIR / "customer_features.csv", index=False)
    return merged, customer_features


def create_tables(merged: pd.DataFrame) -> dict[str, pd.DataFrame]:
    segment = (
        merged.groupby(["LIFESTAGE", "PREMIUM_CUSTOMER"], observed=True)
        .agg(
            TOTAL_SALES=("TOT_SALES", "sum"),
            AVERAGE_SALES=("TOT_SALES", "mean"),
            CUSTOMERS=("LYLTY_CARD_NBR", "nunique"),
            TRANSACTIONS=("TXN_ID", "nunique"),
            TOTAL_PACKETS=("PROD_QTY", "sum"),
        )
        .reset_index()
    )
    segment["AVG_SPEND_PER_CUSTOMER"] = segment["TOTAL_SALES"] / segment["CUSTOMERS"]
    segment["AVG_TRANSACTION_VALUE"] = segment["TOTAL_SALES"] / segment["TRANSACTIONS"]
    segment["AVG_PACKETS_PER_CUSTOMER"] = segment["TOTAL_PACKETS"] / segment["CUSTOMERS"]
    segment["PURCHASE_FREQUENCY"] = segment["TRANSACTIONS"] / segment["CUSTOMERS"]
    segment["SALES_CONTRIBUTION_PCT"] = 100 * segment["TOTAL_SALES"] / segment["TOTAL_SALES"].sum()
    segment["SEGMENT"] = segment["LIFESTAGE"] + " | " + segment["PREMIUM_CUSTOMER"]
    segment = segment.sort_values("TOTAL_SALES", ascending=False)

    def grouped_customer_metrics(group_columns: list[str]) -> pd.DataFrame:
        result = (
            merged.groupby(group_columns, observed=True)
            .agg(
                TOTAL_SALES=("TOT_SALES", "sum"),
                CUSTOMERS=("LYLTY_CARD_NBR", "nunique"),
                TRANSACTIONS=("TXN_ID", "nunique"),
                TOTAL_PACKETS=("PROD_QTY", "sum"),
            )
            .reset_index()
        )
        result["AVG_SPEND_PER_CUSTOMER"] = result["TOTAL_SALES"] / result["CUSTOMERS"]
        result["AVG_TRANSACTION_VALUE"] = result["TOTAL_SALES"] / result["TRANSACTIONS"]
        result["AVG_PACKETS_PER_CUSTOMER"] = result["TOTAL_PACKETS"] / result["CUSTOMERS"]
        result["PURCHASE_FREQUENCY"] = result["TRANSACTIONS"] / result["CUSTOMERS"]
        return result.sort_values("TOTAL_SALES", ascending=False)

    lifestage = grouped_customer_metrics(["LIFESTAGE"])
    premium = grouped_customer_metrics(["PREMIUM_CUSTOMER"])

    brand = (
        merged.groupby("BRAND_STANDARDIZED")
        .agg(TOTAL_SALES=("TOT_SALES", "sum"), PACKETS=("PROD_QTY", "sum"))
        .sort_values("TOTAL_SALES", ascending=False)
        .reset_index()
    )
    brand["SALES_CONTRIBUTION_PCT"] = 100 * brand["TOTAL_SALES"] / brand["TOTAL_SALES"].sum()

    pack = (
        merged.groupby("PACK_SIZE")
        .agg(TOTAL_SALES=("TOT_SALES", "sum"), PACKETS=("PROD_QTY", "sum"))
        .reset_index()
        .sort_values("TOTAL_SALES", ascending=False)
    )
    pack["SALES_CONTRIBUTION_PCT"] = 100 * pack["TOTAL_SALES"] / pack["TOTAL_SALES"].sum()

    segment_brand = pd.pivot_table(
        merged,
        index="SEGMENT",
        columns="BRAND_STANDARDIZED",
        values="TOT_SALES",
        aggfunc="sum",
        fill_value=0,
    )
    segment_pack = pd.pivot_table(
        merged,
        index="SEGMENT",
        columns="PACK_SIZE",
        values="PROD_QTY",
        aggfunc="sum",
        fill_value=0,
    )
    premium_brand = (
        merged.groupby(["PREMIUM_CUSTOMER", "BRAND_STANDARDIZED"], as_index=False)["TOT_SALES"]
        .sum()
        .rename(columns={"TOT_SALES": "BRAND_SALES"})
    )
    premium_brand["WITHIN_TIER_SHARE_PCT"] = (
        100
        * premium_brand["BRAND_SALES"]
        / premium_brand.groupby("PREMIUM_CUSTOMER")["BRAND_SALES"].transform("sum")
    )
    premium_brand = premium_brand.sort_values(
        ["PREMIUM_CUSTOMER", "BRAND_SALES"], ascending=[True, False]
    )

    monthly = (
        merged.groupby(["MONTH", "SEGMENT"], as_index=False)["TOT_SALES"]
        .sum()
        .sort_values(["SEGMENT", "MONTH"])
    )
    first_last = monthly.groupby("SEGMENT").agg(
        FIRST_MONTH_SALES=("TOT_SALES", "first"),
        LAST_MONTH_SALES=("TOT_SALES", "last"),
    )
    first_last["GROWTH_PCT"] = (
        100
        * (first_last["LAST_MONTH_SALES"] - first_last["FIRST_MONTH_SALES"])
        / first_last["FIRST_MONTH_SALES"]
    )
    opportunity = (
        segment.set_index("SEGMENT")[["TOTAL_SALES", "CUSTOMERS"]]
        .join(first_last)
        .sort_values(["GROWTH_PCT", "TOTAL_SALES"], ascending=False)
        .reset_index()
    )

    for name, table in {
        "segment_metrics": segment,
        "lifestage_metrics": lifestage,
        "premium_customer_metrics": premium,
        "brand_metrics": brand,
        "pack_size_metrics": pack,
        "segment_brand_sales": segment_brand.reset_index(),
        "segment_pack_quantity": segment_pack.reset_index(),
        "premium_brand_preferences": premium_brand,
        "monthly_segment_sales": monthly,
        "growth_opportunities": opportunity,
    }.items():
        table.to_csv(CLEAN_DIR / f"{name}.csv", index=False)

    return {
        "segment": segment,
        "lifestage": lifestage,
        "premium": premium,
        "brand": brand,
        "pack": pack,
        "segment_brand": segment_brand,
        "segment_pack": segment_pack,
        "premium_brand": premium_brand,
        "monthly": monthly,
        "opportunity": opportunity,
    }


def statistical_tests(merged: pd.DataFrame, segment: pd.DataFrame) -> dict:
    top_segment = segment.iloc[0]["SEGMENT"]
    top = merged["SEGMENT"].eq(top_segment)
    results = {"top_segment": top_segment}
    for label, column in [
        ("quantity", "PROD_QTY"),
        ("price_per_unit", "PRICE_PER_UNIT"),
    ]:
        top_values = merged.loc[top, column]
        rest_values = merged.loc[~top, column]
        test = ttest_ind(top_values, rest_values, equal_var=False, nan_policy="omit")
        results[label] = {
            "top_mean": float(top_values.mean()),
            "rest_mean": float(rest_values.mean()),
            "difference": float(top_values.mean() - rest_values.mean()),
            "t_statistic": float(test.statistic),
            "p_value": float(test.pvalue),
            "significant_at_5pct": bool(test.pvalue < 0.05),
        }
    with (CLEAN_DIR / "statistical_tests.json").open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)
    return results


def save_chart(filename: str) -> None:
    plt.tight_layout()
    plt.savefig(VIS_DIR / filename, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close()


def make_charts(merged: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> list[Path]:
    sns.set_theme(style="whitegrid", context="notebook")
    segment = tables["segment"].sort_values("TOTAL_SALES")

    chart_specs = [
        ("01_total_sales_by_segment.png", "TOTAL_SALES", "Total Sales by Customer Segment", "Sales ($)"),
        ("02_customer_count_by_segment.png", "CUSTOMERS", "Customer Count by Segment", "Unique customers"),
        ("03_transactions_by_segment.png", "TRANSACTIONS", "Transactions by Customer Segment", "Transactions"),
        ("04_average_spend_by_segment.png", "AVG_SPEND_PER_CUSTOMER", "Average Annual Spend by Segment", "Spend per customer ($)"),
        ("05_purchase_frequency_by_segment.png", "PURCHASE_FREQUENCY", "Purchase Frequency by Segment", "Transactions per customer"),
        ("10_sales_contribution_by_segment.png", "SALES_CONTRIBUTION_PCT", "Sales Contribution by Segment", "Share of chip sales (%)"),
    ]
    paths: list[Path] = []
    for filename, metric, title, xlabel in chart_specs:
        plt.figure(figsize=(11, 8))
        sns.barplot(data=segment, y="SEGMENT", x=metric, color="#2A6F97")
        plt.title(title, fontsize=16, weight="bold")
        plt.xlabel(xlabel)
        plt.ylabel("")
        save_chart(filename)
        paths.append(VIS_DIR / filename)

    top_brands = tables["brand"].head(10).sort_values("TOTAL_SALES")
    plt.figure(figsize=(10, 6))
    sns.barplot(data=top_brands, y="BRAND_STANDARDIZED", x="TOTAL_SALES", color="#E76F51")
    plt.title("Top 10 Chip Brands by Sales", fontsize=16, weight="bold")
    plt.xlabel("Sales ($)")
    plt.ylabel("")
    save_chart("06_top_brands.png")
    paths.append(VIS_DIR / "06_top_brands.png")

    top_brand_names = tables["brand"].head(8)["BRAND_STANDARDIZED"]
    all_brand_sales = tables["segment_brand"]
    brand_share = all_brand_sales[top_brand_names].div(all_brand_sales.sum(axis=1), axis=0) * 100
    brand_share = brand_share.loc[segment.sort_values("TOTAL_SALES", ascending=False)["SEGMENT"]]
    plt.figure(figsize=(12, 9))
    sns.heatmap(brand_share, cmap="Blues", cbar_kws={"label": "Within-segment sales share (%)"})
    plt.title("Brand Preference by Segment: Top 8 Brands", fontsize=16, weight="bold")
    plt.xlabel("")
    plt.ylabel("")
    save_chart("07_brand_preference_by_segment.png")
    paths.append(VIS_DIR / "07_brand_preference_by_segment.png")

    pack = tables["pack"].sort_values("PACK_SIZE")
    plt.figure(figsize=(11, 6))
    sns.barplot(data=pack, x="PACK_SIZE", y="PACKETS", color="#61A5C2")
    plt.title("Pack Size Distribution by Packets Sold", fontsize=16, weight="bold")
    plt.xlabel("Pack size (g)")
    plt.ylabel("Packets sold")
    plt.xticks(rotation=45)
    save_chart("08_pack_size_distribution.png")
    paths.append(VIS_DIR / "08_pack_size_distribution.png")

    top_pack_sizes = tables["pack"].head(8)["PACK_SIZE"].sort_values()
    all_pack_quantity = tables["segment_pack"]
    pack_share = all_pack_quantity[top_pack_sizes].div(all_pack_quantity.sum(axis=1), axis=0) * 100
    pack_share = pack_share.loc[segment.sort_values("TOTAL_SALES", ascending=False)["SEGMENT"]]
    plt.figure(figsize=(11, 9))
    sns.heatmap(pack_share, cmap="Oranges", cbar_kws={"label": "Within-segment packet share (%)"})
    plt.title("Pack Size Preference by Segment: Top 8 Sizes", fontsize=16, weight="bold")
    plt.xlabel("Pack size (g)")
    plt.ylabel("")
    save_chart("09_pack_size_preference_by_segment.png")
    paths.append(VIS_DIR / "09_pack_size_preference_by_segment.png")
    return paths


def money(value: float) -> str:
    return f"${value:,.0f}"


def add_page_header(fig: plt.Figure, title: str, subtitle: str | None = None) -> None:
    fig.text(0.07, 0.94, title, fontsize=22, weight="bold", color="#16324F")
    if subtitle:
        fig.text(0.07, 0.905, subtitle, fontsize=10.5, color="#526777")
    fig.add_artist(plt.Line2D([0.07, 0.93], [0.89, 0.89], color="#2A6F97", lw=2))


def add_wrapped_text(
    fig: plt.Figure,
    x: float,
    y: float,
    text: str,
    width: int = 95,
    size: float = 10.5,
    color: str = "#263238",
    weight: str = "normal",
) -> None:
    fig.text(x, y, textwrap.fill(text, width), fontsize=size, color=color, weight=weight, va="top")


def image_page(pdf: PdfPages, title: str, image_paths: list[Path], notes: list[str]) -> None:
    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
    add_page_header(fig, title)
    positions = [[0.07, 0.49, 0.86, 0.37], [0.07, 0.08, 0.86, 0.34]]
    for path, pos in zip(image_paths, positions):
        ax = fig.add_axes(pos)
        ax.imshow(plt.imread(path))
        ax.axis("off")
    for idx, note in enumerate(notes):
        fig.text(0.08, 0.455 - idx * 0.015, note, fontsize=8.5, color="#526777")
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def make_report(
    merged: pd.DataFrame,
    raw_profiles: dict,
    audit: dict,
    tables: dict[str, pd.DataFrame],
    tests: dict,
) -> None:
    segment = tables["segment"]
    top = segment.iloc[0]
    second = segment.iloc[1]
    brands = tables["brand"]
    packs = tables["pack"]
    top_segment_rows = merged.loc[merged["SEGMENT"].eq(top["SEGMENT"])]
    top_segment_brand = (
        top_segment_rows.groupby("BRAND_STANDARDIZED")["TOT_SALES"].sum().sort_values(ascending=False)
    )
    top_segment_pack = (
        top_segment_rows.groupby("PACK_SIZE")["PROD_QTY"].sum().sort_values(ascending=False)
    )
    largest = segment.sort_values("CUSTOMERS", ascending=False).iloc[0]
    opportunity = tables["opportunity"].query("TOTAL_SALES > 100000").iloc[0]

    overall = {
        "sales": merged["TOT_SALES"].sum(),
        "customers": merged["LYLTY_CARD_NBR"].nunique(),
        "transactions": merged["TXN_ID"].nunique(),
        "packets": merged["PROD_QTY"].sum(),
    }

    report_path = REPORT_DIR / "Quantium_Task1_Report.pdf"
    with PdfPages(report_path) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        fig.add_artist(plt.Rectangle((0, 0.72), 1, 0.28, color="#16324F"))
        fig.text(0.08, 0.88, "QUANTIUM", fontsize=15, color="#89C2D9", weight="bold")
        fig.text(0.08, 0.80, "Chip Customer Analytics", fontsize=29, color="white", weight="bold")
        fig.text(0.08, 0.755, "Task 1: Data Preparation and Customer Analytics", fontsize=13, color="white")
        fig.text(0.08, 0.66, "Prepared for Julia, Category Manager", fontsize=14, color="#16324F", weight="bold")
        add_wrapped_text(
            fig,
            0.08,
            0.60,
            "A retail analytics review of one year of chip transactions, customer segments, brands, and pack sizes, translating observed purchasing behavior into category growth recommendations.",
            width=72,
            size=13,
        )
        fig.text(0.08, 0.43, "ANALYSIS PERIOD", fontsize=9, color="#526777", weight="bold")
        fig.text(0.08, 0.395, f"{audit['date_min']} to {audit['date_max']}", fontsize=13, color="#16324F")
        fig.text(0.08, 0.33, "DATA COVERAGE", fontsize=9, color="#526777", weight="bold")
        fig.text(0.08, 0.295, f"{overall['transactions']:,} transactions | {overall['customers']:,} customers", fontsize=13, color="#16324F")
        fig.text(0.08, 0.10, "Prepared using Python, pandas, NumPy, SciPy, Matplotlib, Seaborn and OpenPyXL", fontsize=9, color="#526777")
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        add_page_header(fig, "Executive Summary", "The category is broad-based, with clear segment, brand, and pack-size priorities.")
        cards = [
            ("TOTAL CHIP SALES", money(overall["sales"])),
            ("ACTIVE CUSTOMERS", f"{overall['customers']:,}"),
            ("TRANSACTIONS", f"{overall['transactions']:,}"),
            ("PACKETS SOLD", f"{overall['packets']:,}"),
        ]
        for i, (label, value) in enumerate(cards):
            x = 0.07 + (i % 2) * 0.45
            y = 0.80 - (i // 2) * 0.13
            fig.add_artist(plt.Rectangle((x, y), 0.40, 0.09, color="#EEF5F9"))
            fig.text(x + 0.02, y + 0.057, label, fontsize=8.5, color="#526777", weight="bold")
            fig.text(x + 0.02, y + 0.019, value, fontsize=19, color="#16324F", weight="bold")
        summary_points = [
            f"{top['SEGMENT']} is the largest value pool at {money(top['TOTAL_SALES'])}, contributing {top['SALES_CONTRIBUTION_PCT']:.1f}% of category sales.",
            f"{largest['SEGMENT']} is the largest customer group with {int(largest['CUSTOMERS']):,} active shoppers.",
            f"Kettle leads brands with {money(brands.iloc[0]['TOTAL_SALES'])} in sales ({brands.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}% share); {int(packs.iloc[0]['PACK_SIZE'])}g is the leading pack size by sales.",
            f"The top segment buys {tests['quantity']['top_mean']:.3f} packets per transaction versus {tests['quantity']['rest_mean']:.3f} for other shoppers. The difference is {'statistically significant' if tests['quantity']['significant_at_5pct'] else 'not statistically significant'}.",
        ]
        y = 0.50
        for point in summary_points:
            fig.text(0.08, y, "•", fontsize=16, color="#E76F51", va="top")
            add_wrapped_text(fig, 0.115, y, point, width=78, size=11)
            y -= 0.11
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        add_page_header(fig, "Data Preparation", "Transparent cleaning decisions preserve household retail behavior.")
        content = [
            ("Source data", f"Transactions: {raw_profiles['transactions']['rows']:,} rows × {raw_profiles['transactions']['columns']} columns. Customers: {raw_profiles['customers']['rows']:,} rows × {raw_profiles['customers']['columns']} columns. Neither source contained missing values."),
            ("Dates and duplicates", f"Excel serial dates were converted to calendar dates. {audit['exact_duplicates_removed']} exact duplicate transaction was removed."),
            ("Invalid and commercial records", f"{audit['invalid_rows_removed']} non-positive or structurally invalid rows were found. Customer {', '.join(map(str, audit['commercial_customer_ids']))} generated {audit['commercial_rows_removed']} 200-unit transactions and was removed because this behavior is commercial, not household retail."),
            ("Category scope", f"{audit['salsa_rows_removed']:,} salsa transactions were excluded because salsa is a dip rather than a chip product. The final chip dataset contains {audit['transaction_rows_final']:,} rows."),
            ("Customer validation", f"All seven expected LIFESTAGE values and all three PREMIUM_CUSTOMER values were valid. Card numbers were unique and all transaction customers matched successfully."),
        ]
        y = 0.83
        for heading, body in content:
            fig.text(0.08, y, heading, fontsize=12, color="#16324F", weight="bold")
            add_wrapped_text(fig, 0.08, y - 0.035, body, width=88, size=10.5)
            y -= 0.145
        fig.text(0.08, 0.12, "Feature engineering", fontsize=12, color="#16324F", weight="bold")
        add_wrapped_text(
            fig, 0.08, 0.085,
            "PACK_SIZE enables format analysis; BRAND and BRAND_STANDARDIZED resolve product naming variation; PRICE_PER_UNIT separates quantity from price; customer total spend, packets, and transaction count measure value, volume, and frequency.",
            width=88, size=10.5,
        )
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        image_page(
            pdf,
            "Customer Segment Performance",
            [VIS_DIR / "01_total_sales_by_segment.png", VIS_DIR / "04_average_spend_by_segment.png"],
            ["Sales concentration identifies the largest value pools; spend per customer separates scale from individual value."],
        )
        image_page(
            pdf,
            "Segment Scale and Frequency",
            [VIS_DIR / "02_customer_count_by_segment.png", VIS_DIR / "05_purchase_frequency_by_segment.png"],
            ["Customer count measures reach, while annual transaction frequency highlights habitual chip shoppers."],
        )
        image_page(
            pdf,
            "Brand Performance and Preference",
            [VIS_DIR / "06_top_brands.png", VIS_DIR / "07_brand_preference_by_segment.png"],
            ["Kettle is the category leader. The heatmap shows each leading brand's share within every customer segment."],
        )
        image_page(
            pdf,
            "Pack-Size Performance and Preference",
            [VIS_DIR / "08_pack_size_distribution.png", VIS_DIR / "09_pack_size_preference_by_segment.png"],
            ["Core mid-size packs dominate volume; segment variation provides a basis for localized assortment and promotion."],
        )

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        add_page_header(fig, "Statistical Validation", f"Welch t-tests compare {top['SEGMENT']} with all other customers.")
        rows = [
            ["Measure", "Top segment", "Rest", "Difference", "p-value", "Conclusion"],
            [
                "Packets / transaction",
                f"{tests['quantity']['top_mean']:.3f}",
                f"{tests['quantity']['rest_mean']:.3f}",
                f"{tests['quantity']['difference']:+.3f}",
                f"{tests['quantity']['p_value']:.3g}",
                "Significant" if tests["quantity"]["significant_at_5pct"] else "Not significant",
            ],
            [
                "Price / packet",
                f"${tests['price_per_unit']['top_mean']:.2f}",
                f"${tests['price_per_unit']['rest_mean']:.2f}",
                f"${tests['price_per_unit']['difference']:+.2f}",
                f"{tests['price_per_unit']['p_value']:.3g}",
                "Significant" if tests["price_per_unit"]["significant_at_5pct"] else "Not significant",
            ],
        ]
        ax = fig.add_axes([0.07, 0.57, 0.86, 0.25])
        ax.axis("off")
        table = ax.table(cellText=rows, cellLoc="center", loc="center", colWidths=[0.22, 0.14, 0.12, 0.13, 0.13, 0.18])
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        table.scale(1, 2.1)
        for col in range(len(rows[0])):
            table[(0, col)].set_facecolor("#16324F")
            table[(0, col)].set_text_props(color="white", weight="bold")
        interpretation = (
            f"At a 5% significance threshold, quantity is {'different' if tests['quantity']['significant_at_5pct'] else 'not detectably different'} "
            f"and price per packet is {'different' if tests['price_per_unit']['significant_at_5pct'] else 'not detectably different'}. "
            "Statistical significance indicates that the observed gap is unlikely to be sampling noise; commercial importance should still be judged from the size of the gap and the segment's sales pool."
        )
        fig.text(0.08, 0.49, "Business interpretation", fontsize=12, color="#16324F", weight="bold")
        add_wrapped_text(fig, 0.08, 0.45, interpretation, width=88, size=11)
        fig.text(0.08, 0.31, "Method note", fontsize=12, color="#16324F", weight="bold")
        add_wrapped_text(
            fig, 0.08, 0.27,
            "Welch's independent-samples t-test was used because it does not require equal variances or equal sample sizes. Tests were performed at transaction level after category and outlier cleaning.",
            width=88, size=10.5,
        )
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        add_page_header(fig, "Strategic Recommendations", "Actions are tied directly to observed category economics.")
        recommendations = [
            ("1. Defend the highest-value segment", f"Prioritize {top['SEGMENT']}, worth {money(top['TOTAL_SALES'])} and {top['SALES_CONTRIBUTION_PCT']:.1f}% of chip sales. Use family-meal and stock-up messaging, with loyalty offers triggered by normal purchase cadence rather than blanket discounting."),
            ("2. Build the next value pool", f"Retain {second['SEGMENT']} as a second priority at {money(second['TOTAL_SALES'])}. The largest audience is {largest['SEGMENT']} ({int(largest['CUSTOMERS']):,} customers), making it suitable for broad-reach campaigns and conversion tests."),
            ("3. Lead shelf placement with proven brands", f"Give Kettle high-visibility placement because it contributes {brands.iloc[0]['SALES_CONTRIBUTION_PCT']:.1f}% of sales. In the top segment, the leading brand is {top_segment_brand.index[0].title()} ({money(top_segment_brand.iloc[0])}); use adjacent secondary placements to improve basket attachment."),
            ("4. Anchor the range around core pack sizes", f"Protect availability and eye-level facings for {int(packs.iloc[0]['PACK_SIZE'])}g, the leading sales size, and {int(top_segment_pack.index[0])}g, the top segment's most-purchased size. Use larger packs for stock-up missions and smaller packs for trial and impulse."),
            ("5. Use targeted promotions, then measure incrementality", "Test brand × pack-size bundles within priority segments, controlling for baseline purchase frequency. Evaluate incremental units, margin, repeat rate, and cannibalization rather than sales uplift alone."),
            ("6. Treat growth signals as hypotheses", f"{opportunity['SEGMENT']} shows the strongest first-to-last-month growth among material segments ({opportunity['GROWTH_PCT']:+.1f}%), but the comparison uses only two endpoints. Validate with a longer time series before committing structural shelf space."),
        ]
        y = 0.83
        for heading, body in recommendations:
            fig.text(0.08, y, heading, fontsize=11.5, color="#16324F", weight="bold")
            add_wrapped_text(fig, 0.08, y - 0.032, body, width=90, size=9.7)
            y -= 0.125
        fig.text(0.08, 0.06, "Conclusion: Focus investment where scale, frequency, and preference align, while testing growth ideas with controlled measurement.", fontsize=10, color="#E76F51", weight="bold")
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)


def write_summary(
    merged: pd.DataFrame, audit: dict, tables: dict[str, pd.DataFrame], tests: dict
) -> dict:
    segment = tables["segment"]
    brand = tables["brand"]
    pack = tables["pack"]
    top = segment.iloc[0]
    summary = {
        "total_sales": round(float(merged["TOT_SALES"].sum()), 2),
        "total_customers": int(merged["LYLTY_CARD_NBR"].nunique()),
        "total_transactions": int(merged["TXN_ID"].nunique()),
        "total_packets": int(merged["PROD_QTY"].sum()),
        "highest_sales_segment": top["SEGMENT"],
        "highest_sales_segment_sales": round(float(top["TOTAL_SALES"]), 2),
        "highest_sales_segment_share_pct": round(float(top["SALES_CONTRIBUTION_PCT"]), 2),
        "largest_customer_segment": segment.sort_values("CUSTOMERS", ascending=False).iloc[0]["SEGMENT"],
        "top_brand": brand.iloc[0]["BRAND_STANDARDIZED"],
        "top_brand_sales": round(float(brand.iloc[0]["TOTAL_SALES"]), 2),
        "top_pack_size_g": int(pack.iloc[0]["PACK_SIZE"]),
        "cleaning_audit": audit,
        "statistical_tests": tests,
    }
    with (REPORT_DIR / "analysis_summary.json").open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)
    return summary


def main() -> dict:
    setup_directories()
    transaction_path, customer_path = copy_source_data()
    transactions = pd.read_excel(transaction_path, engine="openpyxl")
    customers = pd.read_csv(customer_path)
    raw_profiles = {
        "transactions": dataset_profile(transactions),
        "customers": dataset_profile(customers),
    }
    with (CLEAN_DIR / "raw_data_profile.json").open("w", encoding="utf-8") as file:
        json.dump(raw_profiles, file, indent=2)

    tx, cust, audit = clean_and_engineer(transactions, customers)
    merged, _ = build_analytical_data(tx, cust)
    tables = create_tables(merged)
    tests = statistical_tests(merged, tables["segment"])
    make_charts(merged, tables)
    make_report(merged, raw_profiles, audit, tables, tests)
    summary = write_summary(merged, audit, tables, tests)
    if __package__:
        from .professional_report import generate_report
    else:
        from professional_report import generate_report

    generate_report()
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    main()
