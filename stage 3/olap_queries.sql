-- =====================================================================
-- Stage 3: OLAP Operations on the Olist Data Warehouse (MySQL, ROLAP)
-- Database: olist_dw        Period: 2017-01-01 to 2018-08-31
-- Rules: time = purchase date; geography = customer state/city;
--        orders = COUNT(DISTINCT order_id); on-time rate on delivered
--        orders with a delivery date; revenue = SUM(price), delivered.
-- =====================================================================
USE olist_dw;

-- ---------------------------------------------------------------------
-- 0) Base view: fact joined to the dimensions used by the OLAP queries
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_olap AS
SELECT
    f.order_id,
    f.order_item_id,
    d.`year`         AS purchase_year,
    d.`quarter`      AS purchase_quarter,
    d.`month`        AS purchase_month,
    d.`year_month`   AS purchase_ym,
    g.region         AS customer_region,
    g.state          AS customer_state,
    g.city           AS customer_city,
    p.category_en    AS category,
    f.seller_key,
    s.status         AS order_status,
    f.price,
    f.freight_value,
    f.delivery_days,
    f.is_late,
    f.review_score,
    f.is_bad_review
FROM fact_orderitems f
JOIN dim_date        d ON f.purchase_date_key = d.date_key
JOIN dim_geography   g ON f.customer_geo_key  = g.geo_key
JOIN dim_product     p ON f.product_key       = p.product_key
JOIN dim_orderstatus s ON f.status_key        = s.status_key;

-- ---------------------------------------------------------------------
-- 1) SLICE: fix one dimension value (customer_state = 'SP')
-- ---------------------------------------------------------------------
SELECT r.customer_state,
       r.delivered_orders,
       ROUND(r.revenue)                          AS revenue_brl,
       ROUND(r.revenue / r.delivered_orders, 1)  AS aov_brl,
       o.on_time_pct,
       o.avg_delivery_days,
       o.avg_review,
       o.bad_review_pct
FROM (
    SELECT customer_state,
           COUNT(DISTINCT order_id) AS delivered_orders,
           SUM(price)               AS revenue
    FROM v_olap
    WHERE customer_state = 'SP' AND order_status = 'delivered'
    GROUP BY customer_state
) r
JOIN (
    SELECT customer_state,
           ROUND(100 * (1 - AVG(is_late)), 1) AS on_time_pct,
           ROUND(AVG(delivery_days), 2)       AS avg_delivery_days,
           ROUND(AVG(review_score), 2)        AS avg_review,
           ROUND(100 * AVG(is_bad_review), 1) AS bad_review_pct
    FROM (
        SELECT order_id, customer_state,
               MAX(is_late)       AS is_late,
               MAX(delivery_days) AS delivery_days,
               MAX(review_score)  AS review_score,
               MAX(is_bad_review) AS is_bad_review
        FROM v_olap
        WHERE customer_state = 'SP'
          AND order_status = 'delivered'
          AND delivery_days IS NOT NULL
        GROUP BY order_id, customer_state
    ) x
    GROUP BY customer_state
) o ON o.customer_state = r.customer_state;

-- ---------------------------------------------------------------------
-- 2) DICE: filter on several dimensions (state + category + quarter)
-- ---------------------------------------------------------------------
SELECT customer_state,
       category,
       purchase_quarter,
       COUNT(*)                           AS delivered_orders,
       ROUND(SUM(revenue))                AS revenue_brl,
       ROUND(100 * (1 - AVG(is_late)), 1) AS on_time_pct
FROM (
    SELECT order_id, customer_state, category, purchase_quarter,
           SUM(price)   AS revenue,
           MAX(is_late) AS is_late
    FROM v_olap
    WHERE order_status = 'delivered'
      AND delivery_days IS NOT NULL
      AND purchase_year = 2018
      AND purchase_quarter IN (1, 2)
      AND customer_state IN ('SP', 'RJ', 'MG')
      AND category IN ('health_beauty', 'bed_bath_table',
                       'sports_leisure', 'computers_accessories')
    GROUP BY order_id, customer_state, category, purchase_quarter
) x
GROUP BY customer_state, category, purchase_quarter
ORDER BY customer_state, category, purchase_quarter;

-- ---------------------------------------------------------------------
-- 3) ROLL-UP: month -> quarter -> year -> grand total
-- ---------------------------------------------------------------------
SELECT
    CASE WHEN GROUPING(purchase_year)    = 1 THEN 'Grand total'
         WHEN GROUPING(purchase_quarter) = 1 THEN 'Year'
         WHEN GROUPING(purchase_month)   = 1 THEN 'Quarter'
         ELSE 'Month' END                         AS level,
    purchase_year                                 AS yr,
    purchase_quarter                              AS qtr,
    purchase_month                                AS mth,
    COUNT(*)                                      AS delivered_orders,
    ROUND(SUM(revenue))                           AS revenue_brl,
    ROUND(100 * (1 - AVG(is_late)), 1)            AS on_time_pct
FROM (
    SELECT order_id, purchase_year, purchase_quarter, purchase_month,
           SUM(price)   AS revenue,
           MAX(is_late) AS is_late
    FROM v_olap
    WHERE order_status = 'delivered'
    GROUP BY order_id, purchase_year, purchase_quarter, purchase_month
) x
GROUP BY purchase_year, purchase_quarter, purchase_month WITH ROLLUP;

-- ---------------------------------------------------------------------
-- 4a) DRILL-DOWN level 1: all states
-- ---------------------------------------------------------------------
SELECT customer_region                       AS region,
       customer_state                        AS state,
       COUNT(*)                              AS delivered_orders,
       ROUND(SUM(revenue))                   AS revenue_brl,
       ROUND(100 * (1 - AVG(is_late)), 1)    AS on_time_pct
FROM (
    SELECT order_id, customer_region, customer_state,
           SUM(price)   AS revenue,
           MAX(is_late) AS is_late
    FROM v_olap
    WHERE order_status = 'delivered'
    GROUP BY order_id, customer_region, customer_state
) x
GROUP BY customer_region, customer_state
ORDER BY delivered_orders DESC;

-- ---------------------------------------------------------------------
-- 4b) DRILL-DOWN level 2: cities inside state SP (top 10)
-- ---------------------------------------------------------------------
SELECT customer_state                        AS state,
       customer_city                         AS city,
       COUNT(*)                              AS delivered_orders,
       ROUND(SUM(revenue))                   AS revenue_brl,
       ROUND(100 * (1 - AVG(is_late)), 1)    AS on_time_pct
FROM (
    SELECT order_id, customer_state, customer_city,
           SUM(price)   AS revenue,
           MAX(is_late) AS is_late
    FROM v_olap
    WHERE order_status = 'delivered'
      AND customer_state = 'SP'
    GROUP BY order_id, customer_state, customer_city
) x
GROUP BY customer_state, customer_city
ORDER BY delivered_orders DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- 5) PIVOT: categories as rows, states as columns, value = on-time rate
-- ---------------------------------------------------------------------
SELECT category,
       ROUND(100 * (1 - AVG(CASE WHEN customer_state = 'SP' THEN is_late END)), 1) AS SP,
       ROUND(100 * (1 - AVG(CASE WHEN customer_state = 'RJ' THEN is_late END)), 1) AS RJ,
       ROUND(100 * (1 - AVG(CASE WHEN customer_state = 'MG' THEN is_late END)), 1) AS MG,
       ROUND(100 * (1 - AVG(CASE WHEN customer_state = 'RS' THEN is_late END)), 1) AS RS,
       ROUND(100 * (1 - AVG(CASE WHEN customer_state = 'PR' THEN is_late END)), 1) AS PR,
       ROUND(100 * (1 - AVG(CASE WHEN customer_state = 'SC' THEN is_late END)), 1) AS SC,
       ROUND(100 * (1 - AVG(CASE WHEN customer_state = 'BA' THEN is_late END)), 1) AS BA,
       ROUND(100 * (1 - AVG(CASE WHEN customer_state = 'DF' THEN is_late END)), 1) AS DF,
       ROUND(100 * (1 - AVG(is_late)), 1)                                          AS all_8_states
FROM (
    SELECT order_id, category, customer_state,
           MAX(is_late) AS is_late
    FROM v_olap
    WHERE order_status = 'delivered'
      AND delivery_days IS NOT NULL
      AND customer_state IN ('SP','RJ','MG','RS','PR','SC','BA','DF')
      AND category IN ('bed_bath_table','health_beauty','sports_leisure',
                       'furniture_decor','computers_accessories','housewares',
                       'watches_gifts','telephony')
    GROUP BY order_id, category, customer_state
) x
GROUP BY category
ORDER BY category;

-- ---------------------------------------------------------------------
-- 6) Evidence for the ROLAP justification: indexes on the fact table
-- ---------------------------------------------------------------------
SHOW INDEX FROM fact_orderitems;