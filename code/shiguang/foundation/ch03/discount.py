# code/shiguang/foundation/ch03/discount.py
# 折扣计算器：输入价格和折扣系数，输出折后价。
# 本章练习工具，不是平台正式系统。


def final_price(price, discount):
    # 只算折后价，不校验；按 Python 规则保留两位小数
    return round(price * discount, 2)


def is_valid(price, discount):
    # 只判断，不打印；错误信息由 main 打印
    return price > 0 and discount > 0 and discount <= 1


def main():
    print("拾光集市折扣计算器（练习工具）")

    while True:
        price_text = input("价格（q 退出）：")
        if price_text == "q":
            break

        discount_text = input("折扣系数（如 0.8，q 退出）：")
        if discount_text == "q":
            break

        price = float(price_text)
        discount = float(discount_text)

        if is_valid(price, discount):
            result = final_price(price, discount)
            print(f"折后价：{result:.2f} 元")
        else:
            print(
                "输入不合法，请检查价格和折扣系数：价格 > 0；折扣系数大于 0、不超过 1"
            )


main()
