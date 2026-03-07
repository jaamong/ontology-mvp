"""샘플 데이터 삽입 스크립트.

실행: python -m db.seed
"""
import asyncio
from datetime import datetime, timedelta, timezone

from db.session import AsyncSessionLocal, engine
from ontology.models import Base, Barista, Customer, Menu, Order, OrderMenuLink


async def create_tables() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed() -> None:
    await create_tables()

    async with AsyncSessionLocal() as session:
        # ── Menu ──────────────────────────────────────────────
        menus = [
            Menu(name="아메리카노", price=4500, category="beverage", is_available=True),
            Menu(name="카페라떼", price=5000, category="beverage", is_available=True),
            Menu(name="바닐라라떼", price=5500, category="beverage", is_available=True),
            Menu(name="카푸치노", price=5000, category="beverage", is_available=False),
            Menu(name="크루아상", price=3500, category="food", is_available=True),
            Menu(name="치즈케이크", price=6500, category="food", is_available=True),
        ]

        # ── Customer ──────────────────────────────────────────
        customers = [
            Customer(name="김민준", grade="vip"),
            Customer(name="이서연", grade="normal"),
            Customer(name="박도윤", grade="new"),
            Customer(name="최지아", grade="vip"),
        ]

        # ── Barista ───────────────────────────────────────────
        baristas = [
            Barista(name="정우진", is_available=True),
            Barista(name="한소희", is_available=True),
            Barista(name="임현우", is_available=False),
        ]

        session.add_all(menus + customers + baristas)
        await session.flush()  # ID 확보

        now = datetime.now(timezone.utc)

        # ── Order ─────────────────────────────────────────────
        orders = [
            # 오래된 대기 주문 (위험 주문 테스트용)
            Order(
                status="pending",
                total_price=9500,
                customer_id=customers[0].id,
                created_at=now - timedelta(minutes=25),
            ),
            # 일반 대기 주문
            Order(
                status="pending",
                total_price=5000,
                customer_id=customers[1].id,
                created_at=now - timedelta(minutes=5),
            ),
            # 승인된 주문
            Order(
                status="approved",
                total_price=5500,
                customer_id=customers[2].id,
                barista_id=baristas[0].id,
                created_at=now - timedelta(minutes=10),
            ),
            # 완료된 주문
            Order(
                status="completed",
                total_price=10000,
                customer_id=customers[3].id,
                barista_id=baristas[1].id,
                created_at=now - timedelta(minutes=30),
            ),
            # 취소된 주문
            Order(
                status="cancelled",
                total_price=4500,
                customer_id=customers[1].id,
                created_at=now - timedelta(minutes=15),
            ),
        ]

        session.add_all(orders)
        await session.flush()

        # ── OrderMenuLink (contains) ──────────────────────────
        links = [
            OrderMenuLink(order_id=orders[0].id, menu_id=menus[0].id, quantity=1),  # 아메리카노
            OrderMenuLink(order_id=orders[0].id, menu_id=menus[4].id, quantity=1),  # 크루아상
            OrderMenuLink(order_id=orders[1].id, menu_id=menus[1].id, quantity=1),  # 카페라떼
            OrderMenuLink(order_id=orders[2].id, menu_id=menus[2].id, quantity=1),  # 바닐라라떼
            OrderMenuLink(order_id=orders[3].id, menu_id=menus[1].id, quantity=1),  # 카페라떼
            OrderMenuLink(order_id=orders[3].id, menu_id=menus[5].id, quantity=1),  # 치즈케이크
            OrderMenuLink(order_id=orders[4].id, menu_id=menus[0].id, quantity=1),  # 아메리카노
        ]

        session.add_all(links)
        await session.commit()

    print("✅ Seed 완료!")
    print(f"  - Menu: {len(menus)}개")
    print(f"  - Customer: {len(customers)}개")
    print(f"  - Barista: {len(baristas)}개")
    print(f"  - Order: {len(orders)}개")
    print(f"  - OrderMenuLink: {len(links)}개")


if __name__ == "__main__":
    asyncio.run(seed())
