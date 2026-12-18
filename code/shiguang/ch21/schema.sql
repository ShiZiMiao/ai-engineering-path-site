-- 第 21 章 SQLite 教学库的 schema。
-- 数据来自第 20 章的 orders.csv / products.csv；拆表只发生在数据库里。
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS products (
    item_id   TEXT PRIMARY KEY NOT NULL,
    title     TEXT NOT NULL,
    price     TEXT,
    condition TEXT,
    category  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY NOT NULL,
    status   TEXT NOT NULL
        CHECK (status IN ('已完成', '已取消', '退款中', '未知'))
);

-- 教学样本保留 2 行 SP099 未匹配；生产应先 staging/quarantine，再加 item_id 外键。
CREATE TABLE IF NOT EXISTS order_items (
    order_id   TEXT NOT NULL,
    item_id    TEXT NOT NULL,
    quantity   INTEGER CHECK (quantity IS NULL OR quantity > 0),
    unit_price REAL CHECK (unit_price IS NULL OR unit_price >= 0),
    PRIMARY KEY (order_id, item_id),
    FOREIGN KEY (order_id) REFERENCES orders (order_id)
);

CREATE INDEX IF NOT EXISTS idx_order_items_item_id
    ON order_items (item_id);

CREATE VIEW IF NOT EXISTS v_order_lines AS
SELECT
    o.order_id,
    o.status,
    i.item_id,
    p.category,
    i.quantity,
    i.unit_price,
    i.quantity * i.unit_price AS amount
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
LEFT JOIN products AS p ON p.item_id = i.item_id;
