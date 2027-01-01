from io import BytesIO
from pathlib import Path
from uuid import uuid4
import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 16_000_000
UPLOADS = Path(__file__).resolve().parents[1] / "uploads"


def preprocess(data):
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Image must be between 1 byte and 8 MB.")
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in ("PNG", "JPEG"):
                raise ValueError("Only PNG and JPEG images are supported.")
            if image.width * image.height > MAX_PIXELS or max(image.size) > 8192:
                raise ValueError("Image dimensions exceed the limit.")
            fmt = image.format
            image.load()
            original = image.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Image could not be decoded.") from exc
    gray = cv2.cvtColor(np.asarray(original), cv2.COLOR_RGB2GRAY)
    resized = cv2.resize(gray, (min(1024, gray.shape[1]), max(1, round(gray.shape[0] * min(1, 1024 / gray.shape[1])))))
    denoised = cv2.GaussianBlur(resized, (3, 3), 0)
    contrast = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(denoised)
    sharpened = cv2.addWeighted(contrast, 1.5, cv2.GaussianBlur(contrast, (3, 3), 0), -0.5, 0)
    quality = {"brightness": round(float(gray.mean()), 1), "sharpness": round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 1)}
    return original, Image.fromarray(sharpened), quality, fmt


def store_image(original, fmt):
    UPLOADS.mkdir(exist_ok=True)
    path = UPLOADS / (uuid4().hex + (".png" if fmt == "PNG" else ".jpg"))
    original.save(path, format=fmt)
    return path.name
