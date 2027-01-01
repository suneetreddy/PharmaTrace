from io import BytesIO
from datetime import date
import hashlib
import pytest
from PIL import Image
from core.images import preprocess, MAX_BYTES
from database.seed import seed, generate_images
from database.models import Manufacturer, Medicine, Batch, Verification


def image_bytes(fmt):
    stream = BytesIO()
    Image.new("RGB", (100, 80), "white").save(stream, format=fmt)
    return stream.getvalue()


@pytest.mark.parametrize("fmt", ["PNG", "JPEG"])
def test_supported_images(fmt):
    original, processed, quality, detected = preprocess(image_bytes(fmt))
    assert detected == fmt and original.size == processed.size
    assert processed.mode == "L" and quality["brightness"] > 0


@pytest.mark.parametrize("data", [b"", b"not an image", b"abc" * (MAX_BYTES // 3 + 1)])
def test_invalid_images(data):
    with pytest.raises(ValueError):
        preprocess(data)


def test_unsupported_image():
    with pytest.raises(ValueError):
        preprocess(image_bytes("GIF"))


def test_dimension_limit():
    stream = BytesIO()
    Image.new("RGB", (8193, 1)).save(stream, format="PNG")
    with pytest.raises(ValueError, match="dimensions"):
        preprocess(stream.getvalue())


def test_resize():
    stream = BytesIO()
    Image.new("RGB", (2048, 100)).save(stream, format="PNG")
    assert preprocess(stream.getvalue())[1].width == 1024


def test_seed_idempotent(factory, service):
    assert seed(factory, date(2025, 1, 1))
    assert not seed(factory, date(2025, 1, 1))
    assert [len(service.list(m)) for m in (Manufacturer, Medicine, Batch, Verification)] == [10, 30, 100, 200]


def test_demo_images(tmp_path):
    generate_images(tmp_path)
    files = sorted(tmp_path.glob("*.png"))
    assert len(files) == 60
    first = hashlib.sha256(files[0].read_bytes()).digest()
    generate_images(tmp_path)
    assert hashlib.sha256(files[0].read_bytes()).digest() == first
