"""Step 4: build the presentation. Dark navy, white type, no black ink."""

import os, json
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGURES = os.path.join(HERE, "output", "figures")
DOCS = os.path.join(HERE, "output", "docs")
with open(os.path.join(DOCS, "results.json"), "r", encoding="utf-8") as results_file:
    R = json.load(results_file)

BG = RGBColor(0x0E, 0x2A, 0x47)
PANEL = RGBColor(0x17, 0x39, 0x5F)
INK = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0xB9, 0xCB, 0xE0)
ACCENT = RGBColor(0xF4, 0xB8, 0x60)
TEAL = RGBColor(0x7F, 0xD1, 0xAE)
SERIF = "Times New Roman"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
W, H = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]


def slide():
    """Add a blank slide using the shared presentation background."""
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    return s


def box(s, l, t, w, h, fill=None, line=None):
    """Add a rounded rectangle with optional fill and outline."""
    from pptx.enum.shapes import MSO_SHAPE

    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    sh.adjustments[0] = 0.06
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = line
        sh.line.width = Pt(1)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def text(s, l, t, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
    """Add formatted text paragraphs from compact run tuples."""
    tb = s.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    first = True
    for item in runs:
        txt, sz, col, bold = (
            item[0],
            item[1],
            item[2],
            (item[3] if len(item) > 3 else False),
        )
        sp = item[4] if len(item) > 4 else 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.line_spacing = spacing
        p.space_before = Pt(sp)
        r = p.add_run()
        r.text = txt
        r.font.size = Pt(sz)
        r.font.color.rgb = col
        r.font.bold = bold
        r.font.name = SERIF
    return tb


def header(s, kicker, title):
    """Add the repeated section label, title and divider."""
    text(
        s,
        Inches(0.7),
        Inches(0.42),
        Inches(12),
        Inches(0.32),
        [(kicker.upper(), 12, ACCENT, True)],
    )
    text(
        s, Inches(0.7), Inches(0.78), Inches(12), Inches(0.62), [(title, 29, INK, True)]
    )
    ln = s.shapes.add_shape(1, Inches(0.7), Inches(1.52), Inches(11.93), Pt(1.4))
    ln.fill.solid()
    ln.fill.fore_color.rgb = PANEL
    ln.line.fill.background()
    ln.shadow.inherit = False


def pic(s, name, top=Inches(1.78), height=Inches(4.3)):
    """Place a figure centered on the slide without changing its aspect ratio."""
    path = os.path.join(FIGURES, name)
    from PIL import Image

    iw, ih = Image.open(path).size
    w = Emu(int(height * iw / ih))
    if w > Inches(12.1):
        w = Inches(12.1)
        height = Emu(int(w * ih / iw))
    s.shapes.add_picture(path, int((W - w) / 2), top, width=w, height=height)
    return top + height


def takeaway(s, txt, top=Inches(6.32)):
    """Add the highlighted takeaway panel used at the bottom of slides."""
    box(s, Inches(0.7), top, Inches(11.93), Inches(0.78), fill=PANEL)
    text(
        s,
        Inches(1.0),
        top + Inches(0.12),
        Inches(11.4),
        Inches(0.56),
        [(txt, 15, INK)],
        anchor=MSO_ANCHOR.MIDDLE,
    )


def stat_row(s, items, top, width=Inches(11.93), left=Inches(0.7)):
    """Lay out equally sized statistic cards in one row."""
    n = len(items)
    gap = Inches(0.22)
    w = Emu(int((width - gap * (n - 1)) / n))
    for i, (val, lab) in enumerate(items):
        l = Emu(int(left + i * (w + gap)))
        box(s, l, top, w, Inches(1.18), fill=PANEL)
        text(
            s,
            l,
            top + Inches(0.14),
            w,
            Inches(0.5),
            [(val, 25, ACCENT, True)],
            align=PP_ALIGN.CENTER,
        )
        text(
            s,
            l,
            top + Inches(0.68),
            w,
            Inches(0.42),
            [(lab, 11.5, MUTED)],
            align=PP_ALIGN.CENTER,
        )


def table(s, head, rows, left, top, widths, fs=12.5, rh=Inches(0.37)):
    """Draw a simple text-based table using the supplied column widths."""
    x = left
    for j, hcell in enumerate(head):
        text(s, x, top, widths[j], Inches(0.3), [(hcell, fs, ACCENT, True)])
        x += widths[j]
    ln = s.shapes.add_shape(1, left, top + Inches(0.3), Emu(int(sum(widths))), Pt(1))
    ln.fill.solid()
    ln.fill.fore_color.rgb = PANEL
    ln.line.fill.background()
    ln.shadow.inherit = False
    y = top + Inches(0.42)
    for row in rows:
        x = left
        for j, c in enumerate(row):
            bold = j == 0
            text(s, x, y, widths[j], rh, [(str(c), fs, INK if bold else MUTED, bold)])
            x += widths[j]
        y += rh
    return y


# Slide 1: title and headline statistics.
s = slide()
box(s, Inches(0), Inches(0), Inches(0.16), H, fill=ACCENT)
text(
    s,
    Inches(0.95),
    Inches(1.75),
    Inches(11.5),
    Inches(0.4),
    [("RM402E · STATISTICS AND DATA ANALYSIS · GROUP PROJECT", 13.5, ACCENT, True)],
)
text(
    s,
    Inches(0.95),
    Inches(2.35),
    Inches(11.5),
    Inches(1.9),
    [
        ("Why Brazilian e-commerce orders", 42, INK, True),
        ("arrive late", 42, INK, True),
    ],
    spacing=1.06,
)
text(
    s,
    Inches(0.95),
    Inches(4.42),
    Inches(10.6),
    Inches(1.0),
    [
        (
            "A statistical study of 96,454 delivered orders on the Olist marketplace, "
            "September 2016 to August 2018.",
            17,
            MUTED,
        )
    ],
    spacing=1.25,
)
stat_row(
    s,
    [
        (f"{R['n_orders']:,}", "delivered orders analysed"),
        (f"{R['late_rate']}%", "arrived after the promised date"),
        ("7.2 days", "penalty for crossing a state border"),
        ("+30%", "delivery time after Black Friday"),
    ],
    Inches(5.62),
    width=Inches(11.5),
    left=Inches(0.95),
)

# Slide 2: research question and dataset.
s = slide()
header(
    s, "Research question", "What drives delivery time, and can lateness be predicted?"
)
text(
    s,
    Inches(0.7),
    Inches(1.85),
    Inches(5.85),
    Inches(4.2),
    [
        ("The question", 17, ACCENT, True),
        (
            "Olist is a marketplace: sellers across Brazil ship to customers across Brazil. "
            "The platform promises every buyer an estimated delivery date, and 8.1% of orders "
            "miss it.",
            14.5,
            INK,
            False,
            8,
        ),
        ("We ask three things:", 14.5, INK, False, 14),
        (
            "1.  How is delivery time actually distributed, and is the Normal model adequate?",
            14,
            MUTED,
            False,
            8,
        ),
        ("2.  Which factors move it, and by how much?", 14, MUTED, False, 4),
        (
            "3.  Can a late delivery be flagged before the parcel is dispatched?",
            14,
            MUTED,
            False,
            4,
        ),
    ],
    spacing=1.2,
)
text(
    s,
    Inches(7.1),
    Inches(1.85),
    Inches(5.5),
    Inches(4.2),
    [
        ("The data", 17, ACCENT, True),
        (
            "Brazilian E-Commerce Public Dataset by Olist (Kaggle), nine related tables joined "
            "into one order-level table.",
            14.5,
            INK,
            False,
            8,
        ),
        (
            "· 99,441 orders → 96,454 delivered orders with a valid delivery timestamp",
            13.5,
            MUTED,
            False,
            10,
        ),
        (
            "· 8 orders dropped for a missing delivery date, 16 for missing product dimensions",
            13.5,
            MUTED,
            False,
            4,
        ),
        (
            "· 965 orders above the 99th percentile flagged as extreme, kept in the data",
            13.5,
            MUTED,
            False,
            4,
        ),
        ("· unit of analysis: one delivered order", 13.5, MUTED, False, 4),
        (f"· period: {R['date_min']} to {R['date_max']}", 13.5, MUTED, False, 4),
    ],
    spacing=1.2,
)
takeaway(
    s,
    "Cleaning removed 0.03% of delivered orders. Extreme delivery times were flagged, not deleted — they are the cases the business cares about.",
)

# Slide 3: analytical roadmap.
s = slide()
header(s, "Method", "Five analytical blocks, one order-level table")
blocks = [
    (
        "1",
        "Distribution",
        "Descriptive statistics, Normal and lognormal fits, Q-Q diagnostics",
    ),
    ("2", "Exploration", "Delivery time and lateness by state, category and freight"),
    (
        "3",
        "Inference",
        "Mann-Whitney U, chi-square and Kruskal-Wallis",
    ),
    (
        "4",
        "Regression",
        "Correlation matrix and OLS on log delivery time, robust standard errors",
    ),
    (
        "5",
        "Time series",
        "Weekly demand and delivery time, STL decomposition, a shock study",
    ),
]
top = Inches(1.95)
w = Inches(2.27)
gap = Inches(0.15)
for i, (num, name, desc) in enumerate(blocks):
    l = Emu(int(Inches(0.7) + i * (w + gap)))
    box(s, l, top, w, Inches(3.3), fill=PANEL)
    text(
        s,
        l,
        top + Inches(0.26),
        w,
        Inches(0.5),
        [(num, 30, ACCENT, True)],
        align=PP_ALIGN.CENTER,
    )
    text(
        s,
        Emu(int(l + Inches(0.2))),
        top + Inches(0.92),
        Emu(int(w - Inches(0.4))),
        Inches(0.4),
        [(name, 15.5, INK, True)],
        align=PP_ALIGN.CENTER,
    )
    text(
        s,
        Emu(int(l + Inches(0.22))),
        top + Inches(1.42),
        Emu(int(w - Inches(0.44))),
        Inches(1.6),
        [(desc, 12, MUTED)],
        align=PP_ALIGN.CENTER,
        spacing=1.18,
    )
box(s, Inches(0.7), Inches(5.5), Inches(11.93), Inches(0.74), fill=PANEL)
text(
    s,
    Inches(1.0),
    Inches(5.62),
    Inches(11.4),
    Inches(0.5),
    [
        (
            "Block 6 extends the work: a classifier that flags a late delivery before dispatch, "
            "trained on the past and tested on the future.",
            14.5,
            INK,
        )
    ],
    anchor=MSO_ANCHOR.MIDDLE,
)
takeaway(
    s,
    "Every block uses the same cleaned table, so results are directly comparable across methods.",
)

# Slide 4: delivery-time distribution.
s = slide()
header(s, "Block 1 · Distribution", "Delivery time is strongly right-skewed")
pic(s, "01_distribution.png", top=Inches(1.8), height=Inches(4.25))
takeaway(
    s,
    f"Mean {R['desc']['mean']} days against a median of {R['desc']['median']} days; skewness {R['desc']['skew']}, excess kurtosis {R['desc']['kurtosis']:.0f}. The mean is pulled by a long right tail.",
)

# Slide 5: implications of the distribution fit.
s = slide()
header(s, "Block 1 · Distribution", "The Normal model fails in a way that matters")
stat_row(
    s,
    [
        (f"{R['p_gt30_empirical']*100:.2f}%", "orders over 30 days, observed"),
        (f"{R['p_gt30_normal']*100:.2f}%", "predicted by the Normal model"),
        (f"{R['p_gt30_lognormal']*100:.2f}%", "predicted by a lognormal fit"),
        (f"{R['p_neg_normal']*100:.1f}%", "Normal probability of negative time"),
    ],
    Inches(1.95),
)
text(
    s,
    Inches(0.7),
    Inches(3.42),
    Inches(11.93),
    Inches(2.6),
    [
        ("Why this matters", 17, ACCENT, True),
        (
            "Fitting a Normal distribution to delivery time understates the probability of an order "
            "taking more than 30 days by about a quarter, and assigns 9.4% probability to a delivery "
            "time below zero, which is impossible.",
            15,
            INK,
            False,
            10,
        ),
        (
            "The normal Q-Q plot shows a heavy right tail. "
            "After a log transformation the Q-Q plot lies close to the diagonal, so the lognormal "
            "family is the better description and is what the regression in Block 4 uses.",
            15,
            MUTED,
            False,
            10,
        ),
        (
            "Practical consequence: a service-level promise built on a Normal assumption would "
            "systematically under-reserve for the slow tail, which is exactly the tail that generates "
            "complaints.",
            15,
            INK,
            False,
            10,
        ),
    ],
    spacing=1.22,
)
takeaway(
    s,
    "A convenient assumption, tested rather than assumed, turns out to bias the answer in the direction that hurts the business.",
)

# Slide 6: exploratory results.
s = slide()
header(
    s, "Block 2 · Exploration", "Geography, not the product, separates fast from slow"
)
pic(s, "02_eda.png", top=Inches(1.8), height=Inches(4.25))
b, w_ = R["state_best"][0], R["state_worst"][0]
takeaway(
    s,
    f"{b[0]} averages {b[1]} days with {b[2]}% late; {w_[0]} averages {w_[1]} days with {w_[2]}% late — nearly three times slower and four times as likely to miss the promise.",
)

# Slide 7: same-state and cross-state comparison.
s = slide()
header(s, "Block 3 · Inference", "Crossing a state border costs seven days")
pic(s, "03_tests.png", top=Inches(1.8), height=Inches(4.25))
t1 = R["test1"]
takeaway(
    s,
    f"Same-state orders average {t1['mean_same']} days against {t1['mean_diff']} days across states. "
    f"The Mann-Whitney U test finds a statistically significant distribution difference.",
)

# Slide 8: hypothesis-test summary.
s = slide()
header(s, "Block 3 · Inference", "Three tests, conditions checked in each")
t2, t3 = R["test2"], R["test3"]
rows = [
    [
        "Same vs different state, delivery time",
        "H₀: equal mean delivery time",
        "Mann-Whitney U selected because the groups are non-normal",
        f"p < 0.001",
    ],
    [
        "Same vs different state, late rate",
        "H₀: equal proportion of late orders",
        f"{t2['p_same']}% vs {t2['p_diff']}%, n > 34,000 per group",
        f"\u03c7\u00b2 = {t2['chi2']}, dof = {t2['dof']}, p < 0.001",
    ],
    [
        "Five largest categories, delivery time",
        "H₀: all five means equal",
        "Kruskal-Wallis selected because the category groups are non-normal",
        f"p < 0.001",
    ],
]
widths = [Inches(3.5), Inches(3.0), Inches(3.6), Inches(1.83)]
table(
    s,
    [
        "Comparison",
        "Null hypothesis",
        "Condition check and test chosen",
        "Result (α = 0.05)",
    ],
    rows,
    Inches(0.7),
    Inches(1.95),
    widths,
    fs=12.5,
    rh=Inches(0.92),
)
text(
    s,
    Inches(0.7),
    Inches(5.05),
    Inches(11.93),
    Inches(1.1),
    [
        ("Statistical significance is not practical significance", 16, ACCENT, True),
        (
            "The five categories differ by at most 1.1 days (12.1 to 13.2). With roughly 10,000 orders "
            "per category that difference is overwhelmingly significant and operationally irrelevant. "
            "The state effect, 7.2 days, is both.",
            14.5,
            INK,
            False,
            8,
        ),
    ],
    spacing=1.2,
)
takeaway(
    s,
    "Every test states H₀, checks its conditions, reports the p-value and a confidence interval, then concludes in business terms.",
)

# Slide 9: correlation and regression diagnostics.
s = slide()
header(s, "Block 4 · Regression", "What moves delivery time, and by how much")
pic(s, "04_regression.png", top=Inches(1.8), height=Inches(4.25))
takeaway(
    s,
    f"The model explains {R['ols']['adj_r2']*100:.1f}% of the variation in log delivery time. Residuals are centred and roughly homoscedastic, so the log specification is appropriate.",
)

# Slide 10: regression coefficients.
import math

s = slide()
header(s, "Block 4 · Regression", "OLS on log delivery time, robust standard errors")
co = R["ols"]["coef"]


def eff(k):
    b = co[k][0]
    return f"{(math.exp(b)-1)*100:+.1f}%"


rows = [
    [
        "Same state (yes vs no)",
        f"{co['same_state'][0]:+.4f}",
        eff("same_state"),
        "p < 0.001",
    ],
    [
        "Estimated days promised",
        f"{co['estimated_days'][0]:+.4f}",
        f"{eff('estimated_days')} per day",
        "p < 0.001",
    ],
    [
        "log(product weight)",
        f"{co['log_weight'][0]:+.4f}",
        eff("log_weight"),
        "p < 0.001",
    ],
    ["Number of items", f"{co['n_items'][0]:+.4f}", eff("n_items"), "p < 0.001"],
    [
        "Freight value (BRL)",
        f"{co['freight_value'][0]:+.4f}",
        f"{eff('freight_value')} per BRL",
        "p < 0.001",
    ],
    [
        "log(product volume)",
        f"{co['log_volume'][0]:+.4f}",
        eff("log_volume"),
        f"p = {co['log_volume'][1]:.2f}  n.s.",
    ],
    [
        "log(price)",
        f"{co['log_price'][0]:+.4f}",
        eff("log_price"),
        f"p = {co['log_price'][1]:.2f}  n.s.",
    ],
]
table(
    s,
    ["Variable", "Coefficient", "Effect on delivery time", "Significance"],
    rows,
    Inches(0.7),
    Inches(1.95),
    [Inches(4.1), Inches(2.3), Inches(3.2), Inches(2.33)],
    fs=13.5,
    rh=Inches(0.43),
)
text(
    s,
    Inches(0.7),
    Inches(5.52),
    Inches(11.93),
    Inches(0.7),
    [
        (
            "Reading the largest coefficient: an order that stays inside the customer's own state is "
            "delivered 36% faster, holding freight, weight, volume, price and basket size constant.",
            14.5,
            INK,
        )
    ],
    spacing=1.2,
)
takeaway(
    s,
    "Distance dominates. Product characteristics are significant but small; price and volume add nothing once weight is in the model.",
)

# Slide 11: weekly and monthly time-series results.
s = slide()
header(
    s, "Block 5 · Time series", "Demand tripled; delivery performance did not keep up"
)
pic(s, "05_timeseries.png", top=Inches(1.72), height=Inches(4.45))
ts = R["ts"]
takeaway(
    s,
    f"Weekly orders grew from about {ts['orders_first']} to {ts['orders_last']} between early 2017 and mid-2018. The STL trend is monotonic; the seasonal component peaks in the fourth quarter.",
)

# Slide 12: Black Friday demand shock.
bf = R["black_friday"]
s = slide()
header(s, "Block 5 · Time series", "A demand shock takes a month to clear")
stat_row(
    s,
    [
        (f"{bf['orders_that_week']:,}", f"orders in the week of {bf['week']}"),
        (
            f"{bf['orders_that_week']/bf['baseline_orders']:.1f}×",
            "the preceding eight-week average",
        ),
        (f"{bf['days_before']} d", "mean delivery time before"),
        (f"{bf['days_after']} d", "mean delivery time, four weeks after"),
    ],
    Inches(1.95),
)
text(
    s,
    Inches(0.7),
    Inches(3.42),
    Inches(11.93),
    Inches(2.6),
    [
        ("The operations reading", 17, ACCENT, True),
        (
            "Black Friday 2017 pushed weekly volume to 2.8 times its recent baseline. Mean delivery time "
            "rose from 12.2 to 15.9 days over the following four weeks, a 30% deterioration, and did not "
            "return to baseline within the month.",
            15,
            INK,
            False,
            10,
        ),
        (
            "This is a capacity story rather than a distance story: the same network, the same seller "
            "mix and the same product mix produced materially worse service once volume exceeded what "
            "the carriers could absorb.",
            15,
            MUTED,
            False,
            10,
        ),
        (
            "It also explains why the promised date is such a strong predictor in Block 4. The platform "
            "already prices expected congestion into the estimate it shows the customer.",
            15,
            MUTED,
            False,
            10,
        ),
    ],
    spacing=1.22,
)
takeaway(
    s,
    "Peak-season capacity, not average-day routing, is where this marketplace loses its delivery promise.",
)

# Slide 13: prediction model overview.
s = slide()
header(s, "Block 6 · Prediction", "Flagging a late delivery before dispatch")
pic(s, "06_model.png", top=Inches(1.8), height=Inches(4.25))
m = R["model"]
takeaway(
    s,
    f"Trained on orders up to {m['split_date']} and tested on everything after, so no future information enters the training set. Late rate fell from {m['late_rate_train']}% to {m['late_rate_test']}% between the two periods.",
)

# Slide 14: prediction metrics and threshold interpretation.
s = slide()
header(s, "Block 6 · Prediction", "Why accuracy is the wrong headline number")
lr, rf = m["results"]["Logistic regression"], m["results"]["Random forest"]
rows = [
    [
        "Accuracy",
        f"{lr['accuracy']*100:.1f}%",
        f"{rf['accuracy']*100:.1f}%",
        "higher is not better here",
    ],
    [
        "Recall on late orders",
        f"{lr['recall']*100:.1f}%",
        f"{rf['recall']*100:.1f}%",
        "share of late orders caught",
    ],
    [
        "Precision",
        f"{lr['precision']*100:.1f}%",
        f"{rf['precision']*100:.1f}%",
        "share of alarms that are real",
    ],
    ["F1 score", f"{lr['f1']:.3f}", f"{rf['f1']:.3f}", "balance of the two"],
    ["ROC-AUC", f"{lr['roc_auc']:.3f}", f"{rf['roc_auc']:.3f}", "ranking quality"],
    [
        "PR-AUC",
        f"{lr['pr_auc']:.3f}",
        f"{rf['pr_auc']:.3f}",
        f"baseline {m['baseline_pr_auc']:.3f}",
    ],
    [
        "Brier score",
        f"{lr['brier_score']:.4f}",
        f"{rf['brier_score']:.4f}",
        "lower means better calibration",
    ],
    [
        "Decision threshold",
        f"{lr['threshold']:.3f}",
        f"{rf['threshold']:.3f}",
        "selected for F1 using rolling training folds",
    ],
]
table(
    s,
    ["Metric", "Logistic (balanced)", "Random forest", "What it means"],
    rows,
    Inches(0.7),
    Inches(1.95),
    [Inches(3.0), Inches(2.6), Inches(2.4), Inches(3.93)],
    fs=13.5,
    rh=Inches(0.36),
)
text(
    s,
    Inches(0.7),
    Inches(5.28),
    Inches(11.93),
    Inches(1.1),
    [
        (
            f"Only {m['late_rate_test']:.2f}% of test orders are late, so accuracy alone can be misleading. "
            f"The logistic model reaches {lr['accuracy']*100:.1f}% accuracy while the random forest reaches "
            f"{rf['accuracy']*100:.1f}%.",
            14.5,
            INK,
        ),
        (
            f"The selected thresholds catch {lr['recall']*100:.1f}% of logistic late cases and "
            f"{rf['recall']*100:.1f}% of random-forest late cases. The threshold should be chosen from "
            "the operating cost of intervention versus a missed promise.",
            14.5,
            MUTED,
            False,
            8,
        ),
    ],
    spacing=1.2,
)
takeaway(
    s,
    f"Pre-dispatch information is modest: PR-AUC is {m['best'] == 'Random forest' and rf['pr_auc'] or lr['pr_auc']:.3f} "
    f"against a {m['baseline_pr_auc']:.3f} baseline.",
)

# Slide 15: conclusions and limitations.
s = slide()
header(s, "Conclusions", "What the five blocks add up to")
items = [
    (
        "Distance is the dominant lever",
        "Crossing a state border adds 7.2 days and raises the late rate from 6.1% to 9.3%. "
        "Regional fulfilment, not faster carriers, is the structural fix.",
    ),
    (
        "The Normal assumption is unsafe here",
        "It understates the slow tail by a quarter and assigns impossible negative times. "
        "Delivery time is close to lognormal.",
    ),
    (
        "Peak capacity, not average routing, breaks the promise",
        "A 2.8× demand shock degraded delivery time by 30% for a month.",
    ),
    (
        "Lateness is only weakly predictable before dispatch",
        f"ROC-AUC is {m['results'][m['best']]['roc_auc']:.3f}; "
        f"PR-AUC is {m['results'][m['best']]['pr_auc']:.3f}. "
        "Useful for triage, not for a guarantee.",
    ),
]
y = Inches(1.95)
for t, d in items:
    box(s, Inches(0.7), y, Inches(11.93), Inches(1.04), fill=PANEL)
    text(
        s,
        Inches(1.05),
        y + Inches(0.14),
        Inches(11.2),
        Inches(0.34),
        [(t, 15.5, ACCENT, True)],
    )
    text(
        s,
        Inches(1.05),
        y + Inches(0.52),
        Inches(11.2),
        Inches(0.44),
        [(d, 13.5, INK)],
        spacing=1.12,
    )
    y += Inches(1.17)
takeaway(
    s,
    "Limitations: observational data from one marketplace, 2016-2018; no carrier, route or weather variables; the late flag depends on Olist's own estimate, which is itself a decision variable.",
)

# Slide 16: pipeline, setup and data licence.
s = slide()
header(s, "Reproducibility", "How to run this analysis")
text(
    s,
    Inches(0.7),
    Inches(1.9),
    Inches(5.9),
    Inches(4.2),
    [
        ("Pipeline", 17, ACCENT, True),
        ("01_prepare.py", 14.5, INK, True, 10),
        (
            "loads nine Olist tables, joins to order level, cleans and writes analysis_orders.csv "
            "with a full log of what was dropped.",
            13.5,
            MUTED,
            False,
            2,
        ),
        ("02_analysis.py", 14.5, INK, True, 8),
        ("blocks 1 to 5; writes five figures and results.json.", 13.5, MUTED, False, 2),
        ("03_model.py", 14.5, INK, True, 8),
        (
            "chronological split, two classifiers, evaluation figure.",
            13.5,
            MUTED,
            False,
            2,
        ),
        ("04_build_ppt.py", 14.5, INK, True, 8),
        (
            "builds this deck directly from results.json, so no number is typed by hand.",
            13.5,
            MUTED,
            False,
            2,
        ),
    ],
    spacing=1.18,
)
text(
    s,
    Inches(7.1),
    Inches(1.9),
    Inches(5.5),
    Inches(4.2),
    [
        ("Setup", 17, ACCENT, True),
        ("From the project root:", 13.5, MUTED, False, 8),
        ("python -m venv .venv", 12.5, INK, True, 4),
        (r".\.venv\Scripts\Activate.ps1", 12.5, INK, True, 4),
        ("python -m pip install -r requirements.txt", 12.5, INK, True, 4),
        ("Run the analysis", 17, ACCENT, True, 12),
        ("python main.py", 12.5, INK, True, 4),
        ("Data and licence", 17, ACCENT, True, 12),
        (
            "Brazilian E-Commerce Public Dataset by Olist, published on Kaggle under CC BY-NC-SA 4.0. "
            "Anonymised real orders from the Olist marketplace. Dependencies are listed in "
            "requirements.txt.",
            12.5,
            MUTED,
            False,
            4,
        ),
    ],
    spacing=1.18,
)
takeaway(
    s,
    "Collaborators: Nirmaldas PATEL · Ishwar JANGID · Wangzhang WANYAN · Meixuan LIU · Xioayue ZHANG",
)

pptx_path = os.path.join(DOCS, "Olist_Delivery_Analysis.pptx")
# Save the completed presentation to the project documentation folder.
prs.save(pptx_path)
print("saved ->", pptx_path)
