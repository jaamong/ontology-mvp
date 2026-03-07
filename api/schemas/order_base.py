"""Order 기본 스키마 — 다른 스키마에 의존하지 않는 순수 스칼라 필드만 포함.

순환 참조 방지를 위해 OrderSummary를 별도 파일로 분리.
customer.py → order_base.py (단방향, 순환 없음)
order.py    → order_base.py + customer.py (단방향)
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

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


class OrderItemCreate(BaseModel):
    menu_id: int
    quantity: int = 1
