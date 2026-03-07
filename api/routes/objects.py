"""Object CRUD 라우터 — 4개 Object Type의 조회/생성 엔드포인트."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from api.schemas.barista import BaristaRead
from api.schemas.customer import CustomerDetail, CustomerRead
from api.schemas.menu import MenuRead
from api.schemas.order import OrderCreate, OrderRead, OrderSummary
from db.session import get_db
from ontology.models import Barista, Customer, Menu, Order, OrderMenuLink

router = APIRouter(prefix="/api/objects", tags=["objects"])

DB = Annotated[AsyncSession, Depends(get_db)]


# ── Menu ──────────────────────────────────────────────────────────────────────

@router.get("/menus", response_model=list[MenuRead])
async def list_menus(db: DB):
    result = await db.execute(select(Menu).order_by(Menu.id))
    return result.scalars().all()


@router.get("/menus/{menu_id}", response_model=MenuRead)
async def get_menu(menu_id: int, db: DB):
    menu = await db.get(Menu, menu_id)
    if not menu:
        raise HTTPException(status_code=404, detail="Menu not found")
    return menu


# ── Customer ──────────────────────────────────────────────────────────────────

@router.get("/customers", response_model=list[CustomerRead])
async def list_customers(db: DB):
    result = await db.execute(select(Customer).order_by(Customer.id))
    return result.scalars().all()


@router.get("/customers/{customer_id}", response_model=CustomerDetail)
async def get_customer(customer_id: int, db: DB):
    result = await db.execute(
        select(Customer)
        .where(Customer.id == customer_id)
        .options(selectinload(Customer.orders))
    )
    customer = result.scalar_one_or_none()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


# ── Barista ───────────────────────────────────────────────────────────────────

@router.get("/baristas", response_model=list[BaristaRead])
async def list_baristas(db: DB):
    result = await db.execute(select(Barista).order_by(Barista.id))
    return result.scalars().all()


@router.get("/baristas/{barista_id}", response_model=BaristaRead)
async def get_barista(barista_id: int, db: DB):
    barista = await db.get(Barista, barista_id)
    if not barista:
        raise HTTPException(status_code=404, detail="Barista not found")
    return barista


# ── Order ─────────────────────────────────────────────────────────────────────

@router.get("/orders", response_model=list[OrderSummary])
async def list_orders(db: DB, status: str | None = None):
    stmt = select(Order).order_by(Order.created_at.desc())
    if status:
        stmt = stmt.where(Order.status == status)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/orders/{order_id}", response_model=OrderRead)
async def get_order(order_id: int, db: DB):
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.customer),
            selectinload(Order.barista),
            selectinload(Order.menu_links).selectinload(OrderMenuLink.menu),
        )
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/orders", response_model=OrderRead, status_code=201)
async def create_order(body: OrderCreate, db: DB):
    # Customer 존재 확인
    customer = await db.get(Customer, body.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    # 메뉴 조회 및 총액 계산
    menu_ids = [item.menu_id for item in body.items]
    result = await db.execute(select(Menu).where(Menu.id.in_(menu_ids)))
    menus = {m.id: m for m in result.scalars().all()}

    missing = set(menu_ids) - set(menus.keys())
    if missing:
        raise HTTPException(status_code=404, detail=f"Menu not found: {missing}")

    total_price = sum(menus[item.menu_id].price * item.quantity for item in body.items)

    # Order 생성
    order = Order(customer_id=body.customer_id, total_price=total_price)
    db.add(order)
    await db.flush()  # order.id 확보

    # OrderMenuLink 생성 (contains Link)
    for item in body.items:
        db.add(OrderMenuLink(order_id=order.id, menu_id=item.menu_id, quantity=item.quantity))

    await db.commit()

    # 연관 데이터 포함해서 재조회
    result = await db.execute(
        select(Order)
        .where(Order.id == order.id)
        .options(
            selectinload(Order.customer),
            selectinload(Order.barista),
            selectinload(Order.menu_links).selectinload(OrderMenuLink.menu),
        )
    )
    return result.scalar_one()
