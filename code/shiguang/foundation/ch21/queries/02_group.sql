-- 按状态汇总：明细行、非空金额行、订单数、金额合计。
SELECT status,
       COUNT(*) AS lines,
       COUNT(amount) AS amount_lines,
       COUNT(DISTINCT order_id) AS orders,
       SUM(amount) AS amount_sum
FROM v_order_lines
GROUP BY status
ORDER BY CASE status
    WHEN '已完成' THEN 1
    WHEN '已取消' THEN 2
    WHEN '退款中' THEN 3
    ELSE 4
END;

-- HAVING 筛的是分组，不是单行。
SELECT status, COUNT(*) AS lines
FROM v_order_lines
GROUP BY status
HAVING COUNT(*) >= 3
ORDER BY lines DESC;

-- 条件聚合：行数含所有状态，gmv 只算已完成且金额完整的行。
SELECT COALESCE(category, '未匹配') AS category,
       COUNT(*) AS lines,
       COUNT(DISTINCT order_id) AS orders,
       SUM(CASE WHEN status = '已完成' THEN amount END) AS gmv,
       ROUND(1.0 * COUNT(*) / (SELECT COUNT(*) FROM v_order_lines), 3) AS line_share
FROM v_order_lines
GROUP BY COALESCE(category, '未匹配')
ORDER BY gmv DESC, category;
