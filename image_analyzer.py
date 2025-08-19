from typing import Dict, Any, Optional
from io import BytesIO
from PIL import Image, ImageChops, ImageStat, ExifTags
import numpy as np


IMAGE_MIME_PREFIXES = ("image/")
IMAGE_FILE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp", ".heic"}


def is_image_file(content_type: str, filename: str) -> bool:
    content_type = (content_type or "").lower()
    name = (filename or "").lower()
    if content_type.startswith("image/"):
        return True
    for ext in IMAGE_FILE_EXTENSIONS:
        if name.endswith(ext):
            return True
    return False


def _open_image_rgb(file_bytes: bytes) -> Image.Image:
    img = Image.open(BytesIO(file_bytes))
    return img.convert("RGB")


def _extract_exif(img: Image.Image) -> Dict[str, Any]:
    exif: Dict[str, Any] = {}
    try:
        raw_exif = img.getexif()
        if raw_exif:
            for k, v in raw_exif.items():
                tag = ExifTags.TAGS.get(k, str(k))
                # Convert bytes to string when possible
                if isinstance(v, bytes):
                    try:
                        v = v.decode(errors="ignore")
                    except Exception:
                        v = str(v)
                exif[tag] = v
    except Exception:
        pass

    # Image.info sometimes carries hints like Software, ICCProfile
    try:
        for k, v in (img.info or {}).items():
            if k not in exif:
                exif[k] = v if not isinstance(v, bytes) else v.decode(errors="ignore")
    except Exception:
        pass

    return exif


def _compute_ela_metrics(img: Image.Image, quality: int = 90) -> Dict[str, Any]:
    # Save a JPEG-compressed copy, then compute pixel-wise difference
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    comp = Image.open(BytesIO(buf.getvalue())).convert("RGB")
    ela = ImageChops.difference(img, comp)

    stat = ImageStat.Stat(ela)
    mean_intensity = float(sum(stat.mean) / 3.0)

    # Convert to numpy array for fraction of high residual pixels
    ela_np = np.asarray(ela)
    # Use the max channel per pixel as residual magnitude
    residual = ela_np.max(axis=2)
    high_threshold = 50  # heuristic threshold
    high_fraction = float((residual > high_threshold).mean())

    score = min(100.0, (mean_intensity / 255.0) * 100.0)

    return {
        "meanIntensity": round(mean_intensity, 2),
        "highResidualFraction": round(high_fraction, 4),
        "score": round(score, 2),
        "note": "Higher score/fraction often correlates with more editing, but it's not definitive.",
    }


def _guess_filters_from_exif(exif: Dict[str, Any]) -> Optional[str]:
    software = str(exif.get("Software", "") or exif.get("ProcessingSoftware", ""))
    if not software:
        return None
    sw = software.lower()
    if any(x in sw for x in ["photoshop", "lightroom", "gimp", "snapseed", "vsco", "prisma", "picsart", "canva"]):
        return software
    return software


def analyze_image(file_bytes: bytes, filename: str, content_type: str) -> Dict[str, Any]:
    img = _open_image_rgb(file_bytes)

    exif = _extract_exif(img)
    ela = _compute_ela_metrics(img)

    width, height = img.size
    fmt = img.format or (filename.split(".")[-1].upper() if "." in filename else "")

    result: Dict[str, Any] = {
        "mediaType": "image",
        "filename": filename,
        "contentType": content_type,
        "width": width,
        "height": height,
        "format": fmt,
        "exif": exif,
        "editingSignals": {
            "ela": ela,
        },
        "aiGenerated": {
            "enabled": False,
            "vendor": None,
            "score": None,
            "label": None,
            "reason": "External AI-generated detector not configured.",
        },
    }

    filter_hint = _guess_filters_from_exif(exif)
    if filter_hint:
        result["filterHint"] = filter_hint

    return result


