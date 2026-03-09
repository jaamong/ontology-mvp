from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routes import actions, chat, functions, objects
from db.session import engine
from ontology.models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 서버 시작 시 테이블 생성 (없으면)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Ontology MVP",
    description="Palantir-inspired Ontology MVP — Cafe Order Management",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(objects.router)
app.include_router(functions.router)
app.include_router(actions.router)
app.include_router(chat.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
