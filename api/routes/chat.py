"""Chat 라우터 — OAG(Ontology-Augmented Generation) 인터페이스."""
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from llm.oag_engine import run_oag

router = APIRouter(prefix="/api/chat", tags=["chat"])

DB = Annotated[AsyncSession, Depends(get_db)]


class ChatRequest(BaseModel):
    message: str
    history: list[dict[str, Any]] = []


class ChatResponse(BaseModel):
    response: str
    tool_calls: list[dict[str, Any]] = []


@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest, db: DB):
    """자연어 질의를 받아 OAG Tool calling 루프를 실행하고 응답을 반환한다."""
    response_text, tool_calls = await run_oag(
        user_message=req.message,
        history=req.history,
        db=db,
    )
    return ChatResponse(response=response_text, tool_calls=tool_calls)
