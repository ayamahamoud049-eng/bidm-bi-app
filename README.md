# Online Retail BI Dashboard

Interactive Streamlit + Plotly dashboard for BIDM Assignment 3.

**Live app:** https://bidm-bi-app-xnescwrgfqgrsdqpvracu8.streamlit.app/

![Dashboard screenshot](screenshots/dashboard.png)

## Features
- 4 sidebar filters (date, country, customer type, unit price) with empty-state handling
- 5 KPI cards with period-on-period deltas and a return-rate limit
- Trend, comparison, relationship and drill-down charts
- Automated insight callouts and filtered CSV download

## Data
[Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), UCI Machine Learning Repository
(Chen, D., 2015), licensed CC BY 4.0. Real transactions of a UK online gift retailer,
1 December 2010 to 9 December 2011.

Cleaning (`prepare_data.py`): removed exact duplicates, non-product lines (postage, fees,
manual adjustments) and zero-price lines. Cancellations are kept and counted as returns.
There is no cost data, so the dashboard reports revenue, not profit.

## Business recommendations
Figures cover the whole dataset after cleaning.

1. **Protect the top customers.** The top 10% of registered customers bring about 60% of registered net revenue.
2. **Plan stock and staff early for autumn.** September to November delivered about 36% of net revenue. With one year of data, this pattern is not yet proven to repeat.
3. **Confirm unusually large orders before processing.** Two cancelled products (Paper Craft Little Birdie and Medium Ceramic Top Storage Jar) account for about £246K of the £476K in returns.

## Run locally
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
