"""
RM402E Group Project - Olist Brazilian E-Commerce
Step 1: load, join, clean and build the analysis table.

Input : data/*.csv  (Brazilian E-Commerce Public Dataset by Olist, Kaggle)
Output: output/docs/analysis_orders.csv
        output/docs/prep_log.txt
"""

import os, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")
DOCS = os.path.join(HERE, "output", "docs")
os.makedirs(DOCS, exist_ok=True)
log = []


def note(s):
    print(s)
    log.append(s)


# ---------------------------------------------------------------- load
orders = pd.read_csv(f"{DATA}/olist_orders_dataset.csv")
items = pd.read_csv(f"{DATA}/olist_order_items_dataset.csv")
customers = pd.read_csv(f"{DATA}/olist_customers_dataset.csv")
sellers = pd.read_csv(f"{DATA}/olist_sellers_dataset.csv")
products = pd.read_csv(f"{DATA}/olist_products_dataset.csv")
transl = pd.read_csv(f"{DATA}/product_category_name_translation.csv")
payments = pd.read_csv(f"{DATA}/olist_order_payments_dataset.csv")

note(
    f"raw orders={len(orders):,}  items={len(items):,}  customers={len(customers):,}  "
    f"sellers={len(sellers):,}  products={len(products):,}"
)

# ------------------------------------------------------------ 1. dates
datecols = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]
for c in datecols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")

note(f"order_status counts: {orders.order_status.value_counts().to_dict()}")

# ------------------------------- 2. keep delivered orders with a real delivery date
d = orders[orders.order_status == "delivered"].copy()
note(f"delivered orders: {len(d):,}")
miss = d.order_delivered_customer_date.isna().sum()
d = d.dropna(subset=["order_delivered_customer_date", "order_purchase_timestamp"])
note(f"dropped {miss} delivered orders with no delivery timestamp -> {len(d):,}")

# --------------------------------------------------- 3. target variables
d["delivery_days"] = (
    d.order_delivered_customer_date - d.order_purchase_timestamp
).dt.total_seconds() / 86400
d["estimated_days"] = (
    d.order_estimated_delivery_date - d.order_purchase_timestamp
).dt.total_seconds() / 86400
d["delay_vs_estimate"] = d.delivery_days - d.estimated_days  # >0 means late
d["is_late"] = (
    d.order_delivered_customer_date > d.order_estimated_delivery_date
).astype(int)

bad = (d.delivery_days <= 0).sum()
d = d[d.delivery_days > 0]
note(f"dropped {bad} orders with non-positive delivery time -> {len(d):,}")

# --------------------------------------------- 4. order level item aggregates
items_g = (
    items.groupby("order_id")
    .agg(
        n_items=("order_item_id", "count"),
        price=("price", "sum"),
        freight_value=("freight_value", "sum"),
        n_sellers=("seller_id", "nunique"),
        main_seller=("seller_id", "first"),
        main_product=("product_id", "first"),
    )
    .reset_index()
)
d = d.merge(items_g, on="order_id", how="inner")
note(f"after join with order items: {len(d):,}")

# ------------------------------------------------- 5. geography and category
d = d.merge(
    customers[["customer_id", "customer_state", "customer_city"]],
    on="customer_id",
    how="left",
)
d = d.merge(
    sellers[["seller_id", "seller_state"]].rename(columns={"seller_id": "main_seller"}),
    on="main_seller",
    how="left",
)

prod = products.merge(transl, on="product_category_name", how="left")
prod["category"] = prod.product_category_name_english.fillna(
    prod.product_category_name
).fillna("unknown")
prod = prod.rename(
    columns={
        "product_id": "main_product",
        "product_weight_g": "weight_g",
        "product_length_cm": "length_cm",
        "product_height_cm": "height_cm",
        "product_width_cm": "width_cm",
    }
)
d = d.merge(
    prod[
        ["main_product", "category", "weight_g", "length_cm", "height_cm", "width_cm"]
    ],
    on="main_product",
    how="left",
)

d["volume_cm3"] = d.length_cm * d.height_cm * d.width_cm
d["same_state"] = (d.customer_state == d.seller_state).astype("Int64")

# ------------------------------------------------------- 6. payment value
pay_g = (
    payments.groupby("order_id")
    .agg(
        payment_value=("payment_value", "sum"),
        n_installments=("payment_installments", "max"),
    )
    .reset_index()
)
d = d.merge(pay_g, on="order_id", how="left")

# -------------------------------------------- 7. duplicates and remaining NaN
dups = d.order_id.duplicated().sum()
d = d.drop_duplicates(subset="order_id")
note(f"dropped {dups} duplicate order_id rows -> {len(d):,}")

key = [
    "delivery_days",
    "freight_value",
    "price",
    "weight_g",
    "volume_cm3",
    "customer_state",
    "seller_state",
    "category",
]
before = len(d)
na_report = d[key].isna().sum()
note("missing values before final dropna:\n" + na_report.to_string())
d = d.dropna(subset=key)
note(f"dropped {before-len(d):,} rows with missing key fields -> {len(d):,}")

# --------------------------------------------------------- 8. time columns
d["purchase_date"] = d.order_purchase_timestamp.dt.date
d["purchase_month"] = d.order_purchase_timestamp.dt.to_period("M").astype(str)
d["purchase_week"] = d.order_purchase_timestamp.dt.to_period("W").apply(
    lambda p: p.start_time
)
d["purchase_dow"] = d.order_purchase_timestamp.dt.day_name()

# ------------------------------------------- 9. outliers: report, do not delete
q99 = d.delivery_days.quantile(0.99)
note(
    f"delivery_days: min={d.delivery_days.min():.2f} median={d.delivery_days.median():.2f} "
    f"mean={d.delivery_days.mean():.2f} p99={q99:.2f} max={d.delivery_days.max():.2f}"
)
note(
    f"orders above the 99th percentile of delivery time: {(d.delivery_days>q99).sum():,} "
    f"({(d.delivery_days>q99).mean()*100:.2f}%) - flagged, not removed"
)
d["extreme_delivery"] = (d.delivery_days > q99).astype(int)

# a trimmed copy is used only where a method is sensitive to the tail
keep = [
    "order_id",
    "customer_state",
    "seller_state",
    "same_state",
    "category",
    "order_purchase_timestamp",
    "purchase_date",
    "purchase_month",
    "purchase_week",
    "purchase_dow",
    "delivery_days",
    "estimated_days",
    "delay_vs_estimate",
    "is_late",
    "extreme_delivery",
    "n_items",
    "n_sellers",
    "price",
    "freight_value",
    "payment_value",
    "n_installments",
    "weight_g",
    "length_cm",
    "height_cm",
    "width_cm",
    "volume_cm3",
]
d[keep].to_csv(os.path.join(DOCS, "analysis_orders.csv"), index=False)
note(f"\nFINAL analysis table: {len(d):,} delivered orders x {len(keep)} columns")
note(
    f"date range: {d.order_purchase_timestamp.min().date()} -> {d.order_purchase_timestamp.max().date()}"
)
note(f"late rate: {d.is_late.mean()*100:.2f}%")

with open(os.path.join(DOCS, "prep_log.txt"), "w", encoding="utf-8") as prep_log:
    prep_log.write("\n".join(log))
