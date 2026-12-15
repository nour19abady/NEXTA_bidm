# Stage 6 — Python Dashboard

## Included files
- `app.py`: Streamlit dashboard source code.
- `requirements.txt`: Python packages required to run the dashboard.
- `olist_dw.sqlite`: Stage 2 SQLite data warehouse used by the dashboard.

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Install dependencies:
   `pip install -r requirements.txt`
4. Run:
   `streamlit run app.py`

The dashboard opens in your browser. The SQLite database must remain in the same folder as `app.py`.

## Dashboard contents
- 7 KPIs: Total Revenue, Orders, AOV, On-time Delivery Rate, Average Delivery Time,
  Average Review Score, and Bad Review Rate.
- Interactive filters: Purchase Date, Customer State, Product Category, and Seller ID.
- Plotly charts: monthly revenue, delivery status, delivery time by state,
  review score distribution, and late delivery by product category.

## Calculation notes
- Revenue is `SUM(price)` for delivered order items.
- Orders is the distinct order count in the filtered `Fact_OrderItems` data.
- AOV is delivered item revenue divided by distinct delivered orders.
- Delivery and review measures are calculated after deduplicating to one row per order.
- On-time delivery means `is_late = 0` among delivered orders with a delivery date.
- Review KPIs use delivered orders with a review; bad reviews are scores 1 or 2.
- The purchase date is used for the date filter.

## Important
The Stage 2 report records 99,092 orders in the source/payment fact and 98,353 distinct orders
in `Fact_OrderItems`, because 739 orders have no items. This dashboard uses the item fact
for the main Orders KPI so that Category and Seller filters can be applied consistently.
