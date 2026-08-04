import logging
from pathlib import Path
import boto3
from botocore.exceptions import ClientError
from botocore.config import Config

from app.config import settings

logger = logging.getLogger(__name__)


def _get_s3_client():
    """
    S3 client banao.
    AWS S3 aur Cloudflare R2 dono same boto3 client use karte hain —
    sirf endpoint_url alag hota hai R2 ke liye.
    """
    kwargs = dict(
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
        config=Config(
            retries={"max_attempts": 3, "mode": "adaptive"},
        ),
    )
    if settings.s3_endpoint_url:
        kwargs["endpoint_url"] = settings.s3_endpoint_url

    return boto3.client("s3", **kwargs)


async def upload_to_s3(
    file_bytes: bytes,
    s3_key: str,
    content_type: str = "application/octet-stream",
) -> str:
    """
    File S3 pe upload karo.
    
    s3_key = S3 mein file ka path, jaise:
      "tenders/abc123.pdf"
      "bids/bidder001/docs/financial.pdf"
    
    Returns: S3 key (future mein URL generate karne ke liye)
    """
    try:
        client = _get_s3_client()
        client.put_object(
            Bucket=settings.s3_bucket_name,
            Key=s3_key,
            Body=file_bytes,
            ContentType=content_type,
            ServerSideEncryption="AES256",
        )
        logger.info(f"Uploaded to S3: {s3_key}")
        return s3_key

    except ClientError as e:
        logger.error(f"S3 upload failed for {s3_key}: {e}")
        raise RuntimeError(f"File upload failed: {e}")


def generate_presigned_url(s3_key: str, expires_in: int = 3600) -> str:
    """
    Temporary download URL generate karo.
    
    expires_in = seconds (default: 1 hour)
    Iske baad URL invalid ho jaayega — security ke liye
    
    USE CASE: Report download karne ke liye
    """
    try:
        client = _get_s3_client()
        url = client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.s3_bucket_name, "Key": s3_key},
            ExpiresIn=expires_in,
        )
        return url
    except ClientError as e:
        logger.error(f"Presigned URL generation failed: {e}")
        raise RuntimeError(f"Could not generate download URL: {e}")


def delete_from_s3(s3_key: str) -> bool:
    """File S3 se delete karo."""
    try:
        client = _get_s3_client()
        client.delete_object(Bucket=settings.s3_bucket_name, Key=s3_key)
        logger.info(f"Deleted from S3: {s3_key}")
        return True
    except ClientError as e:
        logger.error(f"S3 delete failed: {e}")
        return False