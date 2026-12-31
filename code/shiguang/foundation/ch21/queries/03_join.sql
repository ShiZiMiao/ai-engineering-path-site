-- 未匹配的 2 行 SP099；它们是有效明细，只是商品表没有。
SELECT i.order_id, i.item_id, i.quantity, i.unit_price
FROM order_items AS i
LEFT JOIN products AS p ON p.item_id = i.item_id
WHERE p.item_id IS NULL
ORDER BY i.order_id, i.item_id;
