"""Safe image handling: check it is really an image, limit size, shrink, store as WebP."""
import io
import os

from django.core.files.base import ContentFile
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

MAX_BYTES = 5 * 1024 * 1024  # 5 MB upload
MAX_SIDE = 1600  # longest side after shrinking
ALLOWED = {"JPEG", "PNG", "WEBP"}


def clean_image(upload):
    """Return a WebP ContentFile for `upload`, or raise a clear validation error."""
    if upload.size > MAX_BYTES:
        raise serializers.ValidationError("Image is larger than 5 MB. Compress it and try again.")
    try:
        img = Image.open(upload)
        img.verify()
        upload.seek(0)
        img = Image.open(upload)
        if img.format not in ALLOWED:
            raise serializers.ValidationError("Use a JPG, PNG or WebP image.")
        img = img.convert("RGB") if img.mode not in ("RGB", "RGBA") else img
        img.thumbnail((MAX_SIDE, MAX_SIDE))
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise serializers.ValidationError("That file is not a valid image.")
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=82, method=4)
    stem = os.path.splitext(os.path.basename(upload.name))[0][:40] or "image"
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in stem)
    return ContentFile(buf.getvalue(), name=f"{safe}.webp")
