import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="send_evaluation_email",
    max_retries=3,
    default_retry_delay=60,
)
def send_evaluation_email_task(
    to_email: str,
    to_name: str,
    tender_title: str,
    report_id: str,
    eligible: int,
    not_eligible: int,
    manual_review: int,
):
    """Background mein email bhejo."""
    from app.services.email_service import send_evaluation_complete_email
    try:
        success = send_evaluation_complete_email(
            to_email=to_email,
            to_name=to_name,
            tender_title=tender_title,
            report_id=report_id,
            eligible_count=eligible,
            not_eligible_count=not_eligible,
            manual_review_count=manual_review,
        )
        if not success:
            logger.warning(f"Email not sent to {to_email} — check SendGrid config")
    except Exception as exc:
        logger.error(f"Email task failed: {exc}")
        raise self.retry(exc=exc)


@celery_app.task(name="send_welcome_email")
def send_welcome_email_task(to_email: str, to_name: str):
    """Welcome email background mein."""
    from app.services.email_service import send_welcome_email
    send_welcome_email(to_email, to_name)