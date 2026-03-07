from sqlalchemy import Boolean, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ontology.models.base import Base


class Menu(Base):
    """Object Type: Menu — 음료/푸드 메뉴."""
    __tablename__ = "menus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # "beverage" | "food"
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Link: contains (Order → Menu)
    order_links: Mapped[list["OrderMenuLink"]] = relationship(  # noqa: F821
        "OrderMenuLink", back_populates="menu"
    )

    def __repr__(self) -> str:
        return f"<Menu id={self.id} name={self.name!r} price={self.price}>"
