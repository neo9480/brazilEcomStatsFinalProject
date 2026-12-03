# Olist Delivery Analysis — RM402E Group Project

Final statistics and data analysis project. Research questions: what determines delivery duration on Brazil's Olist e-commerce platform, and can late deliveries be predicted before dispatch?

## How to Run

```bash
pip install pandas numpy scipy statsmodels scikit-learn matplotlib python-pptx pillow
python code/01_prepare.py      # 9 source tables -> out/analysis_orders.csv
python code/02_analysis.py     # Sections 1-5; produces figures/01-05 + out/results.json
python code/03_model.py        # Section 6 classification model; produces figures/06
python code/04_build_ppt.py    # Generate the PPT from results.json; do not enter numbers manually
```

Run the four scripts in order. Each script depends only on the output of the preceding script. `code/style.py` defines the common color scheme (deep blue background with white text; body text is not black).

## Directory Structure

| Path | Description |
|---|---|
| `data/` | Raw Olist CSV files (9 tables; the geolocation table with 1,000,163 rows is excluded because it is not needed for the analysis) |
| `code/` | Four scripts + the color-style module |
| `figures/` | Six charts with a deep-blue background, ready to add to the PPT or notebook |
| `out/analysis_orders.csv` | Cleaned and merged order-level analysis table, 96,454 rows x 26 columns |
| `out/prep_log.txt` | Cleaning log: what was removed and why |
| `out/results.json` | All statistics used by the PPT |
| `out/Olist_Delivery_Analysis.pptx` | 16-page presentation |

## Five Required Sections

1. **Descriptive statistics and distributions** — Delivery duration is right-skewed (skewness 3.83). A normal fit underestimates the probability of deliveries taking more than 30 days by roughly one quarter and assigns a 9.4% probability to negative delivery times. A log-normal distribution is more suitable.
2. **EDA** — Delivery performance by state, category, and freight cost: SP averages 8.8 days with a 5.9% late-delivery rate; AL averages 24.5 days with a 23.9% late-delivery rate.
3. **Hypothesis testing and confidence intervals** — Welch's t-test (inter-state vs. intra-state: difference of 7.21 days, 95% CI [7.10, 7.31], Cohen's d = 0.81), two-proportion z-test, ANOVA, and Kruskal-Wallis; assumptions are checked before each test.
4. **Linear regression and correlation** — OLS on log(delivery days) with HC3 robust standard errors, adjusted R² = 0.331; intra-state orders are 36% faster.
5. **Time series** — Weekly order volume and delivery duration, plus STL decomposition; in 2017, Black Friday order volume was 2.8 times normal, and delivery time increased by 30% over the following four weeks.

Section 6 is an additional late-delivery classification model with time-based train/test splits. It demonstrates why accuracy can be misleading for imbalanced data.

## Data Source

Brazilian E-Commerce Public Dataset by Olist, Kaggle, CC BY-NC-SA 4.0. It contains anonymized real orders from September 2016 through August 2018.

## Before Submission

- Add the team member names and GitHub repository link to the final PPT slide.
- The course requires submission as a Colab notebook (the notebook itself serves as the report), so these scripts need to be converted into notebook format.
