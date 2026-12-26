"""Bounded image/PDF validation, page rasterization, quality and focused crops."""

from __future__ import annotations

import io
import math
import re
from dataclasses import dataclass

from PIL import Image, ImageFilter, ImageStat

from commander.document_intelligence.contracts import BoundingBox
from commander.document_intelligence.verification import QualityAssessment
from commander.errors import DomainError

SUPPORTED_MEDIA_TYPES = ("image/png", "image/jpeg", "application/pdf")


@dataclass
class PageImage:
    page_number: int
    media_type: str
    data: bytes
    width: int
    height: int


def detect_media_type(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    return None


def sanitize_filename(name: str) -> str:
    base = re.split(r"[\\/]", name or "")[-1]
    base = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip(" .")
    if not base:
        base = "document"
    stem, dot, suffix = base.rpartition(".")
    if not dot:
        return base[:255]
    return (stem[: 254 - len(suffix)] + "." + suffix)[:255]


def _validate_image(data: bytes, max_pixels: int) -> tuple[Image.Image, int, int]:
    try:
        image = Image.open(io.BytesIO(data), formats=("PNG", "JPEG"))
        if image.width * image.height > max_pixels:
            raise DomainError(
                "The image dimensions exceed the allowed limit", 413, "file_too_large"
            )
        image.verify()
        image = Image.open(io.BytesIO(data), formats=("PNG", "JPEG"))
        image.load()
    except DomainError:
        raise
    except Exception:
        raise DomainError(
            "The uploaded image is corrupted or unsupported", 422, "invalid_file"
        ) from None
    width, height = image.size
    if width <= 0 or height <= 0 or width * height > max_pixels:
        raise DomainError("The image dimensions exceed the allowed limit", 413, "file_too_large")
    return image.convert("RGB"), width, height


def _render_pdf(data: bytes, max_pages: int, max_pixels: int) -> list[PageImage]:
    try:
        import pypdfium2 as pdfium
    except Exception:
        raise DomainError("PDF rendering is unavailable", 503, "pdf_unavailable") from None
    try:
        document = pdfium.PdfDocument(data)
    except Exception:
        raise DomainError(
            "The uploaded PDF is corrupted or encrypted", 422, "invalid_file"
        ) from None
    pages: list[PageImage] = []
    try:
        count = len(document)
        if count <= 0:
            raise DomainError("The PDF contains no pages", 422, "invalid_file")
        if count > max_pages:
            raise DomainError(
                f"PDF contains {count} pages; maximum is {max_pages}",
                413,
                "too_many_pages",
            )
        for index in range(count):
            page = document[index]
            try:
                width, height = page.get_size()
                scale = min(2.0, (max_pixels / max(1, width * height)) ** 0.5)
                scale = max(0.5, scale)
                if math.ceil(width * scale) * math.ceil(height * scale) > max_pixels:
                    raise DomainError(
                        "Rendered PDF page exceeds the pixel limit", 413, "file_too_large"
                    )
                bitmap = page.render(scale=scale)
                try:
                    image = bitmap.to_pil().convert("RGB")
                finally:
                    bitmap.close()
                if image.width * image.height > max_pixels:
                    raise DomainError(
                        "Rendered PDF page exceeds the pixel limit", 413, "file_too_large"
                    )
                buffer = io.BytesIO()
                image.save(buffer, format="PNG", optimize=True)
                pages.append(
                    PageImage(
                        page_number=index + 1,
                        media_type="image/png",
                        data=buffer.getvalue(),
                        width=image.width,
                        height=image.height,
                    )
                )
            finally:
                page.close()
    finally:
        document.close()
    return pages


def render_pages(data: bytes, media_type: str, max_pages: int, max_pixels: int) -> list[PageImage]:
    if media_type == "application/pdf":
        return _render_pdf(data, max_pages, max_pixels)
    image, width, height = _validate_image(data, max_pixels)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return [
        PageImage(
            page_number=1,
            media_type="image/png",
            data=buffer.getvalue(),
            width=width,
            height=height,
        )
    ]


def assess_quality(page: PageImage) -> QualityAssessment:
    try:
        image = Image.open(io.BytesIO(page.data), formats=("PNG", "JPEG")).convert("L")
    except Exception:
        return QualityAssessment(unreadable=True)
    width, height = image.size
    stat = ImageStat.Stat(image)
    contrast = float(stat.stddev[0]) if stat.stddev else 0.0
    edges = image.filter(ImageFilter.FIND_EDGES)
    edge_stat = ImageStat.Stat(edges)
    edge_std = float(edge_stat.stddev[0]) if edge_stat.stddev else 0.0
    low_resolution = width < 600 or height < 400 or width * height < 300_000
    low_contrast = contrast < 25.0
    blurred = edge_std < 8.0
    unreadable = width < 100 or height < 100 or contrast < 8.0
    return QualityAssessment(
        width=width,
        height=height,
        contrast=round(contrast, 2),
        unreadable=unreadable,
        low_resolution=low_resolution,
        low_contrast=low_contrast,
        blurred=blurred,
    )


def focused_crop(page: PageImage, bbox: BoundingBox | None) -> tuple[bytes, dict]:
    """Crop a padded evidence box, or a deterministic bottom region when absent."""
    image = Image.open(io.BytesIO(page.data), formats=("PNG", "JPEG")).convert("RGB")
    width, height = image.size
    if bbox is not None:
        x0 = max(0.0, bbox.x0 - 0.04)
        y0 = max(0.0, bbox.y0 - 0.04)
        x1 = min(1.0, bbox.x1 + 0.04)
        y1 = min(1.0, bbox.y1 + 0.04)
        source = "model_bbox"
    else:
        x0, y0, x1, y1 = 0.0, 0.45, 1.0, 1.0
        source = "bottom_region"
    box = (
        int(x0 * width),
        int(y0 * height),
        max(int(x1 * width), int(x0 * width) + 1),
        max(int(y1 * height), int(y0 * height) + 1),
    )
    cropped = image.crop(box)
    buffer = io.BytesIO()
    cropped.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue(), {
        "source": source,
        "x0": round(box[0] / width, 4),
        "y0": round(box[1] / height, 4),
        "x1": round(box[2] / width, 4),
        "y1": round(box[3] / height, 4),
        "width": cropped.width,
        "height": cropped.height,
    }
