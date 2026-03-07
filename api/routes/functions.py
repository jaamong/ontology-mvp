"""Function 라우터 — Kinetic Layer의 순수 로직을 API로 노출."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from api.schemas.barista import BaristaRead
from api.schemas.order import OrderRead
from db.session import get_db
from ontology.functions.order_functions import (
    calculate_priority_score,
    get_available_baristas,
    get_risky_orders,
)
from ontology.models import Order, OrderMenuLink

router = APIRouter(prefix="/api/functions", tags=["functions"])

DB = Annotated[AsyncSession, Depends(get_db)]


@router.get("/orders/{order_id}/priority-score")
async def priority_score(order_id: int, db: DB):
    """주문의 우선순위 점수를 계산해 반환한다 (DB 미저장 — 순수 계산)."""
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.customer),
            selectinload(Order.menu_links),
        )
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    score = calculate_priority_score(order)
    return {"order_id": order_id, "priority_score": score}


@router.get("/baristas/available", response_model=list[BaristaRead])
async def available_baristas(db: DB):
    """현재 가용한 바리스타 목록을 반환한다."""
    return await get_available_baristas(db)


@router.get("/orders/risky", response_model=list[OrderRead])
async def risky_orders(
    db: DB,
    threshold_minutes: int = Query(default=15, ge=1, description="대기 시간 임계값 (분)"),
):
    """대기 시간이 임계값을 초과한 위험 주문 목록을 반환한다."""
    return await get_risky_orders(db, threshold_minutes)
