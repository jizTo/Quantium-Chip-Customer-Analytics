# Quantium Chip Customer Analytics

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![pandas](https://img.shields.io/badge/pandas-Data%20Analysis-150458)
![SciPy](https://img.shields.io/badge/SciPy-Statistics-8CAAE6)
![Status](https://img.shields.io/badge/Status-Complete-2A9D8F)

## Project Overview

This portfolio project completes Quantium Virtual Internship Task 1: Data Preparation and Customer Analytics. It analyzes one year of Australian retail chip transactions to identify valuable customer segments, purchasing drivers, brand preferences, pack-size preferences, and evidence-based category opportunities.

The work is designed for three audiences: Julia, the Category Manager; a technical reviewer who needs reproducible code; and hiring managers evaluating practical data analytics skills.

## Business Problem

Julia needs to understand who buys chips, what drives category sales, and which actions can improve category performance. The analysis answers:

- Which life-stage and premium-customer segments create the most value?
- Is value driven by reach, spend, frequency, quantity, or price?
- Which brands and pack sizes deserve priority?
- Are differences between the top segment and other shoppers statistically significant?
- What marketing, shelf, promotion, brand, and pack-size actions should follow?

## Dataset Description

| Dataset | Raw rows | Columns | Purpose |
|---|---:|---:|---|
| `QVI_transaction_data.xlsx` | 264,836 | 8 | Product, quantity, sales, store, transaction, and customer records |
| `QVI_purchase_behaviour.csv` | 72,637 | 3 | Customer life-stage and premium classification |

The analysis period is July 1, 2018 through June 30, 2019.

## Methodology

1. Profiled dimensions, data types, summary statistics, missing values, duplicates, and category validity.
2. Converted Excel serial dates, removed one exact duplicate, excluded one commercial-style customer with 200-unit purchases, and removed 18,094 salsa rows.
3. Engineered pack size, raw and standardized brand, price per packet, customer spend, packets, and transaction count.
4. Merged both sources on `LYLTY_CARD_NBR` with a many-to-one validation.
5. Calculated business KPIs and segment metrics for sales, customers, transactions, spend, basket value, packets, and frequency.
6. Analyzed brand and pack-size contribution and segment preference.
7. Used Welch t-tests to compare the highest-sales segment with all other customers.
8. Produced ten business-ready charts and a nine-page consulting report.

## Key Insights

- The cleaned chip category generated **$1.805M** from **71,287 customers**, **245,255 transactions**, and **470,397 packets**.
- **Older Families | Budget** is the highest-sales segment at **$156,863.75**, contributing **8.69%** of total sales. It averages **4.62 transactions** and **$34.02 annual spend per customer**.
- **Young Singles/Couples | Mainstream** is the largest segment with **7,917 customers** and the second-largest sales pool at **$147,582.20**.
- **Kettle** leads with **$390,239.80** and **21.62%** of chip sales. Kettle, Doritos, and Smiths together contribute **46.20%**.
- **175g** is the leading pack size with **$485,431.40** and **26.89%** of sales. The 175g and 150g formats together contribute **42.94%**.
- Older Families | Budget purchase **1.945 packets per transaction** versus **1.903** for other customers and pay **$3.75 per packet** versus **$3.84**. Both differences are statistically significant, but commercially small.

## Strategic Recommendations

- Defend Older Families | Budget with family-oriented stock-up messaging and loyalty offers aligned to repeat cadence.
- Use Young Singles/Couples | Mainstream for broad-reach digital and impulse campaigns, validating its 7.1% endpoint growth with a longer time series.
- Give Kettle high-visibility placement and use segment preference to select secondary brands.
- Protect availability for 175g and 150g packs; use larger packs for stock-up and smaller packs for trial.
- Test promotions with control groups and measure incremental units, margin, repeat purchase, and cannibalization.

## Visual Results

### Sales by Customer Segment

![Total sales by segment](visualizations/01_total_sales_by_segment.png)

### Top Brands

![Top brands](visualizations/06_top_brands.png)

### Pack-Size Distribution

![Pack-size distribution](visualizations/08_pack_size_distribution.png)

## Project Structure

```text
Quantium-Chip-Customer-Analytics/
├── data/
│   ├── raw/
│   └── cleaned/
├── notebooks/
│   └── customer_analytics.ipynb
├── visualizations/
├── reports/
│   └── Quantium_Task1_Report.pdf
├── src/
│   ├── analysis.py
│   └── build_notebook.py
├── README.md
└── requirements.txt
```

## Technologies Used

- Python
- pandas and NumPy
- Matplotlib and Seaborn
- SciPy
- OpenPyXL
- Jupyter / nbformat

## Reproduce the Project

```bash
pip install -r requirements.txt
python src/analysis.py
python src/build_notebook.py
```

Run commands from the project root. The pipeline rebuilds cleaned datasets, metric tables, charts, summary JSON, and the final PDF report.

## Results

- [Portfolio notebook](notebooks/customer_analytics.ipynb)
- [Quantium Task 1 PDF report](reports/Quantium_Task1_Report.pdf)
- [Final merged analytical dataset](data/cleaned/merged_dataset.csv)
- [Reusable analysis pipeline](src/analysis.py)

## Resume Project Description

- Analyzed **246K+ cleaned retail chip line items** with Python, pandas, NumPy, and OpenPyXL to profile customer purchasing behavior across 21 life-stage and value segments.
- Built a reproducible data-cleaning pipeline that converted dates, validated categories, removed duplicate and commercial-style records, and excluded **18K+ non-chip salsa transactions**.
- Engineered brand, pack-size, unit-price, customer-spend, volume, and frequency features, then merged transaction and demographic data for **71K+ customers**.
- Identified a **$156.9K highest-value segment**, a **21.6% leading-brand sales share**, and a **26.9% leading pack-size share** through segment, brand, and assortment analysis.
- Applied Welch t-tests to validate quantity and price differences and translated findings into targeted marketing, shelf-placement, promotion, and pack-size recommendations.

## Notes

This is an educational portfolio analysis based on the Quantium virtual experience dataset. Recommendations should be validated with margin data, promotion history, store availability, and a longer time series before production rollout.
