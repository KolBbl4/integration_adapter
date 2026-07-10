from pydantic import BaseModel
from typing import List


class OrderItem(BaseModel):
    """Pydantic-схема одной позиции заказа: код товара, количество, цена."""
    product_code: str
    quantity: int
    price: float


class OrderRequest(BaseModel):
    """Pydantic-схема входящего JSON-запроса от внешней системы."""
    order_number: str
    customer_name: str
    items: List[OrderItem]
    total: float
