from celery.result import AsyncResult
from fastapi import APIRouter, Depends
from app.auth.dependencies import get_current_user
from app.db.models import UserModel
from app.tasks.celery_app import celery_app

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}/status")
async def get_task_status(
    task_id: str,
    _: UserModel = Depends(get_current_user),
):

    result = AsyncResult(task_id, app=celery_app)

    if result.state == "PENDING":
        return {"status": "pending", "percent": 0, "message": "Waiting in queue..."}

    elif result.state == "STARTED":
        return {"status": "started", "percent": 5, "message": "Starting evaluation..."}

    elif result.state == "PROGRESS":
        info = result.info or {}
        return {
            "status": "processing",
            "percent": info.get("percent", 0),
            "message": info.get("message", "Processing..."),
        }

    elif result.state == "SUCCESS":
        return {
            "status": "completed",
            "percent": 100,
            "result": result.result,  
        }

    else:  
        return {
            "status": "failed",
            "error": str(result.info),  
        }