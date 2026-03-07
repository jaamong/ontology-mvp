"""Order 관련 Functions — Kinetic Layer의 순수 로직."""
from datetime import datetime, timezone, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ontology.models import Barista, Order, OrderMenuLink


# ── 고객 등급 가중치 ───────────────────────────────────────────────────────────

_GRADE_WEIGHT: dict[str, float] = {
    "vip": 3.0,
    "normal": 1.5,
    "new": 1.0,
}


# ── Functions ─────────────────────────────────────────────────────────────────

def calculate_priority_score(order: Order) -> float:
    """우선순위 점수를 계산한다 (순수 함수).

    score = wait_minutes × grade_weight × (1 + 0.1 × item_count)

    - wait_minutes : 주문 생성 이후 경과 시간 (분)
    - grade_weight : 고객 등급 가중치 (vip=3.0 / normal=1.5 / new=1.0)
    - item_count   : 주문에 포함된 메뉴 종류 수 (복잡도 근사치)

    전제: order.customer 와 order.menu_links 가 이미 로드되어 있어야 함.
    """
    now = datetime.now(timezone.utc)
    wait_minutes = (now - order.created_at).total_seconds() / 60

    grade = order.customer.grade if order.customer else "normal"
    grade_weight = _GRADE_WEIGHT.get(grade, 1.0)

    item_count = len(order.menu_links)

    return round(wait_minutes * grade_weight * (1 + 0.1 * item_count), 4)


async def get_available_baristas(db: AsyncSession) -> list[Barista]:
    """현재 가용한 바리스타 목록을 반환한다."""
    result = await db.execute(
        select(Barista).where(Barista.is_available.is_(True)).order_by(Barista.id)
    )
    return list(result.scalars().all())


async def get_risky_orders(
    db: AsyncSession,
    threshold_minutes: int = 15,
) -> list[Order]:
    """대기 시간이 임계값을 초과한 위험 주문 목록을 반환한다.

    status 가 'pending' 또는 'approved' 인 주문 중
    created_at 기준 대기 시간이 threshold_minutes 를 넘은 것만 반환한다.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=threshold_minutes)
    result = await db.execute(
        select(Order)
        .where(Order.status.in_(["pending", "approved"]))
        .where(Order.created_at < cutoff)
        .options(
            selectinload(Order.customer),
            selectinload(Order.barista),
            selectinload(Order.menu_links).selectinload(OrderMenuLink.menu),
        )
        .order_by(Order.created_at.asc())
    )
    return list(result.scalars().all())
