# Retail Purchase Behavior Analysis - Part 2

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

- Store 77: Control Store 233
- Store 86: Control Store 155
- Store 88: Control Store 237

## Comparative Results

| Trial Store | Control Store | Sales Uplift | Customer Uplift | Significant? | Recommendation |
|---:|---:|---:|---:|---|---|
| 77 | 233 | 26.2% | 23.1% | Yes | Roll out / retain trial layout |
| 86 | 155 | 13.2% | 13.5% | Yes | Roll out / retain trial layout |
| 88 | 237 | 12.1% | 6.4% | Yes | Promising; validate with extended test |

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
