"""
Retail Sales Analysis & Business Insights
=========================================
Dataset : UCI Online Retail (id 352). 541,909 invoice lines from a UK-based online gift
          retailer, 1 Dec 2010 to 9 Dec 2011, customers in 38 countries.
Questions:
  1. How is revenue trending, and how seasonal is demand?
  2. When (day/hour) do customers buy?
  3. Which products and countries drive revenue?
  4. How concentrated is revenue across customers, and who should we target? (RFM)

Run:  python src/analysis.py      (writes reports/figures/*.png and reports/summary.json)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "Online Retail.xlsx"
FIG = ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

NAVY, GOLD, GREY, INK = "#1a3d7c", "#b8862b", "#9aa5b8", "#0b1b33"
plt.rcParams.update({
    "figure.dpi": 140, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#c9d1de", "axes.labelcolor": INK, "xtick.color": "#46536a",
    "ytick.color": "#46536a", "axes.grid": True, "grid.color": "#e2e7ef", "grid.linewidth": .8,
})
gbp = mtick.FuncFormatter(lambda v, _: f"£{v/1e6:.1f}M" if v >= 1e6 else f"£{v/1e3:.0f}k")

NON_PRODUCT = {"POST", "D", "M", "C2", "DOT", "CRUK", "BANK CHARGES", "PADS", "AMAZONFEE", "B", "S"}


def load_and_clean():
    raw = pd.read_excel(DATA, dtype={"InvoiceNo": str, "StockCode": str})
    log = {"raw_rows": int(len(raw))}
    df = raw.copy()
    df["is_cancel"] = df["InvoiceNo"].str.startswith("C")
    log["cancellation_rows"] = int(df["is_cancel"].sum())
    # Keep cancellations as NEGATIVE revenue so they net out against the original sale.
    # (Dropping them would leave phantom orders in, e.g. an 80,995-unit order of
    #  "PAPER CRAFT , LITTLE BIRDIE" that was cancelled the same day.)
    df = df[df["UnitPrice"] > 0]                      # drops stock adjustments / write-offs
    df = df[~df["StockCode"].str.upper().isin(NON_PRODUCT)]
    df = df[(df["Quantity"] > 0) | df["is_cancel"]]   # negative qty only allowed on cancellations
    df = df.drop_duplicates()
    df["Revenue"] = df["Quantity"] * df["UnitPrice"]  # net revenue: cancellations are negative
    df["Month"] = df["InvoiceDate"].dt.to_period("M")
    log["clean_rows"] = int(len(df))
    log["rows_missing_customer"] = int(df["CustomerID"].isna().sum())
    return df, log


def main():
    df, log = load_and_clean()
    s = {"cleaning": log}
    sales = df[~df["is_cancel"]]
    s["gross_sales_gbp"] = round(float(sales["Revenue"].sum()), 2)
    s["cancelled_gbp"] = round(float(-df.loc[df["is_cancel"], "Revenue"].sum()), 2)
    s["total_revenue_gbp"] = round(float(df["Revenue"].sum()), 2)          # net of cancellations
    s["orders"] = int(sales["InvoiceNo"].nunique())
    s["customers"] = int(sales["CustomerID"].nunique())
    s["avg_order_value_gbp"] = round(s["total_revenue_gbp"] / s["orders"], 2)

    # 1. Monthly revenue (Dec 2011 is a partial month: only 9 days, so excluded from trend)
    monthly = df[df["Month"] < pd.Period("2011-12")].groupby("Month")["Revenue"].sum()
    s["monthly_revenue_gbp"] = {str(k): round(float(v), 0) for k, v in monthly.items()}
    peak = monthly.idxmax()
    s["peak_month"] = str(peak)
    s["sep_to_nov_share_of_jan_nov_2011_revenue"] = round(float(
        monthly[(monthly.index >= pd.Period("2011-09")) & (monthly.index <= pd.Period("2011-11"))].sum()
        / monthly[monthly.index.year == 2011].sum()), 3)
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    xs = [p.strftime("%b %y") for p in monthly.index]
    ax.bar(xs, monthly.values, color=[GOLD if p == peak else NAVY for p in monthly.index], width=.65)
    ax.yaxis.set_major_formatter(gbp)
    ax.set_title("Monthly revenue: demand builds from September and peaks in November")
    ax.grid(axis="x", visible=False); plt.xticks(rotation=0, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "monthly_revenue.png"); plt.close(fig)

    # 2. When do people buy? weekday x hour
    df["Weekday"] = df["InvoiceDate"].dt.day_name()
    df["Hour"] = df["InvoiceDate"].dt.hour
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Sunday"]
    heat = df.pivot_table(index="Weekday", columns="Hour", values="Revenue", aggfunc="sum").reindex(order).fillna(0)
    heat = heat.loc[:, (heat.columns >= 7) & (heat.columns <= 20)]
    s["saturday_invoice_lines"] = int((df["Weekday"] == "Saturday").sum())
    s["busiest_hour"] = int(df.groupby("Hour")["Revenue"].sum().idxmax())
    s["busiest_weekday"] = df.groupby("Weekday")["Revenue"].sum().idxmax()
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    im = ax.imshow(heat.values, aspect="auto", cmap=matplotlib.colors.LinearSegmentedColormap.from_list(
        "brand", ["#f5f7fb", "#9dbbf5", NAVY]))
    ax.set_xticks(range(heat.shape[1]), [f"{h}:00" for h in heat.columns], fontsize=8)
    ax.set_yticks(range(heat.shape[0]), heat.index, fontsize=9)
    ax.grid(False); ax.set_title("Revenue by weekday and hour (UK time): weekday lunchtimes dominate")
    cb = fig.colorbar(im, ax=ax, fraction=.025, pad=.01); cb.ax.yaxis.set_major_formatter(gbp)
    fig.tight_layout(); fig.savefig(FIG / "weekday_hour_heatmap.png"); plt.close(fig)

    # 3. Products and countries
    prod = df.groupby("Description")["Revenue"].sum().sort_values(ascending=False)
    s["top_products"] = {k: round(float(v), 0) for k, v in prod.head(10).items()}
    top = prod.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.barh([t.title()[:38] for t in top.index], top.values, color=NAVY, height=.6)
    ax.xaxis.set_major_formatter(gbp); ax.grid(axis="y", visible=False)
    ax.set_title("Top 10 products by revenue")
    fig.tight_layout(); fig.savefig(FIG / "top_products.png"); plt.close(fig)

    country = df.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
    s["uk_revenue_share"] = round(float(country.get("United Kingdom", 0) / country.sum()), 3)
    s["top_non_uk_countries"] = {k: round(float(v), 0) for k, v in country.drop("United Kingdom").head(5).items()}

    # 4. Customer concentration & RFM (customers with an ID only)
    cust = df.dropna(subset=["CustomerID"])
    snapshot = cust["InvoiceDate"].max() + pd.Timedelta(days=1)
    cust_sales = cust[~cust["is_cancel"]]
    rfm = cust_sales.groupby("CustomerID").agg(
        Recency=("InvoiceDate", lambda d: (snapshot - d.max()).days),
        Frequency=("InvoiceNo", "nunique"))
    rfm["Monetary"] = cust.groupby("CustomerID")["Revenue"].sum()       # net of that customer's cancellations
    rfm = rfm[rfm["Monetary"] > 0]                                       # drop customers who cancelled everything
    rev_sorted = rfm["Monetary"].sort_values(ascending=False)
    cum = rev_sorted.cumsum() / rev_sorted.sum()
    s["top_20pct_customers_revenue_share"] = round(float(cum.iloc[int(len(cum) * .2) - 1]), 3)
    s["one_time_buyer_share"] = round(float((rfm["Frequency"] == 1).mean()), 3)

    r = pd.qcut(rfm["Recency"], 4, labels=[4, 3, 2, 1]).astype(int)
    f = pd.qcut(rfm["Frequency"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    m = pd.qcut(rfm["Monetary"], 4, labels=[1, 2, 3, 4]).astype(int)

    def segment(ri, fi, mi):
        if ri >= 3 and fi >= 3 and mi >= 3: return "Champions"
        if ri >= 3 and fi >= 2: return "Loyal / promising"
        if ri <= 2 and fi >= 3: return "At risk (lapsed regulars)"
        if ri >= 3: return "New / occasional"
        return "Dormant"
    rfm["Segment"] = [segment(a, b, c) for a, b, c in zip(r, f, m)]
    seg = rfm.groupby("Segment").agg(customers=("Monetary", "size"), revenue=("Monetary", "sum"))
    seg["customer_share"] = seg["customers"] / seg["customers"].sum()
    seg["revenue_share"] = seg["revenue"] / seg["revenue"].sum()
    seg = seg.sort_values("revenue", ascending=False)
    s["rfm_segments"] = {k: {"customers": int(v.customers), "customer_share": round(float(v.customer_share), 3),
                             "revenue_share": round(float(v.revenue_share), 3)} for k, v in seg.iterrows()}

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    y = np.arange(len(seg))
    ax.barh(y - .19, seg["customer_share"], height=.36, color=GREY, label="Share of customers")
    ax.barh(y + .19, seg["revenue_share"], height=.36, color=NAVY, label="Share of revenue")
    ax.set_yticks(y, seg.index); ax.invert_yaxis()
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0)); ax.grid(axis="y", visible=False)
    champ = seg.loc["Champions"]
    ax.legend(frameon=False, loc="lower right")
    ax.set_title(f"RFM segments: Champions are {champ.customer_share:.0%} of customers but {champ.revenue_share:.0%} of revenue")
    fig.tight_layout(); fig.savefig(FIG / "rfm_segments.png"); plt.close(fig)

    (ROOT / "reports" / "summary.json").write_text(json.dumps(s, indent=2, default=str))
    print(json.dumps(s, indent=2, default=str))


if __name__ == "__main__":
    main()
