import warnings
from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


IMAGE_LIMIT = 12 * 1024 * 1024
VIDEO_LIMIT = 200 * 1024 * 1024
PDF_LIMIT = 250 * 1024 * 1024
IMAGE_FORMATS = {"JPEG": {".jpg", ".jpeg"}, "PNG": {".png"}, "WEBP": {".webp"}}
IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _validate_size(upload, limit):
    if upload.size > limit:
        raise ValidationError("The uploaded file exceeds the allowed size.")


def validate_public_image(upload):
    _validate_size(upload, IMAGE_LIMIT)
    if Path(upload.name).suffix.lower() not in {suffix for values in IMAGE_FORMATS.values() for suffix in values}:
        raise ValidationError("Use a JPEG, PNG, or WebP image.")
    if upload.content_type and upload.content_type not in IMAGE_MIME_TYPES:
        raise ValidationError("The image content type is not allowed.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(upload)
            if image.format not in IMAGE_FORMATS or Path(upload.name).suffix.lower() not in IMAGE_FORMATS[image.format]:
                raise ValidationError("The file extension does not match the image format.")
            if image.width > 8192 or image.height > 8192 or image.width * image.height > 40_000_000:
                raise ValidationError("The image dimensions exceed the allowed limit.")
            image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ValidationError("The uploaded image is invalid or too large to decode.") from error
    finally:
        upload.seek(0)


def validate_mp4_upload(upload):
    _validate_size(upload, VIDEO_LIMIT)
    if Path(upload.name).suffix.lower() != ".mp4":
        raise ValidationError("Upload an MP4 video.")
    if upload.content_type and upload.content_type not in {"video/mp4", "application/mp4"}:
        raise ValidationError("The video content type is not allowed.")
    header = upload.read(12)
    upload.seek(0)
    if len(header) < 12 or header[4:8] != b"ftyp":
        raise ValidationError("The uploaded file is not a valid MP4 container.")


def validate_pdf_upload(upload):
    _validate_size(upload, PDF_LIMIT)
    if Path(upload.name).suffix.lower() != ".pdf":
        raise ValidationError("Upload a PDF digital edition.")
    if upload.content_type and upload.content_type != "application/pdf":
        raise ValidationError("The digital edition content type is not allowed.")
    if upload.read(5) != b"%PDF-":
        upload.seek(0)
        raise ValidationError("The uploaded file is not a valid PDF.")
    upload.seek(0)


def _image_upload_path(folder, filename):
    suffix = Path(filename).suffix.lower()
    return f"{folder}/{uuid4().hex}{suffix}"


def character_portrait_path(_instance, filename):
    return _image_upload_path("characters", filename)


def publication_cover_path(_instance, filename):
    return _image_upload_path("publications/covers", filename)


def preview_page_path(_instance, filename):
    return _image_upload_path("publications/previews", filename)


def mp4_upload_path(_instance, _filename):
    return f"trailers/{uuid4().hex}.mp4"


def pdf_upload_path(_instance, _filename):
    return f"editions/{uuid4().hex}.pdf"
