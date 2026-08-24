import uuid
from typing import TypedDict

import cloudinary.uploader

from backend.app.core import cloudinary_config  # noqa: F401 — runs cloudinary.config()
from backend.app.core.celery_app import celery_app
from backend.app.core.config import settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)

class UploadResponse(TypedDict):
    url: str
    image_type: str
    public_id: str
    thumbnail_url: str | None


@celery_app.task(
    name="upload_profile_image_task",
    bind=True,
    max_retries=3,
    soft_time_limit=10,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=60,
)
def upload_profile_image_task(
    self, file_data: bytes, image_type: str, user_id: str, content_type: str
) -> UploadResponse:
    logger.info(f"Starting image upload for user {user_id}, type: {image_type}")

    if content_type not in settings.ALLOWED_MIME_TYPES:
        # Not retried — a bad content type will never become valid on
        # retry, so raising ValueError (not caught by autoretry_for's
        # generic Exception handling below in spirit) fails fast.
        raise ValueError(
            f"Invalid file type: {content_type}. "
            f"Allowed types: {', '.join(settings.ALLOWED_MIME_TYPES)}"
        )

    file_size_mb = len(file_data) / (1024 * 1024)
    max_size_mb = settings.MAX_FILE_SIZE / (1024 * 1024)
    if file_size_mb > max_size_mb:
        raise ValueError(f"File too large: {file_size_mb:.2f}MB. Maximum allowed: {max_size_mb:.1f}MB")

    upload_options = {
        "resource_type": "image",
        "folder": f"profiles/{user_id}",
        "public_id": f"{image_type}_{uuid.uuid4()}",
        "overwrite": True,
        "allowed_formats": ["jpg", "jpeg", "png"],
        "eager": [
            {"width": 800, "height": 800, "crop": "limit"},
            {"width": 200, "height": 200, "crop": "fill"},
        ],
        "tags": [f"user_{user_id}", image_type],
        "quality": "auto:good",
        "fetch_format": "auto",
    }

    logger.debug(f"Uploading image with options: {upload_options}")
    result = cloudinary.uploader.upload(file_data, **upload_options)
    logger.debug(f"Cloudinary upload result: {result}")

    if not result.get("secure_url"):
        raise ValueError("Upload successful but secure URL not received from Cloudinary")

    eager_results = result.get("eager", [])
    response: UploadResponse = {
        "url": result["secure_url"],
        "image_type": image_type,
        "public_id": result["public_id"],
        "thumbnail_url": eager_results[1]["secure_url"] if len(eager_results) > 1 else None,
    }

    for key in ("url", "image_type", "public_id"):
        if not response.get(key):
            raise ValueError(f"Required field {key} missing in upload response")

    logger.info(
        f"Successfully uploaded {image_type} image for user {user_id}. "
        f"URL: {response['url']}, "
        f"Thumbnail: {response.get('thumbnail_url', 'No thumbnail')}, "
        f"Public ID: {response['public_id']}"
    )
    return response