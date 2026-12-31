-- 已完成明细，按金额降序；金额为 NULL 的行被排除。
SELECT order_id, item_id, quantity, unit_price, amount
FROM v_order_lines
WHERE status = '已完成' AND amount IS NOT NULL
ORDER BY amount DESC, order_id, item_id
LIMIT 5;

-- 金额缺失的明细：amount 是 NULL，不是 0。
SELECT order_id, item_id, quantity, unit_price
FROM v_order_lines
WHERE amount IS NULL
ORDER BY order_id, item_id;

-- 行数与非空金额行数：44 行，其中 39 行有金额。
SELECT COUNT(*) AS lines, COUNT(amount) AS amount_lines
FROM v_order_lines
WHERE status = '已完成';
