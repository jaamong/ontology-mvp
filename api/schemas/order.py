from pydantic import BaseModel

from api.schemas.barista import BaristaRead
from api.schemas.customer import CustomerRead
from api.schemas.order_base import OrderItemCreate, OrderItemRead, OrderSummary

# re-export — routes는 api.schemas.order 에서 일괄 import 가능
__all__ = ["OrderItemRead", "OrderSummary", "OrderItemCreate", "OrderRead", "OrderCreate"]


class OrderRead(OrderSummary):
    """Order 단건 상세 — customer / barista / items 포함."""
    customer: CustomerRead
    barista: BaristaRead | None
    menu_links: list[OrderItemRead] = []


class OrderCreate(BaseModel):
    customer_id: int
    items: list[OrderItemCreate]
