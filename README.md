# Olist Delivery Analysis

### Collaborators

- **Wangzhang WANYAN** — Data preparation, cleaning, and feature engineering
- **Ishwar JANGID** — Descriptive statistics, probability distributions, and distribution visualizations
- **Nirmaldas PATEL** — Exploratory data analysis and hypothesis testing
- **Meixuan LIU** — Correlation analysis, linear regression, and time-series analysis
- **Xioayue ZHANG** — Late-delivery modeling, model evaluation, and project reporting

## Repository structure

```
├── data
│   ├── brazil_code_states.csv
│   ├── olist_customers_dataset.csv
│   ├── olist_order_items_dataset.csv
│   ├── olist_order_payments_dataset.csv
│   ├── olist_order_reviews_dataset.csv
│   ├── olist_orders_dataset.csv
│   ├── olist_products_dataset.csv
│   ├── olist_sellers_dataset.csv
│   └── product_category_name_translation.csv
├── output
│   ├── docs
│   │   ├── analysis_orders.csv
│   │   ├── prep_log.txt
│   │   └── results.json
│   └── figures
│       ├── 01_distribution.png
│       ├── 02_eda.png
│       ├── 03_tests.png
│       ├── 04_regression.png
│       ├── 05_timeseries.png
│       └── 06_model.png
├── src
│   ├── 01_prepare.py
│   ├── 02_analysis.py
│   ├── 03_model.py
│   └── style.py
├── .gitignore
├── README.md
├── main.py
└── requirements.txt
```

## Setup and execution

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the complete pipeline from the project root:

```powershell
python main.py
```

The stages can also be run individually:

```powershell
python src/01_prepare.py
python src/02_analysis.py
python src/03_model.py
```

## Project information

This project was completed as the **final project for the Statistics and Data Analysis course taught by Prof. Atil Ahmed**.

## Project objective

The project examines delivery performance in the Brazilian Olist e-commerce marketplace. It investigates how long orders take to arrive, how often they arrive after the estimated delivery date, and which geographic, product, freight and operational factors are associated with delivery performance.

The analysis addresses three main questions:

1. How is delivery time distributed, and is a normal distribution a suitable description?
2. Which states, categories and distance-related factors are associated with slower or late deliveries?
3. Can a late delivery be predicted before dispatch using information available with the order?

The project combines descriptive statistics, exploratory data analysis, hypothesis testing, correlation analysis, linear regression, time-series analysis and machine learning.

## Business questions answered

1. **How long does a typical Olist order take to be delivered?**  
   **About 10.22 days median, or 12.56 days mean.**

2. **How often are orders delivered late?**  
   **8.11% overall.**

3. **Which customer state has the fastest delivery performance?**  
   **São Paulo (SP), at 8.8 days on average with a 5.9% late rate.**

4. **Which customer state has the slowest delivery performance?**  
   **Alagoas (AL), at 24.5 days on average with a 23.9% late rate.**

5. **How much faster are same-state deliveries than cross-state deliveries?**  
   **Same-state orders average 7.95 days; cross-state orders average 15.15 days, a difference of 7.21 days.**

6. **Does cross-state delivery increase the likelihood of lateness?**  
   **Yes. The late rate is 6.06% for same-state orders and 9.27% for cross-state orders.**

7. **Is delivery-time difference across the five largest product categories significant?**  
   **Yes. Mean delivery time differs across categories, ranging from 12.09 to 13.19 days.**

8. **What is the strongest measured relationship with delivery time?**  
   **Estimated delivery time, with a Spearman correlation of 0.522. Freight value has the next clearly visible relationship at 0.381.**

9. **How much of delivery-time variation does the regression explain?**  
   **33.15% of the log-delivery-time variation, with an adjusted R-squared of 33.14%.**

10. **How does delivery change during demand spikes?**  
    **During the 2017 Black Friday period, mean delivery time increased from 12.24 days to 15.86 days over the following four weeks, a 30% deterioration.**

11. **How can the late-delivery risk model be used operationally?**  
    **Only for risk-based triage and monitoring. The random forest has a 6.92% PR-AUC versus a 6.31% baseline, so it is not accurate enough for guaranteed individual decisions.**

12. **Which factors have the highest feature importance in the final random forest?**  
    **Purchase month, freight value, package volume, package price, package weight and the São Paulo customer state.**

## Dataset

The project uses the Brazilian E-Commerce Public Dataset from Olist, published on Kaggle under the CC BY-NC-SA 4.0 licence.

The original dataset contains anonymised information about Olist marketplace orders from September 2016 through August 2018. This project uses nine related CSV tables:

| File                                    | Main purpose                                                                    |
| --------------------------------------- | ------------------------------------------------------------------------------- |
| `olist_orders_dataset.csv`              | Order status and purchase, approval, carrier and delivery dates                 |
| `olist_order_items_dataset.csv`         | Products, sellers, prices and freight charges                                   |
| `olist_customers_dataset.csv`           | Customer location                                                               |
| `olist_sellers_dataset.csv`             | Seller location                                                                 |
| `olist_products_dataset.csv`            | Product category and dimensions                                                 |
| `product_category_name_translation.csv` | English product-category names                                                  |
| `olist_order_payments_dataset.csv`      | Payment values and installments                                                 |
| `olist_order_reviews_dataset.csv`       | Customer reviews, retained as source data but not used in the final order table |
| `brazil_code_states.csv`                | Brazilian state reference data                                                  |

## Project methodology

### 1. Data preparation

The preparation stage is performed by [src/01_prepare.py](/C:/Users/Nirmal/Desktop/brazilEcomStatsFinalProject/src/01_prepare.py).

The data is:

- Loaded from all relevant Olist CSV files.
- Converted from text columns into date and datetime values.
- Limited to orders with `order_status = delivered`.
- Checked for missing delivery and purchase timestamps.
- Converted into one row per delivered order.
- Joined with customer, seller, product, category and payment information.
- Aggregated to order level for item count, total price, freight, seller count and main product.
- Used to calculate package volume and whether the seller and customer are in the same state.
- Used to calculate actual delivery days, estimated delivery days and whether the order was late.
- Checked for duplicate order IDs and missing analysis fields.
- Used to create date, month, week and weekday features.
- Checked for extreme delivery times. Orders above the 99th percentile were flagged but not removed.

The final analysis table contains **96,454 delivered orders** and is saved as [output/docs/analysis_orders.csv](/C:/Users/Nirmal/Desktop/brazilEcomStatsFinalProject/output/docs/analysis_orders.csv).

The cleaning history is stored in [output/docs/prep_log.txt](/C:/Users/Nirmal/Desktop/brazilEcomStatsFinalProject/output/docs/prep_log.txt).

### 2. Descriptive statistics and distributions

[src/02_analysis.py](/C:/Users/Nirmal/Desktop/brazilEcomStatsFinalProject/src/02_analysis.py) calculates the mean, median, standard deviation, quartiles, skewness, kurtosis and range of actual delivery time.

It also:

- Compares the observed distribution with normal and lognormal distributions.
- Calculates the proportion of observed and model-predicted deliveries longer than 30 days.
- Creates histogram and probability-plot visuals.
- Uses Shapiro-Wilk tests as a normality check to guide the choice of statistical test.

The delivery distribution is right-skewed. It is more closely described by a lognormal shape than by a normal distribution.

### 3. Exploratory data analysis

EDA compares delivery performance across:

- Customer states.
- Five major product categories.
- Freight values.
- Same-state and cross-state deliveries.
- Late-delivery rates.

The visual results are saved in [output/figures/](/C:/Users/Nirmal/Desktop/brazilEcomStatsFinalProject/output/figures).

### 4. Hypothesis testing

Only the tests necessary for the project questions were used:

- **Mann-Whitney U test:** Compares delivery-time distributions for same-state and cross-state independent groups.
- **Kruskal-Wallis test:** Compares delivery-time distributions across the five largest product categories.
- **Chi-square test:** Tests whether late-delivery status is associated with same-state versus cross-state delivery.
- **Shapiro-Wilk test:** Checks normality to support test selection.

Paired tests, repeated-measures tests, independent two-sample parametric tests and ANOVA were not required because the final comparisons are independent, categorical or distribution-based.

### 5. Correlation and regression

The project uses Spearman correlation because delivery time is not normally distributed.

It also fits an ordinary least squares regression on log-transformed delivery time. Robust HC3 standard errors are used for statistical reliability. The explanatory variables include freight, product weight, volume, price, item count, same-state status and estimated delivery time.

The dependent variable is:

`log(delivery_days)`

The purpose is to estimate the association between each variable and delivery time while holding the other variables in the model constant.

### 6. Time-series analysis

The order records are aggregated into weekly and monthly periods. The time-series analysis includes:

- Weekly order volume.
- Weekly average delivery time.
- Four-week moving averages.
- STL decomposition of monthly order volume.
- Trend and seasonal components.
- A Black Friday demand-shock study.

This section tests whether major sales periods are associated with higher order volume and slower deliveries.

### 7. Machine learning

[src/03_model.py](/C:/Users/Nirmal/Desktop/brazilEcomStatsFinalProject/src/03_model.py) predicts whether an order will arrive late.

The prediction models use:

- Freight value.
- Log-transformed weight, volume and price.
- Number of items.
- Number of sellers.
- Number of payment installments.
- Same-state status.
- Purchase month.
- Customer state.
- Seller state.

The target variable is `is_late`.

The project uses:

- Logistic regression.
- Random forest classification.
- Median imputation for missing numerical values.
- Standardisation for numerical features.
- One-hot encoding for state features.
- Three expanding chronological cross-validation splits.
- Hyperparameter selection based on PR-AUC.
- Sigmoid probability calibration.
- F1-based threshold selection from the rolling training folds.

The first 75% of orders are used for training and validation. The latest 25% are held out for testing. The split prevents future orders from entering the training process.

## Main results

### Final prepared dataset

- Raw orders: 99,441
- Raw items: 112,650
- Delivered orders before cleaning: 96,478
- Final analysis orders: 96,454
- Overall late-delivery rate: 8.11%
- Date range: September 15, 2016 to August 29, 2018

Eight delivered orders were removed because they had no customer-delivery timestamp. Sixteen rows were removed because one or more required product dimensions were missing. These represent 24 rows, or less than 0.03% of the final delivered-order population.

### Delivery-time distribution

- Mean delivery time: 12.56 days
- Median delivery time: 10.22 days
- Standard deviation: 9.55 days
- First quartile: 6.77 days
- Third quartile: 15.72 days
- Minimum: 0.53 days
- Maximum: 209.63 days
- Skewness: 3.834
- Excess kurtosis: 39.319

The median is substantially lower than the mean, showing a long right tail. Empirical probability of delivery in more than 30 days is 4.72%. The normal model estimates 3.38%, while the lognormal model estimates 5.37%. A normal distribution also assigns probability to impossible negative delivery times.

### State-level results

Fastest states:

| State | Mean delivery time | Late rate |
| ----- | -----------------: | --------: |
| SP    |           8.8 days |      5.9% |
| PR    |          12.0 days |      5.0% |
| MG    |          12.0 days |      5.6% |
| DF    |          13.0 days |      7.1% |
| SC    |          15.0 days |      9.8% |

Slowest states:

| State | Mean delivery time | Late rate |
| ----- | -----------------: | --------: |
| AL    |          24.5 days |     23.9% |
| PA    |          23.8 days |     12.4% |
| MA    |          21.6 days |     19.7% |
| SE    |          21.5 days |     15.2% |
| CE    |          21.3 days |     15.3% |

SP is approximately 15.7 days faster than AL on average. Geography is therefore a major operational factor.

### Hypothesis-testing results

**Same-state versus cross-state delivery time**

Shapiro-Wilk tests on 5,000-order samples reject normality for both groups. Therefore, the Mann-Whitney U test is used.

- Same-state mean: 7.95 days
- Cross-state mean: 15.15 days
- Mean difference: 7.21 days
- Mann-Whitney U result: statistically significant with p < 0.001

**Category comparison**

The delivery-time distributions for the five largest categories are compared using the Kruskal-Wallis test.

- p-value: less than 0.001
- This shows that at least one category distribution differs from the others.
- Mean delivery times range from approximately 12.09 to 13.19 days for the top categories.

**Same-state status and late delivery**

A chi-square test compares state relationship and late-delivery status.

- Same-state late rate: 6.06%
- Cross-state late rate: 9.27%
- Chi-square: 306.1
- Degrees of freedom: 1
- p-value: less than 0.001

The result shows a statistically significant association between cross-state delivery and a higher late-delivery rate.

### Correlation and regression results

The Spearman correlation between freight value and delivery time is **0.381**, showing a moderate positive monotonic relationship.

Estimated delivery days has the strongest Spearman correlation with actual delivery time at **0.522**.

The log-linear OLS model has:

- R-squared: 0.3315
- Adjusted R-squared: 0.3314
- 96,454 observations

The same-state coefficient is approximately -0.4511. Holding the included variables constant, an order delivered within the customer's state is associated with about 36% shorter log-scale delivery time.

Freight, weight, item count and estimated delivery time are statistically significant in the model. Product volume and price are not significant at the 0.05 level.

This is an observational result, so the coefficients should be interpreted as associations rather than causal effects.

### Time-series and Black Friday results

The analysis covers 86 weekly periods from January 2017 to September 2018.

- Weekly order volume increased from an average of approximately 256 orders in the first four weeks to 1,235 in the final four weeks.
- The STL trend component increased by approximately 6,241 monthly orders from the beginning to the end of the available period.
- The peak weekly order volume was 2,915 in the week starting November 26, 2017.

For the 2017 Black Friday period:

- Orders that week: 2,915
- Previous eight-week average: 1,039 orders
- Demand increase: approximately 2.8 times the baseline
- Mean delivery time before the shock: 12.24 days
- Mean delivery time after the following four weeks: 15.86 days
- Increase: approximately 30%

This indicates that demand spikes can produce a temporary delivery-performance deterioration.

### Machine-learning results

The chronological test period begins on May 5, 2018.

- Training orders: 72,340
- Test orders: 24,114
- Training late rate: 8.72%
- Test late rate: 6.31%
- Test baseline PR-AUC: 0.0631

**Logistic regression**

- Accuracy: 36.98%
- Precision: 7.06%
- Recall: 73.96%
- F1: 0.129
- ROC-AUC: 0.540
- PR-AUC: 0.0682
- Brier score: 0.0621
- Selected threshold: 0.088

**Random forest**

- Accuracy: 34.32%
- Precision: 6.97%
- Recall: 76.27%
- F1: 0.1278
- ROC-AUC: 0.5473
- PR-AUC: 0.0692
- Brier score: 0.0598
- Selected threshold: 0.0646

The random forest has the higher rolling PR-AUC and test PR-AUC, so it is selected as the final model. However, its PR-AUC is only slightly above the 0.0631 prevalence baseline. The model therefore provides weak but useful early-warning signal rather than reliable individual prediction.

The most important random-forest variables are:

1. Purchase month
2. Freight value
3. Log-transformed volume
4. Log-transformed price
5. Log-transformed weight
6. São Paulo customer state
7. Same-state status

## Conclusions

The project finds that geographic distance is the strongest practical delivery factor. Cross-state orders take much longer and miss the estimated date more often. Product category differences exist, but they are smaller than the state-level effect.

The delivery-time distribution is strongly right-skewed and is better represented by a lognormal distribution than by a normal distribution. This should be considered when creating service-level targets or operational forecasts.

Demand shocks have a measurable impact. The 2017 Black Friday period increased volume substantially and was followed by a roughly 30% increase in mean delivery time.

The late-delivery classifier achieves modest ranking performance. It should be used for triage and risk monitoring rather than guaranteed individual outcomes.

## Limitations

- The data represents one marketplace over a limited two-year period.
- The study is observational, so it does not prove causality.
- Carrier details, route delays, weather, warehouse capacity and seller dispatch schedules are not fully represented.
- Estimated delivery time may already reflect expected congestion or distance.
- The low late-delivery rate makes the prediction task imbalanced.
- Accuracy is not treated as the primary machine-learning metric because predicting every order as on time would be deceptively accurate.

## Data source and licensing

Brazilian E-Commerce Public Dataset by Olist, published on Kaggle under CC BY-NC-SA 4.0. The project uses anonymised marketplace orders from September 2016 through August 2018.
