from pydantic import BaseModel
from typing import List


class OrderItem(BaseModel):
    product_code: str
    quantity: int
    price: float


class OrderRequest(BaseModel):
    order_number: str
    customer_name: str
    items: List[OrderItem]
    total: float
