-- 每个品类按完成 GMV 取前 2；ROW_NUMBER 用 item_id 兜底，保证结果稳定。
WITH item_gmv AS (
    SELECT COALESCE(category, '未匹配') AS category,
           item_id,
           SUM(amount) AS gmv
    FROM v_order_lines
    WHERE status = '已完成' AND amount IS NOT NULL
    GROUP BY COALESCE(category, '未匹配'), item_id
),
ranked AS (
    SELECT category, item_id, gmv,
           ROW_NUMBER() OVER (
               PARTITION BY category
               ORDER BY gmv DESC, item_id
           ) AS rn
    FROM item_gmv
)
SELECT category, item_id, gmv, rn
FROM ranked
WHERE rn <= 2
ORDER BY CASE category
    WHEN '数码' THEN 1
    WHEN '家具' THEN 2
    WHEN '生活用品' THEN 3
    WHEN '图书' THEN 4
    ELSE 5
END, rn;

-- 每行占本品类完成 GMV 的比例（%）。
WITH item_gmv AS (
    SELECT COALESCE(category, '未匹配') AS category,
           item_id,
           SUM(amount) AS gmv
    FROM v_order_lines
    WHERE status = '已完成' AND amount IS NOT NULL
    GROUP BY COALESCE(category, '未匹配'), item_id
)
SELECT category,
       item_id,
       gmv,
       ROUND(100.0 * gmv / SUM(gmv) OVER (PARTITION BY category), 1) AS share_pct
FROM item_gmv
ORDER BY CASE category
    WHEN '数码' THEN 1
    WHEN '家具' THEN 2
    WHEN '生活用品' THEN 3
    WHEN '图书' THEN 4
    ELSE 5
END, gmv DESC, item_id;

-- 按 order_id、item_id 排序的累计；编号顺序不是业务时间。
SELECT order_id,
       item_id,
       amount,
       SUM(amount) OVER (ORDER BY order_id, item_id) AS running_total
FROM v_order_lines
WHERE status = '已完成' AND amount IS NOT NULL
ORDER BY order_id, item_id;
