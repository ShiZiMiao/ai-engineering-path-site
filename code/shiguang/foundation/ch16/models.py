from pydantic import BaseModel, Field


class Product(BaseModel):
    item_id: str
    title: str
    price: float = Field(ge=0)
    condition: str
    category: str


def validate_row(row: dict[str, object]) -> Product:
    """把一条已解析的商品行交给 Pydantic 校验。"""
    return Product.model_validate(row)
