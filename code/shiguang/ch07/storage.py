import csv
import json

FIELDS = ["item_id", "title", "price", "condition", "category"]


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        config = json.load(f)
    if not isinstance(config, dict):
        raise TypeError("config.json 顶层必须是对象")
    for key in ("input_path", "clean_path", "report_path"):
        if key not in config:
            raise ValueError(f"config.json 缺少 {key}")
    return config


def read_rows(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("表头必须是 item_id,title,price,condition,category")
        return list(reader)


def write_clean(path, products):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(products)


def write_report(path, report):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
