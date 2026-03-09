"""Order 관련 Actions — Kinetic Layer의 사이드 이펙트 실행 단위."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ontology.functions.order_functions import (
    calculate_priority_score,
    get_available_baristas,
)
from ontology.models import Order, OrderMenuLink


# ── 상태 전환 유효성 검사 ──────────────────────────────────────────────────────

_VALID_TRANSITIONS: dict[str, list[str]] = {
    "approve":  ["pending"],
    "complete": ["approved"],
    "cancel":   ["pending", "approved"],
    "assign":   ["pending"],
}


def _assert_status(order: Order, action: str) -> None:
    allowed = _VALID_TRANSITIONS[action]
    if order.status not in allowed:
        raise ValueError(
            f"Cannot '{action}' order in status '{order.status}'. "
            f"Allowed: {allowed}"
        )


# ── 공통 헬퍼 ─────────────────────────────────────────────────────────────────

async def _load_order(db: AsyncSession, order_id: int) -> Order:
    """관계 포함 Order 단건 조회."""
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
    if order is None:
        raise LookupError(f"Order {order_id} not found")
    return order


# ── Actions ───────────────────────────────────────────────────────────────────

async def approve_order(db: AsyncSession, order_id: int) -> Order:
    """주문을 승인한다. (pending → approved)"""
    order = await _load_order(db, order_id)
    _assert_status(order, "approve")

    order.status = "approved"
    await db.commit()
    await db.refresh(order)
    return order


async def complete_order(db: AsyncSession, order_id: int) -> Order:
    """주문을 완료 처리한다. (approved → completed)"""
    order = await _load_order(db, order_id)
    _assert_status(order, "complete")

    order.status = "completed"
    await db.commit()
    await db.refresh(order)
    return order


async def cancel_order(db: AsyncSession, order_id: int) -> Order:
    """주문을 취소한다. (pending / approved → cancelled)"""
    order = await _load_order(db, order_id)
    _assert_status(order, "cancel")

    order.status = "cancelled"
    await db.commit()
    await db.refresh(order)
    return order


async def assign_barista(db: AsyncSession, order_id: int) -> Order:
    """가용 바리스타를 자동 배정한다 (Function-backed Action).

    흐름:
    1. get_available_baristas() — Function 호출
    2. 가용 바리스타 없으면 에러
    3. 첫 번째 바리스타 선택
    4. calculate_priority_score() — Function 호출 → Order.priority_score 저장
    5. Order.barista_id 설정 (assigned_to Link)
    6. Order.status → "approved"
    """
    order = await _load_order(db, order_id)
    _assert_status(order, "assign")

    # 1. Function: 가용 바리스타 목록 조회
    available = await get_available_baristas(db)
    if not available:
        raise RuntimeError("No available baristas")

    # 2. 첫 번째 바리스타 선택 (단순 정책)
    barista = available[0]

    # 3. Function: 우선순위 점수 계산 → DB 저장
    score = calculate_priority_score(order)
    order.priority_score = score

    # 4. assigned_to Link 생성 + 상태 전환
    order.barista_id = barista.id
    order.status = "approved"

    await db.commit()
    await db.refresh(order)
    return order
