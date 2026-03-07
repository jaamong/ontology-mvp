from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ontology.models.base import Base


class Customer(Base):
    """Object Type: Customer — 고객."""
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    grade: Mapped[str] = mapped_column(String(20), default="normal", nullable=False)
    # grade: "vip" | "normal" | "new"

    # Link: places (Customer → Order)
    orders: Mapped[list["Order"]] = relationship(  # noqa: F821
        "Order", back_populates="customer"
    )

    def __repr__(self) -> str:
        return f"<Customer id={self.id} name={self.name!r} grade={self.grade!r}>"
