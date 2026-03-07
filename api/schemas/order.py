from datetime import datetime

from pydantic import BaseModel, ConfigDict

from api.schemas.barista import BaristaRead
from api.schemas.customer import CustomerRead
from api.schemas.menu import MenuRead


class OrderItemRead(BaseModel):
    """contains Link — 주문 안의 메뉴 한 줄."""
    model_config = ConfigDict(from_attributes=True)

    menu_id: int
    quantity: int
    menu: MenuRead


class OrderSummary(BaseModel):
    """Order 목록용 간략 스키마 (linked objects 미포함)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    total_price: float
    priority_score: float | None
    created_at: datetime
    customer_id: int
    barista_id: int | None


class OrderRead(OrderSummary):
    """Order 단건 상세 — customer / barista / items 포함."""
    customer: CustomerRead
    barista: BaristaRead | None
    menu_links: list[OrderItemRead] = []


class OrderItemCreate(BaseModel):
    menu_id: int
    quantity: int = 1


class OrderCreate(BaseModel):
    customer_id: int
    items: list[OrderItemCreate]
