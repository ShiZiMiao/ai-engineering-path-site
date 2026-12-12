import logging
from json import JSONDecodeError

from cleaner import ProductCleaner
from storage import load_config, read_rows, write_clean, write_report


def build_report(total_rows, products, skipped):
    prices = [product.price_value() for product in products]
    if len(prices) == 0:
        average_price = 0.0
    else:
        average_price = round(sum(prices) / len(prices), 2)

    category_counts = {}
    for product in products:
        category = product.category
        category_counts[category] = category_counts.get(category, 0) + 1

    return {
        "total_rows": total_rows,
        "valid_rows": len(products),
        "skipped_rows": len(skipped),
        "average_price": average_price,
        "category_counts": category_counts,
        "skipped": skipped,
    }


def print_summary(report, config):
    print(
        f"读取 {report['total_rows']} 行，有效 {report['valid_rows']} 件，"
        f"跳过 {report['skipped_rows']} 行"
    )
    print(f"平均挂牌价：{report['average_price']:.2f} 元")
    print(f"已写入 {config['clean_path']}（{report['valid_rows']} 行）")
    print(f"已写入 {config['report_path']}")
    if report["skipped"]:
        print("跳过明细：")
        for item in report["skipped"]:
            print(f"  第 {item['row']} 行 {item['item_id']}：{item['reason']}")


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        config = load_config("config.json")
        rows = read_rows(config["input_path"])
    except OSError as exc:
        if isinstance(exc, FileNotFoundError):
            print("找不到文件：检查 config.json 和 input_path 是否存在。")
        else:
            print(f"读取失败：{exc}")
        return
    except UnicodeDecodeError:
        print("文件编码不是 UTF-8：用 UTF-8 保存，或按第 5 章 §1 的说明转换。")
        return
    except TypeError as exc:
        print(f"读取失败：{exc}")
        return
    except ValueError as exc:
        if isinstance(exc, JSONDecodeError):
            print("config.json 不是合法 JSON：检查引号、逗号和括号。")
        else:
            print(f"读取失败：{exc}")
        return

    cleaner = ProductCleaner(rows)
    products, skipped = cleaner.clean()
    report = build_report(len(rows), products, skipped)

    try:
        rows_to_write = [product.to_row() for product in products]
        write_clean(config["clean_path"], rows_to_write)
        write_report(config["report_path"], report)
    except OSError as exc:
        print(f"写入失败：{exc}")
        return

    print_summary(report, config)


if __name__ == "__main__":
    main()
