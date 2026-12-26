-- 约束实验：两条都会失败；main.py schema-lab 会捕获 IntegrityError。
INSERT INTO order_items (order_id, item_id, quantity, unit_price)
VALUES ('O9999', 'SP001', 1, 280);

INSERT INTO orders (order_id, status)
VALUES ('O9998', '已发货');
