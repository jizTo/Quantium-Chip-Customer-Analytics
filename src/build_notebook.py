"""Build the portfolio notebook with executable analysis and narrative cells."""

from pathlib import Path

import nbformat as nbf


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_DIR = ROOT / "notebooks"
NOTEBOOK_DIR.mkdir(exist_ok=True)

nb = nbf.v4.new_notebook()
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.13"},
}

cells = []
cells.append(
    nbf.v4.new_markdown_cell(
        """# Quantium Chip Customer Analytics

**Task 1: Data Preparation and Customer Analytics**

This notebook investigates one year of chip purchasing behavior for Julia, the Category Manager. It is structured as a consulting workflow: understand the data, document cleaning decisions, engineer commercial features, quantify segment performance, test key differences, and translate the evidence into actions.

**Business questions**

1. Who buys the most chips, and which customer segments drive category sales?
2. Is segment value driven by customer scale, frequency, quantity, or price?
3. Which brands and pack sizes should be prioritized?
4. Are observed differences statistically reliable?
5. What should Julia do next?"""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """from pathlib import Path
import json
import sys
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import Image, display

PROJECT_ROOT = Path.cwd()
if PROJECT_ROOT.name == "notebooks":
    PROJECT_ROOT = PROJECT_ROOT.parent
sys.path.insert(0, str(PROJECT_ROOT))

pd.set_option("display.max_columns", 50)
pd.set_option("display.float_format", lambda x: f"{x:,.2f}")
PROJECT_ROOT"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 1. Reproducible Pipeline

The production pipeline is maintained in `src/analysis.py`. Running it copies the original sources into `data/raw`, profiles both datasets, cleans and engineers the data, saves analysis tables, creates ten charts, performs statistical tests, and rebuilds the PDF report.

The pipeline intentionally separates reusable logic from presentation. This keeps the notebook readable while ensuring every reported number can be regenerated."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """# Uncomment to rebuild every project artifact.
# from src.analysis import main
# summary = main()

summary = json.loads((PROJECT_ROOT / "reports" / "analysis_summary.json").read_text())
summary"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 2. Data Understanding

The transaction table records product-level purchases; the customer table contributes demographic and value-segment labels.

### Column descriptions

| Dataset | Column | Meaning |
|---|---|---|
| Transactions | `DATE` | Excel serial date, converted to calendar date |
| Transactions | `STORE_NBR` | Store identifier |
| Transactions | `LYLTY_CARD_NBR` | Loyalty customer identifier and merge key |
| Transactions | `TXN_ID` | Transaction identifier |
| Transactions | `PROD_NBR` | Product identifier |
| Transactions | `PROD_NAME` | Product description containing brand and pack size |
| Transactions | `PROD_QTY` | Number of packets purchased |
| Transactions | `TOT_SALES` | Dollar sales for the line |
| Customers | `LIFESTAGE` | Household life-stage segment |
| Customers | `PREMIUM_CUSTOMER` | Budget, Mainstream, or Premium value segment |

The profile below provides dimensions, types, missingness, duplicates, cardinality, and numeric summary statistics. Missing values can invalidate aggregations or merges; duplicates inflate performance; extreme quantity and sales values may indicate commercial rather than household purchases."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """profile = json.loads((PROJECT_ROOT / "data" / "cleaned" / "raw_data_profile.json").read_text())
overview = pd.DataFrame({
    name: {
        "Rows": values["rows"],
        "Columns": values["columns"],
        "Duplicate rows": values["duplicate_rows"],
        "Missing cells": sum(values["missing"].values()),
    }
    for name, values in profile.items()
}).T
display(overview)
display(pd.Series(profile["transactions"]["dtypes"], name="Transaction dtype").to_frame())
display(pd.Series(profile["customers"]["dtypes"], name="Customer dtype").to_frame())"""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """raw_tx = pd.read_excel(PROJECT_ROOT / "data" / "raw" / "QVI_transaction_data.xlsx")
raw_customers = pd.read_csv(PROJECT_ROOT / "data" / "raw" / "QVI_purchase_behaviour.csv")

display(raw_tx.describe(include="all").T)
display(raw_customers.describe(include="all").T)
display(pd.DataFrame({
    "Missing": raw_tx.isna().sum(),
    "Unique": raw_tx.nunique(dropna=False),
}))
print("Quantity distribution:")
display(raw_tx["PROD_QTY"].value_counts().sort_index().to_frame("Rows"))
print("Customer category validation:")
display(raw_customers["LIFESTAGE"].value_counts().to_frame("Customers"))
display(raw_customers["PREMIUM_CUSTOMER"].value_counts().to_frame("Customers"))"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """### Data-quality assessment

- Both files are complete: no missing values were found.
- One exact transaction duplicate would double-count a purchase and is removed.
- Quantity is tightly concentrated at one or two packets, but two rows contain 200 packets and $650 sales. Both belong to one loyalty card and represent commercial-style purchasing, so that customer is excluded from household analysis.
- Salsa appears in 18,094 product descriptions. It is a dip, not a chip, and is removed to keep the category definition consistent.
- All seven life-stage values and all three premium-customer values are valid. Customer card numbers are unique.
- Excel date serials span July 1, 2018 through June 30, 2019 after conversion."""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 3. Cleaning and Feature Engineering

Cleaning decisions are deliberately conservative:

1. Convert Excel serial dates with origin `1899-12-30`.
2. Remove the exact duplicate and structurally invalid rows.
3. Remove the customer associated with 200-unit purchases.
4. Remove products containing the whole word `SALSA`.
5. Normalize whitespace and customer category labels.

Engineered features:

- **PACK_SIZE:** extracts numeric grams, supporting format, shelf-space, and promotion analysis.
- **BRAND:** retains the raw first token for auditability.
- **BRAND_STANDARDIZED:** consolidates aliases such as `RED`/`RRD` and `SNBTS`/`SUNBITES`.
- **PRICE_PER_UNIT:** separates price behavior from packet quantity.
- **CUSTOMER_TOTAL_SPEND:** measures annual customer value.
- **CUSTOMER_TOTAL_PACKETS:** measures category volume.
- **CUSTOMER_TRANSACTION_COUNT:** measures purchase frequency."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """audit = summary["cleaning_audit"]
pd.Series(audit, name="Result").to_frame()"""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """merged = pd.read_csv(PROJECT_ROOT / "data" / "cleaned" / "merged_dataset.csv", parse_dates=["DATE"])
display(merged.head())
print(f"Analytical dimensions: {merged.shape[0]:,} rows × {merged.shape[1]} columns")
print(f"Unmatched customer segments: {merged[['LIFESTAGE', 'PREMIUM_CUSTOMER']].isna().any(axis=1).sum():,}")"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 4. Overall Business Performance

The cleaned analytical dataset represents household chip demand. Unique transaction IDs are used for transaction counts, while product quantities measure packets sold."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """business_kpis = pd.Series({
    "Total sales": merged["TOT_SALES"].sum(),
    "Total customers": merged["LYLTY_CARD_NBR"].nunique(),
    "Total transactions": merged["TXN_ID"].nunique(),
    "Total packets sold": merged["PROD_QTY"].sum(),
    "Average transaction value": merged["TOT_SALES"].sum() / merged["TXN_ID"].nunique(),
})
business_kpis.to_frame("Value")"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 5. Customer Segment Analysis

Total sales identifies the largest value pool. Customer count measures reach. Spend per customer and purchase frequency distinguish a large audience from truly intensive category buyers."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """segment = pd.read_csv(PROJECT_ROOT / "data" / "cleaned" / "segment_metrics.csv")
display(segment[[
    "SEGMENT", "TOTAL_SALES", "CUSTOMERS", "TRANSACTIONS",
    "AVG_SPEND_PER_CUSTOMER", "AVG_TRANSACTION_VALUE",
    "AVG_PACKETS_PER_CUSTOMER", "PURCHASE_FREQUENCY",
    "SALES_CONTRIBUTION_PCT"
]].head(10))"""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """for chart in [
    "01_total_sales_by_segment.png",
    "02_customer_count_by_segment.png",
    "04_average_spend_by_segment.png",
    "05_purchase_frequency_by_segment.png",
]:
    display(Image(filename=str(PROJECT_ROOT / "visualizations" / chart), width=850))"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """### Segment interpretation

- **Older Families | Budget** generates the most sales: **$156,863.75**, or **8.69%** of category sales. Its **4.62 transactions per customer** and **$34.02 annual spend per customer** show that repeat demand, not just audience size, drives value.
- **Young Singles/Couples | Mainstream** is the largest audience with **7,917 customers** and the second-largest sales pool at **$147,582.20**. This segment offers reach but lower annual spend per customer (**$18.64**).
- **Retirees | Mainstream** ranks third in sales at **$145,168.95**, combining a large customer base with moderate purchase frequency.
- First-to-last-month growth is descriptive rather than causal. Young Singles/Couples | Mainstream grew **7.1%**, the strongest result among segments above $100,000 annual sales, but a longer time series is needed before calling this a durable trend."""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 6. Brand Analysis

Brand sales contribution supports assortment and shelf-placement decisions. Segment preference is expressed as within-segment sales share so differently sized segments can be compared fairly."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """brand = pd.read_csv(PROJECT_ROOT / "data" / "cleaned" / "brand_metrics.csv")
display(brand.head(10))
display(Image(filename=str(PROJECT_ROOT / "visualizations" / "06_top_brands.png"), width=850))
display(Image(filename=str(PROJECT_ROOT / "visualizations" / "07_brand_preference_by_segment.png"), width=850))"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """**Interpretation:** Kettle leads with **$390,239.80** and **21.62%** of chip sales, followed by Doritos (**12.54%**) and Smiths (**12.05%**). The top three brands therefore represent **46.20%** of category value. Kettle deserves prominent availability, while segment heatmaps should guide secondary placement and targeted creative rather than assuming one universal brand message."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """premium_brand = pd.read_csv(PROJECT_ROOT / "data" / "cleaned" / "premium_brand_preferences.csv")
display(premium_brand.groupby("PREMIUM_CUSTOMER").head(5))"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """Across Budget, Mainstream, and Premium tiers, Kettle remains the leading brand. This consistency supports broad distribution, while differences in the secondary brand mix are better used for targeted promotions than for removing core brands from any tier."""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 7. Pack-Size Analysis

Pack size reveals purchase missions. Mid-size packs tend to support everyday sharing; large packs support planned stock-up occasions; smaller packs can support trial and impulse."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """pack = pd.read_csv(PROJECT_ROOT / "data" / "cleaned" / "pack_size_metrics.csv")
display(pack.head(10))
display(Image(filename=str(PROJECT_ROOT / "visualizations" / "08_pack_size_distribution.png"), width=850))
display(Image(filename=str(PROJECT_ROOT / "visualizations" / "09_pack_size_preference_by_segment.png"), width=850))

pack_relationship = merged.groupby("PACK_SIZE").agg(
    Sales=("TOT_SALES", "sum"),
    Packets=("PROD_QTY", "sum"),
    Average_Line_Spend=("TOT_SALES", "mean"),
    Average_Price_Per_Packet=("PRICE_PER_UNIT", "mean"),
).sort_values("Sales", ascending=False)
display(pack_relationship.head(10))"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """**Interpretation:** 175g is the largest format at **$485,431.40** and **26.89%** of sales, followed by 150g (**16.05%**). Together they account for **42.94%** of category sales, making on-shelf availability critical. The 134g Pringles format contributes **9.84%**, showing that brand-specific packaging can also create a material format franchise."""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 8. Statistical Validation

Welch's independent-samples t-test compares the highest-sales segment, **Older Families | Budget**, with all other transaction rows. Welch's method is appropriate because group sizes and variances need not be equal.

- Null hypothesis: the group means are equal.
- Alternative hypothesis: the group means differ.
- Significance level: 5%."""
    )
)
cells.append(
    nbf.v4.new_code_cell(
        """tests = summary["statistical_tests"]
test_table = pd.DataFrame({
    "Measure": ["Packets per transaction", "Price per packet"],
    "Top segment mean": [tests["quantity"]["top_mean"], tests["price_per_unit"]["top_mean"]],
    "Rest mean": [tests["quantity"]["rest_mean"], tests["price_per_unit"]["rest_mean"]],
    "Difference": [tests["quantity"]["difference"], tests["price_per_unit"]["difference"]],
    "p-value": [tests["quantity"]["p_value"], tests["price_per_unit"]["p_value"]],
    "Significant at 5%": [tests["quantity"]["significant_at_5pct"], tests["price_per_unit"]["significant_at_5pct"]],
})
test_table"""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """### Plain-language result

Older Families | Budget purchase **1.945 packets per transaction**, versus **1.903** for the rest, a small but statistically significant increase. They pay **$3.75 per packet**, versus **$3.84** for the rest, also statistically significant. Their value is therefore more consistent with **slightly greater volume and high repeat frequency**, not paying a premium price.

Large samples make small differences statistically detectable. Julia should focus on the commercial effect size and segment value pool, not the p-value alone."""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## 9. Strategic Recommendations

1. **Defend Older Families | Budget.** Use family-meal and stock-up messaging for the segment contributing $156.9K in sales. Trigger loyalty offers around its 4.62 annual transaction cadence.
2. **Use Young Singles/Couples | Mainstream for reach.** It is the largest group at 7,917 customers and shows the strongest endpoint growth among material segments. Test digital and impulse-led campaigns before expanding broadly.
3. **Lead with Kettle, support Doritos and Smiths.** Kettle contributes 21.62% of sales; the top three brands contribute 46.20%. Protect availability and premium shelf visibility while using segment preference to choose secondary brands.
4. **Anchor the core range around 175g and 150g.** These formats contribute 42.94% of sales. Use larger formats for family stock-up missions and smaller formats for trial.
5. **Measure incremental value.** Evaluate promotions on incremental units, margin, repeat purchase, and cannibalization. A sales lift without a control group is not enough evidence of category growth.

## 10. Conclusion

The chip category generated **$1.805M** from **71,287 customers**. Older Families | Budget is the strongest annual value pool because it combines repeat purchasing with slightly higher packet quantity, while Young Singles/Couples | Mainstream offers the largest addressable audience. Category execution should protect Kettle and the 175g/150g core, then use controlled segment-level tests to identify incremental growth."""
    )
)
cells.append(
    nbf.v4.new_markdown_cell(
        """## Deliverables

- Cleaned analytical dataset: `data/cleaned/merged_dataset.csv`
- Reusable pipeline: `src/analysis.py`
- Business-ready charts: `visualizations/`
- Consulting report: `reports/Quantium_Task1_Report.pdf`
- Portfolio documentation: `README.md`"""
    )
)

nb["cells"] = cells
nbf.write(nb, NOTEBOOK_DIR / "customer_analytics.ipynb")
print(f"Created {NOTEBOOK_DIR / 'customer_analytics.ipynb'}")
