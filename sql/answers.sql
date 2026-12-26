-- Q1: Total cleaned delivered orders
SELECT COUNT(*) AS delivered_orders
FROM orders;


-- Q2: Net GMV by city ranked
SELECT
    ROW_NUMBER() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank,
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM orders
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv DESC;


-- Q3: Night order share
SELECT
    ROUND(
        100.0 * SUM(
            CASE WHEN band = 'Night' THEN 1 ELSE 0 END
        ) / COUNT(*), 2
    ) AS night_order_percentage
FROM orders
WHERE since_launch = 1;


-- Q4: Average order value
SELECT
    band,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
WHERE since_launch = 1
GROUP BY band;


-- Q5: On-time delivery percentage
SELECT
    band,
    ROUND(AVG(on_time) * 100, 2) AS on_time_percentage
FROM orders
WHERE since_launch = 1
GROUP BY band;


-- Q6: Contribution margin per order
SELECT
    band,
    ROUND(AVG(contribution_margin), 2) AS margin_per_order
FROM orders
WHERE since_launch = 1
GROUP BY band;


-- Q7: City with most negative night margin
SELECT
    city,
    ROUND(AVG(contribution_margin), 2) AS night_margin
FROM orders
WHERE since_launch = 1
AND band = 'Night'
GROUP BY city
ORDER BY night_margin ASC
LIMIT 1;


-- Q8: Night repeat rate
WITH customer_orders AS (
    SELECT customer_id, COUNT(*) AS order_count
    FROM orders
    WHERE since_launch = 1
    AND band = 'Night'
    GROUP BY customer_id
)
SELECT
    ROUND(
        100.0 * SUM(
            CASE WHEN order_count >= 2 THEN 1 ELSE 0 END
        ) / COUNT(*), 2
    ) AS night_repeat_rate
FROM customer_orders;


-- Q9: Refund rate
SELECT
    band,
    ROUND(
        100.0 * SUM(refund_amount) / SUM(gmv), 2
    ) AS refund_rate
FROM orders
WHERE since_launch = 1
GROUP BY band;


-- Q10: Duplicate rows removed
SELECT affected_rows AS duplicates_removed
FROM audit
WHERE issue = 'Duplicate orders';


-- Q11: Raw UTC timestamps
SELECT affected_rows AS utc_rows
FROM audit
WHERE issue = 'UTC timestamps';


-- Q12: Experiment night orders per user and lift
WITH night_counts AS (
    SELECT customer_id, COUNT(*) AS order_count
    FROM orders
    WHERE since_launch = 1
    AND band = 'Night'
    GROUP BY customer_id
),
group_rates AS (
    SELECT
        a.experiment_group,
        AVG(
            COALESCE(n.order_count, 0) * 1.0
        ) AS orders_per_user
    FROM assignments a
    LEFT JOIN night_counts n
        ON a.customer_id = n.customer_id
    GROUP BY a.experiment_group
)
SELECT
    ROUND(MAX(
        CASE WHEN experiment_group = 'free_delivery'
        THEN orders_per_user END
    ), 4) AS free_delivery_orders_per_user,

    ROUND(MAX(
        CASE WHEN experiment_group = 'control'
        THEN orders_per_user END
    ), 4) AS control_orders_per_user,

    ROUND(100.0 * (
        MAX(CASE WHEN experiment_group = 'free_delivery'
            THEN orders_per_user END)
        /
        MAX(CASE WHEN experiment_group = 'control'
            THEN orders_per_user END)
        - 1
    ), 2) AS lift_percentage
FROM group_rates;