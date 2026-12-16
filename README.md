# Retail Sales Analysis & Business Insights

**Where an online retailer's £9.8M of net revenue comes from, and what to do about it**

This is an exploratory analysis of **541,909 invoice lines** from a UK-based online gift retailer (1 Dec 2010 – 9 Dec 2011, customers in 38 countries). It answers four business questions: how seasonal demand is, when customers buy, which products and markets drive revenue, and which customers to prioritise.

![Monthly revenue](reports/figures/monthly_revenue.png)

## Key findings

| | Finding |
|---|---|
| Size | **£9.77M** net revenue (£10.25M gross, minus £476k cancelled, 4.6%) · 19,773 orders · 4,334 identified customers · average order **£494** |
| **Seasonality** | Revenue climbs from September and peaks in **November 2011 (£1.43M)**, about twice a typical spring month. **Sep–Nov delivered 40.8%** of Jan–Nov 2011 revenue. |
| **When people buy** | Weekday working hours, peaking at **12:00**; Thursday is the biggest day. **No orders on Saturdays**, consistent with a wholesale-style B2B customer base. |
| **Products** | Top earners are home-décor and party items: Regency 3-tier cakestand (£164k), white hanging heart T-light holder (£100k), party bunting (£98k). |
| **Markets** | The UK is **85%** of revenue. The biggest export markets are the Netherlands (£283k), Ireland (£259k), Germany (£201k) and France (£182k). |
| **Customer concentration** | The **top 20% of customers produce 73.8%** of revenue, and **34.6%** of customers bought only once. |
| **RFM segments** | **Champions: 30% of customers, 75% of revenue.** At-risk lapsed regulars: 15% of customers, 11.7% of revenue. |

<p float="left">
  <img src="reports/figures/weekday_hour_heatmap.png" width="49%">
  <img src="reports/figures/rfm_segments.png" width="49%">
</p>

![Top products](reports/figures/top_products.png)

## Recommendations
1. **Stock and staff for Q4 by August.** Demand nearly doubles from September to November; secure inventory of the top seasonal lines (decorations, lights, party items) early.
2. **Protect the Champions.** 30% of customers earn 75% of revenue, so offer account management, early access to Christmas ranges, and volume pricing.
3. **Win back at-risk regulars before Q4.** 642 lapsed frequent buyers (11.7% of revenue) are the cheapest growth to recover. Target them with a reactivation campaign in August and September.
4. **Turn one-time buyers into repeat buyers.** 34.6% bought once; a second-order incentive tests cheaply.
5. **Grow the EU wholesale markets.** The Netherlands, Ireland, Germany and France already order at scale with no dedicated effort visible in the data.
6. **Time campaigns to weekday late mornings** (10:00–13:00), when orders actually arrive, not evenings or weekends.

## Method
- **Cleaning:** removed zero-price stock adjustments, non-product codes (postage, manual adjustments, bank charges, Amazon fees) and exact duplicates, leaving 531,236 lines. Rows without a CustomerID count toward revenue but are excluded from customer analysis.
- **Cancellations are netted, not dropped.** The 9,288 cancellation lines (invoices beginning with "C") are kept as negative revenue. Simply deleting them would leave the original sales in. For example, an 80,995-unit order of *Paper Craft, Little Birdie* that was cancelled the same day would wrongly rank as the #2 product.
- **Partial month:** December 2011 has only 9 days of data, so it's left out of the monthly trend.
- **RFM:** recency, frequency and monetary value per customer, scored in quartiles and mapped to five segments.

## Run it
```bash
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
# put "Online Retail.xlsx" in data/  (see data/README.md)
python src/analysis.py
```
The script writes every figure to `reports/figures/` and all numbers to `reports/summary.json`.

**Data:** Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33

---
Author: **Obarinde Abayomi-Rufai**, data analyst and machine learning engineer · [abayomiobarinde.com](https://www.abayomiobarinde.com) · [LinkedIn](https://www.linkedin.com/in/abayomi-rufai-obarinde/)
