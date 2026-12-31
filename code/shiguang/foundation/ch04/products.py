# code/shiguang/foundation/ch04/products.py
# 商品表解析：把代码里的 CSV 文本解析成记录，并打印统计结果。
# 本章练习工具，不是平台正式系统。

import re

PRODUCT_CSV = """item_id,title,price,condition,category
SP001,机械键盘 87键 箱说齐全,300元,九成新,数码
SP002,家用厨具 非管制刀具,80元,九成新,生活用品
SP003,降噪耳机,450元,八成新,数码
SP004,高等数学教材,25元,八成新,图书
SP005,护眼台灯,45元,全新,生活用品
SP006,折叠书桌,120元,八成新,家具
SP007,布艺沙发,面议,八成新,家具
SP008,蓝牙耳机,199元,全新,数码"""


def parse_price(text):
    # 从价格文本里取第一个数字（可带负号）；找不到数字返回 None
    matches = re.findall(r"-?\d+\.?\d*", text)
    if len(matches) == 0:
        return None
    return float(matches[0])


def parse_products(lines):
    # 每行切成 5 个字段；字段数不对、价格无效或为空的行跳过
    products = []
    for line in lines:
        if line.strip() == "":
            continue
        fields = line.split(",")
        if len(fields) != 5:
            continue
        item_id = fields[0].strip()
        title = fields[1].strip()
        price_text = fields[2].strip()
        price_value = parse_price(price_text)
        condition = fields[3].strip()
        category = fields[4].strip()
        if item_id == "" or title == "" or condition == "" or category == "":
            continue
        if price_value is None or price_value < 0:
            continue
        products.append(
            {
                "item_id": item_id,
                "title": title,
                "price": price_text,
                "condition": condition,
                "category": category,
            }
        )
    return products


def count_by(products, field):
    # 统计某个字段每个值出现多少次
    counts = {}
    for product in products:
        value = product[field]
        counts[value] = counts.get(value, 0) + 1
    return counts


def average_price(products):
    # 平均挂牌价；price 保留原始文本，这里再解析成数字
    if len(products) == 0:
        return 0.0
    total = 0.0
    valid = 0
    for product in products:
        price_value = parse_price(product["price"])
        if price_value is None:
            continue
        total = total + price_value
        valid = valid + 1
    if valid == 0:
        return 0.0
    return total / valid


def main():
    lines = PRODUCT_CSV.strip().splitlines()
    header = lines[0]
    data_lines = lines[1:]
    products = parse_products(data_lines)
    print(f"表头：{header}")
    print(f"读取 {len(data_lines)} 行，有效 {len(products)} 件")
    if len(products) == 0:
        print("没有有效记录")
        return

    print(f"平均挂牌价：{average_price(products):.2f} 元")
    category_counts = count_by(products, "category")
    for category, count in category_counts.items():
        print(f"{category}：{count} 件")

    conditions = set()
    for product in products:
        conditions.add(product["condition"])
    print(f"成色种类：{len(conditions)}")

    hits = 0
    for product in products:
        match = re.search(r"键盘|耳机", product["title"])
        if match is not None:
            hits = hits + 1
    print(f"标题含“键盘/耳机”：{hits} 件")


main()
