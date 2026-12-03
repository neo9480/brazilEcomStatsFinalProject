"""
RM402E Group Project - Olist Brazilian E-Commerce
Step 2: the five blocks required by the brief.
  1 descriptive statistics, probability and distributions
  2 exploratory data analysis
  3 hypothesis testing and confidence intervals
  4 linear regression and correlation
  5 time series analysis
  (+ a late-delivery classifier, chronologically split)
Outputs: output/figures/*.png and output/docs/results.json
"""

import os, json, sys, warnings

warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
import statsmodels.api as sm
from statsmodels.tsa.seasonal import STL
import matplotlib.dates as mdates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import style

style.apply()
A, HI, INK, MUTED = style.ACCENT, style.HI, style.INK, style.MUTED

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGURES = os.path.join(HERE, "output", "figures")
DOCS = os.path.join(HERE, "output", "docs")
os.makedirs(FIGURES, exist_ok=True)
# Collect scalar results for later modeling and presentation stages.
R = {}

# Load the prepared order-level data and record its coverage.
df = pd.read_csv(
    os.path.join(DOCS, "analysis_orders.csv"),
    parse_dates=["order_purchase_timestamp", "purchase_week"],
)
print(f"loaded {len(df):,} orders")
R["n_orders"] = int(len(df))
R["date_min"] = str(df.order_purchase_timestamp.min().date())
R["date_max"] = str(df.order_purchase_timestamp.max().date())

# Block 1: describe delivery times and compare distribution fits.
print("\n[1] descriptive statistics and distribution")
x = df.delivery_days
R["desc"] = {
    k: round(float(v), 3)
    for k, v in dict(
        n=len(x),
        mean=x.mean(),
        sd=x.std(),
        median=x.median(),
        q1=x.quantile(0.25),
        q3=x.quantile(0.75),
        skew=x.skew(),
        kurtosis=x.kurtosis(),
        min=x.min(),
        max=x.max(),
    ).items()
}
R["desc"]["n"] = int(len(x))

mu, sd = x.mean(), x.std()
R["p_gt30_normal"] = round(float(stats.norm.sf(30, mu, sd)), 4)
R["p_gt30_empirical"] = round(float((x > 30).mean()), 4)
R["p_neg_normal"] = round(float(stats.norm.cdf(0, mu, sd)), 4)
# Fit a lognormal distribution with a zero location so delivery time stays positive.
sh, loc, sc = stats.lognorm.fit(x, floc=0)
R["p_gt30_lognormal"] = round(float(stats.lognorm.sf(30, sh, loc, sc)), 4)
R["lognorm"] = {"shape": round(float(sh), 4), "scale": round(float(sc), 3)}
samp = x.sample(5000, random_state=0)

fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
# Histogram and fitted density curves show the long right tail and compare model fit.
ax = axes[0]
ax.hist(
    x[x <= 60],
    bins=60,
    color=A[0],
    edgecolor=style.PANEL,
    linewidth=0.4,
    density=True,
    label="observed",
)
g = np.linspace(0.1, 60, 400)
ax.plot(
    g, stats.norm.pdf(g, mu, sd), color=HI, lw=2, label=f"Normal({mu:.1f}, {sd:.1f})"
)
ax.plot(
    g,
    stats.lognorm.pdf(g, sh, loc, sc),
    color=A[2],
    lw=2,
    ls="--",
    label="Lognormal fit",
)
ax.set_title("Delivery time is right-skewed, not Normal")
ax.set_xlabel("Delivery time (days)")
ax.set_ylabel("Density")
ax.legend(fontsize=9)

# Normal Q-Q plot: upper-tail points departing from the line show non-normality.
ax = axes[1]
stats.probplot(samp, dist="norm", plot=ax)
ax.get_lines()[0].set(marker="o", ms=2.5, color=A[0], alpha=0.5)
ax.get_lines()[1].set(color=HI, lw=2)
ax.set_title("Normal Q-Q plot: heavy right tail")
ax.set_xlabel("Theoretical quantiles")
ax.set_ylabel("Sample quantiles")

# Log-time Q-Q plot: points closer to the line support a lognormal shape.
ax = axes[2]
lx = np.log(samp)
stats.probplot(lx, dist="norm", plot=ax)
ax.get_lines()[0].set(marker="o", ms=2.5, color=A[2], alpha=0.5)
ax.get_lines()[1].set(color=HI, lw=2)
ax.set_title("Q-Q plot of log(delivery time): close to Normal")
ax.set_xlabel("Theoretical quantiles")
ax.set_ylabel("Sample quantiles")
fig.suptitle(
    "Block 1 - Distribution of delivery time",
    color=INK,
    fontsize=14,
    fontweight="bold",
    y=1.03,
)
style.finish(fig, os.path.join(FIGURES, "01_distribution.png"))

# Block 2: compare delivery time and lateness across states, categories and freight.
print("\n[2] exploratory data analysis")
state = (
    df.groupby("customer_state")
    .agg(
        n=("order_id", "size"), days=("delivery_days", "mean"), late=("is_late", "mean")
    )
    .query("n >= 300")
    .sort_values("days")
)
R["state_best"] = [
    [s, round(r.days, 1), round(r.late * 100, 1)] for s, r in state.head(5).iterrows()
]
R["state_worst"] = [
    [s, round(r.days, 1), round(r.late * 100, 1)]
    for s, r in state.tail(5).iloc[::-1].iterrows()
]

cat = (
    df.groupby("category")
    .agg(
        n=("order_id", "size"),
        days=("delivery_days", "mean"),
        late=("is_late", "mean"),
        freight=("freight_value", "mean"),
    )
    .query("n >= 500")
    .sort_values("n", ascending=False)
)
R["top_categories"] = [
    [c, int(r.n), round(r.days, 1), round(r.late * 100, 1)]
    for c, r in cat.head(8).iterrows()
]
R["late_rate"] = round(float(df.is_late.mean() * 100), 2)

fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6))
# Horizontal bars rank states by mean delivery time and highlight slower-than-median states.
ax = axes[0]
s = state.sort_values("days")
ax.barh(
    s.index,
    s.days,
    color=[HI if v > s.days.median() else A[0] for v in s.days],
    height=0.72,
)
ax.set_title("Mean delivery time by customer state")
ax.set_xlabel("Days")
ax.tick_params(labelsize=8)
ax.grid(axis="y", visible=False)

# Horizontal bars compare delivery times across the ten largest product categories.
ax = axes[1]
c = cat.head(10).sort_values("days")
ax.barh([t.replace("_", " ")[:22] for t in c.index], c.days, color=A[2], height=0.72)
ax.set_title("Mean delivery time, 10 largest categories")
ax.set_xlabel("Days")
ax.tick_params(labelsize=8)
ax.grid(axis="y", visible=False)

# Scatter plot compares freight and delivery time, with color separating state matches.
ax = axes[2]
sub = df.sample(6000, random_state=1)
for i, (lab, m) in enumerate(
    [("same state", sub.same_state == 1), ("different state", sub.same_state == 0)]
):
    ax.scatter(
        sub.loc[m, "freight_value"],
        sub.loc[m, "delivery_days"],
        s=5,
        alpha=0.35,
        color=A[i * 2],
        label=lab,
    )
ax.set_xlim(0, 80)
ax.set_ylim(0, 70)
ax.set_title("Freight paid vs delivery time")
ax.set_xlabel("Freight value (BRL)")
ax.set_ylabel("Delivery time (days)")
ax.legend(fontsize=9, markerscale=3)
fig.suptitle(
    "Block 2 - Where and what is slow",
    color=INK,
    fontsize=14,
    fontweight="bold",
    y=1.03,
)
style.finish(fig, os.path.join(FIGURES, "02_eda.png"))

# Block 3: test group differences using methods suited to the data.
print("\n[3] hypothesis testing")
same = df.loc[df.same_state == 1, "delivery_days"]
diff = df.loc[df.same_state == 0, "delivery_days"]

same_sample = same.sample(5000, random_state=10)
diff_sample = diff.sample(5000, random_state=11)
shapiro_same_p = float(stats.shapiro(same_sample).pvalue)
shapiro_diff_p = float(stats.shapiro(diff_sample).pvalue)
mw = stats.mannwhitneyu(same, diff, alternative="two-sided")
n1, n2 = len(same), len(diff)
md = same.mean() - diff.mean()
R["test1"] = dict(
    name="Same-state vs cross-state delivery time (Mann-Whitney U)",
    n_same=int(n1),
    n_diff=int(n2),
    mean_same=round(float(same.mean()), 2),
    mean_diff=round(float(diff.mean()), 2),
    shapiro_p_same=shapiro_same_p,
    shapiro_p_diff=shapiro_diff_p,
    mw_p=float(mw.pvalue),
    mean_difference=round(float(md), 2),
)

# Test whether late-delivery status is associated with same-state shipping.
k1, k2 = int(df.loc[df.same_state == 1, "is_late"].sum()), int(
    df.loc[df.same_state == 0, "is_late"].sum()
)
p1, p2 = k1 / n1, k2 / n2
contingency = [[k1, n1 - k1], [k2, n2 - k2]]
chi2, chi2_p, dof, expected = stats.chi2_contingency(contingency)
R["test2"] = dict(
    name="Late-delivery rate, same-state vs cross-state",
    p_same=round(p1 * 100, 2),
    p_diff=round(p2 * 100, 2),
    chi2=round(float(chi2), 2),
    dof=int(dof),
    p_value=float(chi2_p),
)

# Compare the five largest categories with a non-parametric omnibus test.
top5 = cat.head(5).index.tolist()
groups = [df.loc[df.category == c, "delivery_days"].values for c in top5]
R["test3"] = dict(
    name="Delivery time across the five largest categories (Kruskal-Wallis)",
    groups=top5,
    kruskal_p=float(stats.kruskal(*groups).pvalue),
    means={
        c: round(float(df.loc[df.category == c, "delivery_days"].mean()), 2)
        for c in top5
    },
)

fig, axes = plt.subplots(1, 3, figsize=(16.2, 4.6))
# Box plots compare delivery-time distributions; the display is capped at 60 days.
ax = axes[0]
bp = ax.boxplot(
    [same.clip(upper=60), diff.clip(upper=60)],
    tick_labels=["Same state", "Different state"],
    patch_artist=True,
    showfliers=False,
    widths=0.5,
)
for p, c in zip(bp["boxes"], [A[2], A[3]]):
    p.set(facecolor=c, alpha=0.75, edgecolor=INK, linewidth=1)
for e in ("whiskers", "caps", "medians"):
    for ln in bp[e]:
        ln.set(color=INK, linewidth=1.2)
ax.set_title(f"Mann-Whitney U: p < 0.001\nmean difference {md:.1f} days")
ax.set_ylabel("Delivery time (days)")
ax.grid(axis="x", visible=False)

# Bar chart compares late-order rates; the chi-square statistic tests their association.
ax = axes[1]
ax.bar(
    ["Same state", "Different state"],
    [p1 * 100, p2 * 100],
    color=[A[2], A[3]],
    width=0.5,
)
for i, v in enumerate([p1 * 100, p2 * 100]):
    ax.text(i, v + 0.2, f"{v:.1f}%", ha="center", color=INK, fontweight="bold")
ax.set_title(
    f"Chi-square test: \u03c7\u00b2 = {chi2:.1f}, dof = {dof}, p < 0.001"
)
ax.set_ylabel("Late deliveries (%)")
ax.grid(axis="x", visible=False)

# Mean and approximate 95% confidence intervals compare the five largest categories.
ax = axes[2]
m = [df.loc[df.category == c, "delivery_days"].mean() for c in top5]
e95 = [1.96 * df.loc[df.category == c, "delivery_days"].sem() for c in top5]
lbl = [
    c.replace("_", " ").replace("computers accessories", "computers acc.")[:16]
    for c in top5
]
ax.errorbar(
    m,
    range(len(top5)),
    xerr=e95,
    fmt="o",
    color=HI,
    ecolor=A[0],
    elinewidth=2,
    capsize=5,
    ms=8,
)
ax.set_yticks(range(len(top5)))
ax.set_yticklabels(lbl, fontsize=9)
ax.set_title("Mean delivery time with 95% CI\nKruskal-Wallis p < 0.001")
ax.set_xlabel("Days")
ax.grid(axis="y", visible=False)
fig.subplots_adjust(wspace=0.42)
fig.suptitle(
    "Block 3 - Hypothesis testing and confidence intervals",
    color=INK,
    fontsize=14,
    fontweight="bold",
    y=1.03,
)
style.finish(fig, os.path.join(FIGURES, "03_tests.png"))

# Block 4: measure rank correlations and fit a robust log-scale regression.
print("\n[4] correlation and regression")
num = [
    "delivery_days",
    "freight_value",
    "price",
    "weight_g",
    "volume_cm3",
    "n_items",
    "estimated_days",
]
corr = df[num].corr(method="spearman")
R["corr_with_target"] = {
    c: round(float(corr.loc["delivery_days", c]), 3)
    for c in num
    if c != "delivery_days"
}
R["spearman_freight"] = round(
    float(stats.spearmanr(df.freight_value, df.delivery_days).statistic), 3
)

mdl = df.copy()
mdl["log_weight"] = np.log1p(mdl.weight_g)
mdl["log_volume"] = np.log1p(mdl.volume_cm3)
mdl["log_price"] = np.log1p(mdl.price)
# Log-transform skewed predictors; HC3 errors below account for heteroscedasticity.
X = mdl[
    [
        "freight_value",
        "log_weight",
        "log_volume",
        "log_price",
        "n_items",
        "same_state",
        "estimated_days",
    ]
].astype(float)
X = sm.add_constant(X)
y = np.log(mdl.delivery_days)
ols = sm.OLS(y, X).fit(cov_type="HC3")
R["ols"] = dict(
    target="log(delivery_days)",
    n=int(ols.nobs),
    r2=round(float(ols.rsquared), 4),
    adj_r2=round(float(ols.rsquared_adj), 4),
    f_p=float(ols.f_pvalue),
    coef={
        k: [round(float(ols.params[k]), 4), float(ols.pvalues[k])]
        for k in ols.params.index
    },
)
print(ols.summary().tables[1])

fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6))
# Heatmap shows Spearman rank correlations; stronger colors indicate larger relationships.
ax = axes[0]
im = ax.imshow(corr.values, cmap="viridis", vmin=-1, vmax=1)
lbl = [c.replace("_", " ") for c in num]
ax.set_xticks(range(len(num)))
ax.set_xticklabels(lbl, rotation=40, ha="right", fontsize=8)
ax.set_yticks(range(len(num)))
ax.set_yticklabels(lbl, fontsize=8)
for i in range(len(num)):
    for j in range(len(num)):
        ax.text(
            j,
            i,
            f"{corr.values[i,j]:.2f}",
            ha="center",
            va="center",
            color=INK if abs(corr.values[i, j]) < 0.6 else style.BG,
            fontsize=7.5,
        )
ax.grid(False)
ax.set_title("Spearman correlation matrix")
cb = fig.colorbar(im, ax=ax, fraction=0.046)
cb.ax.tick_params(colors=MUTED)
cb.outline.set_edgecolor(style.GRID)

# Binned line plot shows how average delivery time changes across freight-value groups.
ax = axes[1]
b = mdl.groupby(pd.qcut(mdl.freight_value, 20, duplicates="drop"), observed=True).agg(
    f=("freight_value", "mean"), d=("delivery_days", "mean")
)
ax.plot(b.f, b.d, "o-", color=HI, lw=2, ms=6)
ax.set_title(
    f"Delivery time vs freight, binned\nSpearman r = {corr.loc['delivery_days','freight_value']:.2f}"
)
ax.set_xlabel("Freight value (BRL, bin mean)")
ax.set_ylabel("Mean delivery time (days)")

# Residual-versus-fitted scatter checks for systematic patterns left by the regression.
ax = axes[2]
fitted, resid = ols.fittedvalues, ols.resid
idx = np.random.RandomState(0).choice(len(fitted), 5000, replace=False)
ax.scatter(fitted.iloc[idx], resid.iloc[idx], s=4, alpha=0.3, color=A[0])
ax.axhline(0, color=HI, lw=1.5)
ax.set_title(f"Residuals vs fitted\nadj. R-squared = {ols.rsquared_adj:.3f}")
ax.set_xlabel("Fitted log(delivery days)")
ax.set_ylabel("Residual")
fig.subplots_adjust(wspace=0.34)
fig.suptitle(
    "Block 4 - Correlation and linear regression",
    color=INK,
    fontsize=14,
    fontweight="bold",
    y=1.03,
)
style.finish(fig, os.path.join(FIGURES, "04_regression.png"))

# Block 5: summarize weekly performance and decompose monthly demand.
print("\n[5] time series")
ts = df[df.order_purchase_timestamp >= "2017-01-01"].copy()
wk = (
    ts.set_index("order_purchase_timestamp")
    .resample("W")
    .agg(
        orders=("order_id", "size"),
        days=("delivery_days", "mean"),
        late=("is_late", "mean"),
    )
)
wk = wk[wk.orders > 50]
R["ts"] = dict(
    start=str(wk.index.min().date()),
    end=str(wk.index.max().date()),
    n_weeks=int(len(wk)),
    peak_week=str(wk.orders.idxmax().date()),
    peak_orders=int(wk.orders.max()),
    orders_first=int(wk.orders.iloc[:4].mean()),
    orders_last=int(wk.orders.iloc[-4:].mean()),
)

monthly = (
    ts.set_index("order_purchase_timestamp")
    .resample("ME")
    .agg(orders=("order_id", "size"), days=("delivery_days", "mean"))
)
monthly = monthly[monthly.orders > 100]
stl = STL(monthly.orders, period=12, robust=True).fit()
R["ts"]["stl_trend_change"] = round(float(stl.trend.iloc[-1] - stl.trend.iloc[0]), 1)

# Anchor the demand-shock comparison to the nearest observed week.
bf = pd.Timestamp("2017-11-24")
bf_week = wk.index[np.argmin(np.abs(wk.index - bf))]
after = wk.loc[bf_week : bf_week + pd.Timedelta(days=28), "days"]
base = wk.loc[bf_week - pd.Timedelta(days=56) : bf_week - pd.Timedelta(days=7), "days"]
R["black_friday"] = dict(
    week=str(bf_week.date()),
    orders_that_week=int(wk.loc[bf_week, "orders"]),
    baseline_orders=int(
        wk.loc[
            bf_week - pd.Timedelta(days=56) : bf_week - pd.Timedelta(days=7), "orders"
        ].mean()
    ),
    days_before=round(float(base.mean()), 2),
    days_after=round(float(after.mean()), 2),
)

fig, axes = plt.subplots(2, 2, figsize=(17.0, 6.6))
# Weekly order line and four-week average show demand growth; the marker locates Black Friday.
ax = axes[0, 0]
ax.plot(wk.index, wk.orders, color=A[0], lw=1.4, label="weekly orders")
ax.plot(
    wk.index,
    wk.orders.rolling(4, center=True).mean(),
    color=HI,
    lw=2.4,
    label="4-week moving average",
)
ax.axvline(bf_week, color=A[3], ls="--", lw=1.6)
ax.annotate(
    "Black Friday 2017",
    xy=(bf_week, wk.orders.max() * 0.96),
    xytext=(-110, -6),
    textcoords="offset points",
    color=A[3],
    fontsize=9,
    fontweight="bold",
)
ax.set_title("Weekly order volume")
ax.set_ylabel("Orders")
ax.legend(fontsize=9)

# Weekly delivery-time line shows service changes around the marked demand shock.
ax = axes[0, 1]
ax.plot(wk.index, wk.days, color=A[2], lw=1.4, label="weekly mean delivery time")
ax.plot(
    wk.index,
    wk.days.rolling(4, center=True).mean(),
    color=HI,
    lw=2.4,
    label="4-week moving average",
)
ax.axvline(bf_week, color=A[3], ls="--", lw=1.6)
ax.set_title("Weekly mean delivery time")
ax.set_ylabel("Days")
ax.legend(fontsize=9)

# STL trend isolates the long-term direction of monthly order volume.
ax = axes[1, 0]
ax.plot(stl.trend.index, stl.trend, color=HI, lw=2.4)
ax.set_title("STL trend component, monthly orders")
ax.set_ylabel("Orders")

# STL seasonal component shows recurring within-year deviations from the trend.
ax = axes[1, 1]
ax.plot(stl.seasonal.index, stl.seasonal, color=A[4], lw=2)
ax.axhline(0, color=MUTED, lw=0.8)
ax.set_title("STL seasonal component")
ax.set_ylabel("Deviation from trend")
for a in axes.ravel():
    a.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    a.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    for lab in a.get_xticklabels():
        lab.set_rotation(0)
        lab.set_fontsize(9)
fig.subplots_adjust(hspace=0.42, wspace=0.18)
fig.suptitle(
    "Block 5 - Time series of demand and delivery performance",
    color=INK,
    fontsize=15,
    fontweight="bold",
    y=1.0,
)
style.finish(fig, os.path.join(FIGURES, "05_timeseries.png"))

results_path = os.path.join(DOCS, "results.json")
# Save results in JSON so the model and presentation can reuse them.
with open(results_path, "w", encoding="utf-8") as results_file:
    json.dump(R, results_file, indent=2, default=str)
print("\nresults ->", results_path)
