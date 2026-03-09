"""Action 라우터 — Kinetic Layer의 사이드 이펙트 실행 엔드포인트."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.order import OrderRead
from db.session import get_db
from ontology.actions.order_actions import (
    approve_order,
    assign_barista,
    cancel_order,
    complete_order,
)

router = APIRouter(prefix="/api/actions", tags=["actions"])

DB = Annotated[AsyncSession, Depends(get_db)]


@router.post("/orders/{order_id}/approve", response_model=OrderRead)
async def action_approve(order_id: int, db: DB):
    """주문을 승인한다. (pending → approved)"""
    try:
        return await approve_order(db, order_id)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/orders/{order_id}/complete", response_model=OrderRead)
async def action_complete(order_id: int, db: DB):
    """주문을 완료 처리한다. (approved → completed)"""
    try:
        return await complete_order(db, order_id)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/orders/{order_id}/cancel", response_model=OrderRead)
async def action_cancel(order_id: int, db: DB):
    """주문을 취소한다. (pending / approved → cancelled)"""
    try:
        return await cancel_order(db, order_id)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/orders/{order_id}/assign-barista", response_model=OrderRead)
async def action_assign_barista(order_id: int, db: DB):
    """가용 바리스타를 자동 배정한다 (Function-backed Action).

    내부적으로 get_available_baristas / calculate_priority_score Function을 호출.
    """
    try:
        return await assign_barista(db, order_id)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=422, detail=str(e))
