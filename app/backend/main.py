import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.backend.db.session import create_tables
from app.backend.core.llm_client import LLMClient


class ConnectionManager:
    def __init__(self) -> None:
        self._active: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._active.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self._active:
            self._active.remove(websocket)

    async def broadcast(self, message: dict) -> None:
        payload = json.dumps(message)
        disconnected: list[WebSocket] = []
        for ws in list(self._active):
            try:
                await ws.send_text(payload)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.disconnect(ws)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    load_dotenv()
    create_tables()

    app.state.connection_manager = ConnectionManager()
    app.state.watcher = None

    api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    model: str = os.getenv("LLM_MODEL", "claude-opus-4-6")
    if api_key:
        app.state.llm_client = LLMClient(api_key=api_key, model=model)
    else:
        app.state.llm_client = None

    app.state.event_loop = asyncio.get_event_loop()

    yield

    # Shutdown: stop watcher if running
    if app.state.watcher is not None:
        app.state.watcher.stop()


app = FastAPI(title="primer", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register route routers
from app.backend.api.routes import startup as startup_router  # noqa: E402
from app.backend.api.routes import chat as chat_router  # noqa: E402
from app.backend.api.routes import decide as decide_router  # noqa: E402
from app.backend.api.routes import validate as validate_router  # noqa: E402
from app.backend.api.routes import nodes as nodes_router  # noqa: E402
from app.backend.api.routes import settings as settings_router  # noqa: E402

app.include_router(startup_router.router, prefix="/api/v0")
app.include_router(chat_router.router, prefix="/api/v0")
app.include_router(decide_router.router, prefix="/api/v0")
app.include_router(validate_router.router, prefix="/api/v0")
app.include_router(nodes_router.router, prefix="/api/v0")
app.include_router(settings_router.router, prefix="/api/v0")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    manager: ConnectionManager = websocket.app.state.connection_manager
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; browser may send ping messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)
