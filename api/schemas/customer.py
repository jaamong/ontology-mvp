from pydantic import BaseModel, ConfigDict

from api.schemas.order_base import OrderSummary


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    grade: str


class CustomerDetail(CustomerRead):
    """Customer + 연결된 주문 목록 (places Link 포함)."""
    orders: list[OrderSummary] = []
