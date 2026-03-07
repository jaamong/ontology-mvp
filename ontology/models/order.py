from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ontology.models.base import Base


class Order(Base):
    """Object Type: Order — 주문."""
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    # status: "pending" | "approved" | "completed" | "cancelled"
    total_price: Mapped[float] = mapped_column(Float, nullable=False)
    priority_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Link: places (Customer → Order) — FK 측
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False)
    customer: Mapped["Customer"] = relationship(  # noqa: F821
        "Customer", back_populates="orders"
    )

    # Link: assigned_to (Order → Barista) — FK 측
    barista_id: Mapped[int | None] = mapped_column(ForeignKey("baristas.id"), nullable=True)
    barista: Mapped["Barista | None"] = relationship(  # noqa: F821
        "Barista", back_populates="assigned_orders"
    )

    # Link: contains (Order → Menu) — 다대다 through OrderMenuLink
    menu_links: Mapped[list["OrderMenuLink"]] = relationship(
        "OrderMenuLink", back_populates="order", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Order id={self.id} status={self.status!r} total={self.total_price}>"


class OrderMenuLink(Base):
    """Link Type: contains — Order와 Menu 사이의 다대다 관계."""
    __tablename__ = "order_menu_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    menu_id: Mapped[int] = mapped_column(ForeignKey("menus.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    order: Mapped["Order"] = relationship("Order", back_populates="menu_links")
    menu: Mapped["Menu"] = relationship("Menu", back_populates="order_links")  # noqa: F821
