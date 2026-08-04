from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.database import get_db
from app.db.models import EvaluationReportModel, TenderModel, UserModel, BidderModel

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    total_tenders = await db.scalar(select(func.count(TenderModel.id))) or 0
    total_evaluations = await db.scalar(select(func.count(EvaluationReportModel.id))) or 0
    total_bidders = await db.scalar(select(func.count(BidderModel.id))) or 0

    sums = await db.execute(
        select(
            func.sum(EvaluationReportModel.eligible_count),
            func.sum(EvaluationReportModel.not_eligible_count),
            func.sum(EvaluationReportModel.manual_review_count),
            func.sum(EvaluationReportModel.total_bidders),
        )
    )
    row = sums.one()
    total_eligible = row[0] or 0
    total_not_eligible = row[1] or 0
    total_review = row[2] or 0
    total_evaluated = row[3] or 0

    def pct(n): return round(n / total_evaluated * 100, 1) if total_evaluated > 0 else 0

    eligibility = {
        "total_evaluated": total_evaluated,
        "eligible": total_eligible,
        "not_eligible": total_not_eligible,
        "manual_review": total_review,
        "eligible_pct": pct(total_eligible),
        "not_eligible_pct": pct(total_not_eligible),
        "review_pct": pct(total_review),
    }

    recent_result = await db.execute(
        select(EvaluationReportModel)
        .order_by(EvaluationReportModel.generated_at.desc())
        .limit(5)
    )
    recent = [
        {
            "id": r.id,
            "tender_title": r.tender_title or "Untitled",
            "total_bidders": r.total_bidders,
            "eligible": r.eligible_count,
            "not_eligible": r.not_eligible_count,
            "manual_review": r.manual_review_count,
            "generated_at": r.generated_at.isoformat(),
        }
        for r in recent_result.scalars().all()
    ]

    six_months_ago = datetime.now(timezone.utc) - timedelta(days=180)
    trend_result = await db.execute(
        select(EvaluationReportModel)
        .where(EvaluationReportModel.generated_at >= six_months_ago)
        .order_by(EvaluationReportModel.generated_at)
    )
    reports = trend_result.scalars().all()

    monthly: dict = defaultdict(lambda: {"evaluations": 0, "eligible": 0, "total": 0})
    for r in reports:
        key = r.generated_at.strftime("%Y-%m")
        monthly[key]["evaluations"] += 1
        monthly[key]["eligible"] += r.eligible_count
        monthly[key]["total"] += r.total_bidders

    monthly_trend = [
        {
            "month": month,
            "evaluations": data["evaluations"],
            "eligible_bidders": data["eligible"],
            "total_bidders": data["total"],
        }
        for month, data in sorted(monthly.items())
    ]

    this_month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0)
    this_month_count = await db.scalar(
        select(func.count(EvaluationReportModel.id))
        .where(EvaluationReportModel.generated_at >= this_month_start)
    ) or 0

    return {
        "overview": {
            "total_tenders": total_tenders,
            "total_evaluations": total_evaluations,
            "total_bidders": total_bidders,
            "evaluations_this_month": this_month_count,
        },
        "eligibility": eligibility,
        "recent_evaluations": recent,
        "monthly_trend": monthly_trend,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health-detailed")
async def detailed_health(
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    from app.config import settings
    import redis as redis_lib

    checks = {}

    try:
        await db.scalar(select(func.count(TenderModel.id)))
        checks["database"] = {"status": "ok"}
    except Exception as e:
        checks["database"] = {"status": "error", "detail": str(e)}

    try:
        r = redis_lib.from_url(settings.redis_url, socket_connect_timeout=2)
        r.ping()
        checks["redis"] = {"status": "ok"}
    except Exception:
        checks["redis"] = {"status": "unavailable", "detail": "Redis not reachable"}

    checks["llm"] = {
        "status": "configured" if settings.gemini_api_key else "not_configured",
        "provider": "gemini",
    }

    checks["storage"] = {
        "status": "s3" if settings.s3_enabled else "local_disk",
        "bucket": settings.s3_bucket_name if settings.s3_enabled else None,
    }

    checks["email"] = {
        "status": "configured" if settings.sendgrid_api_key else "not_configured",
    }

    overall = "ok" if all(
        v.get("status") in ("ok", "configured", "s3", "local_disk")
        for v in checks.values()
    ) else "degraded"

    return {"overall": overall, "checks": checks, "env": settings.app_env}