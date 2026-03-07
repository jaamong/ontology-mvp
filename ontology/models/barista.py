from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ontology.models.base import Base


class Barista(Base):
    """Object Type: Barista — 바리스타."""
    __tablename__ = "baristas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Link: assigned_to (Order → Barista)
    assigned_orders: Mapped[list["Order"]] = relationship(  # noqa: F821
        "Order", back_populates="barista"
    )

    def __repr__(self) -> str:
        return f"<Barista id={self.id} name={self.name!r} available={self.is_available}>"
