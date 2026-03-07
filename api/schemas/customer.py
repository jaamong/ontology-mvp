from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    grade: str


class CustomerDetail(CustomerRead):
    """Customer + 연결된 주문 목록 (places Link 포함)."""
    orders: list[OrderSummary] = []


# 순환 참조 해소: CustomerRead가 먼저 정의된 후 OrderSummary를 import
from api.schemas.order import OrderSummary  # noqa: E402

CustomerDetail.model_rebuild()
