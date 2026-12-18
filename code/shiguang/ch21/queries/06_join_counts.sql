-- inner 只保留商品表能匹配的明细；left 保留全部；view 是当前视图行数。
SELECT
    (SELECT COUNT(*)
     FROM order_items AS i
     JOIN products AS p ON p.item_id = i.item_id) AS inner_rows,
    (SELECT COUNT(*)
     FROM order_items AS i
     LEFT JOIN products AS p ON p.item_id = i.item_id) AS left_rows,
    (SELECT COUNT(*) FROM v_order_lines) AS view_rows;
