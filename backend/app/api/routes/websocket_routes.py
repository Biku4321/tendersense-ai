import logging
from typing import Dict, Set

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status
from jose import JWTError

from app.auth.security import decode_token

router = APIRouter(tags=["websocket"])
logger = logging.getLogger(__name__)


class EvaluationConnectionManager:

    def __init__(self):
        self.active: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, task_id: str):
        await websocket.accept()
        if task_id not in self.active:
            self.active[task_id] = set()
        self.active[task_id].add(websocket)
        logger.info(f"WS connected: task={task_id}, total={len(self.active[task_id])}")

    def disconnect(self, websocket: WebSocket, task_id: str):
        if task_id in self.active:
            self.active[task_id].discard(websocket)
            if not self.active[task_id]:
                del self.active[task_id]
        logger.info(f"WS disconnected: task={task_id}")

    async def send_to_task(self, task_id: str, message: dict):
        if task_id not in self.active:
            return

        dead = set()
        for ws in self.active[task_id].copy():
            try:
                await ws.send_json(message)
            except Exception:
                dead.add(ws)

        for ws in dead:
            self.active[task_id].discard(ws)

    async def broadcast_all(self, message: dict):
        for task_id, connections in list(self.active.items()):
            await self.send_to_task(task_id, message)


ws_manager = EvaluationConnectionManager()


@router.websocket("/ws/evaluation/{task_id}")
async def evaluation_progress_ws(
    websocket: WebSocket,
    task_id: str,
    token: str = Query(...),  
):
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except (ValueError, JWTError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await ws_manager.connect(websocket, task_id)

    try:
        await websocket.send_json({
            "type": "connected",
            "task_id": task_id,
            "message": "Connected. Waiting for evaluation updates...",
        })

        try:
            from app.tasks.celery_app import celery_app
            from celery.result import AsyncResult
            result = AsyncResult(task_id, app=celery_app)

            if result.state == "SUCCESS":
                await websocket.send_json({
                    "type": "completed",
                    **result.result,
                })
                return

            elif result.state == "FAILURE":
                await websocket.send_json({
                    "type": "error",
                    "message": str(result.info),
                })
                return

        except Exception:
            pass  

        while True:
            try:
                data = await websocket.receive_json()
                if data.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
                elif data.get("type") == "poll":
                    await _send_current_status(websocket, task_id)
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.warning(f"WS error for task {task_id}: {e}")
                break

    finally:
        ws_manager.disconnect(websocket, task_id)


async def _send_current_status(websocket: WebSocket, task_id: str):
    """Current task status fetch karke WebSocket pe bhejo."""
    try:
        from app.tasks.celery_app import celery_app
        from celery.result import AsyncResult
        result = AsyncResult(task_id, app=celery_app)

        if result.state == "PENDING":
            await websocket.send_json({"type": "progress", "percent": 0, "message": "Queued..."})
        elif result.state == "PROGRESS":
            info = result.info or {}
            await websocket.send_json({
                "type": "progress",
                "percent": info.get("percent", 0),
                "message": info.get("message", "Processing..."),
            })
        elif result.state == "SUCCESS":
            await websocket.send_json({"type": "completed", **result.result})
        elif result.state == "FAILURE":
            await websocket.send_json({"type": "error", "message": str(result.info)})
    except Exception as e:
        await websocket.send_json({"type": "error", "message": f"Status check failed: {e}"})


async def push_progress_to_ws(task_id: str, percent: int, message: str):
    await ws_manager.send_to_task(task_id, {
        "type": "progress",
        "percent": percent,
        "message": message,
    })