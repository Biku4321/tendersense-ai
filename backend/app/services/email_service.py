import logging
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, To, From, Subject, HtmlContent

from app.config import settings

logger = logging.getLogger(__name__)


def send_evaluation_complete_email(
    to_email: str,
    to_name: str,
    tender_title: str,
    report_id: str,
    eligible_count: int,
    not_eligible_count: int,
    manual_review_count: int,
) -> bool:
    """
    Evaluation complete hone pe email bhejo.
    Returns True if sent successfully, False otherwise.
    """
    if not settings.sendgrid_api_key:
        logger.warning("SendGrid API key not configured — skipping email")
        return False

    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #1a56db;">TenderSense — Evaluation Complete</h2>
        <p>Hello {to_name},</p>
        <p>The evaluation for <strong>{tender_title}</strong> has been completed.</p>

        <div style="background: #f3f4f6; padding: 16px; border-radius: 8px; margin: 20px 0;">
            <h3 style="margin: 0 0 12px 0;">Summary</h3>
            <p style="margin: 4px 0; color: #16a34a;">✅ Eligible: <strong>{eligible_count}</strong></p>
            <p style="margin: 4px 0; color: #dc2626;">❌ Not Eligible: <strong>{not_eligible_count}</strong></p>
            <p style="margin: 4px 0; color: #d97706;">⚠️ Manual Review: <strong>{manual_review_count}</strong></p>
        </div>

        <a href="{settings.frontend_url}/audit?report={report_id}"
           style="background:
                  text-decoration: none; border-radius: 6px; display: inline-block;">
            View Full Report
        </a>

        <p style="color: #6b7280; font-size: 12px; margin-top: 32px;">
            This is an automated notification from TenderSense AI.
        </p>
    </div>
    """

    try:
        sg = SendGridAPIClient(settings.sendgrid_api_key)
        message = Mail(
            from_email=From(settings.email_from, "TenderSense AI"),
            to_emails=To(to_email, to_name),
            subject=Subject(f"Evaluation Complete — {tender_title}"),
            html_content=HtmlContent(html_content),
        )
        response = sg.send(message)
        logger.info(
            f"Email sent to {to_email} | "
            f"Status: {response.status_code} | "
            f"Report: {report_id}"
        )
        return response.status_code in (200, 202)

    except Exception as e:
        logger.error(f"Email sending failed to {to_email}: {e}")
        return False


def send_welcome_email(to_email: str, to_name: str) -> bool:
    """Registration ke baad welcome email."""
    if not settings.sendgrid_api_key:
        return False

    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #1a56db;">Welcome to TenderSense AI</h2>
        <p>Hello {to_name},</p>
        <p>Your account has been created successfully.</p>
        <p>You can now login and start evaluating tenders.</p>
        <a href="{settings.frontend_url}"
           style="background:
                  text-decoration: none; border-radius: 6px; display: inline-block;">
            Go to TenderSense
        </a>
    </div>
    """
    try:
        sg = SendGridAPIClient(settings.sendgrid_api_key)
        message = Mail(
            from_email=From(settings.email_from, "TenderSense AI"),
            to_emails=To(to_email, to_name),
            subject=Subject("Welcome to TenderSense AI"),
            html_content=HtmlContent(html_content),
        )
        response = sg.send(message)
        return response.status_code in (200, 202)
    except Exception as e:
        logger.error(f"Welcome email failed: {e}")
        return False