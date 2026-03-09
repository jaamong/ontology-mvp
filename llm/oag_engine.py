"""OAG (Ontology-Augmented Generation) Engine.

LLM이 Tool calling을 통해 온톨로지 Function / Action을 도구로 사용한다.
"""
import json
import os
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from llm.base import BaseLLMClient, ToolCall
from ontology.actions.order_actions import (
    approve_order,
    assign_barista,
    cancel_order,
    complete_order,
)
from ontology.functions.order_functions import (
    get_available_baristas,
    get_risky_orders,
)
from ontology.models import Order, OrderMenuLink
from sqlalchemy import select
from sqlalchemy.orm import selectinload

# ── Tool 정의 (Anthropic tool_use 포맷) ──────────────────────────────────────

TOOL_DEFINITIONS: list[dict] = [
    {
        "name": "list_orders",
        "description": "주문 목록을 조회한다. status 필터 가능 (pending/approved/completed/cancelled). 생략하면 전체 조회.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["pending", "approved", "completed", "cancelled"],
                    "description": "필터할 주문 상태 (생략 시 전체)",
                }
            },
        },
    },
    {
        "name": "get_order_detail",
        "description": "특정 주문 1건의 상세 정보(고객, 바리스타, 메뉴 포함)를 조회한다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer", "description": "조회할 주문 ID"}
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "get_available_baristas",
        "description": "현재 가용한(is_available=True) 바리스타 목록을 반환한다.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_risky_orders",
        "description": "대기 시간이 임계값(기본 15분)을 초과한 위험 주문 목록을 반환한다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "threshold_minutes": {
                    "type": "integer",
                    "description": "대기 시간 임계값(분), 기본값 15",
                }
            },
        },
    },
    {
        "name": "approve_order",
        "description": "주문을 승인한다. (pending → approved)",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer", "description": "승인할 주문 ID"}
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "complete_order",
        "description": "주문을 완료 처리한다. (approved → completed)",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer", "description": "완료 처리할 주문 ID"}
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "cancel_order",
        "description": "주문을 취소한다. (pending 또는 approved → cancelled)",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer", "description": "취소할 주문 ID"}
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "assign_barista",
        "description": "가용 바리스타를 자동 배정한다. 내부적으로 get_available_baristas / calculate_priority_score Function을 호출하는 Function-backed Action.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "integer", "description": "바리스타를 배정할 주문 ID"}
            },
            "required": ["order_id"],
        },
    },
]

# ── Tool 실행 ─────────────────────────────────────────────────────────────────


async def _load_order_detail(db: AsyncSession, order_id: int) -> dict:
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
        return {"error": f"Order {order_id} not found"}
    return _order_to_dict(order)


def _order_to_dict(order: Order) -> dict:
    d: dict[str, Any] = {
        "id": order.id,
        "status": order.status,
        "total_price": order.total_price,
        "priority_score": order.priority_score,
        "created_at": str(order.created_at),
        "customer": {"id": order.customer.id, "name": order.customer.name, "grade": order.customer.grade}
        if order.customer
        else None,
        "barista": {"id": order.barista.id, "name": order.barista.name}
        if order.barista
        else None,
        "items": [
            {
                "menu_name": link.menu.name,
                "price": link.menu.price,
                "quantity": link.quantity,
            }
            for link in (order.menu_links or [])
            if link.menu
        ],
    }
    return d


async def execute_tool(tool_call: ToolCall, db: AsyncSession) -> str:
    """Tool 이름과 인자로 실제 Function/Action을 실행하고 JSON 문자열을 반환."""
    name = tool_call.name
    args = tool_call.arguments

    try:
        if name == "list_orders":
            status_filter = args.get("status")
            q = select(Order).options(
                selectinload(Order.customer),
                selectinload(Order.barista),
                selectinload(Order.menu_links).selectinload(OrderMenuLink.menu),
            )
            if status_filter:
                q = q.where(Order.status == status_filter)
            result = await db.execute(q)
            orders = result.scalars().all()
            return json.dumps([_order_to_dict(o) for o in orders], ensure_ascii=False)

        elif name == "get_order_detail":
            return json.dumps(
                await _load_order_detail(db, args["order_id"]), ensure_ascii=False
            )

        elif name == "get_available_baristas":
            baristas = await get_available_baristas(db)
            return json.dumps(
                [{"id": b.id, "name": b.name} for b in baristas], ensure_ascii=False
            )

        elif name == "get_risky_orders":
            threshold = args.get("threshold_minutes", 15)
            orders = await get_risky_orders(db, threshold_minutes=threshold)
            return json.dumps([_order_to_dict(o) for o in orders], ensure_ascii=False)

        elif name == "approve_order":
            order = await approve_order(db, args["order_id"])
            return json.dumps(_order_to_dict(order), ensure_ascii=False)

        elif name == "complete_order":
            order = await complete_order(db, args["order_id"])
            return json.dumps(_order_to_dict(order), ensure_ascii=False)

        elif name == "cancel_order":
            order = await cancel_order(db, args["order_id"])
            return json.dumps(_order_to_dict(order), ensure_ascii=False)

        elif name == "assign_barista":
            order = await assign_barista(db, args["order_id"])
            return json.dumps(_order_to_dict(order), ensure_ascii=False)

        else:
            return json.dumps({"error": f"Unknown tool: {name}"})

    except (LookupError, ValueError, RuntimeError) as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── OAG 루프 ─────────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """당신은 카페 주문 관리 어시스턴트입니다.
온톨로지 시스템의 도구(Tool)를 사용해 주문/바리스타 정보를 조회하고 Action을 실행할 수 있습니다.
한국어로 응답하세요. 숫자는 읽기 쉽게 포맷팅하세요."""


def get_llm_client() -> BaseLLMClient:
    """환경변수 LLM_PROVIDER에 따라 LLM 클라이언트를 반환한다."""
    from llm.anthropic_client import AnthropicClient
    return AnthropicClient(system=_SYSTEM_PROMPT)


async def run_oag(
    user_message: str,
    history: list[dict],
    db: AsyncSession,
) -> tuple[str, list[dict]]:
    """OAG Tool calling 루프를 실행하고 (최종 텍스트, 실행된 tool_calls 요약) 반환.

    Args:
        user_message: 사용자 입력 문자열
        history: 이전 대화 이력 (messages 형식)
        db: AsyncSession

    Returns:
        (response_text, executed_tool_summaries)
        executed_tool_summaries: [{"name": ..., "result": ...}, ...]
    """
    llm = get_llm_client()

    messages = list(history)
    messages.append({"role": "user", "content": user_message})

    executed: list[dict] = []
    max_iterations = 10  # 무한 루프 방지

    for _ in range(max_iterations):
        response = llm.chat(messages, tools=TOOL_DEFINITIONS)

        if not response.tool_calls:
            # 텍스트 응답 → 루프 종료
            return response.text or "", executed

        # assistant 턴 추가
        llm.append_assistant_turn(messages, response)

        # 모든 tool_call 실행
        for tc in response.tool_calls:
            result = await execute_tool(tc, db)
            executed.append({"name": tc.name, "arguments": tc.arguments, "result": result})
            llm.append_tool_result(messages, tc.id, tc.name, result)

    return "최대 반복 횟수를 초과했습니다.", executed
