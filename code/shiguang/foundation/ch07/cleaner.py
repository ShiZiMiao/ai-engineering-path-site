from parsing import parse_product


class ProductCleaner:
    def __init__(self, rows):
        self.rows = rows
        self.products = []
        self.skipped = []

    def clean(self):
        # 每次清洗都从空结果开始，重复调用不会累积
        self.products = []
        self.skipped = []
        for line_no, row in enumerate(self.rows, start=2):
            try:
                self.products.append(parse_product(row))
            except ValueError as exc:
                self.skipped.append(
                    {
                        "row": line_no,
                        "item_id": (row.get("item_id") or "").strip(),
                        "reason": str(exc),
                    }
                )
        return self.products, self.skipped
